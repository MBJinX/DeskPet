using System;
using System.IO;
using System.Collections.Generic;
using System.Text;
using System.Runtime.InteropServices;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Forms = System.Windows.Forms;
using RectI = System.Drawing.Rectangle;

namespace PixelJinx {
    class Options {
        public string Look="classic", Pose="stand";
        public int Size=160;
        public bool Top=true, Pass=false, Auto=true, HideForGames=true;
        public int X,Y;
        public bool Placed=false, Roam=false, Chimes=false, EdgeSeat=true;
        public bool AutoPose=true, AutoTour=false, AutoLook=false;
        public bool Visits=true;
        public int Pace=1;
        public List<string> Favorites=new List<string>(), Muted=new List<string>();
        static readonly string PathName=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "PixelJinxPet","daily48.json");
        public static Options Read() {
            try {
                var s=new JavaScriptSerializer().Deserialize<Options>(File.ReadAllText(PathName));
                if (s!=null) {
                    if (Array.IndexOf(Desktop.Sizes,s.Size)<0) s.Size=160;
                    if(s.Pace<0||s.Pace>2)s.Pace=1;
                    if(s.Favorites==null)s.Favorites=new List<string>();
                    if(s.Muted==null)s.Muted=new List<string>();
                    return s;
                }
            } catch(IOException){} catch(UnauthorizedAccessException){} catch(ArgumentException){} catch(InvalidOperationException){}
            return new Options();
        }
        public void Save() {
            if (Program.Testing) return;
            try {
                Directory.CreateDirectory(Path.GetDirectoryName(PathName));
                File.WriteAllText(PathName,new JavaScriptSerializer().Serialize(this),Encoding.UTF8);
            } catch(IOException){} catch(UnauthorizedAccessException){}
        }
    }

    // A non-activating, click-through layer above the original 160px WPF
    // viewport. It has no effect on the pet's draggable bounds or hit zones.
    sealed class GlowWindow:Window {
        readonly int[] pixels=new int[PixelJinx.Clip.SkyWidth*PixelJinx.Clip.SkyHeight];
        readonly WriteableBitmap frame=new WriteableBitmap(PixelJinx.Clip.SkyWidth,PixelJinx.Clip.SkyHeight,96,96,PixelFormats.Pbgra32,null);
        IntPtr hwnd;
        bool active;
        int lastX,lastY,lastSize;
        public GlowWindow(Window owner) {
            WindowStyle=WindowStyle.None;
            ResizeMode=ResizeMode.NoResize;
            AllowsTransparency=true;
            Background=null;ShowActivated=false;ShowInTaskbar=false;
            Focusable=false;IsHitTestVisible=false;Topmost=owner.Topmost;
            WindowStartupLocation=WindowStartupLocation.Manual;
            Owner=owner;
            var art=new System.Windows.Controls.Image{Source=frame,Stretch=Stretch.Fill};
            RenderOptions.SetBitmapScalingMode(art,BitmapScalingMode.NearestNeighbor);
            Content=art;
            SourceInitialized+=delegate{
                hwnd=new WindowInteropHelper(this).Handle;
                Desktop.PetStyle(hwnd,true);
            };
        }
        public void Paint(Clip clip,int index) {
            if(!active&&clip.light==null)return;
            bool prior=active;
            active=clip.Illuminate(index,pixels);
            if(active||prior)frame.WritePixels(new Int32Rect(0,0,PixelJinx.Clip.SkyWidth,PixelJinx.Clip.SkyHeight),
                                                pixels,PixelJinx.Clip.SkyWidth*4,0);
            if(!active&&IsVisible)Hide();
        }
        public void Follow(int x,int y,int size,bool force){
            if(!active||Owner==null||!Owner.IsVisible)return;
            int left=x-size/2,top=y-size*24/160;
            int w=PixelJinx.Clip.SkyWidth*size/160,h=PixelJinx.Clip.SkyHeight*size/160;
            if(!force&&IsVisible&&left==lastX&&top==lastY&&size==lastSize)return;
            lastX=left;lastY=top;lastSize=size;
            if(!IsVisible){
                double dpi=Desktop.Dpi(Owner);
                Width=w/dpi;Height=h/dpi;
                Left=left/dpi;Top=top/dpi;
                Show();
            }
            double current=Desktop.Dpi(this);
            if(Width!=w/current||Height!=h/current){
                Width=w/current;Height=h/current;
            }
            Desktop.Place(hwnd,left,top,w,h);
        }
    }

    static class Desktop {
        public static readonly int[] Sizes={80,120,160,200,240,320};
        [StructLayout(LayoutKind.Sequential)] struct Bounds { public int Left,Top,Right,Bottom; }
        [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
        [DllImport("user32.dll")] static extern IntPtr GetShellWindow();
        [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr wnd,out Bounds r);
        [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr wnd,StringBuilder s,int n);
        [DllImport("user32.dll",EntryPoint="GetWindowLongW")] static extern int GetLong(IntPtr wnd,int index);
        [DllImport("user32.dll",EntryPoint="SetWindowLongW")] static extern int SetLong(IntPtr wnd,int index,int value);
        [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr w,IntPtr z,int x,int y,int width,int height,int flags);
        [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
        delegate bool WindowVisitor(IntPtr hwnd,IntPtr state);
        [DllImport("user32.dll")] static extern bool EnumWindows(WindowVisitor visitor,IntPtr state);
        [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
        [DllImport("user32.dll")] static extern bool IsIconic(IntPtr hwnd);
        [DllImport("user32.dll")] static extern IntPtr GetWindow(IntPtr hwnd,int cmd);
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);
        [DllImport("dwmapi.dll",EntryPoint="DwmGetWindowAttribute")]
        static extern int FrameBounds(IntPtr hwnd,int attribute,out Bounds rect,int length);
        [DllImport("dwmapi.dll",EntryPoint="DwmGetWindowAttribute")]
        static extern int Cloaked(IntPtr hwnd,int attribute,out int state,int length);
        // Enumerate top-to-bottom only while looking for a support or checking
        // one already selected. No window titles or screen contents are read.
        public static List<Surface> Surfaces(IntPtr own){
            uint self;GetWindowThreadProcessId(own,out self);
            IntPtr shell=GetShellWindow();
            var visible=new List<Surface>();
            EnumWindows(delegate(IntPtr h,IntPtr state){
                if(h==shell||!IsWindowVisible(h)||IsIconic(h))return true;
                uint pid;
                if(GetWindowThreadProcessId(h,out pid)==0||pid==self)return true;
                int cloak;
                if(Cloaked(h,14,out cloak,4)==0&&cloak!=0)return true;
                Bounds r;
                if(FrameBounds(h,9,out r,16)!=0&&!GetWindowRect(h,out r))return true;
                if(r.Left>=r.Right||r.Top>=r.Bottom)return true;
                int style=GetLong(h,-16),ex=GetLong(h,ExStyle);
                bool app=(ex&0x40000)!=0;
                bool ordinary=(ex&(ToolWindow|NoActivate|Transparent))==0&&(style&0x40000000)==0&&
                       (app||(GetWindow(h,4)==IntPtr.Zero&&(style&0x00c40000)!=0));
                var rect=RectI.FromLTRB(r.Left,r.Top,r.Right,r.Bottom);
                // A toolbar or menu cannot serve as a ledge but can cover one.
                visible.Add(new Surface{Handle=h,Frame=rect,Ordinary=ordinary});
                return true;
            },IntPtr.Zero);
            return visible;
        }
        const int ExStyle=-20, Transparent=0x20, ToolWindow=0x80, NoActivate=0x08000000;
        public static void PetStyle(IntPtr hwnd,bool pass) {
            int s=GetLong(hwnd,ExStyle)|ToolWindow|NoActivate;
            SetLong(hwnd,ExStyle,pass?s|Transparent:s&~Transparent);
        }
        public static bool Passive(IntPtr hwnd) { return (GetLong(hwnd,ExStyle)&Transparent)!=0; }
        public static void Place(IntPtr hwnd,int x,int y) {
            SetWindowPos(hwnd,IntPtr.Zero,x,y,0,0,0x15);
        }
        public static void Place(IntPtr hwnd,int x,int y,int width,int height) {
            SetWindowPos(hwnd,IntPtr.Zero,x,y,width,height,0x14);
        }
        public static void Focus(Window w) {
            w.Activate();
            SetForegroundWindow(new WindowInteropHelper(w).Handle);
        }
        public static double Dpi(Visual w) {
            var p=PresentationSource.FromVisual(w);
            return p==null?1:p.CompositionTarget.TransformToDevice.M11;
        }
        public static bool Fullscreen(RectI area) {
            IntPtr h=GetForegroundWindow();
            Bounds r;
            if(h==IntPtr.Zero || h==GetShellWindow() || !GetWindowRect(h,out r)) return false;
            if(r.Left>area.Left || r.Top>area.Top || r.Right<area.Right || r.Bottom<area.Bottom) return false;
            StringBuilder s=new StringBuilder(80);
            GetClassName(h,s,s.Capacity);
            return s.ToString()!="Progman" && s.ToString()!="WorkerW";
        }
        public static int Clip(int x,int min,int max){return Math.Max(min,Math.Min(x,Math.Max(min,max)));}
        public static RectI Work(int x,int y) {
            return Forms.Screen.FromPoint(new System.Drawing.Point(x,y)).WorkingArea;
        }
        public static void Clamp(Options s) {
            Clamp(s,Work(s.X,s.Y));
        }
        public static void Clamp(Options s,RectI area) {
            int half=s.Size/2;
            s.X=Clip(s.X,area.Left+half,area.Right-half);
            s.Y=Clip(s.Y,area.Top+s.Size*108/160,area.Bottom-s.Size*52/160);
        }
        public static void Reset(Options s) {
            var area=Forms.Screen.PrimaryScreen.WorkingArea;
            s.X=area.Right-s.Size/2-48;
            s.Y=area.Bottom-s.Size*52/160;
            s.Placed=true;
            Clamp(s);
        }
    }
}
