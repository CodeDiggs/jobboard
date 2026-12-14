#!/usr/bin/env python3
"""Original painterly motion study. Python + NumPy + OpenCV + Pillow + FFmpeg.
Render: python render.py [output.mp4]. World map uses Natural Earth lowres public-domain polygons.
"""
import os, sys, math, json, subprocess, wave
from pathlib import Path
import numpy as np, cv2
cv2.setNumThreads(1)
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d
from scipy.signal import resample_poly
ROOT=Path(__file__).resolve().parent
W,H,FPS=960,540,24
DURATION=30
OUT=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'ijobboard_motion_v1.mp4'
CFG=json.loads((ROOT/'destinations.json').read_text())
S=CFG['destinations']
PI=np.pi
rng=np.random.default_rng(104)
FONT='/usr/share/fonts/truetype/lato/Lato-Bold.ttf'
REG='/usr/share/fonts/truetype/lato/Lato-Regular.ttf'
def smooth(x):
    x=np.clip(x,0,1);return x*x*(3-2*x)
def mix(a,b,t):return a*(1-t)+b*t
def rgb(v): return tuple(int(x) for x in v)
def composite(img, sprite, x,y, w=None,h=None):
    if w is not None: sprite=cv2.resize(sprite,(max(1,int(w)),max(1,int(h))),interpolation=cv2.INTER_LINEAR)
    x,y=int(x),int(y);hh,ww=sprite.shape[:2]; x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+ww),min(H,y+hh)
    if x1<=x0 or y1<=y0:return
    s=sprite[y0-y:y1-y,x0-x:x1-x]; a=s[:,:,3:4].astype(np.float32)/255
    img[y0:y1,x0:x1]=(img[y0:y1,x0:x1]*(1-a)+s[:,:,:3]*a).astype(np.uint8)
def txt_sprite(text,size,color=(248,240,217),font=FONT,stroke=0):
    f=ImageFont.truetype(font,size); b=f.getbbox(text,stroke_width=stroke); im=Image.new('RGBA',(b[2]-b[0]+8,b[3]-b[1]+8));d=ImageDraw.Draw(im);d.text((4-b[0],4-b[1]),text,font=f,fill=(*color,255),stroke_width=stroke,stroke_fill=(36,48,49,255));return np.array(im)
# Art direction: muted warm palette, softly modeled shapes, brush-like gradients.
X,Y=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(H,dtype=np.float32))
horizon=H*.49
sky_t=np.clip(Y/horizon,0,1)[...,None]
sky=mix(np.array([103,153,171]),np.array([246,211,172]),sky_t)
sun=np.exp(-((X-W*.23)**2+(Y-H*.37)**2)/(2*(H*.14)**2))
sky+=sun[...,None]*np.array([20,13,1]); sky=np.clip(sky,0,255)
# Broad hand-painted cloud bands, with coherent positions.
for cx,cy,sx,sy,a in [(110,100,160,13,.25),(340,66,110,11,.23),(700,117,170,15,.35),(850,73,140,12,.2),(480,187,190,8,.24)]:
    p=np.exp(-((X-cx)/sx)**2-((Y-cy)/sy)**2)*a
    sky=mix(sky,np.array([246,227,203]),p[...,None])
base=np.clip(sky,0,255).astype(np.uint8)
waterY=np.maximum(0,(Y-horizon)/(H-horizon)); ocean=Y>=horizon
water_grad=mix(np.array([113,162,166]),np.array([32,86,104]),waterY[...,None])
# Per-pixel waves move in perspective, not a still background.
wx=X/(.24+waterY*2.9); wy=np.log(.045+waterY)*32
water_ref=np.exp(-((X-W*.23)/(40+waterY*170))**2)
def background(t):
    q=wx*.033+wy*.62+t*1.9+1.8*np.sin(X*.013+wy*.08+t*.23)
    h=np.sin(q)+.55*np.sin(wx*.064-wy*.9-t*2.6)+.3*np.sin(wx*.14+wy*1.4+t*3.6)
    crest=np.maximum(0,h-1.15)**2
    wave_col=water_grad+h[...,None]*np.array([6,9,9])+crest[...,None]*(np.array([66,77,74])+water_ref[...,None]*np.array([50,27,0]))
    im=base.copy();im[ocean]=np.clip(wave_col[ocean],0,255).astype(np.uint8)
    cv2.line(im,(0,int(horizon)),(W,int(horizon)),(165,185,177),1,cv2.LINE_AA)
    return im
# Earth texture: real geographic outlines + painted terrain colors. Cached for rerender.
texfile=ROOT/'earth_texture.png'
if not texfile.exists():
    import glob, geopandas as gpd
    paths=glob.glob('/opt/pyvenv/lib/python*/site-packages/pyogrio/tests/fixtures/naturalearth_lowres/naturalearth_lowres.shp')
    if not paths: raise RuntimeError('Supply earth_texture.png or Natural Earth lowres shapefile')
    gdf=gpd.read_file(paths[0]); tw,th=2048,1024
    mask=np.zeros((th,tw),np.uint8)
    for geom in gdf.geometry:
        polys=[geom] if geom.geom_type=='Polygon' else list(geom.geoms)
        for p in polys:
            coords=np.asarray(p.exterior.coords); xy=np.column_stack(((coords[:,0]+180)/360*(tw-1),(90-coords[:,1])/180*(th-1))).astype(np.int32)
            cv2.fillPoly(mask,[xy],255)
    U,V=np.meshgrid(np.linspace(-PI,PI,tw),np.linspace(PI/2,-PI/2,th));n=np.sin(U*19+np.cos(V*23))*np.sin(V*35+U*7)*.5+np.sin(U*5-V*11)*.5
    lat=np.abs(V)/(PI/2); dry=np.exp(-((lat-.29)/.13)**2)*(.5+.5*np.sin(U*3+1))
    land=mix(np.array([84,144,105]),np.array([202,171,112]),dry[...,None]);land+=n[...,None]*np.array([22,19,10]);land=mix(land,np.array([223,230,213]),smooth((lat-.73)/.22)[...,None])
    sea=np.zeros_like(land)+np.array([57,121,155]);sea+=n[...,None]*np.array([9,13,13]);sea=mix(sea,np.array([109,166,177]),smooth((lat-.55)/.45)[...,None]*.5)
    shore=cv2.GaussianBlur(mask,(9,9),2).astype(float)/255; texture=mix(sea,land,shore[...,None]);cv2.imwrite(str(texfile),cv2.cvtColor(np.clip(texture,0,255).astype(np.uint8),cv2.COLOR_RGB2BGR))
tex=cv2.cvtColor(cv2.imread(str(texfile)),cv2.COLOR_BGR2RGB); TH,TW=tex.shape[:2]
N=512
GX,GY=np.meshgrid(np.linspace(-1,1,N,dtype=np.float32),np.linspace(1,-1,N,dtype=np.float32));rr=GX*GX+GY*GY;GZ=np.sqrt(np.maximum(0,1-rr));GM=rr<=1
lon0=np.arctan2(GX,GZ);lat0=np.arcsin(np.clip(GY,-1,1)); latind=np.clip(((PI/2-lat0)/PI*(TH-1)).astype(np.int32),0,TH-1)
light=np.clip(.72+.4*(-GX*.48+GY*.55+GZ*.66),.42,1.14); rim=np.clip(1-GZ,0,1)**2*.25
alpha=np.clip((1-np.sqrt(rr))*N*.45,0,1)*255
cloudbase=(np.sin(lon0*12+lat0*21)+np.sin(lon0*23-lat0*12)+np.sin(lon0*6+lat0*38))
def globe(view,t):
    ui=(((lon0+view+PI)%(2*PI))/(2*PI)*(TW-1)).astype(np.int32)
    col=tex[latind,ui].astype(np.float32)
    cl=np.clip((np.sin((lon0+view)*12+lat0*21+t*.09)+np.sin((lon0+view)*23-lat0*12)+np.sin((lon0+view)*6+lat0*38)-1.55)*.14,0,.24)
    col=mix(col,np.array([228,237,229]),cl[...,None]);col*=light[...,None];col=mix(col,np.array([183,219,218]),rim[...,None]);return np.dstack((np.clip(col,0,255),alpha)).astype(np.uint8)
# Shell artwork: irregular layered fan, pearly gradient, curved growth lines.
def shell_sprite(lid=True):
    sw,sh=900,460 if lid else 235
    xx,yy=np.meshgrid(np.linspace(-1,1,sw),np.linspace(0,1,sh)); mask=np.zeros((sh,sw),np.uint8)
    u=np.linspace(-1,1,300); scallop=.013*np.sin(u*36)+.007*np.sin(u*69)+.018*np.sin(u*16)
    if lid:
        top=.055+.84*(np.abs(u)**2.6)+scallop;bottom=.98+.013*np.cos(u*PI/2)
    else:
        top=.08+.14*np.cos(u*PI)+scallop;bottom=.15+.78*(1-u*u)**.65+.024*np.sin(u*30)
    poly=np.vstack([np.column_stack(((u+1)*.5*(sw-1),top*(sh-1))),np.column_stack(((u[::-1]+1)*.5*(sw-1),bottom[::-1]*(sh-1)))])
    cv2.fillPoly(mask,[poly.astype(np.int32)],255,lineType=cv2.LINE_AA)
    rad=np.sqrt((xx*.88)**2+((yy-(.95 if lid else .08))*1.04)**2); ang=np.arctan2(xx, (1-yy+.11) if lid else (yy+.15))
    grain=np.sin(rad*73+np.sin(ang*19)*2)+.5*np.sin(rad*137+np.sin(ang*37));flute=np.sin(ang*30+.4*np.sin(rad*13))
    if lid:
        glow=np.exp(-((xx+.25)*1.5)**2-((yy-.41)*2.8)**2); c=mix(np.array([142,112,108]),np.array([248,224,199]),glow[...,None]*.82+.12);c+=np.sin(xx*8+yy*7)[...,None]*np.array([3,12,14]);edge=np.exp(-((rad-.87)/.095)**2);c=mix(c,np.array([173,130,102]),edge[...,None]*.60)
    else:
        glow=np.exp(-((yy-.2)/.25)**2);c=mix(np.array([112,86,79]),np.array([231,200,170]),glow[...,None]*.82);c+=np.cos(xx*8+yy*4)[...,None]*np.array([9,8,4])
    c+=grain[...,None]*np.array([8,7,6])+flute[...,None]*np.array([9,7,5]);c=np.clip(c,0,255).astype(np.uint8)
    # Fine highlighted rim traced along upper edge.
    pts=np.column_stack(((u+1)*.5*(sw-1),top*(sh-1))).astype(np.int32);cv2.polylines(c,[pts],False,(246,224,195),5,cv2.LINE_AA)
    return np.dstack((c,mask))
LID=shell_sprite(True);BASE=shell_sprite(False)
# Car sprite: deliberately small stylized three-quarter side view; editable object.
def car_sprite():
    im=Image.new('RGBA',(180,100));d=ImageDraw.Draw(im)
    d.ellipse((15,73,165,91),fill=(20,36,40,75));d.rounded_rectangle((14,47,168,78),radius=11,fill=(170,81,58),outline=(66,57,55),width=3)
    d.polygon([(37,49),(53,24),(113,24),(139,49)],fill=(205,124,82),outline=(83,70,61),width=3)
    d.polygon([(55,29),(79,29),(79,47),(44,47)],fill=(115,163,169));d.polygon([(85,29),(111,29),(130,47),(85,47)],fill=(104,151,162));d.line((85,28,85,47),fill=(232,171,112),width=3)
    d.rounded_rectangle((145,52,166,59),radius=3,fill=(250,228,172));d.rectangle((15,53,26,62),fill=(236,119,88))
    for x in [46,136]:d.ellipse((x-15,64,x+15,94),fill=(40,51,53),outline=(27,42,45),width=2);d.ellipse((x-7,72,x+7,86),fill=(173,178,168))
    d.line((27,51,148,51),fill=(247,186,133),width=2);return np.array(im)
CAR=car_sprite()
def lat(lon):return .18+.27*np.sin(1.35*lon+.8)+.09*np.sin(3.1*lon-.7)
def project(lon,view,cx,cy,r,lift=0):
    la=lat(lon);d=lon-view;cl=np.cos(la);return cx+(r+lift)*np.sin(d)*cl,cy-(r+lift)*np.sin(la),np.cos(d)*cl

def sign_sprite(name, direction=1):
    f=ImageFont.truetype(FONT,21);b=f.getbbox(name); w=b[2]+42;h=36
    im=Image.new('RGBA',(w+4,h+4));d=ImageDraw.Draw(im)
    p=[(2,2),(w-18,2),(w+1,h/2),(w-18,h+1),(2,h+1)] if direction>0 else [(w+1,2),(20,2),(2,h/2),(20,h+1),(w+1,h+1)]
    d.polygon(p,fill=(42,105,107),outline=(244,230,192),width=3);d.text((10 if direction>0 else 23,6),name,font=f,fill=(250,239,213));return np.array(im)
SIGNS=[sign_sprite(a['label']) for a in S]
TITLE=[txt_sprite('The world is your job market.',43),txt_sprite('Where would you like to work?',30,font=REG),txt_sprite('iJobBoard.com',35,color=(241,203,142))]
# Editable timeline; moving camera follows car while the Earth rotates.
START_LON=-1.9; SPEED=.345
SIGN_TIMES=[11.1,13.7,16.3,18.9,21.5]
SIGN_LONS=[START_LON+SPEED*(v-10)+.44 for v in SIGN_TIMES]
def frame(t):
    im=background(t)
    emerge=smooth((t-.65)/4.35);open_amt=smooth((t-5)/5); zoom=smooth((t-9.6)/2.3)*(1-smooth((t-23)/4))
    r=mix(143,245,zoom);cx=W*.52;cy=mix(246,300,zoom)+225*(1-emerge);hinge=cy+r*.78
    sw=r*3.00; lid_h=r*(.40+1.72*open_amt);base_h=r*.82
    # Soft contact shadow and ripples.
    if emerge>0:
        ol=im.copy();cv2.ellipse(ol,(int(cx),int(min(H-6,hinge+base_h*.52))), (int(sw*.52),int(r*.17)),0,0,360,(31,74,85),-1,cv2.LINE_AA);im=cv2.addWeighted(ol,.3*emerge,im,1-.3*emerge,0)
    # Open rear lid, sphere, road, signs and car are independently animated.
    if t>=5:
        composite(im,LID,cx-sw/2,hinge-lid_h,sw,lid_h)
        vis=smooth((t-5.15)/3.1)
        gr=r*(.78+.22*vis);gcy=cy+(1-vis)*r*.62
        carlon=START_LON+SPEED*(t-10);view=carlon+.48+.13*np.sin((t-10)*.57) if t>=10 else mix(-2.0,START_LON+.48,smooth((t-7)/3))
        if vis>.01:
            composite(im,globe(view,t),cx-gr,gcy-gr,gr*2,gr*2)
            # Asphalt road follows sphere surface. Draw back to front visible segments only.
            p=np.linspace(view-1.56,view+1.56,170);px,py,pz=project(p,view,cx,gcy,gr,gr*.016)
            road_width=gr*.105
            for color,extra in [((215,199,160),4),((82,98,99),0)]:
                for j in range(len(p)-1):
                    if pz[j]>.06 and pz[j+1]>.06:
                        p1=(int(px[j]),int(py[j]));p2=(int(px[j+1]),int(py[j+1]));width=max(2,int(road_width*(.26+.74*pz[j])))
                        cv2.line(im,p1,p2,color,width+extra,cv2.LINE_AA)
            for j in range(0,len(p)-3,8):
                if pz[j]>.09 and pz[j+3]>.09:cv2.line(im,(int(px[j]),int(py[j])),(int(px[j+3]),int(py[j+3])),(242,212,147),max(1,int(gr*.012*pz[j])),cv2.LINE_AA)
            if t>=9.3:
                for i,(tm,sl,sp) in enumerate(zip(SIGN_TIMES,SIGN_LONS,SIGNS)):
                    sx,sy,sz=project(sl,view,cx,gcy,gr,gr*.032);delta=sl-carlon
                    if sz<.15 or t<tm-.65 or delta< -1.1 or delta>1.2:continue
                    grow=smooth((t-(tm-.65))/.73);scale=(.53+.47*sz)*mix(.68,1.05,zoom);rise=gr*.23*grow;postx=int(sx);posty=int(sy-gr*.045);top=int(posty-rise)
                    cv2.line(im,(postx,posty),(postx,top),(53,76,75),max(2,int(5*scale)),cv2.LINE_AA)
                    cv2.line(im,(postx-1,posty),(postx-1,top),(189,199,176),1,cv2.LINE_AA)
                    if grow>.10:composite(im,sp,postx-sp.shape[1]*scale/2,top-sp.shape[0]*scale*grow,sp.shape[1]*scale,sp.shape[0]*scale*grow)
                x,y,z=project(carlon,view,cx,gcy,gr,gr*.04);x2,y2,_=project(carlon+.025,view,cx,gcy,gr,gr*.04)
                cw=gr*.24*(.75+.25*z);ch=cw*CAR.shape[0]/CAR.shape[1];angle=math.degrees(math.atan2(y2-y,x2-x));rot=cv2.getRotationMatrix2D((CAR.shape[1]/2,CAR.shape[0]/2),-angle,1);car=cv2.warpAffine(CAR,rot,(CAR.shape[1],CAR.shape[0]),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
                composite(im,car,x-cw/2,y-ch*.89,cw,ch)
    # Closed top is foreground until opening. Bottom shell is a separate layer.
    composite(im,BASE,cx-sw/2,hinge-base_h*.24,sw,base_h)
    if t<5:
        composite(im,LID,cx-sw/2,hinge-lid_h,sw,lid_h)
    # During emergence, front waves occlude underwater portion.
    if t<5:
        water=background(t);waterline=int(H*.84); fade=np.clip((Y-waterline+9)/18,0,1)*(.98-.10*emerge);im=(im*(1-fade[...,None])+water*fade[...,None]).astype(np.uint8)
    # Cascading water droplets follow gravity; specular streaks against shell.
    if .8<t<10.8:
        amount=(1-smooth((t-8.4)/2.4))*emerge
        for i in range(24):
            dx=(i/23-.5)*sw*.94;phase=((t*.88+i*.173)%1);start=hinge+base_h*.17+base_h*.55*(1-(dx/(sw*.5))**2);yy=start+phase*phase*r*.57;xx=cx+dx+np.sin(i*17+t)*3
            if amount>.12 and yy<H:
                col=rgb(mix(np.array([81,142,157]),np.array([230,237,215]),amount*.8));cv2.line(im,(int(xx),int(yy)),(int(xx+1),int(yy+3+phase*8)),col,1,cv2.LINE_AA)
    # Warm color grading and subtle edge vignette.
    vig=np.clip(1-.15*((X-W*.5)/(W*.58))**2-.11*((Y-H*.46)/(H*.7))**2,.70,1)
    im=(im*vig[...,None]).astype(np.uint8)
    if t>=27:
        a=smooth((t-27)/.48);im=(im*(1-.56*a)).astype(np.uint8)
        for sp,yy in zip(TITLE,[H*.29,H*.44,H*.59]):
            z=sp.copy();z[:,:,3]=(z[:,:,3]*a).astype(np.uint8);composite(im,z,(W-z.shape[1])/2,yy)
    return im
# Original generated soundscape and placeholder British synthetic narration.
def make_audio():
    sr=24000;n=sr*DURATION;tt=np.arange(n)/sr;rrng=np.random.default_rng(52)
    white=rrng.normal(0,1,n);low=gaussian_filter1d(white,15);surf=gaussian_filter1d(white,2.1);ocean=(low*2.1+surf*.36)*(.45+.5*(.5+.5*np.sin(tt*1.38))**2)*.25
    music=np.zeros(n);chords=[(130.81,164.81,196),(110,130.81,164.81),(87.31,130.81,174.61),(98,146.83,196),(130.81,164.81,196)]
    for i,ch in enumerate(chords):
        start=4.0+i*4.7;mask=(tt>=start)&(tt<start+6.4);u=tt[mask]-start;env=np.sin(np.pi*np.clip(u/6.4,0,1))**1.1
        for f in ch:
            tone=sum(np.sin(2*PI*f*k*u+0.2*np.sin(u*3.8+k))/k**1.6 for k in (1,2,3,4));music[mask]+=tone*env*.014
    build=smooth((tt-4)/18)*(1-.56*smooth((tt-23)/.7));audio=ocean+music*build
    for tm in SIGN_TIMES:
        u=tt-tm;mask=(u>=0)&(u<.45);audio[mask]+=.028*np.sin(2*PI*590*u[mask])*np.exp(-u[mask]*13)
    voice_lines=[(.45,"Ever dreamed of seeing the world, but thought you couldn't afford it?",4.65),(5.35,"What if your next job could take you there?",3.9),(10.25,"Somewhere you've always wanted to go.",3.4),(16.4,"Or somewhere you've never even considered.",4.0),(23.3,"The world is your job market.",2.65),(26.0,"Where would you like to work?",2.0),(28.25,"I Job Board dot com.",1.55)]
    for i,(start,line,dur) in enumerate(voice_lines):
        dest=ROOT/f'_voice{i}.wav';subprocess.run(['espeak','-v','en-gb','-p','33','-s','157','-w',str(dest),line],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        with wave.open(str(dest),'rb') as f: orig=f.getframerate();v=np.frombuffer(f.readframes(f.getnframes()),dtype=np.int16).astype(float)/32768
        v=resample_poly(v,sr,orig);v=v[:len(v)-int(sr*.08)];target=int(sr*dur)
        if len(v)>target:v=np.interp(np.linspace(0,len(v)-1,target),np.arange(len(v)),v)
        ix=int(start*sr);length=min(len(v),n-ix);v=v[:length];fade=min(250,length//2);v[:fade]*=np.linspace(0,1,fade);v[-fade:]*=np.linspace(1,0,fade);audio[ix:ix+length]*=.58;audio[ix:ix+length]+=v*.62;dest.unlink()
    audio=np.tanh(audio*1.1);p=ROOT/'soundscape.wav'
    with wave.open(str(p),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(audio,-1,1)*32767).astype(np.int16).tobytes())
    return p
def render_index(i):
    return frame(i/FPS).tobytes()
if __name__=='__main__':
    if '--preview' in sys.argv:
        for t in [2.5,5,8,11.5,14.3,17,20,22.1,25,28.5]:cv2.imwrite(str(ROOT/f'preview-{t}.jpg'),cv2.cvtColor(frame(t),cv2.COLOR_RGB2BGR))
        sys.exit(0)
    audio=make_audio();cmd=['ffmpeg','-y','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(audio),'-c:v','libx264','-preset','fast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-t','30','-movflags','+faststart',str(OUT)]
    p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    from multiprocessing import Pool
    with Pool(4) as pool:
        for i,data in enumerate(pool.imap(render_index,range(FPS*DURATION),chunksize=2)):
            p.stdin.write(data)
            if i%(FPS*5)==0:print(f'{i/FPS:.0f}s rendered',flush=True)
    p.stdin.close();assert p.wait()==0
    print(OUT,flush=True)
