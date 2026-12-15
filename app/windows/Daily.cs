using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Diagnostics;
using System.Windows;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using System.Web.Script.Serialization;
using Forms=System.Windows.Forms;
using PointI=System.Drawing.Point;
using WImage=System.Windows.Controls.Image;
[assembly:AssemblyTitle("金克丝与 Clove")]
[assembly:AssemblyProduct("金克丝与 Clove · 像素桌宠")]
[assembly:AssemblyVersion("22.0.0.0")]
namespace PixelJinx {
    static class Program {
        public static readonly bool Testing=Environment.GetCommandLineArgs().Skip(1).Contains("--check");
        static Forms.NotifyIcon tray;
        public static void Tray(Forms.ContextMenuStrip menu){if(tray!=null) tray.ContextMenuStrip=menu;}
        [STAThread] static int Main(){
            try {
                var app=new Application{ShutdownMode=ShutdownMode.OnMainWindowClose};
                var win=new Daily();
                tray=new Forms.NotifyIcon{Icon=System.Drawing.Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location),Text="金克丝与 Clove · 单击找回，右键选动作",Visible=true};
                tray.MouseClick+=(sender,e)=>{if(e.Button==Forms.MouseButtons.Left)win.Recover();};
                win.BuildMenu();
                if(Testing){
                    win.Loaded+=delegate{
                        win.Dispatcher.BeginInvoke(DispatcherPriority.Background, new Action(delegate{
                            try{win.CheckPlayer(); app.Shutdown(0);}
                            catch(Exception e){Console.Error.WriteLine(e); app.Shutdown(1);}
                        }));
                    };
                }
                return app.Run(win);
            }catch(Exception ex){
                if(Testing){Console.Error.WriteLine(ex);return 1;}
                MessageBox.Show(ex.Message,"桌宠未能启动",MessageBoxButton.OK,MessageBoxImage.Error);return 1;
            }finally{if(tray!=null){tray.Visible=false;tray.Dispose();}}
        }
    }
    sealed partial class Daily:Window {
        readonly Options pref=Program.Testing ? new Options() : Options.Read();
        readonly Book book;
        readonly DispatcherTimer timer=new DispatcherTimer(DispatcherPriority.Render);
        readonly Stopwatch clock=Stopwatch.StartNew();
        readonly Stopwatch wall=Stopwatch.StartNew();
        readonly Random random=new Random();
        readonly Reactions reactions=new Reactions();
        readonly IdleScenes idle;
        readonly Timing exposure=new Timing();
        int tempo=1;
        void FinishMood(){
            if(exposure.Row==null)return;
            long t=clock.ElapsedMilliseconds;
            long mapped=exposure.Resume(C,Math.Max(0,t-started)*book.fps/1000);
            tempo=(int)Math.Max(1,Math.Min(5,(C.frames-mapped+23)/24));
            started=t-(mapped*1000+tempo*book.fps-1)/(tempo*book.fps);
        }
        bool automatic;
        Perch perch;
        long lastPerch;
        int shelf;
        readonly Dictionary<string,System.Drawing.Image> icons=new Dictionary<string,System.Drawing.Image>();
        readonly WImage art=new WImage();
        readonly int[] buffer=new int[160*160];
        readonly WriteableBitmap frame=new WriteableBitmap(160,160,96,96,PixelFormats.Pbgra32,null);
        GlowWindow glow;
        bool mirrored;
        Skin skin; Step now;
        Costume costume;
        Queue<Step> todo=new Queue<Step>();
        Clip C {get{return now.Id==Step.Exchange?costume.Effect:skin.clips[now.Id];}}
        string Rest {get{return costume!=null?skin.home:todo.Count>0?todo.Last().Id:skin.End(now);}}
        Forms.ContextMenuStrip menu;
        string sheetKey;
        BitmapSource sheet;
        IntPtr window;
        long started,ambientAt,lastCheck,clickAt,downAt;
        int touchedFrame;
        string touchedKey;
        int oldFrame=-1,ox,oy,taps,dragX,dragY;
        double travelX,travelY,walkStartX,walkStartY;
        System.Drawing.Rectangle walkArea;
        bool paused,pressed,dragging,manualHidden,fullscreen;
        PointI start;
        Point hit;
        static Stream Open(string file){
            var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream(file);
            if(stream==null)throw new FileNotFoundException("图集缺少 "+file);
            return stream;
        }
        public Daily(){
            idle=new IdleScenes(random);
            using(var s=new StreamReader(Open("index.json")))
                book=new JavaScriptSerializer{MaxJsonLength=64*1024*1024}.Deserialize<Book>(s.ReadToEnd());
            if(String.IsNullOrEmpty(pref.Look)||!book.skins.TryGetValue(pref.Look,out skin)){
                pref.Look=book.Looks()[0];skin=book.skins[pref.Look];
            }
            if(String.IsNullOrEmpty(pref.Pose)||!skin.clips.ContainsKey(pref.Pose)||skin.clips[pref.Pose].kind!="pose")pref.Pose=skin.home;
            if(!pref.Placed)ResetPosition();Desktop.Clamp(pref);
            Title="金克丝与 Clove";WindowStyle=WindowStyle.None;ResizeMode=ResizeMode.NoResize;
            AllowsTransparency=true;Background=null;ShowActivated=false;ShowInTaskbar=false;Focusable=false;
            Width=Height=pref.Size;Topmost=pref.Top;UseLayoutRounding=true;Left=pref.X-Width/2;Top=pref.Y-Height*.675;
            art.Source=frame;art.Stretch=Stretch.Fill;RenderOptions.SetBitmapScalingMode(art,BitmapScalingMode.NearestNeighbor);Content=art;
            SourceInitialized+=delegate{
                window=new WindowInteropHelper(this).Handle;
                Desktop.PetStyle(window,pref.Pass);
                HwndSource.FromHwnd(window).AddHook(Hook);
            };
            timer.Interval=TimeSpan.FromMilliseconds(10);
            timer.Tick+=delegate{Tick();};
            Loaded+=delegate{if(now==null){Begin(new Step(pref.Pose));Draw(0);}timer.Start();};
            Closed+=delegate{
                timer.Stop();pref.Save();
                if(menu!=null){ClearItems(menu.Items);menu.Dispose();}
                foreach(var icon in icons.Values)icon.Dispose();
            };
            IsVisibleChanged+=delegate{
                if(!IsVisible&&glow!=null&&glow.IsVisible)glow.Hide();
            };
            MouseLeftButtonDown+=Down;MouseMove+=Move;MouseLeftButtonUp+=Up;
            MouseRightButtonUp+=delegate{if(menu!=null)menu.Show(Forms.Cursor.Position);};
            LostMouseCapture+=delegate{
                bool moved=dragging;pressed=dragging=false;
                if(moved)FinishDrag();
            };
        }
        IntPtr Hook(IntPtr h,int msg,IntPtr w,IntPtr l,ref bool done){
            if(msg==0x21){done=true;return new IntPtr(3);}
            if(msg==0x7e||msg==0x2e0||msg==0x1a)Dispatcher.BeginInvoke(new Action(delegate{
                if(!dragging){
                    Desktop.Clamp(pref);CheckPerch(true);ResetWalk(oldFrame);
                }
                if(now!=null&&C.Flies&&oldFrame>=0)Draw(oldFrame);
                Place(true);
            }));
            return IntPtr.Zero;
        }
        PointI ShowPoint(int i,int x,int y){
            int size=pref.Size;
            int space=Math.Max(0,Math.Min(size/2,walkArea.Width-size));
            int tx=now.Id=="fire-left"?Math.Max(x,walkArea.Left+space):Math.Min(x,walkArea.Right-size-space);
            int margin=Math.Max(0,Math.Min(size*24/160,(walkArea.Height-size)/2));
            int ty=Math.Max(walkArea.Top+margin,Math.Min(y,walkArea.Bottom-size-margin));
            double v=.5-.5*Math.Cos(Math.PI*Math.Max(0,Math.Min(26,Math.Min(i,C.frames-1-i)))/26.0);
            // Card actions keep their hips on the support line.
            if(perch!=null&&C.from=="ledge"){
                ty=y;
                if(!perch.Floor)tx=Desktop.Clip(tx,perch.MinLeft,perch.MaxLeft);
            }
            return new PointI((int)Math.Round(x+v*(tx-x)),(int)Math.Round(y+v*(ty-y)));
        }
        void Place(bool force=false){
            int x=pref.X-pref.Size/2,y=pref.Y-pref.Size*108/160;
            // Keep Options anchored at home throughout a ride. A settings save,
            // display change or quit mid-flight cannot store a temporary point.
            if(now!=null&&C.Flies&&!dragging){
                int left,top;
                C.Locate(oldFrame,x-walkArea.Left,y-walkArea.Top,
                         walkArea.Width-pref.Size,walkArea.Height-pref.Size,out left,out top);
                x=walkArea.Left+left;y=walkArea.Top+top;
            }
            int glowX=x,glowY=y;
            if(now!=null&&C.light!=null&&!dragging){
                var pt=ShowPoint(oldFrame,x,y);
                var sky=ShowPoint(Math.Min(oldFrame,C.frames-27),x,y);
                x=pt.X;y=pt.Y;glowX=sky.X;glowY=sky.Y;
            }
            double side=pref.Size/Desktop.Dpi(this);
            if(Width!=side)Width=Height=side;
            if(force||ox!=x||oy!=y){Desktop.Place(window,x,y);ox=x;oy=y;}
            if(glow!=null)glow.Follow(glowX,glowY,pref.Size,force);
        }
        void ResetPosition(){
            Desktop.Reset(pref);
            var all=book.skins.Values.SelectMany(look=>look.clips.Values);
            double right=Math.Max(0,all.Max(c=>c.travelX??0));
            double down=Math.Max(0,all.Max(c=>c.travelY??0));
            pref.X-=Math.Max(0,(int)Math.Ceiling(right*pref.Size/160.0)-42);
            pref.Y-=(int)Math.Ceiling(down*pref.Size/160.0);
            Desktop.Clamp(pref);
        }
        void ResetWalk(int frameIndex){
            travelX=travelY=0;
            if(now==null)return;
            walkArea=Desktop.Work(pref.X,pref.Y);
            if(C.Flies)return;
            travelX=C.X(now.Id)*pref.Size/book.size;
            travelY=C.Y()*pref.Size/book.size;
            // The original roaming clips reverse if their next step is blocked.
            // Explicit direction clips stay facing the selected direction.
            if(frameIndex<0&&(now.Id=="walk-left"||now.Id=="walk-right")&&!C.travelX.HasValue&&
                (pref.X+travelX<walkArea.Left+pref.Size/2||pref.X+travelX>walkArea.Right-pref.Size/2)){
                var opposite=now.Id=="walk-left"?"walk-right":"walk-left";
                if(skin.clips.ContainsKey(opposite)){
                    now=new Step(opposite);travelX=C.X(opposite)*pref.Size/book.size;
                }
            }
            double progress=C.Fraction(Math.Max(0,frameIndex));
            walkStartX=pref.X-progress*travelX;
            walkStartY=pref.Y-progress*travelY;
            if(C.path!=null && frameIndex>=0){
                walkStartX-=C.path[frameIndex][0]*pref.Size/(double)book.size;
                walkStartY-=C.path[frameIndex][1]*pref.Size/(double)book.size;
            }
        }
        void MoveWalk(int index){
            if(dragging||C.Flies)return;
            if(C.path!=null){
                int size=pref.Size;
                double scale=size/(double)book.size;
                pref.X=Math.Max(walkArea.Left+size/2,Math.Min(walkArea.Right-size/2,(int)Math.Round(walkStartX+C.path[index][0]*scale)));
                pref.Y=Math.Max(walkArea.Top+size*108/160,Math.Min(walkArea.Bottom-size*52/160,(int)Math.Round(walkStartY+C.path[index][1]*scale)));
                return;
            }
            if(travelX==0&&travelY==0)return;
            int sz=pref.Size;
            pref.X=C.Project(walkStartX,travelX,index,walkArea.Left+sz/2,walkArea.Right-sz/2);
            pref.Y=C.Project(walkStartY,travelY,index,walkArea.Top+sz*108/160,walkArea.Bottom-sz*52/160);
        }
        readonly System.Media.SoundPlayer[] chimes=new System.Media.SoundPlayer[3];
        void PlayChime(int index){
            if(!pref.Chimes||Program.Testing)return;
            try{
                var player=chimes[index];
                if(player==null){
                    var audio=Open("swirl"+index+".wav");
                    if(audio==null)return;
                    player=new System.Media.SoundPlayer(audio);
                    player.Load();
                    chimes[index]=player;
                }
                player.Play();
            }catch(IOException){}catch(InvalidOperationException){}catch(TimeoutException){}catch(System.Runtime.InteropServices.ExternalException){}
        }
        int ShelfWidth(int i){
            if(perch==null||!perch.Floor||dragging)return 0;
            if(C.Flies||C.path!=null){
                if(C.from!="ledge"||C.to!="ledge")return 0;
                return Math.Max(0,53-5*Math.Min(i,C.frames-1-i));
            }
            if(now.Id=="on-edge"){
                int t=now.Back?C.frames-1-i:i;
                return Math.Max(0,Math.Min(53,(t-15)*3));
            }
            return C.from=="ledge"&&C.to=="ledge"?53:0;
        }
        void Draw(int i){
            bool flip=C.Mirror(i,pref.X-pref.Size/2-walkArea.Left,walkArea.Width-pref.Size);
            int platform=ShelfWidth(i);
            if(i!=oldFrame||sheetKey!=C.file||mirrored!=flip||platform!=shelf){
                if(sheetKey!=C.file){
                    using(var stream=Open(C.file)){
                        var p=new PngBitmapDecoder(stream,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad).Frames[0];
                        var source=new FormatConvertedBitmap(p,PixelFormats.Pbgra32,null,0);
                        source.Freeze();sheet=source;sheetKey=C.file;
                    }
                }
                int k=now.Back?C.frames-1-i:i;
                sheet.CopyPixels(new Int32Rect(k%C.cols*160,k/C.cols*160,160,160),buffer,640,0);
                mirrored=flip;
                if(flip)for(int row=0;row<160;row++)Array.Reverse(buffer,row*160,160);
                shelf=platform;
                if(shelf>0)Perch.Shelf(buffer,pref.Look,shelf);
                if(C.light!=null&&glow==null)glow=new GlowWindow(this);
                if(glow!=null)glow.Paint(C,k);
                if(now.Id==Step.Exchange&&pref.Chimes&&!manualHidden){
                    int[] cues={7,19,29};
                    for(int n=0;n<cues.Length;n++)
                        if(oldFrame<cues[n]&&i>=cues[n]&&i-cues[n]<6)PlayChime(n);
                }
                frame.WritePixels(new Int32Rect(0,0,160,160),buffer,640,0);oldFrame=i;
            }
            MoveWalk(i);
            Place();
        }
        void SyncClock(){
            bool frozen=manualHidden||fullscreen||paused;
            if(frozen)clock.Stop();else if(!clock.IsRunning)clock.Start();
            int interval=frozen?175:10;
            if(timer.Interval.TotalMilliseconds!=interval)timer.Interval=TimeSpan.FromMilliseconds(interval);
        }
        void Delay(){ambientAt=clock.ElapsedMilliseconds+idle.Interval();}
        void Begin(Step s){
            if(now!=null&&now.Id==Step.Exchange){
                pref.Look=costume.Effect.target;
                skin=book.skins[pref.Look];pref.Pose=skin.home;
                reactions.Clear();idle.Clear();
            }
            now=s;oldFrame=-1;started=clock.ElapsedMilliseconds;
            tempo=1;exposure.Start(C,random);
            if(C.kind=="pose"){
                automatic=false;
                // An HWND only lives for this session. Do not reopen in a
                // floating ledge pose if its supporting window has gone.
                pref.Pose=perch!=null&&s.Id=="ledge"?FreePose:s.Id;
                Delay();
                if(costume!=null){costume=null;pref.Save();}
            }
            ResetWalk(-1);
        }
        void StartScene(){
            var steps=idle.Plan(skin,now.Id,perch!=null,pref.Roam);
            Delay();
            if(steps.Count==0)return;
            automatic=true;
            todo=new Queue<Step>(steps);
            Begin(todo.Dequeue());Draw(0);
        }
        void InterruptScene(){
            if(!automatic)return;
            string origin=Rest;
            automatic=false;
            // Drop every remaining idle clip immediately. If partway
            // through a posture change, finish just that short transition.
            todo=new Queue<Step>(skin.Route(skin.End(now),origin));
            if(C.kind!="transition"){Begin(todo.Dequeue());Draw(0);}
        }
        void Play(string id,string returnTo=null){
            if(costume!=null||String.IsNullOrEmpty(id)||!skin.clips.ContainsKey(id))return;
            InterruptScene();
            FinishMood();
            var pick=skin.clips[id];
            bool leaves=pick.X(id)!=0||pick.Y()!=0;
            string goal=pick.kind=="pose"?id:(returnTo??pick.to);
            if(perch!=null&&(goal!="ledge"||leaves)){
                if(returnTo=="ledge")returnTo=FreePose;
                perch=null;
            }
            if(manualHidden){manualHidden=false;if(!fullscreen){Show();Place(true);}}
            paused=false;SyncClock();Delay();taps=0;
            if(skin.clips[id].kind=="action")reactions.Last=id;
            todo=new Queue<Step>(skin.Route(skin.End(now),id,returnTo));
            if(C.kind=="pose"){Begin(todo.Dequeue());Draw(0);}
        }
        void Quick(Choice mode,string pose){
            if(costume!=null)return;
            var id=reactions.Pick(skin,pose,mode,mode==Choice.Ambient&&pref.Roam);
            if(id!=null)Play(id,pose);
        }
        void Down(object sender,MouseButtonEventArgs e){
            if(pref.Pass||costume!=null)return;
            if((Keyboard.Modifiers&ModifierKeys.Shift)!=0){
                string next=book.NextLook(pref.Look);
                if(next!=null){ChangeSkin(next);e.Handled=true;return;}
            }
            hit=e.GetPosition(art);start=Forms.Cursor.Position;
            if(C.smileLink==null)InterruptScene();
            touchedKey=now.Id;touchedFrame=oldFrame;
            dragX=ox+pref.Size/2;dragY=oy+pref.Size*108/160;
            downAt=wall.ElapsedMilliseconds;
            pressed=CaptureMouse();dragging=false;Delay();
        }
        void Move(object sender,MouseEventArgs e){
            if(!pressed)return;
            var p=Forms.Cursor.Position;int dx=p.X-start.X,dy=p.Y-start.Y;
            if(!dragging&&Math.Abs(dx)+Math.Abs(dy)<6)return;
            if(!dragging){
                dragging=true;taps=0;
                var pose=perch!=null?FreePose:Rest;
                automatic=false;perch=null;todo.Clear();
                pref.X=dragX+dx;pref.Y=dragY+dy;
                Begin(new Step(!paused&&pose=="stand"&&skin.clips.ContainsKey("lift")?"lift":pose));
                Draw(0);
            }
            pref.X=dragX+dx;pref.Y=dragY+dy;Place();
        }
        void Up(object sender,MouseButtonEventArgs e){
            if(!pressed)return;bool moved=dragging;pressed=dragging=false;ReleaseMouseCapture();
            if(moved){FinishDrag();}
            else if(wall.ElapsedMilliseconds-downAt>=550&&skin.Choices(Rest,Choice.Food).Length>0){
                Quick(Choice.Food,Rest);
            } else {
                taps++;clickAt=clock.ElapsedMilliseconds+275;
                if(paused){paused=false;SyncClock();}
            }
        }
        string FreePose {
            get{return perch!=null?skin.FreePose(perch.Restore):skin.home;}
        }
        void Unseat(){
            if(perch==null)return;
            string home=FreePose;
            perch=null;automatic=false;pref.Pose=home;Delay();
            if(costume!=null)return;
            todo=new Queue<Step>(skin.Route(skin.End(now),home));
            if(C.Flies||C.path!=null)return;
            if(paused){todo.Clear();Begin(new Step(home));Draw(0);}
            else if(C.kind=="transition")Draw(Math.Max(0,oldFrame));
            else{Begin(todo.Dequeue());Draw(0);}
        }
        void CheckPerch(bool force=false){
            if(perch==null||dragging||pressed||costume!=null||C.Flies||C.path!=null)return;
            long t=wall.ElapsedMilliseconds;
            if(!force&&(t-lastPerch<300||perch.Floor||menu.Visible))return;
            lastPerch=t;
            var area=Desktop.Work(pref.X,pref.Y);
            Perch found;
            if(perch.Floor){
                found=Perch.Bottom(area,pref.Size,pref.X,pref.Y,area.Bottom);
            }else{
                found=Perch.Find(Desktop.Surfaces(window),area,pref.Size,pref.X,pref.Y,0,perch);
            }
            if(found==null){Unseat();return;}
            perch.MinLeft=found.MinLeft;perch.MaxLeft=found.MaxLeft;
            if(pref.X==found.CenterX&&pref.Y==found.CenterY)return;
            pref.X=found.CenterX;pref.Y=found.CenterY;
            ResetWalk(oldFrame);Place(true);
        }
        void FinishDrag(){
            var p=Forms.Cursor.Position;
            var area=Desktop.Work(p.X,p.Y);
            pref.X=dragX+p.X-start.X;pref.Y=dragY+p.Y-start.Y;
            Desktop.Clamp(pref,area);
            string original=skin.End(now);
            if(pref.EdgeSeat&&skin.CanPerch){
                perch=Perch.Find(Desktop.Surfaces(window),area,pref.Size,pref.X,pref.Y,p.Y);
                if(perch==null)perch=Perch.Bottom(area,pref.Size,pref.X,pref.Y,p.Y);
                if(perch!=null){
                    perch.Restore=skin.FreePose(original);
                    pref.X=perch.CenterX;pref.Y=perch.CenterY;
                    lastPerch=wall.ElapsedMilliseconds;
                }
            }
            pref.Placed=true;pref.Pose=perch==null?original:FreePose;
            pref.Save();Delay();Place(true);
            string destination=perch==null?original:"ledge";
            // Finish the lift before the pose graph takes over, so that
            // the existing stand -> on-edge drawings are always used.
            todo=new Queue<Step>(skin.Route(original,destination));
            if(now.Id=="lift"&&!paused){
                started=clock.ElapsedMilliseconds-Math.Max(0,C.frames-14)*1000/book.fps;
            }else{
                if(paused){todo.Clear();todo.Enqueue(new Step(destination));}
                Begin(todo.Dequeue());Draw(0);
                if(perch==null&&!paused&&skin.clips.ContainsKey("bounce")&&skin.clips["bounce"].from==now.Id)Play("bounce");
            }
        }
        void React(){
            var x=hit.X*160/ActualWidth;var y=hit.Y*160/ActualHeight;
            var pose=Rest;
            if(taps==1&&now.Id==touchedKey&&x>=49&&x<=118&&y>=32&&y<=111){
                string target;
                int cell=skin.Smile(touchedKey,touchedFrame,out target);
                if(cell>0){
                    automatic=false;taps=0;Delay();reactions.Last=target;
                    todo=new Queue<Step>(skin.Route(C.to,target,pose));
                    Begin(todo.Dequeue());
                    started-=(cell*1000L+book.fps-1)/book.fps;
                    Draw(cell);return;
                }
            }
            var id=skin.Contact(taps,x,y,pose);
            taps=0;
            if(id!=null)Play(id,pose);else Quick(Choice.Body,pose);
        }
        void Tick(){
            long ms=clock.ElapsedMilliseconds;
            if(!manualHidden&&wall.ElapsedMilliseconds-lastCheck>680){
                lastCheck=wall.ElapsedMilliseconds;
                bool cover=pref.HideForGames&&!dragging&&Desktop.Fullscreen(Forms.Screen.FromPoint(new PointI(pref.X,pref.Y)).Bounds);
                if(cover!=fullscreen){fullscreen=cover;if(cover)Hide();else{Show();Place(true);Delay();}}
            }
            SyncClock();
            if(manualHidden||fullscreen)return;
            CheckPerch();
            if(paused)return;
            if(!pressed&&taps>0&&ms>=clickAt)React();
            if(!pressed&&taps==0&&pref.Auto&&C.kind=="pose"&&ms>=ambientAt&&!IsMouseOver&&!menu.Visible){
                StartScene();
            }
            long n=Math.Max(0,clock.ElapsedMilliseconds-started)*book.fps*tempo/1000;
            if(dragging&&now.Id=="lift"&&n>=62)n=16+(n-16)%46;
            if(!dragging&&todo.Count>0&&n>=exposure.Count(C)){
                MoveWalk(C.frames-1);
                Begin(todo.Dequeue());n=0;
            }
            Draw(exposure.Cell((int)(n%exposure.Count(C))));
        }
        public void Recover(){
            if(now==null)return;
            string resetPose=perch!=null?FreePose:Rest;
            automatic=false;perch=null;
            manualHidden=fullscreen=pref.Pass=false;SyncClock();Desktop.PetStyle(window,false);ResetPosition();
            taps=0;
            if(costume==null){todo.Clear();Begin(new Step(resetPose));Draw(0);}
            else ResetWalk(oldFrame);
            Show();Place(true);pref.Save();
        }
        static void ClearItems(Forms.ToolStripItemCollection items){
            // The icon cache is shared across openings, the actual controls are not.
            while(items.Count>0){
                var item=items[items.Count-1];
                items.Remove(item);
                var branch=item as Forms.ToolStripMenuItem;
                if(branch!=null&&branch.HasDropDownItems)ClearItems(branch.DropDownItems);
                item.Image=null;item.Dispose();
            }
        }
        System.Drawing.Image IconFor(Clip clip){
            System.Drawing.Image icon;
            if(icons.TryGetValue(clip.file,out icon))return icon;
            var data=MenuCels.Get(clip.file);
            if(data==null)return null;
            using(var stream=new MemoryStream(Convert.FromBase64String(data)))
            using(var source=System.Drawing.Image.FromStream(stream)){
                var preview=new System.Drawing.Bitmap(48,48);
                using(var g=System.Drawing.Graphics.FromImage(preview)){
                    g.InterpolationMode=System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;
                    g.PixelOffsetMode=System.Drawing.Drawing2D.PixelOffsetMode.Half;
                    g.DrawImage(source,new System.Drawing.Rectangle(0,0,48,48));
                }
                icons[clip.file]=preview;
                return preview;
            }
        }
        static Forms.ToolStripMenuItem Item(string label,Action hit,bool check=false){
            var t=new Forms.ToolStripMenuItem(label){Checked=check};
            if(hit!=null)t.Click+=delegate{hit();};
            return t;
        }
        static Forms.ToolStripMenuItem Caption(string title){
            return new Forms.ToolStripMenuItem(title){Enabled=false};
        }
        Forms.ToolStripMenuItem Branch(string label,Clip sample=null,bool check=false){
            var row=Item(label,null,check);
            if(sample!=null)row.Image=IconFor(sample);
            row.DropDown.ImageScalingSize=new System.Drawing.Size(22,22);
            return row;
        }
        void RandomItem(Forms.ToolStripItemCollection items,string pose){
            var picks=skin.Choices(pose,Choice.Fresh);
            if(picks.Length==0)return;
            bool fresh=picks.Any(k=>skin.clips[k].fresh);
            items.Add(Item(fresh?"随机趣味动作":"随机动作",()=>Quick(Choice.Fresh,pose)));
        }
        Forms.ToolStripMenuItem ActionRow(string key,bool returnToPose=false){
            var clip=skin.clips[key];
            var item=Item(clip.label+(clip.fresh&&!returnToPose?"  ✦":""),()=>Play(key,(returnToPose||clip.Flies)?Rest:null),key==now.Id);
            item.Image=IconFor(clip);
            return item;
        }
        Forms.ToolStripMenuItem PoseRow(string pose){
            var clip=skin.clips[pose];
            var label=pose=="stand"?"站好":clip.label;
            var actions=skin.Actions(pose).ToArray();
            int fresh=actions.Count(id=>skin.clips[id].fresh);
            var row=Branch(label+(fresh>0?"   ✦ "+fresh:""),clip,Rest==pose);
            var choices=row.DropDownItems;
            choices.Add(Item(pose=="stand"?"保持站姿":"保持"+label,()=>Play(pose),Rest==pose));
            RandomItem(choices,pose);
            if(actions.Length==0)return row;
            choices.Add(new Forms.ToolStripSeparator());
            var groups=skin.Sections(pose);
            if(actions.Length<=11){
                foreach(var id in groups.SelectMany(g=>g.Ids).OrderByDescending(k=>skin.clips[k].fresh))
                    choices.Add(ActionRow(id));
            }else{
                foreach(var g in groups){
                    if(g.Ids.Length==1){choices.Add(ActionRow(g.Ids[0]));continue;}
                    var branch=Branch(g.Name+"  ·  "+g.Ids.Length,skin.clips[g.Ids[0]]);
                    foreach(string id in g.Ids)branch.DropDownItems.Add(ActionRow(id));
                    choices.Add(branch);
                }
            }
            return row;
        }
        void ChangeSkin(string key){
            if(pressed||dragging||costume!=null||pref.Look==key||!book.skins.ContainsKey(key))return;
            InterruptScene();
            FinishMood();
            string pose=Rest;
            if(perch!=null&&!book.skins[key].CanPerch)perch=null;
            taps=0;paused=false;
            if(manualHidden){manualHidden=false;if(!fullscreen)Show();}
            SyncClock();Delay();
            costume=book.Change(pref.Look,key,skin.End(now),pose);
            if(costume!=null){
                todo=new Queue<Step>(costume.Plan);
                if(C.kind=="pose"){Begin(todo.Dequeue());Draw(0);}
                return;
            }
            skin=book.skins[key];pref.Look=key;
            todo.Clear();reactions.Clear();idle.Clear();
            Begin(new Step(skin.HasPose(pose)?pose:skin.home));
            Draw(0);Place(true);pref.Save();
        }
        Forms.ToolStripMenuItem Settings(){
            var settings=Branch("桌宠设置");
            var options=settings.DropDownItems;
            var sizes=Branch("显示大小");
            foreach(int n in Desktop.Sizes){int size=n;
                sizes.DropDownItems.Add(Item(size+" px",delegate{
                    pref.Y+=(pref.Size-size)*52/160;pref.Size=size;
                    Desktop.Clamp(pref);CheckPerch(true);ResetWalk(oldFrame);if(C.Flies&&oldFrame>=0)Draw(oldFrame);Place(true);pref.Save();
                },pref.Size==size));
            }
            options.Add(sizes);
            options.Add(Item("换装音效",()=>{pref.Chimes=!pref.Chimes;pref.Save();if(pref.Chimes)PlayChime(2);},pref.Chimes));
            options.Add(Item("空闲时做小动作",()=>{
                pref.Auto=!pref.Auto;if(!pref.Auto)InterruptScene();Delay();pref.Save();
            },pref.Auto));
            if(skin.CanPerch)options.Add(Item("靠边松手坐下",()=>{
                pref.EdgeSeat=!pref.EdgeSeat;if(!pref.EdgeSeat)Unseat();pref.Save();
            },pref.EdgeSeat));
            var roam=Item("偶尔走动",()=>{pref.Roam=!pref.Roam;pref.Save();},pref.Roam);
            roam.Enabled=pref.Auto&&(skin.clips.ContainsKey("walk-right")||skin.clips.ContainsKey("profile-right"));
            if(skin.Directions().Length>0)options.Add(roam);
            options.Add(Item("始终置顶",()=>{Topmost=pref.Top=!pref.Top;if(glow!=null)glow.Topmost=Topmost;pref.Save();},pref.Top));
            options.Add(Item("鼠标穿透",()=>{
                pref.Pass=!pref.Pass;Desktop.PetStyle(window,pref.Pass);pref.Save();
            },pref.Pass));
            options.Add(Item("全屏时隐藏",()=>{pref.HideForGames=!pref.HideForGames;pref.Save();},pref.HideForGames));
            return settings;
        }
        public void BuildMenu(){
            menu=new Forms.ContextMenuStrip{ShowImageMargin=true,ImageScalingSize=new System.Drawing.Size(24,24)};
            menu.Opening+=(s,e)=>{
                if(now==null){e.Cancel=true;return;}
                InterruptScene();
                taps=0;Delay();
                var items=menu.Items;ClearItems(items);
                if(costume!=null){
                    items.Add(Caption("切换中  ·  "+book.skins[costume.Effect.target].label));
                    items.Add(new Forms.ToolStripSeparator());
                    items.Add(Item("回到主屏",Recover));
                    items.Add(Item("退出桌宠",Close));
                    e.Cancel=false;return;
                }
                var pose=Rest;
                var state=manualHidden?"藏起来了":paused?"已暂停":C.label;
                items.Add(Caption(skin.label+"  ·  "+state));
                RandomItem(items,pose);
                if(skin.Choices(pose,Choice.Food).Length>0)items.Add(Item("喂点心",()=>Quick(Choice.Food,pose)));
                if(skin.Choices(pose,Choice.Play).Length>0)items.Add(Item("玩一会",()=>Quick(Choice.Play,pose)));
                if(C.Flies){
                    items.Add(Item("结束巡游，回到起点",()=>{
                        if(now==null||!C.Flies||costume!=null)return;
                        string home=Rest;todo.Clear();taps=0;Begin(new Step(home));Draw(0);Delay();
                    }));
                }else if(skin.TourLabel()!=null){
                    var tour=ActionRow("ride",true);
                    tour.Text=skin.TourLabel();
                    items.Add(tour);
                }
                var walkTitle=skin.clips.ContainsKey("turn")?"走动与转身":"走动方向";
                var shortcuts=new[]{skin.Spotlight(pose),new Section{Name=walkTitle,Ids=skin.Directions()}};
                foreach(var section in shortcuts){
                    for(int first=0;first<section.Ids.Length;first+=14){
                        string suffix=section.Ids.Length>14?" "+(first/14+1):"";
                        var pack=Branch(section.Name+suffix,skin.clips[section.Ids[first]]);
                        foreach(string id in section.Ids.Skip(first).Take(14)){
                            var shortcut=ActionRow(id,true);
                            if(section.Name=="专属互动"&&skin.clips[id].from=="ledge")shortcut.Text+="  ·  卡片坐";
                            pack.DropDownItems.Add(shortcut);
                        }
                        items.Add(pack);
                    }
                }
                items.Add(new Forms.ToolStripSeparator());
                foreach(string key in skin.Poses())items.Add(PoseRow(key));
                items.Add(new Forms.ToolStripSeparator());
                var looks=Branch("角色与造型",skin.clips[skin.home]);
                if(book.skins.ContainsKey("clove"))looks.DropDownItems.Add(Caption("金克丝"));
                foreach(string id in book.Looks()){
                    string key=id;
                    var appearance=book.skins[key];
                    if(key=="clove")looks.DropDownItems.Add(new Forms.ToolStripSeparator());
                    var row=Item(appearance.label,()=>ChangeSkin(key),key==pref.Look);
                    row.Image=IconFor(appearance.clips[appearance.home]);
                    looks.DropDownItems.Add(row);
                }
                items.Add(looks);
                items.Add(Settings());
                items.Add(Item(paused?"继续播放":"暂停动作",()=>{
                    paused=!paused;SyncClock();if(!paused)Delay();
                }));
                items.Add(Item(manualHidden?"显示桌宠":"暂时隐藏",()=>{
                    manualHidden=!manualHidden;SyncClock();
                    if(manualHidden)Hide();else if(!fullscreen){Show();Place(true);Delay();}
                }));
                items.Add(Item("回到主屏",Recover));
                items.Add(new Forms.ToolStripSeparator());
                var help=Branch("怎么玩");
                var tips=new List<string>{"✦ 是趣味动作，每种姿势都可以试试","点头顶摸摸，点身体换动作",
                    skin.Choices(pose,Choice.Food).Length>0?"长按喂点心，拖动换位置":"拖动换位置"};
                if(skin.CanPerch)tips.Add("拖到窗口顶边或桌面底边松手坐下");
                if(skin.Seated)tips.Add("空闲时会换坐姿，连做两三个动作");
                string left=skin.SideReaction(true,pose),right=skin.SideReaction(false,pose);
                var target=skin.HandTargets?"手":"侧";
                if(left!=null&&right!=null)tips.Add("点左"+target+" · "+skin.clips[left].label+"　点右"+target+" · "+skin.clips[right].label);
                if(skin.Actions(pose).Any(k=>skin.clips[k].smileLink!=null))tips.Add("托腮时点脸颊，会眯眼微笑");
                tips.Add("双击送心，连点三下鼓脸");
                string next=book.NextLook(pref.Look);
                if(next!=null)tips.Add("按住 Shift 单击，切换到"+book.skins[next].label);
                tips.Add("右键打开菜单，点托盘图标找回桌宠");
                foreach(string text in tips)help.DropDownItems.Add(Caption(text));
                items.Add(help);
                items.Add(Item("退出桌宠",Close));
                e.Cancel=false;
            };
            menu.Closed+=delegate{Delay();};
            Program.Tray(menu);
        }
    }
}
