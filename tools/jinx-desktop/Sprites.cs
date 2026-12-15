using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace PixelJinx {
    // The web cast and the desktop share the same atlas description.
    #pragma warning disable 0649
    class Layout {
        public int width, height, cols, rows, x, y, frames;
        public double[][] path;
    }
    class Grid {
        public string image;
        public Layout frame, sheet;
        public int seat, center;
    }
    class Timing { public int from, every, count; }
    class ActionData {
        public int row, frames;
        public int? start;
        public Grid sheet;
        public Timing shots;
        public int[] side_pose;
    }
    class Outfit {
        public string image;
        public Dictionary<string,string> clips;
    }
    class Cast : Grid {
        public int fps, loop_frames, density = 1;
        public Dictionary<string,ActionData> actions;
        public Dictionary<string,int> faces;
        public int[] head_frames;
        public Dictionary<string,Outfit> skins;
    }
    class StandingAtlas {
        public int cols;
        public Dictionary<string,ActionData> clips;
    }
    class Trips {
        public int fps;
        public Dictionary<string,Layout> clips;
    }
    #pragma warning restore 0649

    static class Assets {
        public static string DirectoryName = AppDomain.CurrentDomain.BaseDirectory;
        public static string Extras { get { return Path.Combine(DirectoryName,"Skins"); } }
        public static Stream Open(string name) {
            Stream stream = Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
            if (stream == null) throw new FileNotFoundException(name);
            return stream;
        }
        static T Read<T>(string name) {
            using (StreamReader reader = new StreamReader(Open(name)))
                return new JavaScriptSerializer().Deserialize<T>(reader.ReadToEnd());
        }
        public static readonly Dictionary<string,Cast> Actors = Read<Dictionary<string,Cast>>("cast.json");
        public static readonly StandingAtlas Standing = Read<StandingAtlas>("stand.json");
        public static readonly Trips Travel = Read<Trips>("travel.json");
        public static readonly string[] Keys = {"classic"};
        public static readonly string[] Labels = {"蓝发原版"};
        public static string Label(string key) {
            int i = Array.IndexOf(Keys,key);
            return i >= 0 ? Labels[i] : key.TrimStart('+');
        }
        public static IEnumerable<string> Skins() {
            foreach (var k in Keys) yield return k;
            if (!Directory.Exists(Extras)) yield break;
            string[] dirs;
            try { dirs = Directory.GetDirectories(Extras); }
            catch (IOException) { yield break; }
            catch (UnauthorizedAccessException) { yield break; }
            foreach (var dir in dirs.OrderBy(x=>x).Take(32))
                if (File.Exists(Path.Combine(dir,"idle.png"))) yield return "+"+Path.GetFileName(dir);
        }
        public static BitmapSource Decode(string name) {
            using (Stream input = Path.IsPathRooted(name) ?
                    (Stream)File.Open(name,FileMode.Open,FileAccess.Read,FileShare.ReadWrite) : Open(name)) {
                if (input.Length > 24*1024*1024) throw new InvalidDataException("PNG 文件过大");
                var png = new PngBitmapDecoder(input,BitmapCreateOptions.PreservePixelFormat,
                    BitmapCacheOption.OnLoad).Frames[0];
                if ((long)png.PixelWidth*png.PixelHeight>16777216) throw new InvalidDataException("图集尺寸过大");
                var source = new FormatConvertedBitmap(png,PixelFormats.Pbgra32,null,0);
                source.Freeze();
                return source;
            }
        }
        public static BitmapSource Portrait(string key) {
            string path = key.StartsWith("+") ? Path.Combine(Extras,key.Substring(1),"idle.png") :
                key=="chunky" ? "e.png" : "d"+(key=="classic"?"":"-"+key)+"-icon.png";
            BitmapSource src = Decode(path);
            int n = key.StartsWith("+") ? src.PixelHeight : key=="chunky" ? 80 : 160;
            // Copy out the visible portrait; a thumbnail must not pin a whole sheet in memory.
            int side = Math.Min(src.PixelWidth,n);
            int[] buf = new int[side*side];
            src.CopyPixels(new Int32Rect(0,0,side,side),buf,side*4,0);
            var image = BitmapSource.Create(side,side,96,96,PixelFormats.Pbgra32,null,buf,side*4);
            image.Freeze();
            return image;
        }
    }

    class Clip {
        public string File;
        public int W,H,Center,Seat,Cols,Start,Count,Fps;
        public Layout Trip;
        public ActionData Data;
        public Int32Rect Tile(int i) {
            int k = i+Start;
            return new Int32Rect(k%Cols*W,k/Cols*H,W,H);
        }
    }

    // Keep only the current look and one separate action loaded. We read a single
    // rectangle from each indexed PNG and reuse buffers for all following frames.
    class Wardrobe {
        public readonly string Key;
        public readonly Dictionary<string,Clip> Clips = new Dictionary<string,Clip>();
        public readonly Cast Actor;
        public bool Custom { get { return Actor == null; } }
        readonly BitmapSource idle, standing;
        string detailFile;
        BitmapSource detail;
        int[] mask = new int[52*36];
        int[] pixels;
        public WriteableBitmap Surface { get; private set; }
        public Wardrobe(string key) {
            Key=key;
            if (key.StartsWith("+")) {
                if (!Assets.Skins().Contains(key)) throw new InvalidDataException("找不到自定义皮肤");
                string dir=Path.Combine(Assets.Extras,key.Substring(1));
                foreach (string id in new[]{"idle","wink","kick","bubble","laugh","doze","fire"}) {
                    string path=Path.Combine(dir,id+".png");
                    if (!File.Exists(path)) continue;
                    var src=Assets.Decode(path);
                    int n=src.PixelHeight;
                    if (n<16 || n>512 || src.PixelWidth%n!=0 || src.PixelWidth/n>240)
                        throw new InvalidDataException("自定义 PNG 需为一行等大的正方形帧，边长 16 至 512 像素。");
                    Clips[id]=new Clip{File=path,W=n,H=n,Center=n/2,Seat=n*54/80,Cols=src.PixelWidth/n,
                        Count=src.PixelWidth/n,Fps=24};
                    if (id=="idle") idle=src;
                }
                if (idle==null) throw new InvalidDataException("缺少 idle.png");
                return;
            }
            Actor=Assets.Actors[key=="chunky"?"e":"d"];
            Outfit skin=key=="classic" || key=="chunky" ? null : Actor.skins[key];
            string main=Path.GetFileName(skin==null ? Actor.image : skin.image);
            Clips["idle"]=Build(Actor,main,0,Actor.loop_frames);
            foreach (var action in Actor.actions) {
                ActionData d=action.Value;
                Grid g=d.sheet??Actor;
                string file=main;
                if (d.sheet!=null) file=Path.GetFileName(skin!=null && skin.clips.ContainsKey(action.Key) ?
                    skin.clips[action.Key] : g.image);
                var clip=Build(g,file,d.start??(d.row*g.sheet.cols),d.frames);
                clip.Data=d;
                Clips[action.Key]=clip;
            }
            foreach (var entry in Assets.Travel.clips) {
                Layout l=entry.Value;
                Clips[entry.Key]=new Clip{ File="travel-"+key+"-"+entry.Key+".png",Trip=l,
                    W=l.width,H=l.height,Cols=l.cols,Center=l.x,Seat=l.y,Count=l.frames,Fps=Assets.Travel.fps };
            }
            idle=Assets.Decode(main);
            if (key=="classic"){
                standing=Assets.Decode("stand.png");
                foreach(var kv in Assets.Standing.clips){
                    var v=kv.Value;
                    Clips[kv.Key]=new Clip{File="stand.png",W=160,H=160,Center=80,Seat=108,
                        Start=v.start.Value,Cols=Assets.Standing.cols,Count=v.frames,Fps=24};
                }
                Clips["stand-up"]=Clips["sit-down"];
            }
        }
        Clip Build(Grid g,string file,int start,int frames) {
            int k=Actor.density;
            return new Clip {File=file,W=g.frame.width*k,H=g.frame.height*k,Cols=g.sheet.cols,
                Center=g.center*k,Seat=g.seat*k,Start=start,Count=frames,Fps=Actor.fps};
        }
        public WriteableBitmap Draw(string name,int frame,string face) {
            Clip clip=Clips[name];
            BitmapSource source=idle;
            if (clip.File=="stand.png") source=standing;
            else if (clip.File!=Clips["idle"].File) {
                if (detailFile!=clip.File) {
                    detail=Assets.Decode(clip.File);
                    detailFile=clip.File;
                }
                source=detail;
            } else if (detail!=null) {
                detail=null;
                detailFile=null;
            }
            int w=clip.W,h=clip.H;
            if(Surface==null || Surface.PixelWidth!=w || Surface.PixelHeight!=h) {
                Surface=new WriteableBitmap(w,h,96,96,PixelFormats.Pbgra32,null);
                pixels=new int[w*h];
            }
            int layer=0;
            if (name=="idle" && Actor!=null && face!="open") Actor.faces.TryGetValue(face,out layer);
            if(name=="stand-up") frame=clip.Count-1-frame;
            int tile=layer!=0 && Actor.head_frames==null ? layer*clip.Cols+frame : frame;
            source.CopyPixels(clip.Tile(tile),pixels,w*4,0);
            if (layer!=0 && Actor.head_frames!=null) {
                var box=clip.Tile(layer+Actor.head_frames[frame]);
                source.CopyPixels(new Int32Rect(box.X+58,box.Y+42,52,36),mask,52*4,0);
                for(int i=0; i<mask.Length;i++) if(mask[i]!=0) pixels[(42+i/52)*w+58+i%52]=mask[i];
            }
            Surface.WritePixels(new Int32Rect(0,0,w,h),pixels,4*w,0);
            return Surface;
        }
    }
}
