"""Keep the original chunky 2x grid and independent knee/arm overlap."""
from math import sin,cos,tau
import chunky as c
CLIPS={'pet-'+s:(label,n,s,s,'action') for s,label,n in (
    ('cross','摸头戴小皇冠',140),('knees','摸头爱心眼',124))}
PICK={'pet-cross':.521,'pet-knees':.48}
CROWN=('..#.....#.....#..','.#+#...#+#...#+#.','#+++###+++###+###','.#+@+++++++++@+#.','.#+##++***++##+#.','..#+++**@**+++#..','..#++++***++++#..','..#############..')
def frames(k):
    _,n,pose,_,_=CLIPS[k];cross=pose=='cross'
    for i in range(n):
        t=i/(n-1);p=t*tau;im=c.sheet()
        w=c.hold(t,.02,.216,.704,.965);rub=sin(p*2.61)*w
        x=-.65*w+1.2*rub; y=(1.1+.75*cos(5*p))*w
        a=w if cross else c.hold(t,.125,.275,.606,.797)
        mood=('soft' if cross else 'hug') if .125<t<.793 else 'half' if .076<t<.867 else 'open'
        if not cross and .304<t<.668:mood='love'
        if cross and .346<t<.621:mood='wink'
        arms=((a,(29,56),(30.5,47+y)),(a,(55,56),(55,43+y)))
        c.pose(im,mood,x,y,p*2,w,c=cross,k=not cross,arms=arms,flick=1.3*rub,spread=.42*w)
        if cross:
            z=c.hold(t,.134,.321,.686,.836)
            c.decal(im,CROWN,36+x,7+y,z)
            c.small_sparkles(im,i,36,[(24,12),(44,9),(63,25)])
            c.float_heart(im,(i-36)/65,12,40,-6,-15,.66)
        else:
            c.decal(im,c.GLOVE,29+4.9*rub,8+y-2*rub,w)
            for j in range(4):
                sign=1-2*(j%2)
                c.float_heart(im,(i-14-j*14)/56,41+sign*24,38+j,sign*6,-15,.63)
        c.close_seams(im)
        out=c.sheet();c.stamp(out,im,0,1)
        yield out
