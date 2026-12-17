using System;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace PixelJinx {
    sealed partial class Daily {
        // Only the guest and prop use the second window. The host keeps the
        // normal alpha hit mask, desktop anchor, drag logic and animation sheet.
        sealed class VisitLayer:Window {
            sealed class Surface:FrameworkElement {
                public Action<DrawingContext> Paint;
                protected override void OnRender(DrawingContext dc){Paint(dc);}
            }
            readonly Daily pet;
            readonly Surface art=new Surface();
            readonly int side;
            readonly Soap soap;
            readonly Dictionary<string,BitmapSource> icons=new Dictionary<string,BitmapSource>();
            readonly Visit.Prop[] props=new Visit.Prop[4];
            readonly WriteableBitmap guest;
            readonly int[] pixels;
            readonly Brush clear=CreateClear();
            BitmapSource sheet;
            string file;
            int frameNumber=-1,seatWidth,count,x0,y0,w0,h0;
            double hostX,hostY,guestX,guestY,opacity;
            IntPtr handle;
            public bool Passive {get{return Desktop.Passive(handle);}}
            static Brush CreateClear(){
                var b=new SolidColorBrush(Color.FromArgb(2,255,255,255));b.Freeze();return b;
            }
            public VisitLayer(Daily owner,int direction,Soap bubbles=null){
                pet=owner;side=direction;soap=bubbles;
                WindowStyle=WindowStyle.None;ResizeMode=ResizeMode.NoResize;
                AllowsTransparency=true;Background=null;ShowActivated=false;ShowInTaskbar=false;
                Focusable=false;Topmost=owner.Topmost;IsHitTestVisible=soap!=null;Owner=owner;
                art.Paint=Paint;art.ClipToBounds=true;
                RenderOptions.SetBitmapScalingMode(art,BitmapScalingMode.NearestNeighbor);
                Content=new Viewbox{Stretch=Stretch.Fill,Child=art};
                SourceInitialized+=delegate{
                    handle=new WindowInteropHelper(this).Handle;
                    Desktop.PetStyle(handle,soap==null);
                };
                if(soap==null){
                    pixels=new int[160*160];
                    guest=new WriteableBitmap(160,160,96,96,PixelFormats.Pbgra32,null);
                }else{
                    MouseLeftButtonDown+=(s,e)=>{
                        var p=e.GetPosition(art);
                        long ms=pet.clock.ElapsedMilliseconds;
                        e.Handled=soap.Pop(p.X-hostX,p.Y-hostY,ms);
                        if(e.Handled)pet.quiet.Touch(ms);
                    };
                }
            }
            BitmapSource Picture(string id){
                BitmapSource value;
                if(icons.TryGetValue(id,out value))return value;
                using(var src=Open("visits/"+id+".png")){
                    value=new PngBitmapDecoder(src,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad).Frames[0];
                    value.Freeze();icons.Add(id,value);return value;
                }
            }
            void Position(){
                int size=pet.pref.Size;
                var area=pet.walkArea;
                int space=side>0?area.Right-pet.ox-size:pet.ox-area.Left;
                int extra=Math.Max(0,Math.Min(space,size*(soap!=null?120:245)/160));
                int headroom=Math.Max(0,Math.Min(pet.oy-area.Top,size*40/160));
                int x=pet.ox-(side<0?extra:0),y=pet.oy-headroom;
                int w=size+extra,h=size+headroom;
                if(IsVisible&&x==x0&&y==y0&&w==w0&&h==h0)return;
                x0=x;y0=y;w0=w;h0=h;
                hostX=80+(side<0?extra*160.0/size:0);
                hostY=headroom*160.0/size;
                art.Width=w*160.0/size;art.Height=h*160.0/size;
                double dpi=Desktop.Dpi(pet);
                Width=w/dpi;Height=h/dpi;
                if(!IsVisible){
                    Left=x/dpi;Top=y/dpi;
                    Show();
                }
                Desktop.Place(handle,x,y,w,h);
            }
            public void Present(Visit scene,int t){
                int cell;
                Step step=scene.Guest.At(t,out cell);
                Clip clip=scene.Other.clips[step.Id];
                if(step.Back)cell=clip.frames-1-cell;
                int glance=scene.Glance(t,true),columns=clip.cols;
                string next=clip.file;
                if(glance>=0){next=QuietTime.Sheet(scene.Friend,"ledge");cell=glance;columns=8;}
                if(next!=file){
                    file=next;frameNumber=-1;
                    using(var stream=Open(file)){
                        var source=new PngBitmapDecoder(stream,BitmapCreateOptions.PreservePixelFormat,BitmapCacheOption.OnLoad).Frames[0];
                        sheet=new FormatConvertedBitmap(source,PixelFormats.Pbgra32,null,0);sheet.Freeze();
                    }
                }
                int seat=scene.SeatWidth(t);
                if(frameNumber!=cell||seatWidth!=seat){
                    var region=new Int32Rect(cell%columns*160,cell/columns*160,160,160);
                    sheet.CopyPixels(region,pixels,640,0);
                    seatWidth=seat;
                    if(seat>0)Perch.Shelf(pixels,scene.Friend,seat);
                    guest.WritePixels(new Int32Rect(0,0,160,160),pixels,640,0);frameNumber=cell;
                }
                Position();
                opacity=scene.Visibility(t);
                guestX=hostX+side*(scene.Gap+scene.Walk*scene.Away(t)+(1-opacity)*36);
                guestY=hostY-scene.Lift(t);
                count=scene.Props(t,props);
                art.InvalidateVisual();
            }
            public void Drift(double fraction,long ms){
                Position();soap.Frame(fraction,ms,side);art.InvalidateVisual();
            }
            void Paint(DrawingContext dc){
                if(soap!=null){
                    foreach(var dot in soap.Dots){
                        if(dot.Alpha<=0)continue;
                        double x=hostX+dot.X,y=hostY+dot.Y,r=dot.Radius;
                        if(!dot.Burst)dc.DrawEllipse(clear,null,new Point(x,y),r,r);
                        dc.PushOpacity(dot.Alpha);
                        dc.DrawImage(Picture(dot.Burst?"spark":"bubble"),new Rect(x-r,y-r,r*2,r*2));
                        dc.Pop();
                    }
                    return;
                }
                if(opacity>0){
                    dc.PushOpacity(opacity);
                    if(side>0)dc.PushTransform(new ScaleTransform(-1,1,guestX,0));
                    dc.DrawImage(guest,new Rect(Math.Round(guestX)-80,Math.Round(guestY),160,160));
                    if(side>0)dc.Pop();
                    dc.Pop();
                }
                for(int i=0;i<count;i++){
                    var prop=props[i];
                    double x=hostX+prop.X,y=Math.Max(prop.Size/2,hostY+prop.Y);
                    dc.PushOpacity(prop.Alpha);
                    dc.PushTransform(new RotateTransform(prop.Angle,x,y));
                    if(prop.Flip)dc.PushTransform(new ScaleTransform(-1,1,x,0));
                    double width=prop.Size*(1-prop.Flap);
                    dc.DrawImage(Picture(prop.Icon),new Rect(x-width/2,y-prop.Size/2,width,prop.Size));
                    if(prop.Flip)dc.Pop();
                    dc.Pop();dc.Pop();
                }
            }
        }
    }
}
