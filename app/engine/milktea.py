"""Two-handed drink. Key the lid/mouth contact first, then solve the arms around the cup."""
from math import sin,pi,tau
from PIL import ImageDraw
from standing import rig,ease as E,span as H,star,heart,INK as K,SKIN
from arms import mix
def cupFrame(t,actor=None):
    h=actor or rig()
    if t<=0 or t>=1:return h.render('stand',0)
    g=H(t,.006,.118,.895,.995)
    # Reach for a cup, clasp it, lift it, take two sips, return it to the counter.
    hold=H(t,.05,.168,.832,.95)
    lift=H(t,.219,.394,.638,.784)
    sip=H(t,.375,.430,.592,.646)
    swallow=sin((t-.405)*tau*7.5)*sip
    size=H(t,.082,.158,.842,.918)
    yhead=round(1.1*hold+1.8*lift+.78*swallow)
    ychest=round(.9*hold+.48*swallow)
    face=('open' if t<.115 else 'soft' if t<.202 else 'open' if t<.33 else
          'blow' if t<.436 else 'sip' if t<.594 else 'blow' if t<.648 else
          'glee' if t<.797 else 'soft' if t<.86 else 'open')
    x=81
    y=round(118-22*lift+swallow*.35)
    armPath=[]
    for j in range(2):
        s=2*j-1
        tx=x+s*10
        ty=y+ (2 if j==0 else -1)
        # The palm is specified in rig space. Subtract the stance adjustment
        # only once, so the cuffs follow the hand through the full lift.
        el=mix(h.elbows[j],(x+2+s*(17+2.4*lift),101-4*lift),hold)
        hand=mix(h.palms[j],(tx+(2 if ty<101 else 1 if ty<113 else 0),ty),hold)
        armPath.append((el,hand))
    im,palms=h.assemble(0,yhead,0,0,ychest,[(0,0)]*2,[(0,0)]*2,face,t*2*tau,g,.8*g,[0,0],armPath if hold>.001 else None)
    d=ImageDraw.Draw(im)
    if size>.05:
        # The straw is behind the lid, with a small bend at the top. Its tip
        # stays on the lower lip through both sips.
        def pt(i,j):return (x+round(i*size),y+round(j*size))
        def block(x0,y0,x1,y1,c):d.rectangle([pt(x0,y0),pt(x1,y1)],c)
        def dot(x0,y0,r,c):
            d.ellipse([pt(x0-r,y0-r),pt(x0+r,y0+r)],c)
        def path(pts,c,w):d.line([pt(xx,yy) for xx,yy in pts],fill=c,width=max(1,round(w*size)),joint='curve')
        sy=round(-24*(1-lift)+(71+yhead-y)*lift)
        for w,col in [(4,'#70204a'),(2,'#ff4181')]:path([(3,-8),(3,sy+4),(0,sy)],col,w)
        path([(2,sy+4),(2,-12)],'#ffb8d6',1)
        # Thin tapered wall. Warm tea, lighter milk, individual pearls,
        # a heart-shaped sticker and a short specular reflection.
        block(-10,-9,10,5,K);block(-9,5,9,10,K);block(-8,10,8,12,K)
        block(-8,-8,8,5,'#fff1dd');block(-7,3,7,10,'#ffb49f')
        block(-8,-6,8,-1,'#ffc28e');block(-7,-2,7,9,'#e48a62')
        block(-7,-6,5,-3,'#ffd39a')
        block(6,-6,7,8,'#bb6256')
        for ix,iy in [(-5,7),(-1,8),(3,7),(6,9),(4,4),(-3,4)]:
            dot(ix,iy,1,'#653046')
            if size>.94:d.point(pt(ix,iy-1),'#9e5249')
        if size>.35:
            dot(0,-1,5,'#fff5d6');heart(d,x,y-round(size),round(3*size),'#ef3b79')
            block(-7,-5,-6,-1,'#fff9ee')
        # Snap-on strawberry lid.
        block(-11,-11,11,-7,K);block(-9,-13,9,-10,K)
        block(-8,-12,8,-10,'#ff84aa');block(-10,-10,10,-8,'#fff6ef')
        block(-8,-12,3,-12,'#ffd4d9')
        if size>.45 and hold>.56:
            # Foreground of each grip. Curl three short fingers onto the cup,
            # with the thumb higher on the far side. Cuffs remain visible.
            for j,(mx,my) in enumerate(palms):
                s=2*j-1
                cx=round(mx);cy=round(my)
                def row(y0,x0,x1,c):
                    x0,x1=sorted([cx+x0*s,cx+x1*s]);d.line((x0,cy+y0,x1,cy+y0),c)
                for yy,xx,ww in [(-5,-1,2),(-4,-3,3),(-3,-4,4),(-2,-5,4),(-1,-5,4),(0,-5,4),(1,-5,4),(2,-4,4),(3,-3,3),(4,-2,2)]:
                    row(yy,xx,ww,K)
                    if -5<yy<4:row(yy,xx+1,ww-1,SKIN)
                row(-2,-3,0,'#fff4e8')
                row(0,-4,-2,'#e8847f')
                row(2,-3,-1,'#e8847f')
    # A sparkle covers the tiny first/last cup cels until both palms meet it.
    if 0<size<.9:star(d,x,y,round(8*(1-size)**.72),'#fff4ba')
    for i,side in enumerate((-1,1)):
        v=(t-.55-i*.072)/.263
        if 0<v<1:
            heart(d,81+(35+10*v)*side,79-29*v,round(5*sin(pi*v)),('#ff5685','#ec3e75')[i])
            star(d,81+(44+8*v)*side,83-26*v,round(4*sin(pi*v)),'#ffd32c')
    for j in (-1,1):
        if .041<t<.21:star(d,x+j*12,117-10*E(t,.041,.21),5*sin(pi*(t-.041)/.169),'#ffe975')
    return im
