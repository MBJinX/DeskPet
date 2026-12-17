using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;

namespace PixelJinx {
    // Exercise the production WPF window after Loaded. Never read or write
    // the user's preferences, and never depend on simulated mouse input.
    sealed partial class Daily {
        static void Require(bool ok,string message){
            if(!ok) throw new InvalidDataException(message);
        }
        string PixelHash(){
            var bytes=new byte[buffer.Length*4];
            Buffer.BlockCopy(buffer,0,bytes,0,bytes.Length);
            using(var sha=SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
        }
        // Use the actual dispatcher tick and queue. Only move the deadlines;
        // unlike a planner-only check this catches accidental timer resets.
        void DrainTestQueue(){
            for(int i=0;todo.Count>0&&i<12;i++){
                started=clock.ElapsedMilliseconds-600000;
                Tick();
            }
            Require(todo.Count==0&&C.kind=="pose","Unfinished sequence: "+now.Id);
        }
        void CheckIdle(string look){
            pref.Auto=pref.AutoPose=true;
            pref.Roam=pref.AutoLook=pref.AutoTour=false;
            pref.HideForGames=false;
            pref.Look=look;skin=book.skins[look];
            Begin(new Step(skin.home));
            Require(idle.NextPose(skin,skin.home,true)==null,"Left an attached window");
            poseAt=0;
            Tick();DrainTestQueue();
            string seat=now.Id;
            Require(seat!=skin.home&&seat!="stand","No automatic seat: "+look);
            if(seat=="ledge")Require(shelf>0,"Missing seat support: "+look);
            long deadline=poseAt;
            ambientAt=0;Tick();
            Require(C.kind=="action"&&C.from==seat&&automatic,"Missing seated activity: "+look);
            DrainTestQueue();
            Require(now.Id==seat&&poseAt==deadline,"Seated action postponed or cancelled posture change");
            poseAt=0;Tick();DrainTestQueue();
            Require(skin.Seated?now.Id!=seat:now.Id=="stand","Stuck in seat: "+look);
            pref.AutoPose=false;
            poseAt=0;ambientAt=long.MaxValue;
            string held=now.Id;
            Tick();Require(now.Id==held,"Ignored posture lock");
            pref.AutoPose=true;
            pref.Muted=Catalog.Keys.ToList();DelayPose();ambientAt=0;
            Tick();Require(now.Id==held,"Played disabled category");
            pref.Muted.Clear();
            int actions=skin.clips.Values.Count(c=>c.kind=="action");
            var catalog=Catalog.Keys.SelectMany(k=>Catalog.Filter(skin,pref,false,k,null,"")).ToArray();
            Require(catalog.Length==actions&&catalog.Distinct().Count()==actions,"Incorrect gallery: "+look);
        }
        void CheckLibrary(){
            pref.Look="elf";skin=book.skins[pref.Look];
            Begin(new Step("stand"));
            RightClickForTest();
            Require(library!=null&&library.View.IsVisible,"Right click did not open the panel directly");
            var panel=library.View;
            Require(Library.ShouldClose(false,false,false,12000)&&!Library.ShouldClose(false,false,false,11999),
                    "Panel timeout");
            Require(Library.ShouldClose(false,true,false,0)&&!Library.ShouldClose(true,true,false,60000)
                    &&!Library.ShouldClose(false,true,true,0),"Panel pin or focus handling");
            var looksTab=(RadioButton)panel.FindName("Tab4");
            looksTab.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            Require(((UniformGrid)panel.FindName("Looks")).Children.Count==8,"Wardrobe");
            Require(((UniformGrid)panel.FindName("Postures")).Children.Count==5,"Postures");
            ((RadioButton)panel.FindName("Tab0")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            var search=(TextBox)panel.FindName("Search");
            var grid=(UniformGrid)panel.FindName("Cards");
            search.Text="晃脚丫";
            Require(grid.Children.Count==1,"Search failed");
            var row=(Grid)grid.Children[0];
            var star=(Button)row.Children[1];
            star.RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            Require(pref.Favorites.SequenceEqual(new[]{"elf/card-kick"}),"Favorite was not added");
            ((Button)row.Children[0]).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            Require(now.Id=="on-edge"&&todo.Peek().Id=="card-kick","Missing sit before playing");
            DrainTestQueue();
            Require(now.Id=="ledge","Seated card returned to standing");
            ChangeSkin("clove");DrainTestQueue();
            Require(pref.Look=="clove"&&!Catalog.Filter(skin,pref,true,null,null,"").Any(),"Favorites crossed skins");
            Require(grid.Children.Count==skin.clips.Values.Count(c=>c.kind=="action"),"Stale gallery");
            RightClickForTest();
            Require(library==null&&!panel.IsVisible,"Second right click did not dismiss the panel");
            Console.WriteLine("Idle and library OK: posture deadlines, filters, search, favorites and playback");
        }
        void RightClickForTest(){
            RaiseEvent(new MouseButtonEventArgs(Mouse.PrimaryDevice,Environment.TickCount,MouseButton.Right){
                RoutedEvent=MouseRightButtonUpEvent
            });
        }
        void CheckQuiet(){
            pref.Look="classic";skin=book.skins[pref.Look];
            pref.Auto=pref.AutoPose=true;
            Begin(new Step("stand"));Draw(0);
            int x=pref.X,y=pref.Y;
            var far=new System.Drawing.Point(x-pref.Size*2,y);
            var near=new System.Drawing.Point(x+20,y);
            Require(!QuietTick(10,far)&&!QuietTick(50,near)&&QuietTick(400,near)&&
                sheetKey=="glances/classic-stand.png"&&oldFrame==16,"Missing right glance");
            StopEffects();
            Require(!quiet.Looking&&sheetKey==C.file&&pref.X==x&&pref.Y==y,"Glance cleanup");
            long due=quiet.NapAt;
            pref.Pass=true;Require(!QuietTick(due),"Nap during pass-through");pref.Pass=false;
            Require(!QuietTick(due-1)&&QuietTick(due)&&automatic&&Rest=="stand","Timed nap");
            for(int i=0;i<6&&C.kind=="transition";i++){
                started=clock.ElapsedMilliseconds-600000;Tick();
            }
            Require(now.Id=="nap"&&Rest=="stand","Missing nap");
            DrainTestQueue();
            Require(now.Id=="stand"&&quiet.NapAt>=due+480000,"Nap return");
            Begin(new Step("ledge"));Draw(0);
            Require(QuietTick(quiet.NapAt)&&now.Id=="card-doze","Window nap");
            Play("stand");DrainTestQueue();
            Require(now.Id=="stand"&&!automatic&&quiet.NapAt<=clock.ElapsedMilliseconds+180000,"Nap interruption");
        }
        void CheckVisits(){
            VisitChecks.Run(book,visitBook);
            CheckQuiet();
            var json=new System.Web.Script.Serialization.JavaScriptSerializer();
            Require(json.Deserialize<Options>("{}").Visits&&
                !json.Deserialize<Options>(json.Serialize(new Options{Visits=false})).Visits,"Visit preference");
            foreach(string id in visitBook.icons)
                using(var file=Open("visits/"+id+".png"))Require(file.Length>0,id);
            pref.Look="classic";skin=book.skins[pref.Look];
            Begin(new Step("stand"));Draw(0);
            int x=pref.X,y=pref.Y;
            long due=visits.Next;
            Require(pref.Visits&&!VisitorTick(due-1),"Visit too soon");
            pref.Visits=false;Require(!VisitorTick(due),"Visit switch ignored");pref.Visits=true;
            pref.Pass=true;Require(!VisitorTick(due),"Mouse pass-through ignored");pref.Pass=false;
            screenBusy=true;Require(!VisitorTick(due),"Full screen ignored");screenBusy=false;
            paused=true;Require(!VisitorTick(due),"Paused visit");paused=false;
            dragging=true;Require(!VisitorTick(due),"Dragged visit");dragging=false;
            manualHidden=true;Require(!VisitorTick(due),"Hidden visit");manualHidden=false;
            pref.Auto=false;Require(!VisitorTick(due),"Manual mode visit");
            RightClickForTest();
            var panel=library.View;
            ((RadioButton)panel.FindName("Tab2")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            var picker=(ComboBox)panel.FindName("Visitor");
            Require(picker.Items.Count==8,"Visitor selection");
            picker.SelectedIndex=7;
            ((Button)panel.FindName("Invite")).RaiseEvent(new RoutedEventArgs(ButtonBase.ClickEvent));
            Tick();
            Require(library==null&&visit!=null&&visit.Friend=="clove"&&visit.Scene.id=="moth"&&
                visitorLayer.IsVisible&&visitorLayer.Passive,"Visit preview");
            visit.Start=clock.ElapsedMilliseconds-5700;Tick();
            Require(now.Id=="shy"&&Rest=="stand"&&pref.Look=="classic","Wrong host");
            visit.Start=clock.ElapsedMilliseconds-Visit.Duration;Tick();
            Require(visit==null&&visitorLayer==null&&now.Id=="stand"&&pref.X==x&&pref.Y==y,"Visit cleanup");
            pref.Auto=true;
            Require(VisitorTick(visits.Next)&&visit!=null&&visit.Friend!="clove","Automatic visit");
            Play("cross");DrainTestQueue();
            Require(visitorLayer==null&&Rest=="cross"&&pref.Look=="classic","Manual interruption");
            Begin(new Step("bubble"));Draw(C.frames/2);
            Require(bubbles!=null&&bubbles.IsVisible&&!bubbles.Passive&&!VisitorTick(visits.Next),"Bubble layer");
            Begin(new Step("ledge"));Draw(0);
            Require(bubbles==null,"Bubbles survived their clip");
            Require(RequestVisit("clove")&&VisitorTick(clock.ElapsedMilliseconds)&&visit.ExtraSeat,"Card visitor seat");
            StopVisit();
            perch=new Perch{Host=new IntPtr(-1),Restore="stand",MinLeft=walkArea.Left,MaxLeft=walkArea.Right-pref.Size};
            Require(RequestVisit("clove")&&VisitorTick(clock.ElapsedMilliseconds)&&visit.Still&&!visit.ExtraSeat,"Real sill");
            visit.Start=clock.ElapsedMilliseconds-6100;VisitorTick(clock.ElapsedMilliseconds);
            Require(sheetKey=="glances/classic-ledge.png"&&pref.X==x&&pref.Y==y&&visitorLayer.Passive,"Sill glance");
            CheckPerch(true);
            Require(drop!=null&&now.Id=="parachute"&&perch==null&&visitorLayer==null,"Support loss");
            started=clock.ElapsedMilliseconds-5000;Tick();
            Require(perch!=null&&perch.Floor&&drop==null&&Rest=="ledge","Parachute landing");
            perch=null;pref.X=x;pref.Y=y;Begin(new Step("stand"));Draw(0);
            Console.WriteLine("Visitor layer, interruptions, bubble layer and parachute OK");
        }
        internal void CheckPlayer(){
            timer.Stop();
            Require(window!=IntPtr.Zero && IsLoaded && IsVisible,"The WPF surface did not open");
            Require(book.size==160 && book.fps==48,"Unexpected animation format");
            int clips=0, exchanges=0, poses=0;
            var looks=book.Looks();
            foreach(string look in looks)CheckIdle(look);
            CheckLibrary();
            CheckVisits();
            foreach(string id in looks){
                skin=book.skins[id]; pref.Look=id;
                Begin(new Step(skin.home)); Draw(0);
                Require(buffer.Any(p=>p!=0),"Blank home pose: "+id);
                if(id=="clove")Console.WriteLine("Clove-BGRA "+PixelHash());
                foreach(string pose in skin.Poses()){
                    Begin(new Step(pose));Draw(0,true);
                    Require(sheet.PixelWidth==1280&&sheet.PixelHeight==640&&buffer.Any(p=>p!=0),"Glance atlas "+sheetKey);
                    Draw(31,true);Require(buffer.Any(p=>p!=0),"Empty glance "+sheetKey);
                }
                foreach(string pose in new[]{"cross","knees","side","ledge"}){
                    Require(skin.HasPose(pose),"Missing posture "+id+"/"+pose);
                    Require(skin.Path(skin.home,pose).Count>0&&skin.Path(pose,skin.home).Count>0,"Posture connections");
                    Require(skin.Actions(pose).Count()>=12,"Missing seated actions "+id+"/"+pose);
                }
                foreach(var row in skin.clips){
                    Clip clip=row.Value;
                    using(var stream=Open(clip.file))Require(stream.Length>0,clip.file);
                    if(clip.kind!="transition")Require(MenuCels.Get(clip.file)!=null,"Missing menu image: "+clip.file);
                    // Traverse the real rendering path for each command, including
                    // card poses, flight paths and out-of-bounds particle layers.
                    Begin(new Step(row.Key)); Draw(clip.thumb);
                    Require(buffer.Any(p=>p!=0),"Blank keyframe: "+clip.file);
                    if(clip.kind=="pose")poses++;
                    clips++;
                }
                foreach(string target in looks.Where(k=>k!=id)){
                    var swap=book.Change(id,target,skin.home,book.skins[target].home);
                    Require(swap!=null,"Missing exchange: "+id+" / "+target);
                    using(var stream=Open(swap.Effect.file))Require(stream.Length>0,swap.Effect.file);
                    exchanges++;
                }
                Console.WriteLine("Checked "+id+" ("+skin.clips.Count+" clips)");
            }
            Require(exchanges==book.swaps.Count,"Wrong exchange count");
            Console.WriteLine("DeskPet OK: "+looks.Length+" looks, "+poses+" poses, "+clips+" clips, "+exchanges+" exchanges");
        }
    }
}
