using System;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;

namespace PixelJinx {
    sealed partial class Daily {
        VisitBook visitBook;
        VisitSchedule visits;
        Visit visit;
        VisitLayer visitorLayer,bubbles;
        string requested;
        bool screenBusy;
        int visitFrame=-1;
        sealed class Descent {
            public int X,Y;
            public string Restore;
        }
        Descent drop;

        void PrepareVisits(){
            using(var file=new StreamReader(Open("visits/visits.json")))
                visitBook=new JavaScriptSerializer().Deserialize<VisitBook>(file.ReadToEnd());
            visits=new VisitSchedule(random);
        }
        bool Available {
            get{return !paused&&!manualHidden&&!fullscreen&&!screenBusy&&!pref.Pass&&
                !pressed&&!dragging&&costume==null&&drop==null;}
        }
        // Work in physical pixels until both characters share one screen.
        // Prefer the empty side, retaining room for a fully seated silhouette.
        int Space(int side){
            return Math.Max(0,side>0?walkArea.Right-ox-pref.Size:ox-walkArea.Left);
        }
        int FreeSide {get{return Space(1)>=Space(-1)?1:-1;}}
        int VisitSpace(int side){
            int room=Space(side);
            if(perch!=null&&!perch.Floor)room=Math.Min(room,perch.Space(ox,side));
            return Math.Max(0,room);
        }
        int SeatSide {get{return VisitSpace(1)>=VisitSpace(-1)?1:-1;}}
        bool RequestVisit(string guest){
            if(!Available||guest==pref.Look||(!String.IsNullOrEmpty(guest)&&!book.skins.ContainsKey(guest)))return false;
            quiet.Touch(clock.ElapsedMilliseconds);
            StopLook(true);StopVisit(true);
            if(VisitSpace(SeatSide)*160.0/pref.Size<124)return false;
            if(C.kind!="pose"||todo.Count>0)ReturnTo(Rest);
            requested=guest??"";
            return true;
        }
        bool VisitorTick(long ms){
            if(visit!=null){
                int t=(int)Math.Min(Visit.Duration,Math.Max(0,ms-visit.Start));
                if(!Available||t>=Visit.Duration||VisitSpace(visit.Side)*160.0/pref.Size<visit.Gap-1){
                    StopVisit();return true;
                }
                // A single clock drives the visit. The pet's regular planner
                // sees one rest pose throughout, not a chain of new poses.
                int f=t*book.fps/1000;
                if(f==visitFrame)return true;
                visitFrame=f;
                int cell;
                var part=visit.Host.At(t,out cell);
                if(now.Id!=part.Id||now.Back!=part.Back){
                    now=part;oldFrame=-1;
                }
                int glance=visit.Glance(t,false);
                if(glance>=0)Draw(glance,true);else Draw(cell);
                visitorLayer.Present(visit,t);
                return true;
            }
            if(!Available||taps!=0||C.kind!="pose"||todo.Count!=0)return false;
            if(requested==null&&(!pref.Auto||!pref.Visits||library!=null||ms<visits.Next))return false;
            int side=SeatSide;
            double room=VisitSpace(side)*160.0/pref.Size;
            if(room<124){requested=null;return false;}
            if(StartRelease())return true;
            string guest=String.IsNullOrEmpty(requested)?visits.Choose(pref.Look,book.Looks()):requested;
            requested=null;
            if(guest==null||guest==pref.Look)return false;
            quiet.ResetLook();
            var scene=visits.Story(visitBook,guest,now.Id=="ledge");
            visits.Delay(ms);
            visit=new Visit(skin,now.Id,guest,book.skins[guest],scene,side,room,ms,perch!=null&&!perch.Floor);
            visitorLayer=new VisitLayer(this,side);
            visitFrame=-1;automatic=false;
            return VisitorTick(ms);
        }
        void StopVisit(bool settle=false){
            requested=null;
            if(visit==null)return;
            string pose=visit.Pose;
            visitorLayer.Close();visitorLayer=null;visit=null;
            if(settle){
                // The short play used a separate clock. Resume on the exact
                // visible host cel without inserting the initial pose first.
                if(C.kind=="pose"&&now.Id==pose){
                    if(sheetKey!=C.file){
                        if(!StartRelease()){started=clock.ElapsedMilliseconds;Draw(0);}
                    }else started=clock.ElapsedMilliseconds-(oldFrame*1000L+book.fps-1)/book.fps;
                    Delay();DelayPose();return;
                }
                ReturnTo(pose);return;
            }
            Begin(new Step(pose));DelayPose();Draw(0);
        }
        void ClearBubbles(){
            if(bubbles==null)return;
            bubbles.Close();bubbles=null;
        }
        void DriftBubbles(int i){
            if(visit!=null||drop!=null||!Available||!IsVisible||
                (now.Id!="bubble"&&now.Id!="sit-bubble"&&now.Id!="card-bubble")){
                ClearBubbles();return;
            }
            double part=i/(double)(C.frames-1);
            if(part<.16||part>.98){ClearBubbles();return;}
            if(bubbles==null)bubbles=new VisitLayer(this,FreeSide,new Soap());
            bubbles.Drift(part,clock.ElapsedMilliseconds);
        }
        void BeginFall(){
            StopVisit();ClearBubbles();
            drop=new Descent{X=pref.X,Y=pref.Y,Restore=FreePose};
            perch=null;todo.Clear();automatic=false;taps=0;
            Begin(new Step("parachute"));Draw(0);
        }
        void FallTick(long ms){
            int i=(int)Math.Min(C.frames-1,Math.Max(0,ms-started)*book.fps/1000);
            if(i>=C.frames-1){EndFall(true);return;}
            int size=pref.Size;
            double v=Visit.Ease((i-9.0)/(C.frames-25));
            int floor=walkArea.Bottom-size*52/160;
            int sway=C.path==null?0:C.path[i][0]*size/160;
            pref.X=Desktop.Clip(drop.X+sway,walkArea.Left+size/2,walkArea.Right-size/2);
            pref.Y=(int)Math.Round(drop.Y+(floor-drop.Y)*v);
            Draw(i);
        }
        void EndFall(bool landed){
            if(drop==null)return;
            var restore=drop.Restore;
            if(landed){
                pref.X=drop.X;pref.Y=walkArea.Bottom-pref.Size*52/160;
                perch=Perch.Bottom(walkArea,pref.Size,pref.X,pref.Y,walkArea.Bottom);
                if(perch!=null)perch.Restore=restore;
            }
            drop=null;Desktop.Clamp(pref);
            Begin(new Step(perch!=null?"ledge":restore));DelayPose();Draw(0);
        }
        void StopEffects(bool settle=false){
            StopLook(settle);ClearBubbles();StopVisit(settle);EndFall(false);
        }
    }
}
