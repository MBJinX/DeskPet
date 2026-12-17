using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using RectI=System.Drawing.Rectangle;

namespace PixelJinx {
#pragma warning disable 0649
    sealed class Hold {
        public int cells,start,stop,cut;
        public int[][] tracks;
    }
    // Each trigger takes one path through the artwork. The clock advances
    // at 48 Hz; redraws, clicks and pauses all refer to the same path.
    sealed class Timing {
        readonly Dictionary<string,int> recent=new Dictionary<string,int>();
        public int[] Row { get; private set; }
        public void Start(Clip c,Random dice){
            Row=null;
            if(c.linger==null)return;
            var h=c.linger;
            int prev;
            bool repeat=recent.TryGetValue(c.label,out prev);
            var picks=Enumerable.Range(0,h.tracks.Length)
                .Where(i=>repeat?Math.Abs(i-prev)>=3:i>=3&&i<=9).ToArray();
            int slot=picks.Length==0?0:picks[dice.Next(picks.Length)];
            recent[c.label]=slot;
            Row=h.tracks[slot];
        }
        public int Count(Clip c){return Row==null?c.frames:Row.Length;}
        public int Cell(int tick){return Row==null?tick:Row[tick];}
    }

    // All entries are atlas cells, including the extra artwork used by
    // extended expressions. A release starts on the exact displayed cell.
    sealed class ReleasePath {
        readonly List<int> cells=new List<int>();
        public int Count {get{return cells.Count;}}
        public int First {get{return cells[0];}}
        public int Last {get{return cells[cells.Count-1];}}
        public readonly int Duration;
        public readonly bool Move,Glance;
        public ReleasePath(Clip clip,string id,int cell,int fps,int distance){
            cells.Add(cell);
            if(!Follow(clip))Fallback(clip,cell);
            int count=cells.Count;
            if(count==1)return;
            int target=clip.kind=="pose"?fps/4:(fps*3+4)/5;
            // Short releases retain their native cadence. Never exceed 1.5x.
            Duration=(Math.Min(count,target)*1000+fps-1)/fps;
            Duration=Math.Max(Duration,(count*2000+3*fps-1)/(3*fps));
            bool natural=count<=target&&Last==clip.frames-1;
            for(int i=1;natural&&i<count;i++)natural=cells[i]==cells[i-1]+1;
            Move=!natural&&(clip.path!=null||clip.Flies||clip.light!=null||clip.X(id)!=0||clip.Y()!=0);
            if(Move&&distance>0)Duration=Math.Max(Duration,Math.Min(1400,380+distance*2));
        }
        // The separate glance strip has two 16-cell loops. Return through
        // the nearer end of the current eye direction, never through the other.
        public ReleasePath(int glance){
            Glance=true;
            int goal=glance/16*16+(glance%16<8?0:15);
            cells.Add(glance);
            while(Last!=goal)cells.Add(Last+Math.Sign(goal-Last));
            if(Count>1)Duration=(Count*1400+23)/24;
        }
        bool Follow(Clip clip){
            var next=clip.releaseNext;
            if(next==null||next.Length!=clip.CellCount)return false;
            while(Last!=0&&Last!=clip.frames-1){
                if(Count>=next.Length||Last<0||Last>=next.Length||next[Last]==Last)return false;
                cells.Add(next[Last]);
            }
            return true;
        }
        void Fallback(Clip clip,int cell){
            // Older atlases have no routing table. Leave a held expression
            // through its recorded track, then use the nearer original end.
            cells.Clear();cells.Add(cell);
            if(cell>=clip.frames&&clip.linger!=null){
                foreach(var row in clip.linger.tracks){
                    int at=Array.IndexOf(row,cell);
                    if(at<0)continue;
                    for(int i=at+1;i<row.Length&&Last>=clip.frames;i++)
                        if(row[i]!=Last)cells.Add(row[i]);
                    if(Last<clip.frames)break;
                }
                if(Last>=clip.frames)cells.Add(clip.linger.cut);
            }
            int goal=Last*2<clip.frames?0:clip.frames-1;
            while(Last!=goal)cells.Add(Last+Math.Sign(goal-Last));
        }
        public int Cell(long elapsed){
            if(Duration==0)return Last;
            int n=(int)(Math.Min(Duration,Math.Max(0,elapsed))*Count/Duration);
            return cells[Math.Min(Count-1,n)];
        }
        public int Position(int start,int end,long elapsed){
            if(Duration==0)return end;
            double t=Math.Max(0,Math.Min(1,elapsed/(double)Duration));
            return (int)Math.Round(start+(end-start)*t*t*(3-2*t));
        }
        public static bool Turn(Clip c,bool back,int frame,string goal){
            if(c.kind!="transition"||goal==(back?c.from:c.to))return false;
            return goal==(back?c.to:c.from)||frame*2<c.frames-1;
        }
        public static int Shelf(Clip c,bool back,int i){
            if(c.from==c.to)return c.to=="ledge"?53:0;
            if(c.from!="ledge"&&c.to!="ledge")return 0;
            int t=back?c.frames-1-i:i;
            if(c.from=="ledge")t=c.frames-1-t;
            return Math.Max(0,Math.Min(53,(int)Math.Round((t/(double)(c.frames-1)-.28)*155)));
        }
    }
    sealed class Clip {
        public Hold linger;
        public string label, from, to, kind, file, group, source, target;
        public int frames, cols, thumb;
        public int[][] path,air,light;
        public int[] colors, smileLink,releaseNext;
        public int CellCount {get{return linger==null?frames:linger.cells;}}
        public bool Flies {get{return air!=null&&air.Length==frames;}}
        public bool Mirror(int frame,int x,int width){
            return Flies&&frame>=17&&frame<=frames-18&&x>width*.5;
        }
        // x/y are the sprite's top-left corner relative to the usable desktop.
        // The inverse transform uses the launch point, never the previous frame.
        public void Locate(int i,int x,int y,int width,int height,out int left,out int top){
            int w=Math.Max(0,width),h=Math.Max(0,height);
            x=Math.Max(0,Math.Min(w,x));y=Math.Max(0,Math.Min(h,y));
            left=x;top=y;
            if(!Flies||i<=0||i>=frames-1)return;
            int[] p=air[i];
            bool right=x>w*.5;
            double ax=p[0]*.0001,dx=p[1]*.0001,ay=p[2]*.0001,dy=p[3]*.0001;
            double u=ax*(right?w-x:x)+dx*w;
            double v=ay*y+(y<h*.38?1-ay-dy:dy)*h;
            left=Math.Max(0,Math.Min(w,(int)Math.Round(right?w-u:u)));
            top=Math.Max(0,Math.Min(h,(int)Math.Round(v)));
        }
        public const int SkyWidth=320,SkyHeight=208;
        // Unpack short horizontal runs directly to opaque premultiplied BGRA.
        public bool Illuminate(int i,int[] pixels){
            Array.Clear(pixels,0,pixels.Length);
            if(light==null||i<0||i>=light.Length||light[i].Length==0)return false;
            foreach(int run in light[i]){
                int x=run&511,y=(run>>9)&255,n=(run>>17)&31,c=run>>22;
                if(x+n>SkyWidth||y>=SkyHeight||n==0||c<0||c>=colors.Length)
                    throw new InvalidDataException("无效的烟花色段");
                int rgb=unchecked((int)0xff000000)|colors[c];
                int a=y*SkyWidth+x;
                for(int k=0;k<n;k++)pixels[a+k]=rgb;
            }
            return true;
        }
        public bool fresh;
        public double? travelX,travelY;
        public int? moveStart,moveEnd;
        public double X(string id){return travelX??(id=="walk-left"?-72:id=="walk-right"?72:0);}
        public double Y(){return travelY??0;}
        public double Fraction(int frame){
            int first=Math.Min(Math.Max(0,moveStart??0),Math.Max(0,frames-2));
            int last=Math.Max(first+1,Math.Min(frames-1,moveEnd??(frames-1)));
            return Math.Max(0.0,Math.Min(1.0,(frame-first)/(double)(last-first)));
        }
        public int Project(double start,double offset,int frame,int min,int max){
            var pos=(int)Math.Round(start+offset*Fraction(frame));
            return Math.Max(min,Math.Min(pos,Math.Max(min,max)));
        }
    }
    sealed class Book {
        public Dictionary<string,Skin> skins;
        public Dictionary<string,Clip> swaps;
        public int size,fps;
        static readonly string[] displayOrder={"classic","chunky","elf","heartseeker","star","crimson","firecracker","clove"};
        public string[] Looks(){
            return displayOrder.Where(skins.ContainsKey)
                .Concat(skins.Keys.Except(displayOrder).OrderBy(k=>k,StringComparer.Ordinal)).ToArray();
        }
        public string NextLook(string current){
            var all=Looks();
            int i=Array.IndexOf(all,current);
            return all.Length>1&&i>=0?all[(i+1)%all.Length]:null;
        }
        public Costume Change(string current,string target,string start,string desired){
            Clip effect;
            if(current==target||swaps==null||!swaps.TryGetValue(current+"-"+target,out effect)||effect.target!=target)return null;
            Skin source=skins[current],destination=skins[target];
            if(effect.source!=current||effect.kind!="transition"||effect.from!=source.home||effect.to!=destination.home||
               effect.frames<=0||effect.cols<=0)throw new InvalidDataException("切换索引有误");
            var pose=destination.HasPose(desired)?desired:destination.home;
            var path=source.Path(start,source.home);
            path.Add(new Step(Step.Exchange));
            path.AddRange(destination.Path(destination.home,pose));
            path.Add(new Step(pose));
            return new Costume{Effect=effect,Plan=path};
        }
    }
    sealed class Costume {
        public Clip Effect;
        public List<Step> Plan;
    }
    sealed class Step {
        public const string Exchange="@swap";
        public string Id;
        public bool Back;
        public Step(string key,bool reverse=false){Id=key;Back=reverse;}
    }
    enum Choice { Body, Food, Ambient }

    // Each pose has separate decks for clicks, snacks and ambient actions.
    sealed class Reactions {
        readonly Random random=new Random();
        readonly Dictionary<string,List<string>> decks=new Dictionary<string,List<string>>();
        public string Last="";
        public void Clear(){decks.Clear();Last="";}
        List<string> Shuffle(IEnumerable<string> ids) {
            var a=ids.ToList();
            for(int i=a.Count-1;i>0;i--){
                int j=random.Next(i+1);
                string t=a[i];a[i]=a[j];a[j]=t;
            }
            return a;
        }
        public string Pick(Skin skin,string pose,Choice mode) {
            var all=skin.Choices(pose,mode);
            if(all.Length==0)return null;
            var key=pose+"/"+mode;
            List<string> deck;
            if(!decks.TryGetValue(key,out deck)||deck.Count==0){
                var other=all.Where(id=>skin.Group(id)!="专属互动").ToArray();
                deck=Shuffle(all.Where(id=>skin.Group(id)=="专属互动"));
                deck.AddRange(Shuffle(other.Where(id=>skin.clips[id].fresh)));
                deck.AddRange(Shuffle(other.Where(id=>!skin.clips[id].fresh)));
                decks[key]=deck;
            }
            if(deck[0]==Last&&all.Length>1) {
                if(deck.Count==1){Last=all.First(id=>id!=Last);return Last;}
                deck[0]=deck[1];deck[1]=Last;
            }
            Last=deck[0];deck.RemoveAt(0);
            return Last;
        }
    }

    // Keep the catalog independent of the old art-pack labels and pose IDs.
    static class Catalog {
        public static readonly string[] Keys={"mood","daily","play","move","special"};
        public static readonly string[] Names={"表情互动","日常生活","玩耍娱乐","移动探索","角色专属"};
        public static string Category(Skin skin,string id){
            Clip c=skin.clips[id];
            if(c.Flies||c.path!=null||c.X(id)!=0||c.Y()!=0||id=="ride"||id=="parachute"||
               id.StartsWith("jump-")||id=="skyhop"||id=="spring")return "move";
            switch(skin.Group(id)){
                case "走动":return "move";
                case "专属互动":case "圣诞":return "special";
                case "小表情":case "小心情":return "mood";
                case "吃点心":case "放松":return "daily";
                case "个人主页":
                    if(id=="card-wink"||id=="card-laugh")return "mood";
                    if(id=="card-doze"||id=="card-kick")return "daily";
                    return id=="card-bubble"?"play":"special";
                case "新互动":return skin.Seated?"play":"special";
                default:return "play";
            }
        }
        public static string PoseName(Skin skin,string id){
            return id=="stand"?"站姿":skin.clips[id].label;
        }
        public static IEnumerable<string> Filter(Skin skin,Options options,bool stars,string group,string pose,string query){
            string term=query.Trim();
            foreach(string p in skin.Poses()){
                if(pose!=null&&pose!=p)continue;
                foreach(string id in skin.Actions(p)){
                    if(stars&&!options.Favorites.Contains(options.Look+"/"+id))continue;
                    if(group=="fun"?!skin.clips[id].fresh:group!=null&&Category(skin,id)!=group)continue;
                    var label=skin.clips[id].label+" "+id+" "+PoseName(skin,p);
                    if(term.Length==0||label.IndexOf(term,StringComparison.OrdinalIgnoreCase)>=0)yield return id;
                }
            }
        }
    }

    // A glance needs a real entry from outside, not just a cursor parked
    // over the pet when it starts, moves, resumes, or finishes an action.
    sealed class QuietTime {
        bool outside;
        long entered=-1,lookStart=-1,nextLook;
        int direction;
        public bool Looking {get{return lookStart>=0;}}
        public long NapAt {get;private set;}
        public QuietTime(){Touch(0);}
        public void Touch(long ms){NapAt=ms+180000;}
        public void Slept(long ms,Random dice){NapAt=ms+dice.Next(480000,720001);}
        public void ResumeLook(long ms){if(Looking){lookStart=ms;nextLook=ms+25000;}}
        public void ResetLook(){outside=false;entered=lookStart=-1;}
        public static string Sheet(string skin,string pose){return "glances/"+skin+"-"+pose+".png";}
        public static int Frame(long age,int side){
            if(age<0||age>=1400)return -1;
            return (side>0?16:0)+(int)(age*16/1400);
        }
        public int Observe(long ms,int dx,int dy,int size){
            if(Looking){
                int frame=Frame(ms-lookStart,direction);
                if(frame<0)ResetLook();
                return frame;
            }
            if((long)dx*dx+(long)dy*dy>(long)size*size){
                outside=true;entered=-1;return -1;
            }
            if(!outside)return -1;
            if(ms<nextLook){outside=false;return -1;}
            if(entered<0)entered=ms;
            if(ms-entered<350)return -1;
            outside=false;entered=-1;lookStart=ms;nextLook=ms+25000;
            direction=dx<0?-1:1;
            return Frame(0,direction);
        }
        public static bool IsNap(string id){return id=="nap"||id=="doze"||id=="card-doze";}
        public static string Nap(Skin skin,string pose,Options opt){
            if(!opt.Auto||opt.Muted.Contains("daily"))return null;
            string id=pose=="ledge"?"card-doze":skin.Seated?"doze":"nap";
            Clip action;
            if(!skin.clips.TryGetValue(id,out action)||(!opt.AutoPose&&action.from!=pose))return null;
            return id;
        }
    }

    sealed class IdleScenes {
        readonly Random dice;
        readonly Queue<string> recent=new Queue<string>();
        public static readonly string[] Levels={"安静","自然","活泼"};
        public static readonly int[,] Seconds={{40,90,180,480},{12,30,60,180},{5,15,30,90}};
        public IdleScenes(Random random){dice=random;}
        public int Interval(int pace,bool posture){
            int col=posture?2:0;
            return dice.Next(Seconds[pace,col]*1000,Seconds[pace,col+1]*1000+1);
        }
        public void Clear(){recent.Clear();}
        string Pick(string[] source){
            if(source.Length==0)return null;
            var fresh=source.Where(id=>!recent.Contains(id)).ToArray();
            if(fresh.Length>0)source=fresh;
            string choice=source[dice.Next(source.Length)];
            recent.Enqueue(choice);
            while(recent.Count>4)recent.Dequeue();
            return choice;
        }
        // A posture is a new resting state, independent of the next action.
        // Only a real window edge pins it. A freestanding ledge has its own shelf.
        public string NextPose(Skin skin,string pose,bool pinned){
            if(pinned)return null;
            if(!skin.Seated&&pose!="stand")return "stand";
            var seats=skin.Poses().Where(p=>p!=pose&&p!="stand").ToArray();
            if(seats.Length>0)return seats[dice.Next(seats.Length)];
            return skin.CanPerch?"ledge":null;
        }
        static readonly string[] Evening={"blanket","story","book",
            "lantern","sit-lantern","cocoa","fireflies","card-magic"};
        static readonly string[] Daytime={"sketch","airmail","plane","bubble","sit-bubble",
            "card-bubble","water","kite","pinwheel"};
        internal static bool Preferred(string id,int hour){
            return (hour>=22||hour<6?Evening:Daytime).Contains(id);
        }
        public string Activity(Skin skin,string pose,Options opt,bool attached){
            if(pose==skin.home&&!attached){
                if(opt.AutoTour&&skin.TourLabel()!=null&&dice.Next(10)==0)return "ride";
                if(opt.Roam&&dice.Next(6)==0){
                    var walks=skin.Actions(pose).Where(k=>k.StartsWith("profile-")||k.StartsWith("walk-")).ToArray();
                    if(walks.Length>0)return Pick(walks);
                }
            }
            var allowed=skin.Choices(pose,Choice.Ambient).Where(id=>{
                var c=skin.clips[id];
                string category=Catalog.Category(skin,id);
                return category!="move"&&!QuietTime.IsNap(id)&&!opt.Muted.Contains(category)&&c.to==pose&&c.light==null;
            }).ToArray();
            if(dice.Next(3)==0){
                int hour=DateTime.Now.Hour;
                var preferred=allowed.Where(id=>Preferred(id,hour)&&!recent.Contains(id)).ToArray();
                if(preferred.Length!=0)return Pick(preferred);
            }
            return Pick(allowed);
        }
    }

    // Physical pixels, including negative monitor origins. "Center" uses
    // the desktop pet's normal registration at (80,108) in the source tile.
    sealed class Surface {
        public IntPtr Handle;
        public RectI Frame;
        public bool Ordinary;
    }
    sealed class Perch {
        public IntPtr Host;
        public int Offset,CenterX,CenterY,MinLeft,MaxLeft;
        public int Space(int left,int side){return side>0?MaxLeft-left:left-MinLeft;}
        public bool Floor {get{return Host==IntPtr.Zero;}}
        public string Restore;
        public static int Tolerance(int size){return Math.Max(14,size*26/160);}
        public static int Line(int size){return size*120/160;}
        public static Perch Bottom(RectI screen,int size,int x,int y,int pointerY){
            if(screen.Width<size||screen.Height<size||x-size/2<screen.Left||x+size/2>screen.Right)return null;
            int safe=screen.Bottom-size*52/160;
            if(Math.Abs(y-safe)>Tolerance(size)&&Math.Abs(screen.Bottom-pointerY)>Tolerance(size))return null;
            return new Perch{CenterX=x,CenterY=safe};
        }
        public static Perch Find(IList<Surface> surfaces,RectI screen,int size,int x,int y,int pointerY,Perch pinned=null){
            var front=new List<RectI>();
            Perch best=null;
            int distance=Tolerance(size)+1;
            foreach(var window in surfaces){
                RectI r=window.Frame;
                if(window.Ordinary&&(pinned==null||window.Handle==pinned.Host)){
                    int cx=pinned==null?x:r.Left+pinned.Offset;
                    int cy=r.Top-Line(size)+size*108/160;
                    int delta=pinned==null?Math.Min(Math.Abs(y-cy),Math.Abs(pointerY-r.Top)):0;
                    var sprite=new RectI(cx-size/2,r.Top-Line(size),size,size);
                    var seat=new RectI(sprite.Left,r.Top,size,size-Line(size));
                    // A covered title bar or covered feet are not a support
                    // surface. Check the full sprite width, not a single point.
                    if(delta<distance&&screen.Contains(sprite)&&r.Contains(seat)&&
                       !front.Any(a=>a.IntersectsWith(seat))){
                        best=new Perch{Host=window.Handle,Offset=cx-r.Left,CenterX=cx,CenterY=cy,
                            MinLeft=Math.Max(screen.Left,r.Left),MaxLeft=Math.Min(screen.Right,r.Right)-size};
                        distance=delta;
                    }
                }
                front.Add(r);
                if(pinned!=null&&window.Handle==pinned.Host)break;
            }
            return best;
        }
        public static void Shelf(int[] pixels,string look,int half){
            // The raised lip appears at the same height as the window contact
            // line. Add only behind the character, leaving every boot intact.
            half=Math.Min(53,Math.Max(0,half));
            int ink=0x21173d,trim=0x7bf8ff,face=0x554c88,edge=0x3a315e,glint=0xaea6ff;
            switch(look){
                case "elf":trim=0xffce57;face=0x257277;edge=0x164450;glint=0xb8fff0;break;
                case "heartseeker":trim=0xffe4e8;face=0xda4779;edge=0x8f3460;glint=0xffa6ae;break;
                case "star":trim=0xffed9e;face=0xb267ce;edge=0x62388f;glint=0xffd1f3;break;
                case "crimson":trim=0xffe2c1;face=0xb0324f;edge=0x632946;glint=0xff8b76;break;
                case "firecracker":trim=0xffda67;face=0xdb482b;edge=0x84283a;glint=0xffb776;break;
                case "clove":trim=0x9efae7;face=0x9b6cc9;edge=0x533b84;glint=0xf8b7ed;break;
            }
            // A low cushion fills the space behind the knees between kicks.
            for(int y=117;y<120;y++){
                int span=Math.Max(0,Math.Min(half-2,23)-(120-y));
                for(int x=-span;x<span;x++){
                    int loc=80+x+160*y;
                    int tone=(y==117||x==-span||x==span-1)?ink:y==118?face:edge;
                    if(pixels[loc]==0)pixels[loc]=unchecked((int)0xff000000)|tone;
                }
            }
            for(int y=0;y<11;y++){
                int span=half-(y==0?3:y==1?1:y>8?y-7:0);
                for(int x=-span;x<span;x++){
                    int loc=80+x+160*(120+y);
                    if(pixels[loc]!=0)continue;
                    int d=Math.Min(x+span,span-1-x);
                    int color=d==0||y==0||y==10?ink:y==1?trim:y==2?0xfff6db:y==3||y>=8?edge:face;
                    if(d>=3&&d<6&&y>=5&&y<7)color=0xffce57;
                    if(d>=8&&d<16&&y==5)color=glint;
                    pixels[loc]=unchecked((int)0xff000000)|color;
                }
            }
        }
    }

    sealed class Skin {
        public string label,home;
        public Dictionary<string,Clip> clips;
        public bool Seated {get{return home=="seat";}}
        public bool HandTargets {get{return !Seated&&!clips.ContainsKey("braid");}}
        public string Contact(int taps,double x,double y,string pose){
            if(taps>=3)return Gesture("pout",pose);
            if(taps==2)return Gesture("heart",pose);
            if(y<(Seated?97:pose=="stand"?80:105))return Gesture("pet",pose);
            // In the short-haired silhouette only the hands occupy the
            // sides. The wider braid targets would land in clear space.
            if(x<(HandTargets?65:53))return SideReaction(true,pose);
            if(x>(HandTargets?95:109))return SideReaction(false,pose);
            return null;
        }
        public bool CanPerch {
            get{
                return HasPose("ledge")&&clips.Values.Any(c=>c.kind=="transition"&&
                    ((c.from==home&&c.to=="ledge")||(c.from=="ledge"&&c.to==home)));
            }
        }
        public string FreePose(string id){return id!="ledge"&&HasPose(id)?id:home;}
        public string TourLabel(){
            Clip ride;
            if(!clips.TryGetValue("ride",out ride)||ride.kind!="action"||!ride.Flies)return null;
            if(ride.label=="骑鲨鱼火箭")return "骑火箭环游桌面";
            if(ride.label=="圣诞小火车")return "小火车环游桌面";
            return ride.label.Contains("环游")||ride.label.Contains("巡游")?ride.label:ride.label+" · 环游桌面";
        }
        string[] Available(IEnumerable<string> ids){
            return ids.Where(id=>clips.ContainsKey(id)&&clips[id].kind=="action").ToArray();
        }
        public string SideReaction(bool left,string pose){
            if(pose=="ledge"){
                if(clips.ContainsKey("card-magic"))return left?"card-magic":"card-bubble";
                return Available(left?new[]{"fire-left","card-kick"}:new[]{"fire","card-bubble","card-wink"}).FirstOrDefault();
            }
            if(pose=="side")return left?"pinwheel":"send-off";
            if(Seated){
                var pair=pose=="cross"?new[]{"magic","accordion"}:pose=="knees"?new[]{"kitten","lantern"}:new[]{"monkey","bubble"};
                return Gesture(pair[left?0:1],pose);
            }
            if(!clips.ContainsKey("braid"))return Available(left?new[]{"mist","orb","hello"}:new[]{"butterfly-kiss","butterfly","wink"}).FirstOrDefault();
            return Gesture(left?"braid":"butterfly",pose);
        }
        public string End(Step s){return s.Back?clips[s.Id].from:clips[s.Id].to;}
        public bool HasPose(string id){return !String.IsNullOrEmpty(id)&&clips.ContainsKey(id)&&clips[id].kind=="pose";}
        static int Rank(string[] order,string id){int n=Array.IndexOf(order,id);return n<0?99:n;}
        public IEnumerable<string> Poses() {
            string[] order={home,"cross","knees","side"};
            return clips.Keys.Where(HasPose).OrderBy(k=>Rank(order,k)).ThenBy(k=>k,StringComparer.Ordinal);
        }
        public IEnumerable<string> Actions(string pose) {
            return clips.Keys.Where(k=>clips[k].kind=="action"&&clips[k].from==pose).OrderBy(k=>k,StringComparer.Ordinal);
        }
        public string Group(string id){
            var c=clips[id];
            if(!String.IsNullOrEmpty(c.group))return c.group;
            switch(id) {
                case "bubble": case "snack": return "吃点心";
                case "kitten": case "monkey": case "butterfly": return "小伙伴";
                case "dance": case "bounce": case "peek": case "joy": case "music": case "star": return "玩一会";
                case "nap": case "doze": case "stretch": case "lie": case "peek-around": return "放松";
                case "walk-left": case "walk-right": case "lift":
                case "profile-left": case "profile-right": case "approach": case "depart": case "turn": return "走动";
                default: return "小表情";
            }
        }
        public string[] Choices(string pose,Choice mode){
            var local=Actions(pose).Where(id=>id!="ride"&&!clips[id].Flies&&Group(id)!="走动"&&
                clips[id].X(id)==0&&clips[id].Y()==0).ToArray();
            switch(mode) {
                case Choice.Ambient: case Choice.Body:
                    return local.Where(id=>id!="pet"&&!id.StartsWith("pet-")&&id!="heart"&&id!="pout"&&
                        id!="lift"&&(mode!=Choice.Ambient||(id!="braid"&&clips[id].path==null))).ToArray();
                case Choice.Food:
                    var groups=new[]{"吃点心"};
                    var here=local.Where(id=>groups.Contains(Group(id))).ToArray();
                    if(here.Length>0)return here;
                    foreach(var p in Poses().Where(p=>p!=pose).OrderBy(p=>Path(pose,p).Count)){
                        var there=Actions(p).Where(id=>id!="ride"&&!clips[id].Flies&&clips[id].X(id)==0&&clips[id].Y()==0&&groups.Contains(Group(id))).ToArray();
                        if(there.Length>0)return there;
                    }
                    return new string[0];
                default: return local;
            }
        }
        public string Gesture(string role,string pose){
            foreach(string id in new[]{role+"-"+pose,role})
                if(clips.ContainsKey(id)&&clips[id].kind=="action")return id;
            return null;
        }

        // A pose change can traverse any transition in either direction.
        public List<Step> Path(string start,string to) {
            var ways=new Dictionary<string,List<Step>>();
            var todo=new Queue<string>();todo.Enqueue(start);ways[start]=new List<Step>();
            while(todo.Count>0) {
                var at=todo.Dequeue();
                if(at==to)return ways[at];
                foreach(var kv in clips) {
                    var clip=kv.Value;
                    if(clip.kind!="transition" || (clip.from!=at && clip.to!=at))continue;
                    var item=new Step(kv.Key,at==clip.to);
                    var next=End(item);
                    if(ways.ContainsKey(next))continue;
                    ways[next]=new List<Step>(ways[at]){item};todo.Enqueue(next);
                }
            }
            throw new InvalidOperationException("缺少姿势切换动画");
        }
        public int Smile(string source,int frame,out string target) {
            target=null;
            Clip clip,dest;
            if(!source.EndsWith("cheeks")||!clips.TryGetValue(source,out clip)||
                clip.smileLink==null||frame<0||frame>=clip.smileLink.Length)return 0;
            int to=clip.smileLink[frame];
            string id=source.Substring(0,source.Length-6)+"beaming";
            if(to<=0||!clips.TryGetValue(id,out dest)||dest.from!=clip.to||to>=dest.frames)return 0;
            target=id;
            return to;
        }
        public List<Step> Route(string start,string goal,string returnTo=null) {
            var clip=clips[goal];
            var list=Path(start,clip.from);
            list.Add(new Step(goal));
            if(clip.kind!="pose"){
                string destination=returnTo??clip.to;
                list.AddRange(Path(clip.to,destination));
                list.Add(new Step(destination));
            }
            return list;
        }
    }
#pragma warning restore 0649
}
