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
[assembly:AssemblyVersion("27.1.2.0")]
namespace PixelJinx {
    static class Program {
        public static readonly bool Testing=Environment.GetCommandLineArgs().Skip(1).Contains("--check");
        static Forms.NotifyIcon tray;
        [STAThread] static int Main(){
            try {
                var app=new Application{ShutdownMode=ShutdownMode.OnMainWindowClose};
                var win=new Daily();
                tray=new Forms.NotifyIcon{Icon=System.Drawing.Icon.ExtractAssociatedIcon(Assembly.GetExecutingAssembly().Location),Text="金克丝与 Clove · 单击找回，右键选动作",Visible=true};
                tray.MouseClick+=(sender,e)=>{
                    if(e.Button==Forms.MouseButtons.Left)win.Recover();
                    if(e.Button==Forms.MouseButtons.Right)win.ShowControls();
                };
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
        readonly QuietTime quiet=new QuietTime();
        long nextProbe;
        readonly Timing exposure=new Timing();
        ReleasePath release;
        int releaseX,releaseY;
        bool automatic;
        Perch perch;
        long lastPerch;
        int shelf;
        readonly WImage art=new WImage();
        readonly int[] buffer=new int[160*160];
        readonly WriteableBitmap frame=new WriteableBitmap(160,160,96,96,PixelFormats.Pbgra32,null);
        GlowWindow glow;
        bool mirrored;
        Skin skin; Step now;
        Costume costume;
        Queue<Step> todo=new Queue<Step>();
        Clip C {get{return now.Id==Step.Exchange?costume.Effect:skin.clips[now.Id];}}
        string Rest {get{return visit!=null?visit.Pose:drop!=null?drop.Restore:
            costume!=null?skin.home:todo.Count>0?todo.Last().Id:skin.End(now);}}
        string sheetKey;
        BitmapSource sheet;
        IntPtr window;
        long started,ambientAt,poseAt,nextLookAt=180000,lastCheck=-700,clickAt,downAt;
        string restingPose;
        int touchedFrame;
        string touchedKey;
        int oldFrame=-1,ox,oy,taps,dragX,dragY;
        string dragPose;
        bool detached,dragFacing;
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
            PrepareVisits();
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
                timer.Stop();if(library!=null)library.View.Close();pref.Save();
            };
            IsVisibleChanged+=delegate{
                if(!IsVisible&&glow!=null&&glow.IsVisible)glow.Hide();
            };
            MouseLeftButtonDown+=Down;MouseMove+=Move;MouseLeftButtonUp+=Up;
            MouseRightButtonUp+=(sender,e)=>{e.Handled=true;ShowControls();};
            LostMouseCapture+=delegate{
                bool moved=dragging;pressed=dragging=false;
                if(moved)FinishDrag();
            };
        }
        IntPtr Hook(IntPtr h,int msg,IntPtr w,IntPtr l,ref bool done){
            if(msg==0x21){done=true;return new IntPtr(3);}
            if(msg==0x7e||msg==0x2e0||msg==0x1a)Dispatcher.BeginInvoke(new Action(delegate{
                if(msg==0x7e)StopEffects();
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
            if(now!=null&&C.Flies&&!dragging&&!detached){
                int left,top;
                C.Locate(oldFrame,x-walkArea.Left,y-walkArea.Top,
                         walkArea.Width-pref.Size,walkArea.Height-pref.Size,out left,out top);
                x=walkArea.Left+left;y=walkArea.Top+top;
            }
            int glowX=x,glowY=y;
            if(now!=null&&C.light!=null&&!dragging&&!detached){
                var pt=ShowPoint(oldFrame,x,y);
                var sky=ShowPoint(Math.Min(oldFrame,C.frames-27),x,y);
                x=pt.X;y=pt.Y;glowX=sky.X;glowY=sky.Y;
            }
            if(release!=null&&release.Move&&!dragging&&!detached){
                long age=clock.ElapsedMilliseconds-started;
                x=glowX=release.Position(releaseX,pref.X-pref.Size/2,age);
                y=glowY=release.Position(releaseY,pref.Y-pref.Size*108/160,age);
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
            if(visit!=null||drop!=null||dragging||detached||C.Flies||(release!=null&&release.Move))return;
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
            if((perch!=null&&!perch.Floor)||dragging)return 0;
            if(C.Flies||C.path!=null){
                if(C.from!="ledge"||C.to!="ledge")return 0;
                return Math.Max(0,53-5*Math.Min(i,C.frames-1-i));
            }
            return ReleasePath.Shelf(C,now.Back,i);
        }
        void Draw(int i,bool glance=false){
            string file=glance?QuietTime.Sheet(pref.Look,now.Id):C.file;
            int columns=glance?8:C.cols;
            bool flip=detached?C.Mirror(i,dragFacing?1:0,1):
                C.Mirror(i,pref.X-pref.Size/2-walkArea.Left,walkArea.Width-pref.Size);
            int platform=ShelfWidth(i);
            if(i!=oldFrame||sheetKey!=file||mirrored!=flip||platform!=shelf){
                if(sheetKey!=file){
                    using(var stream=Open(file)){
                        var p=new PngBitmapDecoder(stream,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad).Frames[0];
                        var source=new FormatConvertedBitmap(p,PixelFormats.Pbgra32,null,0);
                        source.Freeze();sheet=source;sheetKey=file;
                    }
                }
                int k=now.Back&&!glance?C.frames-1-i:i;
                sheet.CopyPixels(new Int32Rect(k%columns*160,k/columns*160,160,160),buffer,640,0);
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
            DriftBubbles(i);
        }
        void SyncClock(){
            bool frozen=manualHidden||fullscreen||paused;
            if(frozen)clock.Stop();else if(!clock.IsRunning)clock.Start();
            int interval=frozen?175:10;
            if(timer.Interval.TotalMilliseconds!=interval)timer.Interval=TimeSpan.FromMilliseconds(interval);
        }
        void Delay(){ambientAt=clock.ElapsedMilliseconds+idle.Interval(pref.Pace,false);}
        void DelayPose(){poseAt=clock.ElapsedMilliseconds+idle.Interval(pref.Pace,true);}
        void Reschedule(){
            if(!pref.Auto){StopLook(true);StopVisit(true);InterruptScene();}
            Delay();DelayPose();pref.Save();
        }
        void Begin(Step s){
            quiet.ResetLook();
            release=null;detached=false;
            ClearBubbles();
            if(now!=null&&now.Id==Step.Exchange){
                pref.Look=costume.Effect.target;
                skin=book.skins[pref.Look];pref.Pose=skin.home;
                reactions.Clear();idle.Clear();
                if(library!=null)library.Reload();
            }
            now=s;oldFrame=-1;started=clock.ElapsedMilliseconds;
            exposure.Start(C,random);
            if(C.kind=="pose"){
                automatic=false;
                // An HWND only lives for this session. Do not reopen in a
                // floating ledge pose if its supporting window has gone.
                if(poseAt==0||restingPose!=s.Id||costume!=null)DelayPose();
                restingPose=s.Id;
                pref.Pose=perch!=null&&s.Id=="ledge"?FreePose:s.Id;
                Delay();
                if(costume!=null){
                    costume=null;nextLookAt=clock.ElapsedMilliseconds+180000;pref.Save();
                    if(library!=null)library.RefreshSettings();
                }
            }
            ResetWalk(-1);
        }
        void StopLook(bool settle=false){
            bool looking=quiet.Looking;
            quiet.ResetLook();
            if(!looking||sheetKey==C.file)return;
            if(settle&&StartRelease())return;
            started=clock.ElapsedMilliseconds;Draw(0);
        }
        bool QuietTick(long ms,PointI? cursor=null){
            if(!Available||!pref.Auto||library!=null||taps!=0||C.kind!="pose"||todo.Count!=0){
                StopLook();return false;
            }
            if(pref.Muted.Contains("mood"))StopLook();
            else if((!Program.Testing||cursor.HasValue)&&(quiet.Looking||ms>=nextProbe)){
                // Poll sparingly, and never hook, capture or move the pointer.
                int dx=0,dy=0;
                if(!quiet.Looking){
                    nextProbe=ms+35;
                    var p=cursor??Forms.Cursor.Position;
                    dx=p.X-pref.X;dy=p.Y-oy-pref.Size/2;
                }
                bool wasLooking=quiet.Looking;
                int glance=quiet.Observe(ms,dx,dy,pref.Size);
                if(!wasLooking&&quiet.Looking&&StartRelease())return true;
                if(glance>=0){Draw(glance,true);return true;}
                if(wasLooking){started=clock.ElapsedMilliseconds;Draw(0);return true;}
            }
            if(ms<quiet.NapAt)return false;
            string id=QuietTime.Nap(skin,now.Id,pref);
            if(id==null)return false;
            quiet.Slept(ms,random);DelayPose();
            QueueScene(skin.Route(now.Id,id,now.Id));
            return true;
        }
        void StartScene(long ms){
            if(pref.AutoPose&&ms>=poseAt){
                string target=idle.NextPose(skin,now.Id,perch!=null&&!perch.Floor);
                if(target!=null){
                    perch=null;
                    poseAt=0;
                    QueueScene(skin.Route(now.Id,target));
                    return;
                }
                DelayPose();
            }
            if(ms<ambientAt)return;
            Delay();
            if(pref.AutoLook&&perch==null&&library==null&&ms>=nextLookAt&&random.Next(12)==0){
                string[] others=book.Looks().Where(k=>k!=pref.Look).ToArray();
                if(others.Length>0){ChangeSkin(others[random.Next(others.Length)]);return;}
            }
            var id=idle.Activity(skin,now.Id,pref,perch!=null);
            if(id!=null)QueueScene(skin.Route(now.Id,id,now.Id));
        }
        void QueueScene(List<Step> steps){
            automatic=true;
            todo=new Queue<Step>(steps);
            StartPlanned();
        }
        // The caller can change the queue without restarting a release.
        // No queue means an idle pose is settling for a glance or visitor.
        bool StartRelease(){
            if(release!=null)return true;
            if(oldFrame<0)return false;
            int x=pref.X,y=pref.Y;
            if(!detached&&C.path!=null&&!C.Flies){
                x=(int)Math.Round(walkStartX);y=(int)Math.Round(walkStartY);
            }
            int distance=detached?0:Math.Max(Math.Abs(x-pref.Size/2-ox),Math.Abs(y-pref.Size*108/160-oy));
            var path=sheetKey!=C.file&&C.kind=="pose"?new ReleasePath(oldFrame):
                new ReleasePath(C,now.Id,oldFrame,book.fps,distance);
            if(path.Duration==0)return false;
            release=path;releaseX=ox;releaseY=oy;
            if(path.Move&&!detached){pref.X=x;pref.Y=y;Desktop.Clamp(pref,walkArea);}
            started=clock.ElapsedMilliseconds;
            return true;
        }
        bool AdvanceRelease(long ms){
            long elapsed=Math.Max(0,ms-started);
            if(elapsed<release.Duration){Draw(release.Cell(elapsed),release.Glance);return true;}
            MoveWalk(release.Last);
            if(todo.Count>0){Begin(todo.Dequeue());Draw(0);return true;}
            release=null;started=ms;Draw(0);
            quiet.ResumeLook(ms);
            return false;
        }
        void StartPlanned(){
            if(C.kind=="pose"&&todo.Count==1&&todo.Peek().Id==now.Id){
                if(release!=null&&!release.Glance){
                    release=null;
                    started=clock.ElapsedMilliseconds-(Math.Max(0,oldFrame)*1000L+book.fps-1)/book.fps;
                }
                todo.Clear();Delay();DelayPose();automatic=false;return;
            }
            if(C.kind=="transition"||StartRelease())return;
            Begin(todo.Dequeue());Draw(0);
        }
        void Redirect(string target){
            if(C.kind!="transition"||now.Id==Step.Exchange)return;
            int n=Math.Max(0,oldFrame);
            if(ReleasePath.Turn(C,now.Back,n,target)){
                now=new Step(now.Id,!now.Back);
                oldFrame=C.frames-1-n;
            }
            // Backward and forward indices refer to the exact same artwork.
            started=clock.ElapsedMilliseconds-(Math.Max(0,oldFrame)*1000L+book.fps-1)/book.fps;
        }
        void ReturnTo(string pose){
            automatic=false;
            Redirect(pose);
            todo=new Queue<Step>(skin.Route(skin.End(now),pose));
            StartPlanned();
        }
        void InterruptScene(){
            if(automatic)ReturnTo(Rest);
        }
        void Play(string id,string returnTo=null){
            if(costume!=null||String.IsNullOrEmpty(id)||!skin.clips.ContainsKey(id))return;
            quiet.Touch(clock.ElapsedMilliseconds);
            StopEffects(true);
            automatic=false;
            var pick=skin.clips[id];
            bool leaves=pick.X(id)!=0||pick.Y()!=0;
            string goal=pick.kind=="pose"?id:(returnTo??pick.to);
            if(perch!=null&&(goal!="ledge"||leaves)){
                if(returnTo=="ledge")returnTo=FreePose;
                perch=null;
            }
            if(manualHidden){manualHidden=false;if(!fullscreen){Show();Place(true);}}
            paused=false;SyncClock();Delay();poseAt=0;taps=0;
            if(skin.clips[id].kind=="action")reactions.Last=id;
            Redirect(pick.from);
            todo=new Queue<Step>(skin.Route(skin.End(now),id,returnTo));
            StartPlanned();
        }
        void Quick(Choice mode,string pose){
            if(costume!=null)return;
            var id=reactions.Pick(skin,pose,mode);
            if(id!=null)Play(id,pose);
        }
        void Down(object sender,MouseButtonEventArgs e){
            if(pref.Pass||costume!=null)return;
            quiet.Touch(clock.ElapsedMilliseconds);
            StopEffects(true);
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
            DragTo(dragX+dx,dragY+dy);
        }
        void DragTo(int x,int y){
            pref.X=x;pref.Y=y;
            if(dragging){Place();return;}
            // Move the window immediately. The previous trajectory must
            // stay detached through its final cel, even on a quick release.
            dragPose=perch!=null?FreePose:skin.FreePose(Rest);
            dragging=detached=true;dragFacing=mirrored;taps=0;
            automatic=false;perch=null;todo.Clear();Place();
            if(paused)return;
            string goal=dragPose=="stand"&&skin.clips.ContainsKey("lift")?"lift":dragPose;
            Redirect(skin.clips[goal].from);
            todo=new Queue<Step>(skin.Route(skin.End(now),goal));
            StartPlanned();
        }
        void Up(object sender,MouseButtonEventArgs e){
            if(!pressed)return;bool moved=dragging;pressed=dragging=false;ReleaseMouseCapture();
            quiet.Touch(clock.ElapsedMilliseconds);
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
            StopEffects(true);
            string home=FreePose;
            perch=null;automatic=false;pref.Pose=home;Delay();
            if(costume!=null)return;
            if(paused){todo.Clear();Begin(new Step(home));Draw(0);}
            else ReturnTo(home);
        }
        void CheckPerch(bool force=false){
            if(perch==null||dragging||pressed||costume!=null||C.Flies||C.path!=null)return;
            long t=wall.ElapsedMilliseconds;
            if(!force&&(t-lastPerch<(visit!=null&&visit.Still?80:300)||perch.Floor))return;
            lastPerch=t;
            var area=Desktop.Work(pref.X,pref.Y);
            Perch found;
            if(perch.Floor){
                found=Perch.Bottom(area,pref.Size,pref.X,pref.Y,area.Bottom);
            }else{
                var surfaces=Desktop.Surfaces(window);
                found=Perch.Find(surfaces,area,pref.Size,pref.X,pref.Y,0,perch);
                // A covered but still present window only releases the perch.
                if(found==null&&Available&&skin.clips.ContainsKey("parachute")&&
                   !surfaces.Any(s=>s.Handle==perch.Host)){BeginFall();return;}
            }
            if(found==null){Unseat();return;}
            perch.MinLeft=found.MinLeft;perch.MaxLeft=found.MaxLeft;
            if(pref.X==found.CenterX&&pref.Y==found.CenterY)return;
            if(!quiet.Looking)quiet.ResetLook();
            pref.X=found.CenterX;pref.Y=found.CenterY;
            ResetWalk(oldFrame);Place(true);
        }
        void FinishDrag(){
            var p=Forms.Cursor.Position;
            var area=Desktop.Work(p.X,p.Y);
            pref.X=dragX+p.X-start.X;pref.Y=dragY+p.Y-start.Y;
            Desktop.Clamp(pref,area);
            Perch support=null;
            if(pref.EdgeSeat&&skin.CanPerch){
                support=Perch.Find(Desktop.Surfaces(window),area,pref.Size,pref.X,pref.Y,p.Y);
                if(support==null)support=Perch.Bottom(area,pref.Size,pref.X,pref.Y,p.Y);
            }
            LandAt(support);
        }
        void LandAt(Perch support){
            string original=dragPose;dragPose=null;
            perch=support;
            if(perch!=null){
                perch.Restore=original;
                pref.X=perch.CenterX;pref.Y=perch.CenterY;
                lastPerch=wall.ElapsedMilliseconds;
            }
            pref.Placed=true;pref.Pose=perch==null?original:FreePose;
            pref.Save();Delay();poseAt=0;Place(true);
            ResetWalk(oldFrame);
            SetDown(original,perch==null?original:"ledge");
        }
        void SetDown(string original,string destination){
            if(!paused&&perch==null&&original==destination&&skin.clips.ContainsKey("bounce")&&skin.clips["bounce"].from==original){
                Play("bounce");return;
            }
            // A pending lift belongs only to this drag. Replace it with the
            // landing route from the current clip, not the intended lift.
            Redirect(destination);
            todo=new Queue<Step>(skin.Route(skin.End(now),destination));
            StartPlanned();
            if(C.kind=="pose"&&release==null)detached=false;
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
                screenBusy=!Program.Testing&&Desktop.Fullscreen(Forms.Screen.FromPoint(new PointI(pref.X,pref.Y)).Bounds);
                if(screenBusy)StopEffects();
                bool cover=pref.HideForGames&&!dragging&&screenBusy;
                if(cover!=fullscreen){fullscreen=cover;if(cover)Hide();else{Show();Place(true);Delay();}}
            }
            SyncClock();
            if(manualHidden||fullscreen)return;
            CheckPerch();
            if(paused)return;
            if(drop!=null){FallTick(ms);return;}
            if(!pressed&&taps>0&&ms>=clickAt)React();
            if(release!=null&&AdvanceRelease(ms))return;
            if(!quiet.Looking&&VisitorTick(ms))return;
            if(QuietTick(ms))return;
            if(!pressed&&!dragging&&taps==0&&pref.Auto&&C.kind=="pose"&&todo.Count==0&&
                (ms>=ambientAt||(pref.AutoPose&&ms>=poseAt))){
                StartScene(ms);
            }
            if(release!=null)return;
            long elapsed=Math.Max(0,clock.ElapsedMilliseconds-started);
            long n=elapsed*book.fps/1000;
            if(dragging&&now.Id=="lift"&&n>=62)n=16+(n-16)%46;
            if((!dragging||now.Id!="lift")&&todo.Count>0&&n>=exposure.Count(C)){
                MoveWalk(C.frames-1);
                Begin(todo.Dequeue());n=0;
            }
            Draw(exposure.Cell((int)(n%exposure.Count(C))));
        }
        public void Recover(){
            if(now==null)return;
            quiet.Touch(clock.ElapsedMilliseconds);
            StopEffects();
            string resetPose=perch!=null?FreePose:Rest;
            automatic=false;perch=null;
            manualHidden=fullscreen=pref.Pass=false;SyncClock();Desktop.PetStyle(window,false);ResetPosition();
            taps=0;
            if(costume==null){todo.Clear();Begin(new Step(resetPose));Draw(0);}
            else ResetWalk(oldFrame);
            Show();Place(true);pref.Save();
            if(library!=null)library.RefreshSettings();
        }
        void ChangeSkin(string key){
            if(pressed||dragging||costume!=null||pref.Look==key||!book.skins.ContainsKey(key))return;
            StopEffects(true);
            automatic=false;
            string pose=Rest;
            if(perch!=null&&!book.skins[key].CanPerch)perch=null;
            taps=0;paused=false;
            if(manualHidden){manualHidden=false;if(!fullscreen)Show();}
            SyncClock();Delay();
            Redirect(skin.home);
            costume=book.Change(pref.Look,key,skin.End(now),pose);
            if(costume!=null){
                todo=new Queue<Step>(costume.Plan);
                StartPlanned();
                return;
            }
            skin=book.skins[key];pref.Look=key;
            todo.Clear();reactions.Clear();idle.Clear();
            Begin(new Step(skin.HasPose(pose)?pose:skin.home));
            Draw(0);Place(true);pref.Save();if(library!=null)library.Reload();
        }
        void SwitchPause(){
            StopEffects();
            paused=!paused;SyncClock();if(!paused)Delay();
            if(library!=null)library.RefreshSettings();
        }
        void SwitchHidden(){
            StopEffects();
            manualHidden=!manualHidden;
            if(manualHidden)Hide();else if(!fullscreen){Show();Place(true);Delay();}
            SyncClock();
        }
        void ResizePet(int size){
            StopEffects();
            pref.Y+=(pref.Size-size)*52/160;pref.Size=size;
            Desktop.Clamp(pref);CheckPerch(true);ResetWalk(oldFrame);
            if(C.Flies&&oldFrame>=0)Draw(oldFrame);
            Place(true);pref.Save();
        }
        public void ShowControls(){
            if(now==null)return;
            quiet.Touch(clock.ElapsedMilliseconds);
            StopEffects(true);
            taps=0;
            if(library!=null&&library.View.IsVisible&&library.View.WindowState!=WindowState.Minimized){
                library.View.Close();return;
            }
            OpenLibrary(0);
        }
    }
}
