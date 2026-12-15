"""Hand and elbow blocking, in the same stage space as the holiday props."""
from math import hypot,sin,cos,tau,pi,radians,sqrt
from standing import span as hold,ease,pulse,rot
from arms import mix,shift


def cap(a,b,reach):
    return mix(a,b,min(1,reach/max(1,hypot(b[0]-a[0],b[1]-a[1]))))


def fit_arm(shoulder,elbow,hand,j,key):
    # Hold the two limb lengths through a reach. The palm is the contact
    # point. At a deep fold, draw the elbow on an arc round the shoulder,
    # so the cuff cannot spin when the palm passes its original guide.
    hand=cap(shoulder,hand,29.65)
    el=elbow
    for _ in range(3):
        el=cap(hand,cap(shoulder,el,14.9),15.55)
    low=hypot(el[0]-hand[0],el[1]-hand[1])
    high=hypot(el[0]-shoulder[0],el[1]-shoulder[1])
    bend=1-ease(min(low,high+1),6,12)
    if bend>0 and key!='release':
        outward=key in ('bells','pet','shy','catpaw','hello','wink','stretch','shades') or (j and key in ('tree','snowbuddy','candycane','parcel'))
        vx=hand[0]-shoulder[0];vy=hand[1]-shoulder[1]
        span=max(.5,hypot(vx,vy))
        height=sqrt(max(0,12.8**2-.25*span**2))
        normal=(2*j-1)*(1 if outward else -1)*height/span
        folded=shift(mix(shoulder,hand,.5),-vy*normal,vx*normal)
        el=mix(el,folded,bend)
    return el,hand


def solve(rig,j,k,t,sh,hx,ch,head,angles,arm_path):
    s=2*j-1
    a,b=angles
    normal=shift(rig.elbows[j],hx,ch)
    rest=shift(rig.palms[j],hx,ch)
    mode='rest'
    if arm_path:
        el,h=arm_path[j]
        # Generated prop paths can have a very high elbow. Bring that
        # guide down and out as the hands close around the object.
        reach=ease(hypot(h[0]-rest[0],h[1]-rest[1]),.4,11)
        guide=(sh[0]+s*11.8,sh[1]+10.1)
        el=mix(el,guide,.37*reach)
        el,h=fit_arm(sh,el,h,j,k)
        return el,h,'grip' if k=='tea' and reach>.5 else 'rest'
    el=rot(normal,sh,radians(a))
    h=rot(rot(rest,normal,radians(b)),sh,radians(a))
    # A free swing is led by the shoulder; a reaching hand leads the
    # elbow instead. Never inflate the forearm to chase a prop.
    def target(w,fx,fy,ex,ey,style='rest',curl=0,follow=True):
        x,y=(hx,ch) if follow else (0,0)
        e=mix(normal,(ex+x,ey+y),w)
        p=mix(rest,(fx+x,fy+y),w)
        return e,shift(p,s*curl*sin(w*pi),1.1*sin(w*pi)),style if w>.62 else 'rest'
    x,y=head
    wave=sin(t*tau*3)
    if k=='hello' and j:
        w=hold(t,.025,.24,.73,.98)
        swing=sin((t-.235)*tau*5)*hold(t,.18,.255,.7,.81)
        el,h,mode=target(w,113+4.2*swing,72+1.8*cos(t*tau*5),104+2.1*swing,86+1.2*swing,'wave',6)
    elif k=='wink' and not j:
        w=hold(t,.01,.27,.72,.975)
        el,h,mode=target(w,56+1.3*wave,70+1.4*wave,60.5,85.4,'peace',8)
    elif k in ('pet','catpaw','shy'):
        if k=='shy':
            w=hold(t,.04,.254,.73,.98)
            peek=hold(t,.395,.51,.628,.765) if j else 0
            fx=(99 if j else 71)+x+s*6*peek
            fy=(64 if j else 65)+y+11*peek
            el,h,mode=target(w,fx,fy,82+s*(16+2*peek)+hx,80+ch+5*peek,'cup',11,False)
        elif k=='pet':
            w=hold(t,.025,.192,.744,.99)
            el,h,mode=target(w,84+18.8*s+x,72+y-1.5*j+.7*wave,82+s*20.5+hx,88+ch,'cup',8,False)
        else:
            w=hold(t,.02,.235,.73,.977)
            el,h,mode=target(w,82+s*20+1.4*wave,75+2.1*wave*s,82+s*20.5,89,'cup',7)
    elif k=='pout':
        w=hold(t,.03,.20,.75,.95)
        beat=pulse(t,.26,.13)+pulse(t,.43,.13)
        el,h,mode=target(w,82+s*(13+1.1*beat),102-2.1*beat,82+s*21,94-1.2*beat,'rest',3)
    elif k=='braid' and not j:
        w=hold(t,.04,.26,.5,.77)
        lift=pulse(t,.22,.38)
        el,h,mode=target(w,53-8.3*lift,103-12*lift,59-1.7*lift,95-3.2*lift,'grip',2)
    elif k=='heart':
        w=hold(t,.018,.268,.62,.89)
        send=hold(t,.352,.505,.57,.746)
        # The heart rises first and the hands open after it. Keep the
        # elbows under the palms during the release.
        release=ease(send,.12,1)
        el,h,mode=target(w,82+s*(10.8+12*release)+4*release,94-13*ease(send,0,.74),82+s*(22-4*send),94+send,'grip',.6)
        if send>.001:
            el,h=fit_arm(sh,el,h,j,'release')
            return el,h,mode
    elif k=='snack' and j:
        w=hold(t,.085,.26,.65,.90)
        take=hold(t,.265,.359,.387,.464)
        second=hold(t,.435,.512,.558,.624)
        near=max(take,second)
        # Follow the change in height after the first bite.
        el,h,mode=target(w,103-14*near+x,107-11*take-18*second+y,102+hx,96+ch-2*near,'grip',3,False)
    elif k=='butterfly' and j:
        w=hold(t,.127,.356,.674,.94)
        el,h,mode=target(w,116,86+.94*wave,103.5,94,'rest',3)
    elif k=='stretch':
        w=hold(t,.075,.34,.61,.91)
        el,h,mode=target(w,82+s*26.2+wave,65+1.6*s*wave,82+s*23.2,80,'wave',8)
    elif k in ('joy','hoop','skate','rain','rope','chick','lift'):
        amt=min(1,(abs(a)+.45*abs(b))/90)
        # Free wrists; turn the forearm up and leave a visible elbow.
        el=shift(el,-s*1.2*amt,2.7*amt)
        h=shift(h,-s*2.75*amt,-1.4*amt)
    elif k in ('walk-left','walk-right','peek-around'):
        el=shift(el,s*min(1,abs(a)/6)*1.45,0)
        h=shift(h,0,-min(1,abs(a)/11)*1.7)
    elif k in ('basket','fan','bloom','balloon','party','pancake','dandelion') and j:
        w=hold(t,.02,.235,.73,.977)
        if k=='basket':el,h,mode=target(w,116+1.05*wave,90+1.6*wave,102,95,'point',3)
        if k=='bloom':el,h,mode=target(w,114+.8*wave,99+wave,101,96,'grip',2)
        if k=='fan':el,h,mode=target(w,115+1.6*wave,97+wave,102,95,'grip',2)
        if k=='dandelion':
            sip=hold(t,.283,.415,.61,.753)
            el,h,mode=target(w,116-2*sip,101+1.7*sip+wave,101,97,'grip',2)
        if k=='balloon':
            rise=hold(t,.245,.403,.639,.776)
            el,h,mode=target(w,114+3*rise,84-8*rise,104,92-4*rise,'grip',4)
        if k=='party':
            bang=pulse(t,.24,.27)
            el,h,mode=target(w,112+5*bang,97-12*bang,102,96-4*bang,'grip',3)
        if k=='pancake':
            toss=pulse(t,.173,.198)+pulse(t,.678,.172)
            el,h,mode=target(w,110+3*toss,104-12*toss,100,97,'grip',3)
    elif k=='cotton' and j:
        w=hold(t,.02,.235,.73,.977)
        bite=hold(t,.298,.418,.615,.748)
        el,h,mode=target(w,114-24.7*bite+x,105-(9.25+3.7*ease(t,.42,.52))*bite+y,103+hx,95+ch,'grip',3,False)
    elif k=='solo' and j:
        w=hold(t,.02,.235,.73,.977)
        el,h,mode=target(w,92.7,92+.68*wave,102,94,'grip',3)
    elif k=='shades' and j:
        w=pulse(t,.21,.337)+pulse(t,.59,.34)
        el,h,mode=target(w,106.5,68.5,105,83,'rest',7)
    elif k in ('ribbon','dance','solo'):
        bend=min(1,abs(a)/58)
        el=shift(el,-1.3*s*bend,2.2*bend)
        h=shift(h,-1.2*s*bend,-1.2*bend)
        if k=='ribbon' and j and hold(t,.02,.235,.73,.977)>.54:mode='grip'
    el,h=fit_arm(sh,el,h,j,k)
    return el,h,mode
