using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

namespace PixelJinx {
    sealed partial class Daily {
        Library library;

        void OpenLibrary(int page){
            if(library==null){
                library=new Library(this);
                library.View.Closed+=delegate{library=null;};
            }
            library.OpenPage(page);
        }

        // Own one modeless window. The pet keeps playing while a user browses.
        sealed class Library {
            readonly Daily pet;
            readonly Options opt;
            internal readonly Window View;
            readonly TextBox search;
            readonly ComboBox poses,visitors;
            readonly UniformGrid cards;
            readonly Dictionary<string,BitmapSource> previews=new Dictionary<string,BitmapSource>();
            readonly List<string> visible=new List<string>();
            readonly RadioButton[] tabs=new RadioButton[5];
            readonly DispatcherTimer dismissTimer=new DispatcherTimer();
            const int InactiveSeconds=12;
            long lastActivity;
            bool deactivated;
            string shownPose;
            string group;
            int page;
            bool loading;
            string[] poseKeys,visitorKeys;
            static readonly Brush Soft=new SolidColorBrush(Color.FromRgb(107,101,132));

            T Find<T>(string id) where T:FrameworkElement{return (T)View.FindName(id);}
            void Toggle(string name,bool value,Action<bool> changed,bool timing=false){
                var box=Find<CheckBox>(name);
                box.IsChecked=value;
                box.Click+=delegate{
                    changed(box.IsChecked==true);
                    if(timing)pet.Reschedule();else opt.Save();
                    RefreshSettings();
                };
            }

            public Library(Daily owner){
                pet=owner;opt=pet.pref;
                using(var stream=Daily.Open("Library.xaml"))View=(Window)XamlReader.Load(stream);
                View.MaxHeight=SystemParameters.WorkArea.Height;
                View.MaxWidth=SystemParameters.WorkArea.Width;
                View.Topmost=opt.Top;
                View.PreviewMouseMove+=delegate{Touch();};
                View.PreviewMouseDown+=delegate{Touch();pet.quiet.Touch(pet.clock.ElapsedMilliseconds);};
                View.PreviewMouseWheel+=delegate{Touch();pet.quiet.Touch(pet.clock.ElapsedMilliseconds);};
                View.Activated+=delegate{deactivated=false;Touch();};
                View.Deactivated+=delegate{deactivated=true;};
                View.Closed+=delegate{dismissTimer.Stop();};
                dismissTimer.Interval=TimeSpan.FromMilliseconds(250);
                dismissTimer.Tick+=delegate{Poll();};
                View.PreviewKeyDown+=(s,e)=>{
                    Touch();pet.quiet.Touch(pet.clock.ElapsedMilliseconds);
                    if(e.Key==System.Windows.Input.Key.Escape&&!poses.IsDropDownOpen&&!visitors.IsDropDownOpen){
                        e.Handled=true;View.Close();
                    }
                };
                search=Find<TextBox>("Search");
                poses=Find<ComboBox>("PoseFilter");
                visitors=Find<ComboBox>("Visitor");
                cards=Find<UniformGrid>("Cards");
                Find<CheckBox>("Pin").Click+=delegate{Touch();Poll();};
                Find<Button>("SetPose").Click+=delegate{
                    if(poses.SelectedIndex>0)SetPose(poseKeys[poses.SelectedIndex-1]);
                    else SelectPage(4);
                };
                Find<Button>("Pause").Click+=delegate{pet.SwitchPause();};
                Find<Button>("Hide").Click+=delegate{pet.SwitchHidden();RefreshSettings();};
                Find<Button>("Exit").Click+=delegate{pet.Close();};
                Find<Button>("StopRide").Click+=delegate{
                    if(!pet.C.Flies||pet.costume!=null)return;
                    var rest=pet.Rest;pet.todo.Clear();pet.taps=0;pet.Begin(new Step(rest));pet.Draw(0);Poll();
                };
                for(int n=0;n<tabs.Length;n++){
                    int p=n;
                    tabs[n]=Find<RadioButton>("Tab"+n);
                    tabs[n].Click+=delegate{SelectPage(p);};
                }
                var categories=Find<UniformGrid>("Categories");
                var allowed=Find<UniformGrid>("Groups");
                for(int i=-2;i<Catalog.Keys.Length;i++){
                    string key=i==-2?null:i==-1?"fun":Catalog.Keys[i];
                    var chip=new RadioButton{Content=i==-2?"全部":i==-1?"趣味动作":Catalog.Names[i],GroupName="Category",IsChecked=i==-2};
                    chip.Click+=delegate{group=key;RefreshCards();};
                    categories.Children.Add(chip);
                    if(i<0||key=="move")continue;
                    var box=new CheckBox{Content=Catalog.Names[i],IsChecked=!opt.Muted.Contains(key)};
                    box.Click+=delegate{
                        opt.Muted.RemoveAll(k=>k==key);
                        if(box.IsChecked!=true)opt.Muted.Add(key);
                        opt.Save();
                    };
                    allowed.Children.Add(box);
                }
                search.TextChanged+=delegate{RefreshCards();};
                poses.SelectionChanged+=delegate{RefreshCards();};
                Find<Button>("Clear").Click+=delegate{ClearFilters();RefreshCards();};
                Find<Button>("Random").Click+=delegate{
                    if(visible.Count>0)PlayAction(visible[pet.random.Next(visible.Count)]);
                };
                Toggle("Auto",opt.Auto,v=>opt.Auto=v,true);
                Toggle("AutoPose",opt.AutoPose,v=>opt.AutoPose=v,true);
                Toggle("AutoLook",opt.AutoLook,v=>opt.AutoLook=v);
                Toggle("Visits",opt.Visits,v=>{opt.Visits=v;if(!v)pet.StopVisit();});
                Find<Button>("Invite").Click+=delegate{
                    int index=visitors.SelectedIndex;
                    string guest=index>0?visitorKeys[index-1]:"";
                    var hint=Find<TextBlock>("VisitHint");
                    if(!pet.RequestVisit(guest)){
                        hint.Text=pet.manualHidden?"请先让角色显示在桌面上。":
                            pet.paused?"请先继续播放动作。":opt.Pass?"请先关闭鼠标穿透。":
                            pet.costume!=null?"等换装完成后再邀请朋友吧。":"请退出全屏，并在角色一侧留出空位。";
                        return;
                    }
                    if(Find<CheckBox>("Pin").IsChecked!=true)View.Close();
                    else hint.Text="等手上的动作结束，朋友就来了。";
                };
                Toggle("AutoTour",opt.AutoTour,v=>opt.AutoTour=v);
                Toggle("Roam",opt.Roam,v=>opt.Roam=v);
                for(int i=0;i<IdleScenes.Levels.Length;i++){
                    int pace=i;
                    var btn=Find<RadioButton>("Pace"+i);
                    btn.IsChecked=opt.Pace==i;
                    btn.Click+=delegate{opt.Pace=pace;pet.Reschedule();RefreshSettings();};
                }
                foreach(int value in Desktop.Sizes){
                    int size=value;
                    var btn=new RadioButton{Content=size+" px",GroupName="Sizes",IsChecked=opt.Size==size};
                    btn.Click+=delegate{pet.ResizePet(size);};
                    Find<UniformGrid>("Sizes").Children.Add(btn);
                }
                Toggle("Chimes",opt.Chimes,v=>{opt.Chimes=v;if(v)pet.PlayChime(2);});
                Toggle("Games",opt.HideForGames,v=>opt.HideForGames=v);
                Toggle("Edge",opt.EdgeSeat,v=>{opt.EdgeSeat=v;if(!v)pet.Unseat();});
                Toggle("Top",opt.Top,v=>{
                    View.Topmost=pet.Topmost=opt.Top=v;
                    if(pet.glow!=null)pet.glow.Topmost=v;
                    if(pet.visitorLayer!=null)pet.visitorLayer.Topmost=v;
                    if(pet.bubbles!=null)pet.bubbles.Topmost=v;
                });
                Toggle("Pass",opt.Pass,v=>{pet.StopEffects();opt.Pass=v;Desktop.PetStyle(pet.window,v);});
                Find<Button>("Recover").Click+=delegate{pet.Recover();RefreshSettings();};
                Reload();
            }

            BitmapSource Preview(Clip clip){
                BitmapSource cached;
                if(previews.TryGetValue(clip.file,out cached))return cached;
                var preview=new BitmapImage();
                using(var stream=new MemoryStream(Convert.FromBase64String(MenuCels.Get(clip.file)))){
                    preview.BeginInit();
                    preview.CacheOption=BitmapCacheOption.OnLoad;
                    preview.StreamSource=stream;
                    preview.EndInit();
                }
                preview.Freeze();previews[clip.file]=preview;return preview;
            }
            public void OpenPage(int next){
                Touch();deactivated=false;
                SelectPage(next);
                if(View.WindowState==WindowState.Minimized)View.WindowState=WindowState.Normal;
                if(!View.IsVisible){
                    View.Show();
                    var area=Desktop.Work(opt.X,opt.Y);
                    var dpi=Desktop.Dpi(View);
                    int w=(int)Math.Ceiling(View.ActualWidth*dpi),h=(int)Math.Ceiling(View.ActualHeight*dpi);
                    int gap=opt.Size/2+16;
                    int x=opt.X+gap+w<=area.Right?opt.X+gap:opt.X-w-gap;
                    Desktop.Place(new System.Windows.Interop.WindowInteropHelper(View).Handle,
                        Desktop.Clip(x,area.Left,area.Right-w),Desktop.Clip(opt.Y-h/2,area.Top,area.Bottom-h));
                }
                View.Activate();dismissTimer.Start();Poll();
            }
            void Touch(){lastActivity=pet.wall.ElapsedMilliseconds;}
            internal static bool ShouldClose(bool pinned,bool lostFocus,bool choosing,long idle){
                return !pinned&&!choosing&&(lostFocus||idle>=InactiveSeconds*1000);
            }
            void Poll(){
                bool pin=Find<CheckBox>("Pin").IsChecked==true;
                long elapsed=pet.wall.ElapsedMilliseconds-lastActivity;
                if(ShouldClose(pin,deactivated,poses.IsDropDownOpen||visitors.IsDropDownOpen,elapsed)){View.Close();return;}
                Find<TextBlock>("Dismiss").Text=pin?"按 Esc 关闭":
                    "无操作 "+Math.Max(1,InactiveSeconds-elapsed/1000)+" 秒后收起";
                Find<Button>("StopRide").Visibility=pet.C.Flies?Visibility.Visible:Visibility.Collapsed;
                if(page==4&&pet.costume==null&&shownPose!=pet.Rest)RefreshWardrobe();
            }
            void SetPose(string id){
                if(pet.costume!=null)return;
                pet.Play(id);
                RefreshSettings();RefreshWardrobe();
                Find<TextBlock>("Summary").Text="已选择   "+Catalog.PoseName(pet.skin,id);
            }
            Button Tile(string name,Clip clip,bool chosen,Action select){
                var stack=new StackPanel();
                var icon=new Image{Source=Preview(clip),Width=82,Height=82};
                RenderOptions.SetBitmapScalingMode(icon,BitmapScalingMode.NearestNeighbor);
                stack.Children.Add(icon);
                stack.Children.Add(new TextBlock{Text=name,TextAlignment=TextAlignment.Center,FontSize=13,
                    Margin=new Thickness(0,4,0,0),FontWeight=FontWeights.SemiBold});
                var button=new Button{Content=stack,Padding=new Thickness(2,7,2,8),Margin=new Thickness(4)};
                if(chosen){
                    button.Background=new SolidColorBrush(Color.FromRgb(237,232,255));
                    button.BorderBrush=new SolidColorBrush(Color.FromRgb(96,71,201));
                }
                AutomationProperties.SetName(button,name);
                button.Click+=delegate{select();};
                return button;
            }
            void RefreshWardrobe(){
                var looks=Find<UniformGrid>("Looks");
                var posesList=Find<UniformGrid>("Postures");
                looks.Children.Clear();posesList.Children.Clear();
                foreach(string k in pet.book.Looks()){
                    string key=k;
                    var model=pet.book.skins[key];
                    looks.Children.Add(Tile(model.label,model.clips[model.home],key==opt.Look,()=>{
                        if(pet.costume!=null||key==opt.Look)return;
                        pet.ChangeSkin(key);
                        Find<TextBlock>("PoseHelp").Text="正在换装   ·   "+model.label;
                    }));
                }
                shownPose=pet.Rest;
                foreach(string k in poseKeys){
                    string key=k;
                    posesList.Children.Add(Tile(Catalog.PoseName(pet.skin,k),pet.skin.clips[k],k==shownPose,()=>SetPose(key)));
                }
                Find<TextBlock>("PoseHelp").Text=opt.Auto&&opt.AutoPose?
                    "想保持当前姿势，可在「自主生活」里关闭自动切换。":"点击姿势直接切换，点「全部动作」挑选互动。";
            }
            void SelectPage(int next){
                if(next!=page&&next<2)ClearFilters();
                page=next;tabs[next].IsChecked=true;
                Find<Grid>("Gallery").Visibility=next<2?Visibility.Visible:Visibility.Collapsed;
                Find<ScrollViewer>("Life").Visibility=next==2?Visibility.Visible:Visibility.Collapsed;
                Find<ScrollViewer>("Settings").Visibility=next==3?Visibility.Visible:Visibility.Collapsed;
                Find<ScrollViewer>("Wardrobe").Visibility=next==4?Visibility.Visible:Visibility.Collapsed;
                if(next==4)RefreshWardrobe();
                RefreshSettings();RefreshCards();
            }
            public void Reload(){
                var skin=pet.skin;
                previews.Clear();
                Find<TextBlock>("SkinName").Text=skin.label;
                Find<Image>("Portrait").Source=Preview(skin.clips[skin.home]);
                poseKeys=skin.Poses().ToArray();
                loading=true;
                visitors.Items.Clear();visitors.Items.Add("随机朋友");
                visitorKeys=pet.book.Looks().Where(k=>k!=opt.Look).ToArray();
                foreach(string key in visitorKeys){
                    var model=pet.book.skins[key];
                    var line=new StackPanel{Orientation=Orientation.Horizontal};
                    var image=new Image{Source=Preview(model.clips[model.home]),Width=30,Height=30};
                    RenderOptions.SetBitmapScalingMode(image,BitmapScalingMode.NearestNeighbor);
                    line.Children.Add(image);
                    line.Children.Add(new TextBlock{Text=model.label,VerticalAlignment=VerticalAlignment.Center,Margin=new Thickness(6,0,0,0)});
                    AutomationProperties.SetName(line,model.label);
                    visitors.Items.Add(line);
                }
                visitors.SelectedIndex=0;
                poses.Items.Clear();poses.Items.Add("全部姿势");
                foreach(var id in poseKeys)poses.Items.Add(Catalog.PoseName(skin,id));
                ClearFilters();
                if(page==4)RefreshWardrobe();
                RefreshSettings();RefreshCards();
            }
            void ClearFilters(){
                loading=true;group=null;
                ((RadioButton)Find<UniformGrid>("Categories").Children[0]).IsChecked=true;
                search.Clear();poses.SelectedIndex=0;loading=false;
            }
            public void RefreshSettings(){
                Find<Button>("Pause").Content=pet.paused?"继续":"暂停";
                Find<Button>("Hide").Content=pet.manualHidden?"显示":"隐藏";
                Find<TextBlock>("State").Text=pet.paused?"动作已暂停":opt.Auto?
                    "自主生活  ·  "+IdleScenes.Levels[opt.Pace]:"手动模式";
                Find<CheckBox>("Pass").IsChecked=opt.Pass;
                Find<CheckBox>("AutoPose").Content=pet.skin.Seated?"自动换坐姿":"自动切换站坐";
                Find<CheckBox>("Edge").IsEnabled=pet.skin.CanPerch;
                Find<CheckBox>("Roam").IsEnabled=pet.skin.Actions(pet.skin.home).Any(
                    k=>k.StartsWith("walk-")||k.StartsWith("profile-"));
                Find<CheckBox>("AutoTour").IsEnabled=pet.skin.TourLabel()!=null;
                Find<UniformGrid>("Paces").IsEnabled=opt.Auto;
                Find<Border>("Behavior").IsEnabled=opt.Auto;
                Find<CheckBox>("Visits").IsEnabled=opt.Auto;
                Find<TextBlock>("VisitHint").Text=opt.Auto?
                    "光标停在身旁，她会偷看一眼，闲久了会小睡。选卡片坐再请朋友来，两人会一起晃脚。":
                    "朋友只在受邀时来玩。选卡片坐或坐上窗沿，就能一起晃脚。";
                Find<Border>("Allow").IsEnabled=opt.Auto;
                int i=opt.Pace;
                var s=IdleScenes.Seconds;
                Find<TextBlock>("Timing").Text=!opt.Auto?"已关闭，角色会保持当前姿势。":
                    String.Format("小动作间隔 {0}～{1} 秒     ·     ",s[i,0],s[i,1])+
                    (!opt.AutoPose?"保持当前姿势":i==2?"换姿势间隔 30～90 秒":
                    String.Format("换姿势间隔 {0}～{1} 分钟",s[i,2]/60,s[i,3]/60));
                Find<TextBlock>("LifeHint").Text=pet.skin.Seated?
                    "大头方块可切换并脚坐、盘腿坐、抱膝坐、并腿侧坐和卡片坐。":
                    "坐在窗口上沿时会留在原处。拖回桌面空处即可恢复自由活动。";
            }
            void PlayAction(string id){
                if(pet.costume!=null||!pet.skin.clips.ContainsKey(id))return;
                pet.Play(id);
                RefreshSettings();
                Find<TextBlock>("Summary").Text="已选择   "+pet.skin.clips[id].label+"   ·   "+
                    Catalog.PoseName(pet.skin,pet.skin.clips[id].from);
            }
            void RefreshCards(){
                if(loading||page>1)return;
                var skin=pet.skin;
                string pose=poses.SelectedIndex>0?poseKeys[poses.SelectedIndex-1]:null;
                Find<Button>("SetPose").Content=pose==null?"切换姿势":"使用姿势";
                Find<TextBlock>("Prompt").Visibility=search.Text.Length==0?Visibility.Visible:Visibility.Hidden;
                visible.Clear();
                visible.AddRange(Catalog.Filter(skin,opt,page==1,group,pose,search.Text)
                    .OrderByDescending(k=>skin.Group(k)=="专属互动"&&skin.clips[k].from!="ledge"));
                cards.Children.Clear();
                foreach(string id in visible)cards.Children.Add(Card(id));
                Find<ScrollViewer>("Scroller").ScrollToTop();
                string empty=page==1&&!opt.Favorites.Any(f=>f.StartsWith(opt.Look+"/"))?
                    "还没有收藏。到全部动作里，点一下卡片上的 ☆。":"没有匹配的动作，试试重置筛选。";
                Find<TextBlock>("Empty").Text=visible.Count==0?empty:"";
                Find<TextBlock>("Summary").Text=visible.Count+" 个动作   ·   点卡片播放，点星标收藏。需要时会自动换姿势。";
                Find<Button>("Random").IsEnabled=visible.Count>0;
            }
            static void PaintStar(Button star,bool on){
                star.Content=on?"★":"☆";star.Foreground=on?Brushes.DarkOrange:Soft;
                star.ToolTip=on?"取消收藏":"加入收藏";
            }
            Grid Card(string id){
                var skin=pet.skin;
                var clip=skin.clips[id];
                string key=opt.Look+"/"+id;
                string pose=Catalog.PoseName(skin,clip.from);
                var grid=new Grid{Margin=new Thickness(4),Height=138};
                var content=new StackPanel();
                var image=new Image{Width=82,Height=82,Source=Preview(clip)};
                RenderOptions.SetBitmapScalingMode(image,BitmapScalingMode.NearestNeighbor);
                content.Children.Add(image);
                content.Children.Add(new TextBlock{Text=clip.label,TextAlignment=TextAlignment.Center,
                    FontWeight=FontWeights.SemiBold,FontSize=13});
                content.Children.Add(new TextBlock{Text=pose,TextAlignment=TextAlignment.Center,
                    Margin=new Thickness(0,3,0,0),FontSize=12,Foreground=Soft});
                var play=new Button{Content=content,Padding=new Thickness(1),ToolTip=clip.label+" · "+pose};
                AutomationProperties.SetName(play,"播放 "+clip.label+" "+pose);
                play.Click+=delegate{PlayAction(id);};
                var star=new Button{HorizontalAlignment=HorizontalAlignment.Right,VerticalAlignment=VerticalAlignment.Top,
                    Margin=new Thickness(4),Padding=new Thickness(0),Width=30,Height=29,
                    FontFamily=new FontFamily("Segoe UI Symbol"),FontSize=19,
                    BorderBrush=Brushes.Transparent,Background=Brushes.Transparent};
                AutomationProperties.SetName(star,"收藏 "+clip.label+" "+pose);
                PaintStar(star,opt.Favorites.Contains(key));
                star.Click+=delegate{
                    bool on=!opt.Favorites.Remove(key);
                    if(on)opt.Favorites.Add(key);
                    opt.Save();PaintStar(star,on);
                    if(page==1)RefreshCards();
                };
                grid.Children.Add(play);grid.Children.Add(star);
                return grid;
            }
        }
    }
}
