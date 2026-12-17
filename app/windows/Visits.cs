using System;
using System.Collections.Generic;
using System.Linq;

namespace PixelJinx {
#pragma warning disable 0649
    sealed class VisitBook {
        public sealed class Scene {
            public string id,visitor,title,host,guest,icon,motion;
        }
        public Scene[] scenes;
        public string[] icons;
    }
#pragma warning restore 0649

    // Use the pet's existing monotonic clock. A busy deadline waits for a
    // real rest pose, instead of replacing an action or queuing extra visits.
    sealed class VisitSchedule {
        readonly Random dice;
        readonly HashSet<string> sharedNext=new HashSet<string>();
        string lastFriend,lastStory;
        public long Next {get;private set;}
        public VisitSchedule(Random random){dice=random;Next=dice.Next(300000,600001);}
        public void Delay(long now){Next=now+dice.Next(1200000,2400001);}
        public string Choose(string home,string[] looks){
            var others=looks.Where(k=>k!=home&&k!=lastFriend).ToArray();
            if(others.Length==0)return null;
            string favorite=home=="clove"?"classic":"clove";
            return others.Contains(favorite)?favorite:others[dice.Next(others.Length)];
        }
        public VisitBook.Scene Story(VisitBook catalog,string visitor,bool sill=false){
            VisitBook.Scene scene;
            if(sill){
                // Sitting together never consumes a guest's debut story.
                scene=catalog.scenes.First(s=>s.motion=="still");
            }else if(sharedNext.Remove(visitor)){
                var shared=catalog.scenes.Where(s=>s.visitor=="*"&&s.motion!="still"&&s.id!=lastStory).ToArray();
                scene=shared[dice.Next(shared.Length)];
            }else{
                scene=catalog.scenes.First(s=>s.visitor==visitor);
                sharedNext.Add(visitor);
            }
            lastFriend=visitor;lastStory=scene.id;
            return scene;
        }
    }

    // A dated series of existing clips and reversible graph transitions.
    // The two timelines meet at the hand-off, even if the host starts sitting.
    sealed class VisitTrack {
        sealed class Part {
            public Step Step;
            public int Start,End,Frames;
        }
        readonly Skin model;
        readonly List<Part> parts=new List<Part>();
        public VisitTrack(Skin skin){model=skin;}
        int Duration {get{return parts.Count==0?0:parts[parts.Count-1].End;}}
        void Add(Step step,int end){
            parts.Add(new Part{Step=step,Start=Duration,End=end,Frames=model.clips[step.Id].frames});
        }
        public void Add(string key,int end,bool reverse=false){Add(new Step(key,reverse),end);}
        public void Hold(string key,int end){
            Add(key,end);parts[parts.Count-1].Frames=1;
        }
        public void Connect(string from,string to,int end){
            var route=model.Path(from,to);
            if(route.Count==0){Add(to,end);return;}
            int start=Duration;
            for(int i=0;i<route.Count;i++)Add(route[i],start+(end-start)*(i+1)/route.Count);
        }
        public Step At(int ms,out int frame){
            int i=0;
            while(i<parts.Count-1&&ms>=parts[i].End)i++;
            var part=parts[i];
            int t=Math.Max(0,ms-part.Start);
            frame=Math.Min(part.Frames-1,t*part.Frames/(part.End-part.Start));
            return part.Step;
        }
    }

    sealed class Visit {
        public const int Duration=10600;
        public readonly string Friend,Pose;
        public readonly VisitBook.Scene Scene;
        public readonly VisitTrack Host,Guest;
        public readonly Skin Other;
        public long Start;
        public readonly int Side;
        public readonly double Gap,Walk;
        public readonly bool Low,Still,ExtraSeat;
        public static double Ease(double v){
            v=Math.Max(0,Math.Min(1,v));return v*v*(3-2*v);
        }
        public Visit(Skin owner,string pose,string friend,Skin other,VisitBook.Scene scene,
                     int side,double room,long now,bool windowSeat=false){
            Pose=pose;Friend=friend;Scene=scene;Other=other;Side=side;Start=now;
            Still=scene.motion=="still";
            Gap=Math.Min(room,Still?136:146);Walk=Math.Min(Math.Max(0,room-Gap),Still?28:99);
            Host=new VisitTrack(owner);
            Guest=new VisitTrack(other);
            if(Still){
                ExtraSeat=!windowSeat;
                Host.Add("ledge",1450);
                Host.Add(scene.host,4040);
                Host.Add("card-kick",5650);
                // Both glance strips begin and end on ledge cell zero.
                Host.Hold("ledge",8150);
                Host.Add("card-beaming",Duration);
                Guest.Add("on-edge",1680);
                Guest.Add(scene.guest,4060);
                Guest.Add("card-tilt",5650);
                Guest.Hold("ledge",7560);
                Guest.Add("card-beaming",9430);
                Guest.Add("on-edge",Duration,true);
                return;
            }
            string prefix=pose==owner.home?"":pose=="ledge"?"card-":pose+"-";
            string receive=owner.clips[scene.host].from;
            Low=!owner.Seated&&receive!="stand"&&receive!="ledge";
            Host.Add(prefix+"tilt",1720);
            Host.Connect(pose,receive,3050);
            Host.Add(scene.host,7280);
            Host.Connect(owner.clips[scene.host].to,pose,8610);
            Host.Add(prefix+"beaming",Duration);
            // The whole visitor is mirrored on the right, including its
            // props and both walk clips. Chunky approaches in two little hops.
            string walk=other.Seated?null:other.clips.ContainsKey("profile-right")?"profile-":"walk-";
            Guest.Add("tilt",820);
            Guest.Add(walk==null?"bounce":walk+"right",2150);
            Guest.Connect(other.home,other.clips[scene.guest].from,2960);
            if(scene.id=="moth"){
                // The first butterfly is already drawn on Clove's finger.
                // Its last frames hand off to one loose butterfly.
                Guest.Add(scene.guest,5220);
                Guest.Add("beaming",7030);
            }else Guest.Add(scene.guest,7030);
            Guest.Connect(other.clips[scene.guest].to,other.home,7970);
            Guest.Add("hello",9410);
            Guest.Add(walk==null?"bounce":walk+"left",Duration);
        }
        public double Away(int t){
            if(Still)return 1-Ease(t/1250.0)+Ease((t-9780)/820.0);
            return (1-Ease((t-730)/1420.0))+Ease((t-9300)/1300.0);
        }
        public double Lift(int t){
            if(Still)return -112*(1-Ease(t/680.0))-Ease((t-10000)/600.0)*94;
            // The visitor first peeks up over the bottom of the tile. Pause
            // with just the face visible before stepping onto the desktop.
            double entry=.56*Ease(t/440.0)+.44*Ease((t-555)/330.0);
            double hop=t<2200?(t-820)/1330.0:(t-9410)/1190.0;
            return (entry-1)*160-Ease((t-10000)/600.0)*81+
                (hop>0&&hop<1?Math.Abs(Math.Sin(2*Math.PI*hop))*(Other.Seated?13:3):0);
        }
        public double Visibility(int t){return Ease(t/205.0)*(1-Ease((t-10000)/600.0));}
        public int Glance(int t,bool guest){
            // The guest on the right is mirrored by VisitLayer, so its source
            // frame must always face right to look back at the host.
            return Still?QuietTime.Frame(t-5770,guest?1:Side):-1;
        }
        public int SeatWidth(int t){
            return ExtraSeat?(int)Math.Round(53*Ease((t-420)/850.0)*Ease((Duration-t-350)/690.0)):0;
        }

        // Coordinates are measured from the top centre of the host tile.
        public struct Prop {
            public string Icon;
            public double X,Y,Size,Alpha,Angle,Flap;
            public bool Flip;
        }
        public int Props(int t,Prop[] output){
            if(Still){
                if(t<=6560||t>=8520)return 0;
                double beat=(t-6560)/1960.0;
                output[0]=new Prop{Icon=Scene.icon,X=Side*Gap*.5,Y=58-28*beat,
                    Size=16+3*Math.Sin(beat*Math.PI),Alpha=.8*Math.Sin(beat*Math.PI)};
                return 1;
            }
            int count=0;
            bool trail=Scene.motion=="rise";
            for(int i=0;i<(trail?3:1);i++){
                bool moth=Scene.id=="moth";
                double f=moth?(t-5070)/2090.0:(t-3340-i*560)/(trail?2480.0:3550.0);
                if(f<=0||f>=1)continue;
                double u=Ease(f),angle=0,x=0,y=0;
                double alpha=Ease(f*6)*Ease((1-f)*6);
                double size=Scene.id=="shark"?38:Scene.id=="snow"?23:31;
                switch(Scene.motion){
                    case "flutter":
                        // Circle over the guest's hand, settle briefly on the
                        // host's hair and lift off just before the goodbye.
                        double land=Ease(f/.68);
                        x=(Gap-(moth?51:23))*(1-land)+Math.Sin(f*15)*(1-land)*16-5*land;
                        y=(1-land)*(moth?58:77)+land*(Low?24:4)-Math.Sin(land*Math.PI)*35-
                            Ease((f-.83)/.17)*24+Math.Sin(18*f)*2;
                        angle=13*Math.Sin(21*f);
                        break;
                    case "pass":
                        double across=.5-.5*Math.Cos(Math.PI*2*f);
                        x=Gap-29-(Gap-58)*across;
                        y=95-Math.Abs(Math.Sin(Math.PI*2*f))*53;
                        angle=-16*Math.Cos(Math.PI*2*f);
                        break;
                    case "bounce":
                        x=Gap*.5+Math.Sin(2*Math.PI*f)*15;
                        y=90-Math.Abs(Math.Sin(3*Math.PI*f))*49;
                        angle=10*Math.Sin(12*f);
                        break;
                    default:
                        x=Gap*(i==0?.70:i==1?.30:.5)+Math.Sin(7*f+i)*14;
                        y=100-116*u;size=i==2?29:22;angle=Math.Sin(f*8)*13;
                        break;
                }
                output[count++]=new Prop{Icon=Scene.icon,X=Side*x,Y=y,Size=size,Alpha=alpha,
                    Angle=Side*angle,Flip=Scene.motion=="pass"&&(f<.5)==(Side>0),
                    Flap=moth?.52*(1-Math.Abs(Math.Cos(13*Math.PI*f))):0};
                if(moth)output[count++]=new Prop{Icon="spark",X=Side*(x+18),Y=y+7,Size=13,
                    Alpha=alpha*Math.Abs(Math.Sin(7*Math.PI*f))};
                if(Scene.id=="snow")for(int n=0;n<3;n++){
                    double fall=(f+n/3.0)%1;
                    output[count++]=new Prop{Icon=Scene.icon,X=Side*(Gap*(1+n)/4+Math.Sin(9*fall)*10),
                        Y=-14+fall*106,Size=14,Alpha=alpha*Math.Sin(Math.PI*fall),Angle=fall*66};
                }
            }
            if(t>=8090&&t<9480){
                double f=(t-8090)/1390.0;
                output[count++]=new Prop{Icon="heart",X=Side*Gap*.5,Y=65-33*f,
                    Size=22+4*Math.Sin(f*10),Alpha=Ease(f*4)*Ease((1-f)*4)};
            }
            return count;
        }
    }

    sealed class Soap {
        readonly long[] popped={-1,-1,-1};
        public struct Dot {
            public double X,Y,Radius,Alpha;
            public bool Burst;
        }
        public readonly Dot[] Dots=new Dot[3];
        public void Frame(double fraction,long ms,int side){
            for(int i=0;i<Dots.Length;i++){
                double f=(fraction-.16-.124*i)/(.72-.069*i);
                double age=popped[i]<0?-1:(ms-popped[i])/245.0;
                if(f<=0||f>=1||age>=1){Dots[i]=new Dot();continue;}
                double u=1-(1-f)*(1-f);
                Dots[i]=new Dot{X=side*(40+(66+31*i)*u+5*Math.Sin(f*10+i)),
                    Y=83-f*(94-i*10)+Math.Cos(f*11+i)*4,
                    Radius=age>=0?11+age*13:12+i*2,
                    Alpha=age>=0?1-age:Visit.Ease(f*6)*Visit.Ease((1-f)*6),Burst=age>=0};
            }
        }
        public bool Pop(double x,double y,long ms){
            for(int i=Dots.Length-1;i>=0;i--){
                var d=Dots[i];double dx=x-d.X,dy=y-d.Y;
                if(d.Alpha<=0||popped[i]>=0||dx*dx+dy*dy>d.Radius*d.Radius)continue;
                popped[i]=ms;return true;
            }
            return false;
        }
    }
}
