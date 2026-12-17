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
        // Decode the expected cel independently of Draw and compare every
        // displayed pixel, including the optional ledge and flight mirroring.
        readonly int[] reference=new int[160*160];
        void CheckRawCell(bool glance=false){
            int columns=glance?8:C.cols;
            int k=now.Back&&!glance?C.frames-1-oldFrame:oldFrame;
            Require(sheetKey==(glance?QuietTime.Sheet(pref.Look,now.Id):C.file),"Wrong sheet");
            sheet.CopyPixels(new Int32Rect(k%columns*160,k/columns*160,160,160),reference,640,0);
            if(mirrored)for(int y=0;y<160;y++)Array.Reverse(reference,y*160,160);
            if(shelf>0)Perch.Shelf(reference,pref.Look,shelf);
            Require(reference.SequenceEqual(buffer),"Non-atlas pixels "+sheetKey+" "+k);
        }
        void CheckReleasePixels(){
            Require(release!=null&&release.First==oldFrame,"Skipped initial release cell");
            int expected=oldFrame;
            for(int j=0;j<release.Count;j++){
                long age=(j*release.Duration+release.Count-1)/release.Count;
                AdvanceRelease(started+age);
                CheckRawCell(release.Glance);
                if(!release.Glance&&C.releaseNext!=null){
                    Require(oldFrame==expected,"Wrong release successor");
                    expected=C.releaseNext[oldFrame];
                }
            }
            Require(oldFrame==release.Last,"Missed last release frame");
        }
        void CheckQuiet(){
            pref.Look="classic";skin=book.skins[pref.Look];
            pref.Auto=pref.AutoPose=true;
            Begin(new Step("stand"));Draw(108);
            int x=pref.X,y=pref.Y;
            var far=new System.Drawing.Point(x-pref.Size*2,y);
            var near=new System.Drawing.Point(x+20,y);
            Require(!QuietTick(10,far)&&!QuietTick(50,near)&&QuietTick(400,near)&&quiet.Looking,"Glance entry");
            CheckReleasePixels();
            AdvanceRelease(started+release.Duration);
            Require(QuietTick(started,near)&&sheetKey=="glances/classic-stand.png"&&oldFrame==16,"Missing right glance");
            CheckRawCell(true);
            QuietTick(started+670,near);StopLook(true);
            CheckReleasePixels();
            AdvanceRelease(started+release.Duration);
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
        void CheckInterruptions(){
            pref.Auto=false;pref.Look="classic";skin=book.skins[pref.Look];
            int x=pref.X,y=pref.Y;
            Begin(new Step("stand"));Draw(108);
            Play("stand");Require(oldFrame==108&&todo.Count==0,"Restarted same idle");
            Play("knees");
            if(release!=null){
                CheckReleasePixels();
                started=clock.ElapsedMilliseconds-600000;Tick();
            }
            Require(C.kind=="transition"&&skin.End(now)=="knees","Dynamic idle join");
            Draw(9);
            string pixels=PixelHash();string key=now.Id;bool back=now.Back;
            Play("stand");
            Require(now.Id==key&&now.Back!=back&&oldFrame==C.frames-1-9&&PixelHash()==pixels,"Reversal jumped");
            Play("knees");Play("side");
            Require(now.Id==key&&skin.End(now)=="stand"&&todo.Count==2&&skin.End(todo.Peek())=="side","Third pose detour");
            DrainTestQueue();
            Play("ledge");Draw(C.frames-1);
            Require(shelf==53&&skin.End(now)=="ledge","Direct edge support");
            DrainTestQueue();
            Play("stand");DrainTestQueue();
            Play("pet");Draw(C.frames/2);pixels=PixelHash();
            Play("sketch");
            var pending=release;
            Require(pending!=null&&pending.First==oldFrame&&now.Id=="pet"&&PixelHash()==pixels,"Action interruption jumped");
            Play("gamepad");
            Require(release==pending&&todo.ElementAt(1).Id=="gamepad","Repeated click restarted the release");
            SwitchPause();Tick();
            Require(paused&&release==pending&&PixelHash()==pixels,"Pause advanced release");
            SwitchPause();
            CheckReleasePixels();DrainTestQueue();Require(now.Id=="cross","Rapid action destination");
            QueueScene(skin.Route("cross","nap","cross"));
            started=clock.ElapsedMilliseconds-600000;Tick();
            Require(now.Id=="nap","Missing scheduled nap");
            Draw(C.frames/2);Play("story");
            Require(now.Id=="nap"&&release!=null&&todo.Peek().Id=="story","Nap interruption inserted idle");
            DrainTestQueue();
            Play("stand");DrainTestQueue();
            Begin(new Step("cheeks"));
            int extended=C.linger.tracks.SelectMany(track=>track).First(i=>i>=C.frames);
            Draw(extended);Play("tilt");
            Require(release!=null&&release.First==extended,"Extended expression exit");
            CheckReleasePixels();DrainTestQueue();
            Play("profile-left");Draw(C.frames/2);
            int brake=pref.X;Play("pet");DrainTestQueue();
            Require(pref.X==brake,"Walk snapped to destination");
            pref.X=x;pref.Y=y;Begin(new Step("ledge"));Draw(0);
            Play("ride");Draw(C.frames/2);
            int left=ox,top=oy;
            Play("stand");
            Require(release!=null&&release.Move&&ox==left&&oy==top,"Flight snap");
            DrainTestQueue();
            Require(pref.X==x&&pref.Y==y&&now.Id=="stand","Lost launch anchor");
            foreach(string id in new[]{"parachute","shoulder","powpow","skyhop","jump-up","ride","nap","card-doze","spring"}){
                Begin(new Step(id));Draw(C.frames/2);
                Play(C.to);CheckReleasePixels();
                DrainTestQueue();
                Require(pref.X==x&&pref.Y==y,"Release moved anchor "+id);
            }
            Begin(new Step("stand"));Draw(0);
            Play("pet");Draw(C.frames/2);ChangeSkin("clove");
            Require(release!=null&&costume!=null&&todo.Peek().Id==Step.Exchange,"Change while acting");
            CheckReleasePixels();DrainTestQueue();
            Require(pref.Look=="clove"&&now.Id=="stand"&&costume==null,"Incorrect exchange endpoint");
            foreach(string look in book.Looks().Where(k=>book.skins[k].clips.ContainsKey("lift"))){
                pref.Look=look;skin=book.skins[look];
                foreach(string destination in new[]{skin.home,"ledge"}){
                    Begin(new Step("lift"));Draw(destination=="ledge"?49:32);
                    SetDown(skin.home,destination);
                    CheckReleasePixels();DrainTestQueue();
                    Require(now.Id==destination&&pref.X==x&&pref.Y==y,"Lift landing "+look);
                }
            }
            CheckDragRoutes();
            Console.WriteLine("Playback OK: dynamic idle, reversals, rapid actions, nap, linger, walk, ride, costume");
        }
        void CheckDragRoutes(){
            pref.Look="classic";skin=book.skins[pref.Look];
            int x=pref.X,y=pref.Y;
            int target=walkArea.Left+walkArea.Width/3,top=walkArea.Top+walkArea.Height/2;
            int left=target-pref.Size/2,upper=top-pref.Size*108/160;
            foreach(string id in new[]{"ride","jump-up","profile-left","shoulder","pet","nap","stand"}){
                pref.X=x;pref.Y=y;
                Begin(new Step(id));Draw(C.frames/2);
                string pixels=PixelHash();
                pressed=true;DragTo(target+20,top+10);
                Require(now.Id==id&&PixelHash()==pixels&&ox==left+20&&oy==upper+10,"Initial drag jump "+id);
                DragTo(target,top);
                Require(ox==left&&oy==upper,"Delayed pointer tracking "+id);
                string goal=dragPose;
                pressed=dragging=false;LandAt(null);
                Require(todo.All(k=>k.Id!="lift"),"Late lift "+id);
                if(release!=null)CheckReleasePixels();
                Require(ox==left&&oy==upper,"Dragging inherited old trajectory "+id);
                DrainTestQueue();
                Require(now.Id==goal&&pref.X==target&&pref.Y==top,"Quick drag landing "+id);
            }
            Begin(new Step("ride"));Draw(C.frames/2);Play("stand");
            pressed=true;DragTo(target,top);
            Require(release!=null&&release.Move&&ox==left&&oy==upper,"Interrupted return flight");
            CheckReleasePixels();
            for(int i=0;i<4&&now.Id!="lift";i++){started=clock.ElapsedMilliseconds-600000;Tick();}
            Require(now.Id=="lift"&&ox==left&&oy==upper,"No lift after release and posture change");
            Draw(37);
            var seat=new Perch{CenterX=target,CenterY=walkArea.Bottom-pref.Size*52/160};
            pressed=dragging=false;LandAt(seat);DrainTestQueue();
            Require(perch==seat&&now.Id=="ledge"&&pref.Y==seat.CenterY&&seat.Restore=="stand","Lift to ledge");
            perch=null;
            Begin(new Step("profile-left"));Draw(C.frames/2);SwitchPause();
            int frozen=oldFrame;
            pressed=true;DragTo(target,top);pressed=dragging=false;LandAt(null);Tick();
            Require(paused&&oldFrame==frozen&&now.Id=="profile-left"&&todo.All(k=>k.Id!="lift")&&
                ox==left&&oy==upper,"Paused drag advanced");
            SwitchPause();DrainTestQueue();
            Require(now.Id=="stand"&&pref.X==target&&pref.Y==top,"Paused landing drift");
            pref.X=x;pref.Y=y;Begin(new Step("stand"));Draw(0);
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
            CheckRawCell();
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
            CheckRawCell(true);
            Require(sheetKey=="glances/classic-ledge.png"&&pref.X==x&&pref.Y==y&&visitorLayer.Passive,"Sill glance");
            CheckPerch(true);
            Require(drop!=null&&now.Id=="parachute"&&perch==null&&visitorLayer==null,"Support loss");
            started=clock.ElapsedMilliseconds-5000;Tick();
            Require(perch!=null&&perch.Floor&&drop==null&&Rest=="ledge","Parachute landing");
            perch=null;pref.X=x;pref.Y=y;Begin(new Step("stand"));Draw(0);
            CheckInterruptions();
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
