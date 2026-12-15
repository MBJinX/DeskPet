using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Forms=System.Windows.Forms;

[assembly:AssemblyTitle("金克丝 · 像素桌宠")]
[assembly:AssemblyProduct("Pixel Jinx")]
[assembly:AssemblyVersion("1.0.0.0")]
namespace PixelJinx {
    static class Program {
        public static bool Testing,Exiting;
        static Application app;
        static Forms.NotifyIcon tray;
        static PetWindow pet;
        static Panel panel;
        public static void Exit(){
            if(Exiting)return;
            Exiting=true;
            if(tray!=null){tray.Visible=false;tray.Dispose();tray=null;}
            if(pet!=null)pet.Pref.Save();
            app.Shutdown();
        }
        static void Menu(){
            if(Exiting)return;
            if(panel==null)panel=new Panel(pet);
            panel.Open();
        }
        static void Run(){
            var opts=Options.Read();
            pet=new PetWindow(opts);
            pet.RequestPanel=Menu;
            tray=new Forms.NotifyIcon();
            tray.Text="金克丝 · 点击打开动作和设置";
            tray.Icon=System.Drawing.Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location);
            tray.MouseClick+=delegate{app.Dispatcher.BeginInvoke((Action)Menu);};
            tray.Visible=true;
            pet.Show();
            // The blue review build always opens directly in the chosen resting pose.
            app.SessionEnding+=delegate{Exit();};
            app.Run();
        }
        [STAThread] static int Main(string[] args){
            Testing=args.Length==2 && args[0]=="--test";
            try {
                app=new Application{ShutdownMode=ShutdownMode.OnExplicitShutdown};
                if(Testing){Checks.Run(args[1]);return 0;}
                bool created;
                using(var signal=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\JinxPet.Classic.Summon.v1",out created)){
                    if(!created){signal.Set();return 0;}
                    var registered=ThreadPool.RegisterWaitForSingleObject(signal,delegate {
                        app.Dispatcher.BeginInvoke((Action)delegate{if(!Exiting && pet!=null){pet.ShowPet();Menu();}});
                    },null,-1,false);
                    try{Run();}
                    finally {registered.Unregister(null);if(tray!=null)tray.Dispose();}
                }
                return 0;
            }catch(Exception ex){
                if(Testing)File.AppendAllText(Path.Combine(args[1],"checks.txt"),ex.ToString());
                else MessageBox.Show(ex.Message,"桌宠未能启动",MessageBoxButton.OK,MessageBoxImage.Warning);
                return 1;
            }
        }
    }
}
