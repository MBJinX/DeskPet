using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using Forms=System.Windows.Forms;

namespace PixelJinx {
    sealed class Panel {
        public readonly Window View;
        readonly PetWindow pet;
        readonly Options opts;
        readonly Dictionary<string,BitmapSource> previews = new Dictionary<string,BitmapSource>();
        readonly string[] tabs={"Closet","Moves","Settings"};
        readonly string[] pages={"SkinGrid","ActionGrid","Options"};
        readonly string[] tips={
            "点一下会欢跳，快速连点四下会鼓脸。右键打开面板。",
            "点「坐下」保持坐姿。双击桌宠触发爱心派对。",
            "设置会保存在本机。再次打开程序也能找到桌宠。"
        };

        public T Find<T>(string name) where T:class { return (T)View.FindName(name); }
        Button B(string name){return Find<Button>(name);}
        TextBlock Label(string name){return Find<TextBlock>(name);}
        static SolidColorBrush Brush(string hex){return (SolidColorBrush)new BrushConverter().ConvertFromString(hex);}
        public Panel(PetWindow owner){
            pet=owner;opts=pet.Pref;
            using(Stream s=Assets.Open("Panel.xaml"))View=(Window)XamlReader.Load(s);
            Find<System.Windows.Controls.Grid>("Head").MouseLeftButtonDown+=delegate(object sender,MouseButtonEventArgs e){
                if(e.ButtonState==MouseButtonState.Pressed)View.DragMove();
            };
            View.KeyDown+=delegate(object sender,KeyEventArgs e){if(e.Key==Key.Escape)View.Hide();};
            View.Closing+=delegate(object sender,System.ComponentModel.CancelEventArgs e){
                if(!Program.Exiting){e.Cancel=true; View.Hide();}
            };
            B("ClosePanel").Click+=delegate{View.Hide();};
            B("HidePet").Click+=delegate{
                if(pet.UserHidden)pet.ShowPet();else pet.HidePet();
                View.Hide();
            };
            B("Home").Click+=delegate{pet.Home();View.Hide();};
            B("Pause").Click+=delegate{pet.Pause(!pet.Paused);};
            B("Quit").Click+=delegate{Program.Exit();};
            Find<CheckBox>("Roam").Click+=delegate{opts.Roam=!opts.Roam;opts.Save();};
            for(int i=0;i<tabs.Length;i++){
                int id=i;
                B(tabs[i]).Click+=delegate{Page(id);};
            }
            Find<CheckBox>("Top").Click+=delegate{pet.Topmost=opts.Top=!opts.Top;opts.Save();};
            Find<CheckBox>("Games").Click+=delegate{opts.HideForGames=!opts.HideForGames;opts.Save();};
            Find<CheckBox>("Auto").Click+=delegate{
                opts.Auto=!opts.Auto;opts.Save();
                if(!opts.Auto && pet.Current=="doze")pet.Idle();
            };
            Find<CheckBox>("Pass").Click+=delegate{pet.SetPass(!opts.Pass);Update();};
            pet.Changed=Update;
        }

        void Error(Exception e){
            Label("Tip").Text="读取失败 · "+e.Message;
        }
        public void Update(){

            Label("Look").Text=Assets.Label(pet.Look.Key);
            Label("Status").Text=pet.Status;
            Find<System.Windows.Shapes.Ellipse>("Dot").Fill=Brush(pet.UserHidden || pet.Paused?"#EE9E34":"#1FA677");
            B("Pause").Content=pet.Paused?"继续":"暂停";
            B("HidePet").Content=pet.UserHidden?"显示":"隐藏";
            Find<CheckBox>("Top").IsChecked=opts.Top;
            Find<CheckBox>("Pass").IsChecked=opts.Pass;
            Find<CheckBox>("Auto").IsChecked=opts.Auto;
            Find<CheckBox>("Games").IsChecked=opts.HideForGames;
            Find<CheckBox>("Roam").IsChecked=opts.Roam;
        }
        static void Selected(Button button,bool isCurrent){
            button.Background=Brush(isCurrent?"#FCE7F0":"#F6F2F7");
            button.Foreground=Brush(isCurrent?"#BD175B":"#463858");
            button.BorderBrush=Brush(isCurrent?"#EE478C":"#ECE6F0");
            button.FontWeight=isCurrent?FontWeights.Bold:FontWeights.Normal;
        }
        Button Card(string label,BitmapSource preview,bool picked,bool small){
            var panel=new StackPanel();
            var img=new Image{Source=preview,Width=small?64:78,Height=81,Stretch=Stretch.Uniform,SnapsToDevicePixels=true};
            RenderOptions.SetBitmapScalingMode(img,BitmapScalingMode.NearestNeighbor);
            panel.Children.Add(img);
            panel.Children.Add(new TextBlock{Text=label,TextAlignment=TextAlignment.Center,FontSize=12,
                MaxWidth=small?63:77,TextTrimming=TextTrimming.CharacterEllipsis,Margin=new Thickness(0,6,0,0)});
            var b=new Button{Content=panel,ToolTip=label,Margin=new Thickness(3),Padding=new Thickness(1,3,1,5),Height=123};
            Selected(b,picked);
            return b;
        }
        void Actions(bool stand) {
            var grid=Find<UniformGrid>(stand?"SkinGrid":"ActionGrid");
            grid.Children.Clear();
            string[] ids=stand?
                new[]{"stand","pout","hello","peek-around","stretch","joy","walk-left","walk-right","lift","sit-down"}:
                new[]{"idle","wink","kick","bubble","laugh","fire","doze","jump-up","parachute","ride"};
            string[] labels=stand?
                new[]{"站好","小生气","挥挥手","东张西望","伸懒腰","欢跳","往左走","往右走","拎起来","坐下"}:
                new[]{"坐下","眨眼","晃腿","吹泡泡","捧脸笑","爱心派对","打盹","往上跳","降落伞","飞一圈"};
            int[] timing=stand?new[]{0,26,17,24,30,11,7,6,8,15}:new[]{0,17,11,39,20,17,34,17,38,19};
            Wardrobe preview=null;
            for(int i=0;i<ids.Length;i++){
                string id=ids[i];
                if(!pet.Look.Clips.ContainsKey(id))continue;
                if(!previews.ContainsKey(id)){
                    if(preview==null)preview=new Wardrobe(opts.Look);
                    var still=preview.Draw(id,timing[i],"open").Clone();
                    still.Freeze();
                    previews[id]=still;
                }
                var button=Card(labels[i],previews[id],pet.Current==id,true);
                button.Click+=delegate{
                    pet.ShowPet();
                    pet.Play(id);
                    View.Hide();
                };
                grid.Children.Add(button);
            }
        }
        void Sizes(){
            var grid=Find<UniformGrid>("Sizes");grid.Children.Clear();
            foreach(int n in Desktop.Sizes){
                int size=n;
                var button=new Button{Content=n+"",Margin=new Thickness(2),Padding=new Thickness(3,6,3,6),ToolTip=n+" 像素"};
                Selected(button,opts.Size==size);
                button.Click+=delegate{pet.ResizePet(size);Sizes();};
                grid.Children.Add(button);
            }
        }
        public void Page(int id){
            Update();
            Label("Tip").Text=tips[id];
            for(int j=0;j<3;j++){
                Find<FrameworkElement>(pages[j]).Visibility=j==id?Visibility.Visible:Visibility.Collapsed;
                B(tabs[j]).Background=Brush(j==id?"#FFFFFF":"Transparent");
                B(tabs[j]).Foreground=Brush(j==id?"#A91856":"#726588");
                B(tabs[j]).BorderBrush=Brush(j==id?"#E4DCE7":"Transparent");
            }
            if(id<2)Actions(id==0);
            else Sizes();
        }
        public void Open(){
            Page(opts.Pass?2:opts.Standing?0:1);
            var p=Forms.Cursor.Position;
            var monitor=Forms.Screen.FromPoint(p).WorkingArea;
            var hwnd=new WindowInteropHelper(View).EnsureHandle();
            Desktop.Place(hwnd,p.X,p.Y);
            View.Show();View.UpdateLayout();
            double dpi=Desktop.Dpi(View);
            int w=(int)Math.Ceiling(View.ActualWidth*dpi),h=(int)Math.Ceiling(View.ActualHeight*dpi);
            int x=p.X+w+24<=monitor.Right?p.X+20:p.X-w-20;
            Desktop.Place(hwnd,Desktop.Clip(x,monitor.Left,monitor.Right-w),Desktop.Clip(p.Y-h/2,monitor.Top,monitor.Bottom-h));
            if(!Program.Testing)Desktop.Focus(View);
        }
    }
}
