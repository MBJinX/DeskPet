using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Interop;
using System.Windows.Threading;
using System.Linq;
using Forms=System.Windows.Forms;
using CursorPoint=System.Drawing.Point;

namespace PixelJinx {
    sealed class PetWindow : Window {
        public readonly Options Pref;
        public Wardrobe Look {get;private set;}
        public string Current {get;private set;}
        public bool Paused,UserHidden;
        public Action RequestPanel,Changed;
        public readonly Stopwatch Clock=Stopwatch.StartNew();
        readonly DispatcherTimer timer=new DispatcherTimer(DispatcherPriority.Background);
        readonly Random rand=new Random();
        readonly Image art=new Image();
        readonly Canvas stage=new Canvas();
        readonly ScaleTransform direction=new ScaleTransform();
        readonly List<Image> hearts=new List<Image>();
        IntPtr handle;
        long lastCheck=-10000,nextFrame,started,lastInteraction,nextAmbient,nextBlink,lastHover=-6000,lastPet=-2000;
        long strokesAt,heartTime=-1000;
        int fromX,fromY,toX,toY,lastX=int.MinValue,lastY=int.MinValue;
        int ways,prevX,strokeDirection;
        CursorPoint pressed;
        int dragX,dragY;
        bool captured,dragged,second,asleep,autoHidden;
        bool Walking {get{return Current=="walk-left" || Current=="walk-right";}}
        bool Standing {get{return Pref.Standing && Look.Clips.ContainsKey("stand");}}
        bool Resting {get{return Current=="idle" || Current=="stand";}}
        string afterTransition;
        int walkSteps,clicks;
        long lastClick;
        public string Status {get{return UserHidden?"已隐藏":Paused?"已暂停":Pref.Pass?"鼠标穿透":asleep?"打盹中":"陪伴中";}}
        public PetWindow(Options prefs) {
            Pref=prefs;
            if(!prefs.Placed) Desktop.Reset(prefs); else Desktop.Clamp(prefs);
            if(Pref.Look!="classic" || !Assets.Skins().Contains(Pref.Look)) Pref.Look="classic";
            try { Look=new Wardrobe(Pref.Look); }
            catch(Exception) { Look=new Wardrobe("classic");Pref.Look="classic"; }
            WindowStyle=WindowStyle.None;
            ResizeMode=ResizeMode.NoResize;
            AllowsTransparency=true;
            Background=null;
            ShowInTaskbar=false;
            ShowActivated=false;
            Focusable=false;
            Topmost=Pref.Top;
            Title="金克丝 · 桌面小人";
            Idle();
            Width=Height=Pref.Size;
            Left=Pref.X-Pref.Size/2;Top=Pref.Y-Pref.Size*.675;
            UseLayoutRounding=true;
            art.RenderTransform=direction;
            art.RenderTransformOrigin=new Point(.5,.5);
            RenderOptions.SetBitmapScalingMode(art,BitmapScalingMode.NearestNeighbor);
            stage.Children.Add(art);
            Content=stage;
            for(int i=0;i<9;i++){
                var tile=new Image{Source=HeartIcon(i%3),IsHitTestVisible=false,Visibility=Visibility.Collapsed};
                RenderOptions.SetBitmapScalingMode(tile,BitmapScalingMode.NearestNeighbor);
                hearts.Add(tile);stage.Children.Add(tile);
            }
            SourceInitialized+=delegate{
                handle=new WindowInteropHelper(this).Handle;
                Desktop.PetStyle(handle,Pref.Pass);
                HwndSource.FromHwnd(handle).AddHook(Messages);
            };
            Loaded+=delegate{
                lastInteraction=Clock.ElapsedMilliseconds;
                Idle();
                RenderAt(lastInteraction);
                if(!Program.Testing)timer.Start();
            };
            Closed+=delegate{timer.Stop();};
            MouseRightButtonUp+=delegate{if(RequestPanel!=null) RequestPanel();};
            MouseLeftButtonDown+=Down;
            MouseLeftButtonUp+=Up;
            MouseMove+=MovePet;
            MouseEnter+=delegate{
                long now=Clock.ElapsedMilliseconds;
                if(dragged || captured || Paused || now<1200) return;
                if(asleep) Idle();
                lastInteraction=now;
                if(Resting && now-lastHover>9500) {
                    lastHover=now;
                    Play(Standing?"hello":Key("wink","monkey"));
                }
            };
            LostMouseCapture+=delegate{captured=false;dragged=false;};
            timer.Interval=TimeSpan.FromMilliseconds(15);
            timer.Tick+=delegate{ Tick(); };
        }

        IntPtr Messages(IntPtr w,int msg,IntPtr a,IntPtr b,ref bool done) {
            if(msg==0x21) { done=true;return new IntPtr(3); } // MA_NOACTIVATE
            if(msg==0x7e || msg==0x2e0 || msg==0x1a) Dispatcher.BeginInvoke(new Action(delegate {
                if (!dragged) Desktop.Clamp(Pref);
                lastX=int.MinValue;
                Refresh();
            }));
            return IntPtr.Zero;
        }
        public string Key(string first,string second) {
            return Look.Clips.ContainsKey(first)?first:Look.Clips.ContainsKey(second)?second:"idle";
        }
        static BitmapSource HeartIcon(int variant) {
            string[] rows={".xx..xx.","xxxxxxxx","xxxxxxxx",".xxxxxx.","..xxxx..","...xx..."};
            int[] buf=new int[48];
            int c=unchecked((int)new uint[]{0xffff4083,0xffffb535,0xff16cafa}[variant]);
            for(int y=0;y<6;y++)for(int x=0;x<8;x++)if(rows[y][x]=='x')buf[y*8+x]=c;
            buf[9]=-1;
            var tile=BitmapSource.Create(8,6,96,96,PixelFormats.Pbgra32,null,buf,32);
            tile.Freeze();return tile;
        }
        void Notify(){if(Changed!=null) Changed();}
        void Down(object sender,MouseButtonEventArgs e) {
            if(Pref.Pass)return;
            if(Walking || Current=="ride" || Look.Clips[Current].Trip!=null) {
                Pref.X=screenX;Pref.Y=screenY;Desktop.Clamp(Pref);Idle();
            }
            pressed=Forms.Cursor.Position;dragX=Pref.X;dragY=Pref.Y;
            second=e.ClickCount%2==0;
            dragged=false;
            lastInteraction=Clock.ElapsedMilliseconds;
            captured=CaptureMouse();
        }
        void MovePet(object sender,MouseEventArgs e) {
            CursorPoint p=Forms.Cursor.Position;
            long now=Clock.ElapsedMilliseconds;
            if(captured) {
                int dx=p.X-pressed.X,dy=p.Y-pressed.Y;
                if(!dragged && Math.Abs(dx)+Math.Abs(dy)<5)return;
                if(!dragged){ Idle();dragged=true;if(Standing)Current="lift"; }
                Pref.X=dragX+dx;Pref.Y=dragY+dy;
                lastInteraction=now;
                RenderAt(now);return;
            }
            if(Paused || now-strokesAt<18 || p.Y>Pref.Y-Pref.Size/5)return;
            if(now-strokesAt>550) {ways=strokeDirection=0;prevX=p.X;}
            int delta=p.X-prevX;
            if(Math.Abs(delta)>6 && Math.Sign(delta)!=strokeDirection) {
                ways++;
                strokeDirection=Math.Sign(delta);
            }
            if(Math.Abs(delta)>6)prevX=p.X;
            strokesAt=now;
            if(ways>=4 && now-lastPet>1800) {
                lastPet=now;ways=0;
                Play(Standing?"joy":Key("laugh","monkey"));
                heartTime=now;
            }
        }
        void Up(object sender,MouseButtonEventArgs e) {
            if(!captured)return;
            bool moved=dragged;
            captured=dragged=false;
            ReleaseMouseCapture();
            lastInteraction=Clock.ElapsedMilliseconds;
            if(moved) {
                Desktop.Clamp(Pref);Pref.Placed=true;Pref.Save();
                Idle();
                if(!Paused)Play(Standing?"joy":Key("kick","bounce")); else Refresh();
            } else if(!Paused) {
                clicks=lastInteraction-lastClick<850?clicks+1:1;
                lastClick=lastInteraction;
                if(asleep) {Idle();Refresh();}
                else if(clicks>=4 && Standing){clicks=0;heartTime=-1000;Play("pout");}
                else if(second) Play(Key("fire","laugh"));
                else {
                    Play(Standing?"joy":Key("kick","bounce"));
                    heartTime=Clock.ElapsedMilliseconds;
                }
            }
        }
        public void SetLook(string key) {
            if(key!=Look.Key || Look.Custom) Look=new Wardrobe(key);
            Pref.Look=key;
            Pref.Save();Idle();ShowPet();Refresh();Notify();
        }
        public void Idle() {
            bool sleeping=asleep;
            Current=Standing?"stand":"idle";asleep=false;afterTransition=null;
            started=Clock.ElapsedMilliseconds;
            nextBlink=started+rand.Next(1600,4600);
            nextAmbient=started+rand.Next(16000,32000);
            if(sleeping)Notify();
        }
        public void Pose(bool stand) {
            bool old=Standing;
            Pref.Standing=stand;Pref.Save();
            Paused=false;
            if(old!=stand && Look.Clips.ContainsKey("stand"))Begin(stand?"stand-up":"sit-down");
            else { Idle(); Refresh(); Notify(); }
        }
        public void Play(string id) {
            if(id=="stand" || id=="idle"){Pose(id=="stand");return;}
            if(!Look.Clips.ContainsKey(id))return;
            if(id=="sit-down" || id=="stand-up"){Pose(id=="stand-up");return;}
            if(Standing && Look.Clips[id].File!="stand.png" && Current!="sit-down") {
                afterTransition=id;Begin("sit-down");return;
            }
            if(!Standing && Look.Clips[id].File=="stand.png"){
                Pref.Standing=true;Pref.Save();afterTransition=id;Begin("stand-up");return;
            }
            afterTransition=null;Begin(id);
        }
        void Begin(string id) {
            if(id==null || !Look.Clips.ContainsKey(id))return;
            if(!Look.Custom && id=="doze" && asleep){Idle();return;}
            Paused=false;
            long now=Clock.ElapsedMilliseconds;
            lastInteraction=started=now;
            Current=id;asleep=id=="doze";
            var area=Desktop.Work(Pref.X,Pref.Y);
            fromX=toX=Pref.X;fromY=toY=Pref.Y;
            if(Walking){
                int direction=id=="walk-left"?-1:1;
                int stride=Math.Max(1,Pref.Size*24/160);
                int room=direction<0?Pref.X-area.Left-Pref.Size/2:area.Right-Pref.Size/2-Pref.X;
                if(room<stride){direction=-direction;Current=direction==1?"walk-right":"walk-left";}
                room=direction<0?Pref.X-area.Left-Pref.Size/2:area.Right-Pref.Size/2-Pref.X;
                walkSteps=Desktop.Clip(room/stride,1,4);
                toX=fromX+direction*walkSteps*stride;
            }
            if(Look.Clips[id].Trip!=null) {
                int step=Math.Min(Pref.Size,area.Height/3);
                int inset=Math.Min(Pref.Size,area.Width/3);
                int x=Desktop.Clip(Pref.X+(Pref.X<area.Left+area.Width/2?1:-1)*step,area.Left+inset,area.Right-inset);
                int bottom=area.Bottom-(int)Math.Ceiling(Pref.Size*.325);
                if(id=="parachute") {
                    fromX=x;fromY=Math.Min(Pref.Y-step,area.Top-Pref.Size/3);
                } else if(id=="jump-up"){
                    toX=x;toY=Math.Max(area.Top+Pref.Size,Pref.Y-step);
                    if(toY>=Pref.Y-12){toY=Pref.Y;fromY=Math.Min(bottom,Pref.Y+step);}
                } else {
                    toX=x;toY=Math.Min(bottom,Pref.Y+step);
                    if(toY<=Pref.Y+12){toY=Pref.Y;fromY=Math.Max(area.Top+Pref.Size,Pref.Y-step);}
                }
            }
            Refresh();Notify();
        }
        public void Pause(bool value) {
            Paused=value;heartTime=-1000;
            Idle();Refresh();Notify();
        }
        public void SetPass(bool pass) {
            Pref.Pass=pass;
            Desktop.PetStyle(handle,pass);Pref.Save();Notify();
        }
        public void Home() {
            Desktop.Reset(Pref);Pref.Save();Idle();ShowPet();Refresh();
        }
        public void HidePet() {UserHidden=true;Hide();Notify();}
        public void ShowPet() {
            UserHidden=false;autoHidden=false;
            lastInteraction=Clock.ElapsedMilliseconds;
            if(!IsVisible)Show();
            lastX=int.MinValue;Refresh();Notify();
        }
        public void ResizePet(int size) {
            var area=Desktop.Work(Pref.X,Pref.Y);
            bool bottom=area.Bottom-Pref.Y-Pref.Size*.325 < 3;
            Pref.Size=size;
            if(bottom) Pref.Y=area.Bottom-(int)Math.Ceiling(size*.325);
            Desktop.Clamp(Pref);Pref.Save();Idle();Refresh();Notify();
        }
        void Tick() {
            long now=Clock.ElapsedMilliseconds;
            if(now-lastCheck>=800 && !UserHidden) {
                lastCheck=now;
                var monitor=Forms.Screen.FromPoint(new CursorPoint(Pref.X,Pref.Y));
                bool hide=Pref.HideForGames && !dragged && Desktop.Fullscreen(monitor.Bounds);
                if(hide!=autoHidden){
                    autoHidden=hide;
                    if(hide) Hide();else {Idle();Show();lastX=int.MinValue;}
                }
            }
            if(timer.Interval.TotalMilliseconds!=(UserHidden || autoHidden || Paused ? 240 : 15))
                timer.Interval=TimeSpan.FromMilliseconds(UserHidden || autoHidden || Paused ? 240 : 15);
            if(UserHidden || autoHidden || Paused || now<nextFrame)return;
            if(dragged) {RenderAt(now);return;}
            if(Pref.Auto && Resting && !IsMouseOver) {
                if(now-lastInteraction>120000 && Look.Clips.ContainsKey("doze"))Play("doze");
                else if(now>=nextAmbient) {
                    var choices=(Standing ? new[]{"hello","peek-around","stretch","peek-around","walk-left","walk-right"}
                        :new[]{"wink","bubble","laugh","lie","peek","monkey"}).Where(k=>Look.Clips.ContainsKey(k)
                             && (Pref.Roam || !k.StartsWith("walk-"))).ToArray();
                    long lastUserAction=lastInteraction;
                    if(choices.Length>0) Play(choices[rand.Next(choices.Length)]);
                    lastInteraction=lastUserAction;
                    nextAmbient=now+30000;
                }
            }
            RenderAt(now);
        }
        public void Refresh() {RenderAt(Clock.ElapsedMilliseconds);}
        int screenX,screenY;
        public void RenderAt(long now) {
            Clip c=Look.Clips[Current];
            long elapsed=Math.Max(0,now-started);
            int step=(int)(elapsed*c.Fps/1000);
            double rideTime=elapsed/4600.0;
            if((Current=="ride" && rideTime>=1) || (Walking && step>=c.Count*walkSteps) ||
                (!Resting && Current!="ride" && !Walking && !asleep && step>=c.Count)) {
                if(c.Trip!=null || Walking) {
                    Pref.X=toX;Pref.Y=toY;Desktop.Clamp(Pref);Pref.Save();
                }
                if(afterTransition!=null){
                    string next=afterTransition;afterTransition=null;
                    Begin(next);return;
                }
                if(Standing && c.File!="stand.png" && Current!="idle") {
                    Begin("stand-up");return;
                }
                Idle();c=Look.Clips[Current];step=0;elapsed=0;
            }
            nextFrame=started+(long)Math.Ceiling((step+1)*1000.0/c.Fps);
            int f=Paused ? 0 : step%c.Count;
            int x=Pref.X,y=Pref.Y;
            string face="open";
            var area=Desktop.Work(x,y);
            bool mirror=false;
            if(Walking) {
                x=fromX+(int)Math.Round((toX-fromX)*step/(double)(walkSteps*c.Count));
            } else if(c.Trip!=null) {
                var pos=c.Trip.path[f];
                x=(int)Math.Round(fromX+(toX-fromX)*pos[0]+pos[2]*Pref.Size/160);
                y=(int)Math.Round(fromY+(toY-fromY)*pos[1]+pos[3]*Pref.Size/160);
            } else if(Current=="ride") {
                int gutter=Pref.Size;
                int distance=area.Width+2*gutter;
                x=Pref.X+(int)Math.Round(rideTime*distance);
                if(x>=area.Right+gutter)x-=distance;
                y-=(int)Math.Round(Pref.Size*Math.Sin(rideTime*Math.PI)*(.78+.15*Math.Sin(rideTime*5*Math.PI)));
            } else if(Current=="fire" && c.Data!=null) {
                mirror=x>area.Left+area.Width/2 && (c.Data.side_pose==null ||
                    (f>=c.Data.side_pose[0] && f<c.Data.side_pose[1]));
            } else if(Current=="idle" && !Paused && !Look.Custom) {
                CursorPoint mouse=Forms.Cursor.Position;
                long age=now-nextBlink;
                if(age>=250)nextBlink=now+rand.Next(2400,5400);
                if(dragged)face="taunt";
                else if(age>=0 && age<250)face=new[]{"half","half","closed","closed","half","open"}[age*6/250];
                else if(IsMouseOver)face="happy";
                else if(Math.Abs(mouse.X-x)<350 && Math.Abs(mouse.Y-y)<300 && Math.Abs(mouse.X-x)>40)
                    face=mouse.X<x?"left":"right";
            }
            if(Current=="joy"){
                double t=f/48.0;
                y-=(int)Math.Round(Pref.Size*.066*(Math.Max(0,Math.Sin((t-.08)*Math.PI*3.1)) * (t<.42?1:0)
                    +.6*Math.Max(0,Math.Sin((t-.48)*Math.PI*3.2))*(t>.48?1:0)));
            }
            screenX=x;screenY=y;
            var image=Look.Draw(Current,f,face);
            if(art.Source!=image)art.Source=image;
            direction.ScaleX=mirror?-1:1;
            double scale=Pref.Size/(double)Look.Clips["idle"].W;
            double dpi=Desktop.Dpi(this);
            int w=(int)Math.Round(c.W*scale),h=(int)Math.Round(c.H*scale);
            bool shoot=Current=="fire" && c.Data!=null;
            int margin=shoot?Pref.Size/2:0,above=now-heartTime<930?Pref.Size/3:0;
            art.Width=w/dpi;art.Height=h/dpi;
            Canvas.SetLeft(art,margin/dpi);Canvas.SetTop(art,above/dpi);
            Width=(w+2*margin)/dpi;Height=(h+above)/dpi;
            int px=x-(int)Math.Round((mirror?c.W-c.Center:c.Center)*scale)-margin;
            int py=y-(int)Math.Round(c.Seat*scale)-above;
            if(handle!=IntPtr.Zero && (px!=lastX || py!=lastY)) {
                Desktop.Place(handle,px,py);lastX=px;lastY=py;
            }
            Particles(c,now,elapsed,mirror,margin,above,dpi);
        }
        void Particles(Clip c,long now,long elapsed,bool mirror,int margin,int above,double dpi) {
            for(int j=0;j<hearts.Count;j++){
                Image particle=hearts[j];
                double t=(now-heartTime-j*115)/580.0,u=0,v=0;
                int size=2;
                if(margin>0) {
                    Timing beat=c.Data.shots;
                    t=j>=beat.count ? -1 : (elapsed-(beat.from+j*beat.every)*1000.0/c.Fps)/480;
                    u=margin+Pref.Size*(mirror?.11-.52*t:.89+.52*t);
                    v=above+Pref.Size*(.81-.20*Math.Sin(Math.PI*t)+.045*(j%3));
                } else if(j<4){
                    u=Pref.Size*(.37+.095*j+.05*Math.Sin(5*t+j));
                    v=above+Pref.Size*(.13-.4*t);
                } else t=-1;
                if(t<0 || t>=1 || Paused){particle.Visibility=Visibility.Collapsed;continue;}
                size=Math.Max(1,(int)Math.Round(Pref.Size/94.0));
                particle.Width=8*size/dpi;particle.Height=6*size/dpi;
                Canvas.SetLeft(particle,(Math.Round(u)-4*size)/dpi);
                Canvas.SetTop(particle,(Math.Round(v)-3*size)/dpi);
                particle.Opacity=Math.Min(1,3*(1-t));
                particle.Visibility=Visibility.Visible;
            }
        }
    }
}
