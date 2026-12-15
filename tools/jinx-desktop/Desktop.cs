using System;
using System.IO;
using System.Text;
using System.Runtime.InteropServices;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Media;
using Forms = System.Windows.Forms;
using RectI = System.Drawing.Rectangle;

namespace PixelJinx {
    class Options {
        public string Look="classic";
        public int Size=160;
        public bool Top=true, Pass=false, Auto=true, HideForGames=true;
        public int X,Y;
        public bool Placed=false, Standing=true, Roam=true;
        static readonly string PathName=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "PixelJinxPet","classic.json");
        public static Options Read() {
            try {
                var s=new JavaScriptSerializer().Deserialize<Options>(File.ReadAllText(PathName));
                if (s!=null) {
                    if (Array.IndexOf(Desktop.Sizes,s.Size)<0) s.Size=160;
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
        const int ExStyle=-20, Transparent=0x20, ToolWindow=0x80, NoActivate=0x08000000;
        public static void PetStyle(IntPtr hwnd,bool pass) {
            int s=GetLong(hwnd,ExStyle)|ToolWindow|NoActivate;
            SetLong(hwnd,ExStyle,pass?s|Transparent:s&~Transparent);
        }
        public static bool Passive(IntPtr hwnd) { return (GetLong(hwnd,ExStyle)&Transparent)!=0; }
        public static void Place(IntPtr hwnd,int x,int y) {
            SetWindowPos(hwnd,IntPtr.Zero,x,y,0,0,0x15);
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
            var area=Work(s.X,s.Y);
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
