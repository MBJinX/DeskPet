using System;
using System.IO;
using System.Linq;

namespace PixelJinx {
    // This part of --check also runs without a display or WPF.
    static class VisitChecks {
        static void Expect(bool ok,string message){
            if(!ok)throw new InvalidDataException(message);
        }
        static Step Sample(VisitTrack track,Skin model,int t){
            int frame;
            var step=track.At(t,out frame);
            var clip=model.clips[step.Id];
            Expect(frame>=0&&frame<clip.frames&&!clip.Flies&&clip.path==null,"Bad visit frame "+step.Id);
            return step;
        }
        static void CheckQuiet(Book book){
            var q=new QuietTime();
            Expect(q.NapAt==180000,"Initial nap deadline");
            Expect(q.Observe(0,0,0,160)==-1&&q.Observe(5000,0,0,160)==-1,"Parked pointer at launch");
            q.Observe(5100,-200,0,160);q.Observe(5200,-80,0,160);
            Expect(q.Observe(5549,-80,0,160)==-1,"Early glance");
            q.Observe(5550,-250,0,160);q.Observe(5600,-80,0,160);
            Expect(q.Observe(5950,-80,0,160)==0&&q.Observe(7349,80,0,160)==15&&
                q.Observe(7350,80,0,160)==-1,"Left glance length or tracking");
            q.Observe(7360,200,0,160);q.Observe(7900,80,0,160);
            Expect(q.Observe(8300,80,0,160)==-1&&q.Observe(32000,80,0,160)==-1,"Cooldown or re-entry");
            q.Observe(32100,0,320,240);q.Observe(32200,90,0,240);
            Expect(q.Observe(32550,90,0,240)==16&&q.Observe(33949,-80,0,240)==31,"Right glance");
            q.ResetLook();
            Expect(!q.Looking&&q.Observe(62000,0,0,240)<0&&q.NapAt==180000,"Glance interruption");
            var dice=new Random(427);
            q.Slept(180000,dice);
            Expect(q.NapAt>=660000&&q.NapAt<=900000,"Repeat nap deadline");
            q.Touch(234000);Expect(q.NapAt==414000,"Activity did not reset nap");
            var idle=new IdleScenes(dice);
            foreach(var skin in book.skins.Values){
                var opt=new Options();
                foreach(string pose in skin.Poses()){
                    string id=QuietTime.Nap(skin,pose,opt);
                    Expect(QuietTime.IsNap(id)&&skin.Route(pose,id,pose).Last().Id==pose,"Missing nap route");
                    Expect((pose=="ledge")==(id=="card-doze"),"Left the window to nap");
                    for(int i=0;i<30;i++)Expect(!QuietTime.IsNap(idle.Activity(skin,pose,opt,false)),"Early ambient nap");
                    opt.AutoPose=false;
                    Expect((QuietTime.Nap(skin,pose,opt)!=null)==(skin.clips[id].from==pose),"Lost posture lock");
                    opt.AutoPose=true;
                }
                opt.Muted.Add("daily");
                Expect(QuietTime.Nap(skin,"ledge",opt)==null,"Muted nap");
                opt.Auto=false;opt.Muted.Clear();
                Expect(QuietTime.Nap(skin,"knees",opt)==null,"Manual nap");
            }
            var seat=new Perch{MinLeft=-540,MaxLeft=0};
            Expect(seat.Space(-132,-1)==408&&seat.Space(-132,1)==132,"Window side room");
        }
        static void CheckRoutes(Book book){
            int directions=0,pairs=0,interruptions=0,swaps=0,tables=0;
            foreach(string look in book.Looks()){
                Skin skin=book.skins[look];
                var poses=skin.Poses().ToArray();
                var actions=skin.clips.Where(k=>k.Value.kind=="action").ToArray();
                Expect(skin.CanPerch&&skin.clips.Values.Count(c=>c.kind=="transition")==10,"Incomplete pose graph "+look);
                foreach(string a in poses)foreach(string b in poses.Where(p=>p!=a)){
                    var route=skin.Path(a,b);
                    Expect(route.Count==1&&skin.End(route[0])==b,"Indirect pose change "+look+" "+a+"/"+b);
                    var step=route[0];var clip=skin.clips[step.Id];
                    string other=poses.First(k=>k!=a&&k!=b);
                    directions++;
                    for(int frame=0;frame<clip.frames;frame++){
                        int reverse=clip.frames-1-frame;
                        Expect(ReleasePath.Turn(clip,step.Back,frame,a)&&!ReleasePath.Turn(clip,step.Back,frame,b)&&
                            ReleasePath.Turn(clip,step.Back,frame,other)==(frame<reverse),"Wrong turnaround");
                        int ledge=ReleasePath.Shelf(clip,step.Back,frame);
                        Expect(ledge==ReleasePath.Shelf(clip,!step.Back,reverse),"Shelf jumped on reversal");
                        if(frame==0||reverse==0)
                            Expect(ledge==((frame==0?a:b)=="ledge"?53:0),"Wrong shelf endpoint");
                    }
                }
                foreach(var a in actions){
                    var source=a.Value;
                    foreach(var b in actions){
                        var chain=skin.Route(source.to,b.Key);
                        bool change=source.to!=b.Value.from;
                        Expect(chain.Count==(change?3:2)&&chain[change?1:0].Id==b.Key&&
                            chain.Last().Id==b.Value.to&&(!change||skin.End(chain[0])==b.Value.from),"Extra posture in action pair");
                        pairs++;
                    }
                }
                foreach(var item in skin.clips.Where(k=>k.Value.kind=="pose"||k.Value.kind=="action")){
                    var source=item.Value;
                    var next=source.releaseNext;
                    if(next!=null)tables++;
                    if(next!=null)Expect(next.Length==source.CellCount&&next[0]==0&&next[source.frames-1]==source.frames-1,
                        "Broken release table "+source.file);
                    for(int cell=0;cell<source.CellCount;cell++){
                        var tail=new ReleasePath(source,item.Key,cell,book.fps,1024);
                        Expect(tail.First==cell&&(tail.Last==0||tail.Last==source.frames-1)&&
                            tail.Count<=source.CellCount,"Release bounds");
                        Expect(tail.Count==1||tail.Duration*book.fps*3>=tail.Count*2000,"Fast release");
                        int expected=cell;
                        for(int i=0;i<tail.Count;i++){
                            int t=(i*tail.Duration+tail.Count-1)/tail.Count;
                            int frame=tail.Cell(t);
                            Expect(frame>=0&&frame<source.CellCount&&(next==null||frame==expected),"Release skipped a cell");
                            if(next!=null)expected=next[frame];
                        }
                        if(tail.Move)Expect(tail.Position(-1100,50,0)==-1100&&
                            tail.Position(-1100,50,tail.Duration)==50,"Interrupted path drift");
                        interruptions++;
                    }
                }
                foreach(string target in book.Looks().Where(k=>k!=look))foreach(string pose in poses){
                    var swap=book.Change(look,target,pose,pose);
                    Skin destination=book.skins[target];
                    string goal=destination.HasPose(pose)?pose:destination.home;
                    Expect(swap!=null&&swap.Plan.Count(s=>s.Id==Step.Exchange)==1&&
                        swap.Plan.Last().Id==goal&&swap.Plan.Count<=4,"Costume route");
                    swaps++;
                }
            }
            var extended=new Clip{frames=5,linger=new Hold{cells=7,cut=2,tracks=new[]{new[]{0,1,5,6,2,3,4}}},
                releaseNext=new[]{0,0,4,4,4,6,2}};
            var viaTable=new ReleasePath(extended,"test",5,48,0);
            Expect(viaTable.Count==4&&viaTable.First==5&&viaTable.Cell(25)==6&&viaTable.Last==4,"Raw cell mapping");
            extended.releaseNext=null;
            var legacy=new ReleasePath(extended,"test",5,48,0);
            Expect(legacy.First==5&&legacy.Cell(25)==6&&legacy.Last==0,"Legacy held expression");
            extended.releaseNext=new[]{0,2,1,4,4,6,2};
            Expect(new ReleasePath(extended,"test",1,48,0).Last==0,"Invalid route cycle");
            for(int cell=0;cell<32;cell++){
                var eyes=new ReleasePath(cell);
                Expect(eyes.Glance&&eyes.First==cell&&eyes.Last/16==cell/16&&
                    (eyes.Last%16==0||eyes.Last%16==15),"Glance direction changed");
            }
            Console.WriteLine("Transitions OK: "+directions+" directions, "+pairs+" action pairs, "+tables+" tables, "+interruptions+" releases, "+swaps+" exchanges");
        }
        public static void Run(Book book,VisitBook data){
            var random=new Random(813);
            var looks=book.Looks();
            CheckRoutes(book);
            CheckQuiet(book);
            Expect(data.scenes.Length==13&&data.scenes.Count(s=>s.visitor=="*"&&s.motion!="still")==4,"Incomplete scene catalog");
            Expect(data.scenes.All(s=>data.icons.Contains(s.icon)),"Missing prop");
            Expect(IdleScenes.Preferred("blanket",22)&&IdleScenes.Preferred("story",5)&&
                !IdleScenes.Preferred("blanket",6)&&IdleScenes.Preferred("airmail",6)&&
                IdleScenes.Preferred("water",21)&&!IdleScenes.Preferred("water",22),"Day/night");
            int combinations=0;
            foreach(string home in looks){
                var skin=book.skins[home];
                var plan=new VisitSchedule(random);
                Expect(plan.Next>=300000&&plan.Next<=600000,"First visit timing");
                string previous=null,last=null;
                string favorite=home=="clove"?"classic":"clove";
                var appearances=looks.ToDictionary(k=>k,k=>0);
                for(int n=0;n<100;n++){
                    string who=plan.Choose(home,looks);
                    Expect(who!=home&&who!=previous,"Repeated guest");
                    Expect((who==favorite)==(n%2==0),"Favorite should visit every other time");
                    var chosen=plan.Story(data,who);
                    Expect(chosen.id!=last&&chosen.motion!="still","Repeated scene or misplaced sill");
                    Expect(chosen.visitor==(appearances[who]++%2==0?who:"*"),"Per-guest story rotation");
                    previous=who;last=chosen.id;
                    long t=plan.Next;plan.Delay(t);
                    Expect(plan.Next-t>=1200000&&plan.Next-t<=2400000,"Next visit timing");
                }
                var debut=new VisitSchedule(random);
                foreach(string who in looks.Where(k=>k!=home)){
                    var guest=book.skins[who];
                    Expect(debut.Story(data,who,true).id=="sill","Window story");
                    Expect(debut.Story(data,who).visitor==who&&debut.Story(data,who).visitor=="*"&&
                        debut.Story(data,who).visitor==who,"Invited guest story rotation");
                    foreach(var scene in data.scenes.Where(s=>s.visitor==who||s.visitor=="*"))
                    foreach(string pose in skin.Poses()){
                        if((pose=="ledge")!=(scene.motion=="still"))continue;
                        int side=(combinations++%2==0?1:-1);
                        var run=new Visit(skin,pose,who,guest,scene,side,side>0?350:124,0);
                        var props=new Visit.Prop[4];
                        Expect(Sample(run.Host,skin,3900).Id==scene.host&&Sample(run.Guest,guest,3900).Id==scene.guest,"Story cues");
                        Expect(skin.End(Sample(run.Host,skin,Visit.Duration-1))==pose,"Host did not return");
                        if(run.Still){
                            Expect(Sample(run.Host,skin,6200).Id=="ledge"&&Sample(run.Guest,guest,6200).Id=="ledge","Not seated");
                            Expect(run.Glance(5770,false)==(side>0?16:0)&&run.Glance(5770,true)==16&&
                                run.Glance(7170,false)<0,"Mutual glance direction");
                            int hostCell,guestCell;
                            run.Host.At(7170,out hostCell);run.Guest.At(7170,out guestCell);
                            Expect(hostCell==0&&guestCell==0,"Glance did not meet the seated pose");
                            Expect(run.Lift(6200)==0&&run.Away(6200)==0&&run.SeatWidth(6200)==53,"Unsteady seat");
                            var window=new Visit(skin,pose,who,guest,scene,side,130,0,true);
                            Expect(window.SeatWidth(6200)==0&&window.Gap<=130,"Window edge clipping");
                        }else Expect(Sample(run.Guest,guest,8650).Id=="hello","Goodbye");
                        Expect(run.Visibility(0)==0&&run.Visibility(Visit.Duration)==0,"Entry and exit");
                        bool prop=false;
                        for(int t=0;t<=Visit.Duration;t+=41){
                            Sample(run.Host,skin,t);
                            var action=Sample(run.Guest,guest,t);
                            int count=run.Props(t,props);
                            for(int j=0;j<count;j++){
                                var p=props[j];
                                Expect(p.Alpha>=0&&p.Alpha<=1&&Math.Abs(p.X)<200&&p.Y<135&&p.Y>-50,"Prop bounds");
                                if(p.Icon==scene.icon)prop=true;
                                if(p.Icon=="moth"&&action.Id=="butterfly"){
                                    int frame;run.Guest.At(t,out frame);
                                    Expect(frame>=guest.clips["butterfly"].frames*.87,"Duplicate butterfly");
                                }
                            }
                        }
                        Expect(prop,"Invisible prop");
                    }
                }
            }
            var switched=new VisitSchedule(random);
            switched.Story(data,"clove");
            Expect(switched.Choose("clove",looks)=="classic","New host's favorite");
            switched.Story(data,"classic");
            Expect(switched.Choose("classic",looks)=="clove","Original host's favorite");
            var first=switched.Story(data,"clove");
            var second=switched.Story(data,"classic");
            Expect(first.visitor=="*"&&second.visitor=="*"&&first.id!=second.id,"Repeated shared story");
            Expect(combinations==1176,"Missing casting");
            var soap=new Soap();
            soap.Frame(.54,50,-1);
            Expect(!soap.Pop(0,0,50),"Empty bubble hit");
            foreach(var dot in soap.Dots){
                Expect(dot.Alpha>0&&dot.X<0&&soap.Pop(dot.X,dot.Y,51),"Bubble hit");
            }
            soap.Frame(.55,101,-1);
            Expect(soap.Dots.All(p=>p.Burst),"Bubble feedback");
            soap.Frame(.65,451,-1);
            Expect(soap.Dots.All(p=>p.Alpha==0),"Bubble cleanup");
            Console.WriteLine("Visits OK: "+combinations+" casts, 13 stories, glances, naps, schedule, day/night and bubble hits");
        }
    }
}
