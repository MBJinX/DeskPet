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
        public long Resume(Clip c,long n){
            if(Row==null)return n;
            long normal=Math.Min(n,Math.Max(c.linger.cut,n-(Row.Length-c.frames)));
            Row=null;
            return normal;
        }
    }
    sealed class Clip {
        public Hold linger;
        public string label, from, to, kind, file, group, source, target;
        public int frames, cols, thumb;
        public int[][] path,air,light;
        public int[] colors, smileLink;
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
    sealed class Section {
        public string Name;
        public string[] Ids;
    }
    enum Choice { Fresh, Body, Food, Play, Ambient }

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
        public string Pick(Skin skin,string pose,Choice mode,bool roam=false) {
            var all=skin.Choices(pose,mode,roam);
            if(all.Length==0)return null;
            var key=pose+"/"+mode+"/"+roam;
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

    // Each segment starts and ends on an authored pose. The intermediate
    // actions already end on their own first drawing, so there is no need to
    // insert a full breathing loop between two related clips.
    sealed class IdleScenes {
        readonly Random dice;
        readonly Queue<string> recent=new Queue<string>();
        string lastPose="";
        static readonly string[][] themes={
            "hello wink shy joy giggle".Split(' '),
            "peek-around butterfly dandelion bloom bee chick".Split(' '),
            "stretch cotton pancake tea snack fan".Split(' '),
            "rain dandelion fan stretch".Split(' '),
            "dance ribbon hoop solo party balloon".Split(' '),
            "chomp orb vault catpaw shades".Split(' '),
            "parcel tree bells snowbuddy candycane snowglobe".Split(' '),
            "sketch camera kitten bubble".Split(' '),
            "ukulele drums gamepad spinner blocks".Split(' '),
            "pizza gamepad blocks bubble".Split(' '),
            "story blanket cocoa nap".Split(' '),
            "fireflies lantern snowglobe nap".Split(' '),
            "bunny penguin blanket cocoa".Split(' '),
            "letter airmail kite pinwheel".Split(' '),
            "water fish yarn giggle sundae".Split(' '),
            "card-kick card-wink card-laugh".Split(' '),
            "card-bubble card-wink card-doze".Split(' '),
            "hello peek duck monkey fishhug".Split(' '),
            "bounce yoyo juggle rainbow bubble".Split(' '),
            "robot jack static peek".Split(' '),
            "melon burger donut arcade capsule".Split(' '),
            "accordion musicbox music star comet".Split(' '),
            "plane fish magic star".Split(' '),
            "pillow book cocoa doze".Split(' '),
            "shell lantern ghost kitten".Split(' '),
            "snowjar snowman frog dino".Split(' ')
        };
        public IdleScenes(Random random){dice=random;}
        public int Interval(){return dice.Next(12000,24001);}
        public void Clear(){recent.Clear();lastPose="";}
        string Pick(string[] source){
            var fresh=source.Where(id=>!recent.Contains(id)).ToArray();
            if(fresh.Length>0)source=fresh;
            return source[dice.Next(source.Length)];
        }
        static string[] Safe(Skin skin,string pose){
            return skin.Choices(pose,Choice.Ambient).Where(id=>{
                Clip c=skin.clips[id];
                return c.from==pose&&c.to==pose&&c.path==null&&!c.Flies&&
                    c.light==null&&c.X(id)==0&&c.Y()==0&&skin.Group(id)!="走动";
            }).ToArray();
        }
        public List<Step> Plan(Skin skin,string home,bool attached,bool roam){
            // Walking is a separate, explicit opt-in. Neither a seated pet
            // nor a window attachment can be carried away by it.
            if(roam&&!attached&&home=="stand"&&dice.Next(6)==0){
                var walks=skin.Choices(home,Choice.Ambient,true)
                    .Where(k=>k.StartsWith("profile-")||k.StartsWith("walk-")).ToArray();
                if(walks.Length>0)return skin.Route(home,Pick(walks),home);
            }
            string pose=home;
            if(!attached&&home!="ledge"&&dice.Next(100)<48){
                var choices=skin.Poses().Where(p=>p!=home&&p!="ledge"&&Safe(skin,p).Length>=2).ToArray();
                if(choices.Length>1)choices=choices.Where(p=>p!=lastPose).ToArray();
                if(choices.Length>0)pose=choices[dice.Next(choices.Length)];
            }
            var pool=Safe(skin,pose);
            if(pool.Length<2)return new List<Step>();
            lastPose=pose;
            string hello=pool.FirstOrDefault(s=>s.EndsWith("tilt"));
            var series=new List<string>{recent.Count==0&&hello!=null?hello:Pick(pool)};
            int count=Math.Min(pool.Length,dice.Next(2,4));
            var related=themes.Where(g=>g.Contains(series[0])).SelectMany(g=>g).Distinct().ToArray();
            while(series.Count<count){
                var rest=pool.Except(series).ToArray();
                if(series.Any(k=>skin.Group(k)=="小心情")&&rest.Any(k=>skin.Group(k)!="小心情"))
                    rest=rest.Where(k=>skin.Group(k)!="小心情").ToArray();
                if(rest.Length==0)break;
                var near=rest.Where(related.Contains).ToArray();
                if(recent.Count==0&&series.Count==1){
                    var featured=rest.Where(k=>skin.Group(k)=="专属互动").ToArray();
                    if(featured.Length>0)near=featured;
                }
                if(near.Length==0)near=rest.Where(id=>skin.Group(id)==skin.Group(series[0])).ToArray();
                series.Add(Pick(near.Length>0?near:rest));
            }
            var path=skin.Path(home,pose);
            foreach(string id in series){
                path.Add(new Step(id));recent.Enqueue(id);
                while(recent.Count>4)recent.Dequeue();
            }
            path.AddRange(skin.Path(pose,home));path.Add(new Step(home));
            return path;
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
                Clip transition;
                return home=="stand"&&HasPose("ledge")&&clips.TryGetValue("on-edge",out transition)
                    &&transition.kind=="transition"&&transition.from==home&&transition.to=="ledge";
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
        public string[] Directions(){
            return Available(new[]{clips.ContainsKey("profile-left")?"profile-left":"walk-left",
                clips.ContainsKey("profile-right")?"profile-right":"walk-right","approach",
                clips.ContainsKey("depart")?"depart":"away","turn"});
        }
        public Section Spotlight(string pose){
            if(Seated){
                var keys=pose=="cross"?new[]{"musicbox","arcade","magic","fish","accordion"}:
                    pose=="knees"?new[]{"snowjar","kitten","dino","frog","lantern"}:
                    new[]{"fishhug","monkey","peek","duck","robot"};
                return new Section{Name="坐姿互动",Ids=Available(keys)};
            }
            var special=Poses().SelectMany(Actions).Where(id=>Group(id)=="专属互动").ToArray();
            if(special.Length>0)return new Section{Name="专属互动",Ids=special};
            bool holiday=Actions(home).Any(k=>Group(k)=="圣诞");
            var curated=holiday?
                new[]{"tree","snowglobe","parcel","vault","skyhop","spring","bells","candycane","snowbuddy","ride","parachute","fire","fishbones"}:
                new[]{"shoulder","powpow","vault","fishbones","fire","fire-left","ride","parachute","jump-up","jump-down","skyhop","spring","orb","chomp"};
            return new Section{Name=holiday?"圣诞派对":"飞行与新互动",Ids=Available(curated)};
        }
        public string SideReaction(bool left,string pose){
            if(Seated){
                var pair=pose=="cross"?new[]{"magic","accordion"}:pose=="knees"?new[]{"kitten","lantern"}:new[]{"monkey","bubble"};
                return Gesture(pair[left?0:1],pose);
            }
            if(pose=="ledge")return Available(left?new[]{"fire-left","card-magic","card-kick"}:new[]{"fire","card-bubble","card-wink"}).FirstOrDefault();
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
        public IEnumerable<Section> Sections(string pose){
            string[] order={"专属互动","小心情","新互动","圣诞","个人主页","趣味动作","吃点心","小伙伴","玩一会","放松","小表情","走动"};
            foreach(var group in Actions(pose).GroupBy(Group).OrderBy(g=>Rank(order,g.Key)).ThenBy(g=>g.Key)){
                var rows=group.OrderByDescending(id=>clips[id].fresh).ToArray();
                for(int start=0;start<rows.Length;start+=12){
                    var suffix=rows.Length>12?" "+(1+start/12):"";
                    yield return new Section{Name=group.Key+suffix,Ids=rows.Skip(start).Take(12).ToArray()};
                }
            }
        }
        public string[] Choices(string pose,Choice mode,bool roam=false){
            var local=Actions(pose).Where(id=>id!="ride"&&!clips[id].Flies).Where(id=>(Group(id)!="走动"&&clips[id].X(id)==0&&clips[id].Y()==0)||
                (mode==Choice.Ambient&&roam&&(id.StartsWith("walk-")||id.StartsWith("profile-")))).ToArray();
            switch(mode) {
                case Choice.Fresh:
                    var newer=local.Where(id=>clips[id].fresh).ToArray();
                    return newer.Length==0?local:newer;
                case Choice.Ambient: case Choice.Body:
                    return local.Where(id=>id!="pet"&&!id.StartsWith("pet-")&&id!="heart"&&id!="pout"&&
                        id!="lift"&&(mode!=Choice.Ambient||(id!="braid"&&clips[id].path==null))).ToArray();
                case Choice.Food: case Choice.Play:
                    var groups=mode==Choice.Food?new[]{"吃点心"}:new[]{"玩一会","小伙伴","专属互动","新互动","圣诞","个人主页"};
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
