using System;
using System.Linq;
using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Interop;
using System.Windows.Threading;
using System.Runtime.InteropServices;

namespace PixelJinx {
    static class Checks {
        [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(System.Drawing.Point p);
        static void Pump(int ms){
            DispatcherFrame wait=new DispatcherFrame();
            DispatcherTimer t=new DispatcherTimer();
            t.Interval=TimeSpan.FromMilliseconds(ms);
            t.Tick+=delegate{t.Stop();wait.Continue=false;};
            t.Start();
            Dispatcher.PushFrame(wait);
        }
        static void Require(bool ok,string text){ if(!ok)throw new Exception(text); }
        static void Capture(string folder,string page,FrameworkElement node){
            node.Measure(new Size(436,800));
            node.Arrange(new Rect(0,0,436,node.DesiredSize.Height));
            node.UpdateLayout();
            int w=(int)Math.Ceiling(node.ActualWidth),h=(int)Math.Ceiling(node.ActualHeight);
            var target=new RenderTargetBitmap(w+20,h+20,96,96,PixelFormats.Pbgra32);
            target.Render(node);
            Save(folder,page,target);
        }
        static void Save(string folder,string page,BitmapSource target){
            var enc=new PngBitmapEncoder();
            enc.Frames.Add(BitmapFrame.Create(target));
            using(Stream file=File.Create(Path.Combine(folder,page+".png")))enc.Save(file);
        }
        public static void Run(string folder){
            string output=Path.Combine(folder,"checks.txt");
            File.WriteAllText(output,"Desktop atlas check\n");
            var s=new Options();
            Desktop.Reset(s);
            var pet=new PetWindow(s);
            var hwnd=new WindowInteropHelper(pet).EnsureHandle();
            pet.SetPass(true);Require(Desktop.Passive(hwnd),"pass-through on");
            pet.SetPass(false);Require(!Desktop.Passive(hwnd),"pass-through off");
            foreach (int size in Desktop.Sizes){
                s.Size=size;s.X=-1;s.Y=-1;Desktop.Clamp(s);
                var bounds=Desktop.Work(s.X,s.Y);
                Require(bounds.Contains(s.X,s.Y),"bounds "+s.Size);
            }
            s.Size=160; Desktop.Reset(s);
            var menu=new Panel(pet);
            for(int i=0;i<3;i++){
                menu.Page(i);
                Capture(folder,"page"+i,(FrameworkElement)menu.View.Content);
            }
            pet.Pose(true);
            Require(pet.Current=="stand","default must stand");
            pet.Play("pout"); pet.RenderAt(pet.Clock.ElapsedMilliseconds+1000);
            Require(pet.Current=="pout","pout");
            pet.RenderAt(pet.Clock.ElapsedMilliseconds+4000);
            Require(pet.Current=="stand","back to standing");
            pet.Pose(false);
            pet.RenderAt(pet.Clock.ElapsedMilliseconds+800);
            Require(pet.Current=="idle","sit");
            pet.Pose(true);
            pet.RenderAt(pet.Clock.ElapsedMilliseconds+800);
            Require(pet.Current=="stand","stand up");
            int oldX=s.X;
            pet.Play("walk-left");
            pet.RenderAt(pet.Clock.ElapsedMilliseconds+4300);
            Require(s.X<oldX && pet.Current=="stand","walk and stop");
            File.AppendAllText(output,"Stand, pout, sit, rise, walk, stay in bounds, toggle click-through OK\n");
            int total=0;
            foreach(string key in Assets.Skins()){
                var pack=new Wardrobe(key);
                foreach(var entry in pack.Clips){
                    int count=entry.Value.Count;
                    for(int i=0;i<count;i++){
                        var data=pack.Draw(entry.Key,i,"open");
                        Require(data.PixelWidth==entry.Value.W,"width");
                        Require(data.PixelHeight==entry.Value.H,"height");
                        if(i==Math.Min(count-1,17))Save(folder,key+"-"+entry.Key,data);
                        total++;
                    }
                }
                if(!pack.Custom){
                    foreach(string face in pack.Actor.faces.Keys){
                        for(int i=0;i<pack.Actor.loop_frames;i++)pack.Draw("idle",i,face);
                        Save(folder,key+"-face-"+face,pack.Draw("idle",0,face));
                    }
                }
                File.AppendAllText(output,key+" "+pack.Clips.Count+" clips OK\n");
            }
            File.AppendAllText(output,total+" frames OK\n");
            // Only the prototype window is moved. Inspect native hit testing
            // without sending any clicks or changing the system cursor.
            pet.Show();
            Pump(200);
            foreach(var display in System.Windows.Forms.Screen.AllScreens) {
                var area=display.WorkingArea;
                s.X=area.Right-175; s.Y=area.Bottom-120;
                pet.Refresh();
                Pump(250);
                var face=new System.Drawing.Point(s.X,s.Y-52);
                var corner=new System.Drawing.Point(s.X-75,s.Y-102);
                bool visible=WindowFromPoint(face)==hwnd;
                bool clear=WindowFromPoint(corner)!=hwnd;
                pet.SetPass(true);
                Pump(120);
                bool passive=WindowFromPoint(face)!=hwnd;
                pet.SetPass(false);
                Pump(120);
                bool restored=WindowFromPoint(face)==hwnd;
                File.AppendAllText(output,String.Format("Display {0} pet={1}, clear={2}, pass={3}, restore={4}\n",display.DeviceName,visible,clear,passive,restored));
                Require(visible && clear && passive && restored,"Window hit tests");
            }
            pet.Hide();
            pet.Close();
        }
    }
}
