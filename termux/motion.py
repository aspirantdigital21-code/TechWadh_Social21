"""InfoReel 5.2.0: isolated procedural motion-graphics renderer.
AI supplies only constrained data; no executable code, network calls, or fake vendor UIs.
"""
import argparse
import bisect
import fcntl
import functools
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import wave
import unicodedata

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    PIL_ERROR=None
except ImportError as error:
    PIL_ERROR=error
import render as legacy
import premium

VERSION = "5.2.0"
W,H,FPS = 720,1280,25
TYPES = {"hero","flow","metrics","comparison","checklist","form","timeline","message","calendar","spotlight"}
THEMES = {
    "tech": ("#DCEFFC","#F3F8FC","#102C4C","#1768EA","#536C89","#DDEBFA"),
    "finance": ("#DCF3E9","#F2FAF6","#12382D","#087D58","#567668","#DCEFE5"),
    "news": ("#E9EAF3","#F8F8FC","#282D43","#6551C9","#656C84","#E8E6F8"),
    "sport": ("#EAF0DC","#F9FBF1","#263822","#527F16","#65764E","#E5EED4"),
    "lifestyle": ("#F4E6DE","#FFF8F4","#462F37","#B4535D","#887074","#F2E2E4"),
}
ENG = re.compile(r"[\x20-\x7e€£₹→✓–—’‘“”·]+")
def atomic(path, content):
    """Atomically publish status and metadata in the same filesystem."""
    p = Path(path); tmp = p.with_name(p.name+".motion.tmp")
    tmp.write_text(content,encoding="utf-8"); tmp.replace(p)
def dump(path, obj): atomic(path, json.dumps(obj, ensure_ascii=False, indent=2))
def get(path, default=None):
    try:return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError,ValueError):return default
def clean(v, maxlen=100):
    # Motion graphic labels are English; Hindi is handled by libass below.
    if not isinstance(v,str):return ""
    s=" ".join(v.split())
    return s if len(s)<=maxlen and ENG.fullmatch(s) else ""
def field(v, key, n=100):
    return clean(v.get(key),n) if isinstance(v,dict) else ""
def theme_for(plan):
    c=str(plan.get("category","")).upper()
    return "finance" if c in ("MONEY","FINANCE","BUSINESS") else "sport" if c=="SPORTS" else "tech" if c in ("TECH","AI","SCIENCE") else "lifestyle" if c in ("LIFE","ENTERTAINMENT","FOOD","TRAVEL") else "news"
def nums(v):
    return re.findall(r"(?<!\d)\d+(?:[,.]\d+)*(?!\d)",v)
def sourced(value, source):
    # Only numeric labels verbatim in the supplied source; never infer or count up through fake data.
    if not nums(value):return True
    a=re.sub(r"\s+"," ",source).casefold()
    b=re.sub(r"\s+"," ",value).casefold()
    return bool(re.search(r'(?<![\w])(?<![0-9][.,])'+re.escape(b)+r'(?![\w]|[.,][0-9])',a))
def normalize(plan, source):
    if not isinstance(plan,dict) or not isinstance(plan.get("scenes"),list) or not 1<=len(plan["scenes"])<=16:
        raise ValueError("Invalid motion plan")
    scenes=[]; notes=[]
    sensitive=str(plan.get("category","")).upper() in {"CRIME","HEALTH","MEDICAL","BREAKING","WAR"}
    for i,s in enumerate(plan["scenes"]):
        if not isinstance(s,dict) or not isinstance(s.get("line"),str) or not s["line"].strip() or len(s["line"])>300:
            raise ValueError("Invalid narration, scene "+str(i+1))
        m=s.get("motion"); m=m if isinstance(m,dict) else {}
        kind=m.get("type")
        kind=kind if isinstance(kind,str) and kind in TYPES else "spotlight"
        title=field(m,"title",62) or field(s,"caption_en",62) or "Key idea"
        sub=field(m,"subtitle",96)
        if not sourced(title,source):title="Key idea";notes.append(f"Scene {i+1}: ungrounded numeric title suppressed")
        if not sourced(sub,source):sub=""
        items=[]
        raw=m.get("items")
        for item in raw[:4] if isinstance(raw,list) else []:
            label=field(item,"label",44);value=field(item,"value",48);detail=field(item,"detail",66)
            if label and sourced(label,source) and sourced(value,source) and sourced(detail,source):
                items.append({"label":label,"value":value,"detail":detail})
            else:notes.append(f"Scene {i+1}: invalid/unsupported item omitted")
        # Synthetic interfaces should not imply evidence or actual access.
        if sensitive and kind in {"form","message","calendar","comparison","metrics"}:kind="spotlight"
        values=None
        if kind=="comparison":
            values=premium.comparison_values({"stat_style":"comparison","comparison_unit":field(m,"unit",20)},[(x["value"],x["label"]) for x in items],plan.get("category"))
            if values is None:kind="metrics"
        if kind=="timeline" and not premium.timeline_dates({"stat_style":"timeline"},[(x["value"],x["label"]) for x in items]):kind="checklist"
        if kind=="metrics":items=[x for x in items if x["value"] and nums(x["value"])]
        if kind in {"flow","checklist","timeline","metrics","comparison","calendar","form","message"} and not items:kind="spotlight"
        if kind=="flow" and len(items)<2:kind="checklist"
        if kind=="spotlight":items=items[:2]
        scenes.append({"type":kind,"title":title,"subtitle":sub,"items":items,"values":values,"line":s["line"],"index":i})
    return scenes,notes

@functools.lru_cache(maxsize=128)
def font(size,bold=False):
    name="DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    paths=[Path.home()/".local/share/fonts"/name,
           Path(os.environ.get("PREFIX","/usr"))/"share/fonts/truetype/dejavu"/name,
           Path("/usr/share/fonts/truetype/dejavu")/name,
           Path("/system/fonts")/("Roboto-Bold.ttf" if bold else "Roboto-Regular.ttf")]
    for p in paths:
        if p.is_file():return ImageFont.truetype(str(p),size)
    try:return ImageFont.truetype(name,size)
    except OSError:raise RuntimeError("Motion Studio needs DejaVu Sans or Android Roboto fonts")
def ease(x):x=max(0,min(1,x));return 1-(1-x)**3
def smooth(x):x=max(0,min(1,x));return x*x*(3-2*x)
def roundrect(d,b,r,fill,outline=None,width=1):
    d.rounded_rectangle(tuple(int(x) for x in b),radius=r,fill=fill,outline=outline,width=width)
def wrap(text,f,width):
    rows=[]; row=""
    for w in text.split():
        if f.getlength(w)>width:return []
        trial=(row+" "+w).strip()
        if row and f.getlength(trial)>width:rows.append(row);row=w
        else:row=trial
    if row:rows.append(row)
    return rows
def fit(d,s,box,size,color,bold=False,align="left",minsize=17,lines=2):
    if not s:return True
    x,y,w,h=box
    for n in range(size,minsize-1,-1):
        f=font(n,bold);rows=wrap(s,f,w)
        if rows and len(rows)<=lines and len(rows)*(n+5)<=h:
            lh=n+5;top=y+(h-len(rows)*lh)/2
            for i,r in enumerate(rows):
                left=x if align=="left" else x+(w-f.getlength(r))/2
                d.text((left,top+i*lh),r,font=f,fill=color,anchor="lt")
            return True
    # Keep numbers intact, not clipped or arbitrarily truncated.
    return False
def check(d,x,y,col,rad=14):
    d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=col)
    d.line([(x-6,y),(x-1,y+5),(x+7,y-5)],fill="white",width=3,joint="curve")
def arrow(d,x,y,col):
    d.line([(x-14,y),(x+14,y)],fill=col,width=4)
    d.line([(x+6,y-8),(x+14,y),(x+6,y+8)],fill=col,width=4,joint="curve")
def pointer(d,x,y,click,col):
    if click:
        r=int(8+28*click);d.ellipse((x-r,y-r,x+r,y+r),outline=col,width=3)
    d.polygon([(x,y),(x+3,y+28),(x+10,y+20),(x+19,y+32),(x+24,y+29),(x+15,y+17),(x+28,y+15)],fill="#172837",outline="#FFFFFF",width=2)
@functools.lru_cache(maxsize=5)
def background(theme):
    a,b,*_=THEMES[theme]
    aa=tuple(bytes.fromhex(a[1:]));bb=tuple(bytes.fromhex(b[1:]))
    im=Image.new("RGB",(W,H));d=ImageDraw.Draw(im)
    for y in range(H):
        t=y/H;col=tuple(int(i*(1-t)+j*t) for i,j in zip(bb,aa))
        d.line((0,y,W,y),fill=col)
    return im
def card(w,h,fill="#FFFFFF"):
    im=Image.new("RGBA",(w,h));d=ImageDraw.Draw(im)
    roundrect(d,(0,0,w-1,h-1),26,fill)
    return im
@functools.lru_cache(maxsize=32)
def shadow(w,h):
    im=Image.new("RGBA",(w+32,h+32));d=ImageDraw.Draw(im)
    roundrect(d,(16,11,w+15,h+10),28,(22,42,70,42))
    return im.filter(ImageFilter.GaussianBlur(12))
def place(im,panel,x,y,p=1):
    if p<=0:return
    x=int(x);y=int(y+(1-ease(p))*25)
    if p<1:
        panel=panel.copy();panel.putalpha(panel.getchannel("A").point(lambda a:int(a*ease(p))))
    sh=shadow(*panel.size);im.paste(sh,(x-16,y-5),sh)
    im.paste(panel,(x,y),panel)
def small_icon(d,x,y,kind,col,light):
    roundrect(d,(x,y,x+58,y+58),15,light)
    if kind=="flow":
        d.rounded_rectangle((x+13,y+16,x+45,y+43),radius=4,outline=col,width=3);d.line((x+13,y+24,x+45,y+24),fill=col,width=3)
    elif kind=="metric":
        for i,h in enumerate((11,18,27)):roundrect(d,(x+12+i*12,y+45-h,x+19+i*12,y+45),3,col)
    elif kind=="check":check(d,x+29,y+29,col,15)
    else:
        d.ellipse((x+19,y+19,x+39,y+39),outline=col,width=3)
        d.line([(x+29,y+9),(x+29,y+16)],fill=col,width=3);d.line([(x+29,y+42),(x+29,y+49)],fill=col,width=3)
def metric_text(value,r):
    # A reveal animation, not a claimed historic/live measurement.
    # Preserve the exact sourced string (including unit) at completion.
    if r>=.999:return value
    m=re.fullmatch(r"([0-9]+)([ ]+[A-Za-z%]+)",value)
    if not m:return value
    return str(round(int(m.group(1))*r))+m.group(2)

def reveal(p,i,n):
    return max(0,min(1,(p-(.08+i*.56/max(1,n)))/.20))
def draw_scene(s, theme, progress, global_t, title, handle="", intro=False, clipframe=None, clipended=False):
    _,_,ink,accent,muted,light=THEMES[theme]
    p=max(0,min(1,progress)); im=background(theme).copy()
    # Ambient moving shapes, safely behind foreground.
    overlay=Image.new("RGBA",(W,H)); od=ImageDraw.Draw(overlay)
    for j,(x,y,r) in enumerate([(48,210,55),(660,143,90),(625,940,132),(65,1150,92),(524,1220,47)]):
        yy=y+math.sin(global_t*.35+j)*15;xx=x+math.cos(global_t*.3+j)*11
        od.ellipse((xx-r,yy-r,xx+r,yy+r),fill=(255,255,255,30),outline=(255,255,255,100),width=2)
    im.paste(overlay,(0,0),overlay)
    d=ImageDraw.Draw(im)
    if handle:fit(d,handle,(48,45,550,37),23,muted,True,lines=1)
    # A reserved upper headline; no overlap with the visual panel or subtitles.
    fit(d,title if intro else s["title"],(54,112,612,145),52 if intro else 45,ink,True,"center",22,3)
    if s.get("subtitle"):fit(d,s["subtitle"],(74,261,572,73),25,muted,False,"center",18,2)
    kind=s["type"];items=s["items"];n=len(items)
    if intro:
        panel=card(586,370);q=ImageDraw.Draw(panel)
        shown=items[:3]
        if not shown:shown=[{"label":s["title"],"detail":s.get("subtitle",""),"value":""}]
        step=min(104,280//len(shown))
        start=(370-step*len(shown))//2
        for j,item in enumerate(shown):
            yy=start+j*step;small_icon(q,38,yy,"flow" if j%2==0 else "check",accent,light)
            fit(q,item["label"],(121,yy,425,40),31,ink,True,minsize=19,lines=2)
            fit(q,item["value"] or item["detail"],(121,yy+41,425,44),22,muted,minsize=16,lines=2)
        place(im,panel,67,384,ease(p*2))
    elif kind=="clip":
        panel=card(600,612);q=ImageDraw.Draw(panel)
        fit(q,"Provided footage",(26,14,548,43),23,muted,True,lines=1)
        if clipframe is not None:
            panel.paste(clipframe,(38,64))
        else:
            roundrect(q,(38,64,562,574),12,light)
            fit(q,"Clip ended" if clipended else "Provided footage",(58,220,484,130),38,ink,True,"center")
        place(im,panel,60,350,ease(p*5))
    elif kind=="flow":
        step= max(117,min(166,600//n));total=n*step; y=345+(620-total)//2
        for j,item in enumerate(items):
            r=reveal(p,j,n); panel=card(554,step-21);q=ImageDraw.Draw(panel)
            small_icon(q,24,22,"flow",accent,light)
            fit(q,item["label"],(105,14,421,43),30,ink,True,lines=1)
            fit(q,item["detail"] or item["value"],(105,60,420,step-86),22,muted,False,minsize=16,lines=2)
            place(im,panel,83,y+j*step,r)
            if j<n-1 and r>.8:
                yy=y+(j+1)*step-11;d=ImageDraw.Draw(im)
                d.line((360,yy-8,360,yy+13),fill=accent,width=3);d.polygon([(354,yy+7),(366,yy+7),(360,yy+16)],fill=accent)
    elif kind in {"metrics","comparison"}:
        panel=card(600, min(570,135+n*103));q=ImageDraw.Draw(panel)
        fit(q,"Comparison" if kind=="comparison" else "Key figures",(28,24,540,53),28,muted,True,lines=1)
        for j,item in enumerate(items):
            yy=94+j*103;r=ease(reveal(p,j,n))
            if r<=0:continue
            fit(q,item["label"],(28,yy,300,50),27,ink,True)
            fit(q,metric_text(item["value"],r) if kind=="metrics" else item["value"],(335,yy,235,50),35,accent,True,"center",18,2)
            if kind=="comparison":
                maxv=max(s["values"]);ratio=s["values"][j]/maxv
                roundrect(q,(30,yy+59,568,yy+72),7,light)
                if ratio*r>0:roundrect(q,(30,yy+59,max(31,30+int(538*ratio*r)),yy+72),6,accent)
            else:roundrect(q,(28,yy+62,572,yy+64),1,light)
        place(im,panel,60,365+(550-panel.height)//2,ease(p*4))
    elif kind=="calendar":
        panel=card(600,510);q=ImageDraw.Draw(panel)
        fit(q,"Schedule",(30,20,540,54),30,ink,True,lines=1)
        for j,item in enumerate(items):
            r=ease(reveal(p,j,n))
            if r<=0:continue
            x=26+(j%2)*280;yy=92+(j//2)*196
            roundrect(q,(x,yy,x+268,yy+182),18,light)
            fit(q,item["value"] or item["label"],(x+16,yy+15,236,55),30,accent,True,lines=2)
            if item["value"]:fit(q,item["label"],(x+16,yy+74,236,50),25,ink,True,lines=2)
            fit(q,item["detail"],(x+16,yy+125,236,47),19,muted,lines=2)
        place(im,panel,60,380,ease(p*4))
    elif kind=="message":
        panel=card(600, min(590,101+n*115));q=ImageDraw.Draw(panel)
        fit(q,"Illustrative conversation",(28,18,540,44),23,muted,True,lines=1)
        for j,item in enumerate(items):
            r=ease(reveal(p,j,n));yy=72+j*115
            if r<=0:continue
            x=30 if j%2==0 else 100
            roundrect(q,(x,yy,x+470,yy+101),18,light if j%2==0 else "#F1F6F8")
            fit(q,item["label"],(x+17,yy+8,436,31),21,accent,True,lines=1)
            v=item["value"] or item["detail"]
            fit(q,v[:int(len(v)*r)],(x+17,yy+43,436,49),25,ink,lines=2)
        place(im,panel,60,360+(590-panel.height)//2,ease(p*4))
    elif kind in {"checklist","timeline"}:
        panel=card(600, min(630,115+n*117));q=ImageDraw.Draw(panel)
        # Calendar layout is a schedule illustration, not generated dates.
        fit(q,{"checklist":"Steps","timeline":"Timeline","calendar":"Schedule"}[kind],(32,18,536,53),30,ink,True,lines=1)
        for j,item in enumerate(items):
            yy=90+j*117;r=ease(reveal(p,j,n))
            if r<=0:continue
            roundrect(q,(24,yy,576,yy+104),17,light)
            if kind=="checklist":check(q,56,yy+52,accent)
            else:
                fit(q,item["value"] or item["detail"],(36,yy+10,150,84),23,accent,True,"center",16,2)
            x=90 if kind=="checklist" else 198
            fit(q,item["label"],(x,yy+13,558-x,42),28,ink,True,18,2)
            if kind=="checklist":fit(q,item["detail"] or item["value"],(x,yy+54,558-x,37),22,muted,False,minsize=16,lines=2)
            else:fit(q,item["detail"],(x,yy+54,558-x,37),20,muted,False,minsize=16,lines=2)
        place(im,panel,60,356+(600-panel.height)//2,ease(p*4))
    elif kind=="form":
        panel=card(600, min(600,182+n*96));q=ImageDraw.Draw(panel)
        fit(q,"Illustrative interface",(29,18,540,40),23,muted,True,lines=1)
        q.line((28,70,572,70),fill=light,width=2)
        for j,item in enumerate(items):
            yy=84+j*96; r=ease(reveal(p,j,n))
            fit(q,item["label"],(30,yy,540,30),22,ink,True,lines=1)
            roundrect(q,(28,yy+34,572,yy+87),12,light,accent if .1<r<1 else None,2)
            value=item["value"] or item["detail"]
            typed=value[:int(len(value)*r)]
            fit(q,typed,(45,yy+38,508,43),25,ink,False,minsize=17,lines=1)
        yy=panel.height-77
        done=p>.83
        roundrect(q,(350,yy,572,yy+48),13,"#16845B" if done else accent)
        fit(q,"Demonstrated" if done else "Continue",(360,yy+3,202,42),24,"white",True,"center",16,1)
        x=60;y=346+(610-panel.height)//2
        place(im,panel,x,y,ease(p*4))
        if p>.20:
            xx=110+(x+430-110)*smooth((p-.55)/.25);py=y+95+(yy-95)*smooth((p-.55)/.25)
            pointer(ImageDraw.Draw(im),xx,py, max(0,1-abs(p-.83)/.09) if p>.74 else 0,accent)
    else: # hero / spotlight: a single relevant visual concept, not a photo.
        panel=card(600,440);q=ImageDraw.Draw(panel)
        small_icon(q,32,30,"metric" if n else "idea",accent,light)
        fit(q,items[0]["value"] if n and items[0]["value"] else (items[0]["label"] if n else s["title"]),(44,105,512,170),78 if n and items[0]["value"] else 50,ink,True,"center",23,3)
        desc=(items[0]["label"] if n and items[0]["value"] else (items[0]["detail"] if n else s["subtitle"]))
        fit(q,desc,(48,280,504,70),27,muted,False,"center",18,2)
        roundrect(q,(48,379,552,391),6,light)
        # Moving graphic accent, not a fake progress measurement.
        bx=48+int(346*ease(p*2));roundrect(q,(bx,379,bx+158,391),6,accent)
        place(im,panel,60,407,ease(p*4))
    # Captions are composited separately by libass in the reserved bottom lane.
    d=ImageDraw.Draw(im)
    # A clear caption lane with no bulky card; the pale background supplies contrast.
    # No filler labels, promotional branding, or false progress metrics.
    return im

ASS_HEADER="""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cap,Noto Sans Devanagari,42,&H00382917,&H00382917,&H00FFFFFF,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,60,60,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
def subtitles(scene,speech,total,times,theme):
    words=premium.clean(scene["line"]).split()
    if not words:return ASS_HEADER
    # Existing provider word timings if valid; otherwise duration-weighted estimates.
    weights=[max(2,premium.units(w)) for w in words]; sm=sum(weights);ends=[0]
    for w in weights:ends.append(ends[-1]+speech*w/sm)
    starts=ends[:-1]
    if times and len(times)==len(words):
        try:
            ts=[(float(a),float(b)) for a,b in times]
            if all(0<=a<b<=speech+.08 and (i==0 or a>=ts[i-1][0]) for i,(a,b) in enumerate(ts)):starts=[x[0] for x in ts];ends=[0]+[x[1] for x in ts]
        except (ValueError,TypeError):pass
    ac=THEMES[theme][3].lstrip("#");ac="&H"+ac[4:6]+ac[2:4]+ac[:2]+"&"
    normal="&H00382917&";out=ASS_HEADER;i=0
    while i<len(words):
        j=i+1
        while j<len(words) and j-i<5 and premium.units(" ".join(words[i:j+1]))<=18:j+=1
        chunk=words[i:j];fs=max(20,min(44,int(565/max(1,premium.units(" ".join(chunk))))))
        for k in range(i,j):
            def display(w):
                if premium.units(w)<=26:return w
                return w
            text=" ".join(("{\\c"+ac+"}"+display(w)+"{\\c"+normal+"}") if i+m==k else display(w) for m,w in enumerate(chunk))
            a=starts[k] if k else 0;b=starts[k+1] if k+1<len(words) else min(total,max(speech,ends[k+1]))
            if b>a:
                if premium.units(words[k])>26:
                    # Rare URLs/long unbroken words: reveal all fragments in
                    # sequence rather than forcing them outside the caption lane.
                    fragments=[];part=""
                    for ch in words[k]:
                        if part and premium.units(part+ch)>23 and not unicodedata.category(ch).startswith("M") and part[-1]!="\u094d":
                            fragments.append(part);part=""
                        part+=ch
                    if part:fragments.append(part)
                    for z,frag in enumerate(fragments):
                        st=a+(b-a)*z/len(fragments);en=a+(b-a)*(z+1)/len(fragments)
                        out+=f"Dialogue: 0,{premium.stamp(st)},{premium.stamp(en)},Cap,,0,0,0,,{{\\an5\\pos(360,1064)\\fs30\\c{ac}}}{frag}\n"
                else:
                    out+=f"Dialogue: 0,{premium.stamp(a)},{premium.stamp(b)},Cap,,0,0,0,,{{\\an5\\pos(360,1064)\\fs{fs}}}{text}\n"
        i=j
    return out

def ff(*args,cwd=None):
    return subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*map(str,args)],cwd=cwd,check=True,capture_output=True,text=True)
def encode_scene(path,scene,theme,title,handle,frames,speech,audio,times,preview,global_frame,intro=False,clip=None):
    folder=path.parent;ass=folder/"captions.ass"
    if not intro:ass.write_text(subtitles(scene,speech,frames/FPS,times,theme),encoding="utf-8")
    ow,oh=(540,960) if preview else (1080,1920)
    vf=f"scale={ow}:{oh}:flags=bicubic,setsar=1"
    # libass renders text at output resolution, not at the 720p compositing resolution.
    if not intro:vf+=",ass=captions.ass"
    args=["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","pipe:0","-i",str(audio),"-vf",vf,"-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","ultrafast" if preview else "veryfast","-crf","24" if preview else "20","-threads","2","-filter_threads","1","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-ar","48000","-ac","1","-t",str(frames/FPS),str(path)]
    with (folder/"encode.err").open("wb") as err:
        proc=subprocess.Popen(args,cwd=folder,stdin=subprocess.PIPE,stderr=err)
        decoder=None
        try:
            if clip:
                # On-device selected clip: keep complete framing and all marks,
                # discard source soundtrack, never loop or stretch source footage.
                decoder=subprocess.Popen(["ffmpeg","-nostdin","-v","error","-threads","1","-i",str(clip),"-an","-vf","fps=25,scale=524:510:force_original_aspect_ratio=decrease,pad=524:510:(ow-iw)/2:(oh-ih)/2:color=0x13283b,setsar=1","-filter_threads","1","-pix_fmt","rgb24","-f","rawvideo","pipe:1"],stdout=subprocess.PIPE,stderr=err)
            for f in range(frames):
                pic=None
                if decoder and decoder.stdout:
                    n=524*510*3;raw=decoder.stdout.read(n)
                    if len(raw)==n:pic=Image.frombytes("RGB",(524,510),raw)
                    elif f==0:raise ValueError("Cannot decode selected clip")
                im=draw_scene(scene,theme, f/max(1,frames-1), (global_frame+f)/FPS,title,handle,intro,pic,bool(clip and pic is None))
                proc.stdin.write(im.tobytes())
            proc.stdin.close()
            if proc.wait()!=0:raise RuntimeError("FFmpeg motion scene failed")
        except BaseException:
            if proc.poll() is None:proc.kill();proc.wait()
            if proc.stdin and not proc.stdin.closed:proc.stdin.close()
            raise RuntimeError("Motion scene encode failed: "+(folder/"encode.err").read_text(errors="replace")[-1200:])
        finally:
            if decoder:
                if decoder.stdout:decoder.stdout.close()
                if decoder.poll() is None:decoder.kill()
                decoder.wait()
def file_digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()
def generate(job,preview=False):
    if PIL_ERROR:raise RuntimeError("Pillow is missing; run termux/update.sh") from PIL_ERROR
    plan=get(job/"plan.json",{});source=(job/"article.txt").read_text(encoding="utf-8")
    scenes,notes=normalize(plan,source)
    clipmap=get(job/"motion_clips.json",{})
    clipmap=clipmap if isinstance(clipmap,dict) else {}
    clips={}
    for i,s in enumerate(scenes,1):
        name=clipmap.get(str(i))
        if name==f"motion_clip_{i:02}.mp4":
            clip=job/name
            if not clip.is_file():raise FileNotFoundError("Selected motion clip missing: "+name)
            clips[i]=clip.resolve();s["type"]="clip";s["items"]=[]
    theme=theme_for(plan)
    title=clean(plan.get("title_en"),85) or "Explained"
    if not sourced(title,source):title="Explained"
    handle=clean(legacy.load_brand(job).get("handle"),42)
    settings=premium.settings(job)
    introframes=premium.INTRO_FRAMES[settings["intro"]]
    folder=job/("motion_preview_cache" if preview else "motion_final_cache")
    folder.mkdir(exist_ok=True);folder=folder.resolve()
    progress=job/("motion_preview_progress.json" if preview else "motion_progress.json")
    parts=[];duration=0;report=[]
    def segment(i,s,frames,speech,audio,times,isintro=False):
        nonlocal duration
        path=folder/f"part{i:02}.mp4";sigfile=path.with_suffix(".json")
        clip=clips.get(i) if not isintro else None
        sig=hashlib.sha256(json.dumps([VERSION,"r3",s,theme,title,handle,frames,speech,times,preview,duration,file_digest(audio),file_digest(clip) if clip else None],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        if not(path.is_file() and path.stat().st_size>1000 and get(sigfile)==sig):
            tmp=folder/f"part{i:02}.partial.mp4"
            encode_scene(tmp,s,theme,title,handle,frames,speech,audio,times,preview,duration,isintro,clip)
            tmp.replace(path);dump(sigfile,sig)
        parts.append(path)
        if not isintro:report.append({"scene":i,"type":s["type"],"start":duration/FPS,"duration":frames/FPS,"caption_zone":[1000,1130]})
        duration+=frames
    if introframes:
        silent=folder/"intro.wav"
        with wave.open(str(silent),"wb") as a:
            a.setparams((1,2,48000,0,"NONE","not compressed"));a.writeframes(b"\0\0"*int(introframes/FPS*48000))
        segment(0,scenes[0],introframes,introframes/FPS,silent,None,True)
    for i,s in enumerate(scenes,1):
        dump(progress,{"scene":i,"of":len(scenes)})
        audio=legacy.find_audio(job,f"s{i:02}");clean_audio=folder/f"s{i:02}.wav"
        # Normalize from narration; no extra AI, no downloaded music.
        speech,total=legacy.prepare_clean_audio(audio,clean_audio,.18)
        frames=round(total*FPS)
        segment(i,s,frames,speech,clean_audio,legacy.word_times(audio))
    concat=folder/"concat.txt";concat.write_text("".join(f"file '{p.name}'\n" for p in parts),encoding="utf-8")
    out=job/("motion_preview.mp4" if preview else "final.mp4")
    pending=folder/"assembled.mp4"
    ff("-f","concat","-safe","0","-i",concat,"-c","copy","-movflags","+faststart",pending,cwd=folder)
    if not preview:
        legacy.validate(pending,duration/FPS)
        cover=folder/"cover.jpg"
        draw_scene(scenes[0],theme,1,.8,title,handle,True).resize((1080,1920),Image.Resampling.LANCZOS).save(cover,quality=93)
        cover.replace(job/"cover.jpg")
        legacy.write_social_caption(job,plan,"")
        for name in ("caption","youtube","instagram","facebook"):
            with (job/(name+".txt")).open("a",encoding="utf-8") as f:
                f.write("\nVisuals: original animated illustrations, not real app recordings.\n")
                if clips:f.write("Includes user-provided footage in scenes "+", ".join(map(str,clips))+". Source soundtrack not used.\n")
        dump(job/"motion_layout.json",{"version":VERSION,"theme":theme,"intro_seconds":introframes/FPS,"duration":duration/FPS,"scenes":report,"notes":notes,"composition_resolution":[W,H],"final_resolution":[1080,1920],"exact_voice_timing":"scene durations; word highlights exact when provider timings match, otherwise estimated"})
    else:
        info=legacy.probe(pending);v=next(x for x in info["streams"] if x["codec_type"]=="video")
        if (v["width"],v["height"])!=(540,960) or abs(float(v["duration"])-duration/FPS)>1:raise ValueError("Invalid preview")
    pending.replace(out)
    return out

def main(job,preview=False):
    job=job.resolve();status=job/("motion_preview.status" if preview else "render.status")
    lockname=hashlib.sha256(str(job).encode()).hexdigest()+".lock"
    with (Path(tempfile.gettempdir())/lockname).open("a") as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        atomic(status,"RUNNING")
        try:generate(job,preview);atomic(status,"OK")
        except Exception as error:
            detail=getattr(error,"stderr","") or str(error)
            atomic(status,"ERROR "+detail[-1800:]);raise

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("job",type=Path);parser.add_argument("--preview",action="store_true")
    a=parser.parse_args();main(a.job,a.preview)
