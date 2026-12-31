"""Studio 5.1.8: motion graphics and adaptive visual composition, frame-exact intro and independent text zones.
No new provider/AI request. Never erase existing image text or source marks.
FFmpeg/libass and optional existing Tesseract; no new Python packages.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata

VERSION = "5.1.8"
FPS = 25
INTRO_FRAMES = {"off": 0, "quick": 20, "premium": 38, "documentary": 63}
PALETTE = {"TECH":"78D7F1","AI":"B4A7FF","FINANCE":"88D9AC","MONEY":"88D9AC","SPORTS":"D9F47A","CRIME":"E8BE78","LIFE":"F0B5A5","VIRAL":"E5ACF0","ENTERTAINMENT":"E5ACF0","FACT":"92D7E4","COMMENTARY":"9CDDDC"}

def resolve_settings(raw):
    if not isinstance(raw, dict):
        return {"profile":"classic","smart_layout":False,"intro":"off","intro_sfx":True}
    profile=raw.get("profile")
    # Migrate the ambiguous 5.1.6 two-switch combination to the requested premium profile.
    if profile not in ("premium","classic"):profile="premium"
    mode=raw.get("intro")
    return {"profile":profile,"smart_layout":profile=="premium",
            "intro":mode if isinstance(mode,str) and mode in INTRO_FRAMES else "premium",
            "intro_sfx":raw.get("intro_sfx") is not False}

def settings(job):
    try:
        raw=json.loads((Path(job)/"job_settings.json").read_text(encoding="utf-8")).get("studio")
    except (OSError, ValueError, AttributeError):
        raw=None
    return resolve_settings(raw)

def intro_duration(job):
    return INTRO_FRAMES[settings(job)["intro"]]/FPS

def clean(value):
    return " ".join(str(value or "").translate(str.maketrans({"\\":"","{":"","}":""})).split())

def accent(category):
    color=PALETTE.get(str(category or "").upper(),"EBCF85")
    return "&H"+color[4:6]+color[2:4]+color[0:2]+"&"

def is_indic(s):
    return any("\u0900"<=c<="\u097f" for c in s)

def units(s):
    # Conservative width budget; combining marks do not use a whole glyph cell.
    return sum(.25 if unicodedata.combining(c) or unicodedata.category(c) in ("Mn","Mc","Me")
               else .36 if c.isspace() else .95 if ord(c)>127 or c in "MW@%&" else .79 for c in s)

def wrap(text,max_units,max_lines):
    """Wrap at words (or grapheme-like boundaries for exceptionally long tokens)."""
    tokens=clean(text).split()
    lines=[]; row=""
    for token in tokens:
        if units(token)>max_units:
            pieces=[];piece=""
            for c in token:
                if piece and units(piece+c)>max_units and not unicodedata.category(c).startswith("M") and piece[-1]!="\u094d":
                    pieces.append(piece);piece=""
                piece+=c
            if piece:pieces.append(piece)
        else:pieces=[token]
        for part in pieces:
            test=(row+" "+part).strip()
            if row and units(test)>max_units:lines.append(row);row=part
            else:row=test
    if row:lines.append(row)
    if len(lines)>max_lines:
        lines=lines[:max_lines]
        while units(lines[-1]+"…")>max_units and len(lines[-1])>1:lines[-1]=lines[-1][:-1]
        lines[-1]+="…"
    return lines

def wrap_complete(text,max_units):
    # Wrap on word boundaries; fit_block reduces size rather than dropping text.
    rows=[]; row=""
    for word in clean(text).split():
        if units(word)>max_units:return None
        candidate=(row+" "+word).strip()
        if row and units(candidate)>max_units:rows.append(row);row=word
        else:row=candidate
    if row:rows.append(row)
    return rows

def fit_block(value,width,height,ideal,minimum=22,max_lines=3):
    """Return all words, exact font size, and line block budget, or None."""
    value=clean(value)
    if not value:return None
    for fs in range(ideal,minimum-1,-1):
        rows=wrap_complete(value,width/fs)
        if rows and len(rows)<=max_lines and len(rows)*fs*1.33<=height:
            return {"rows":rows,"fs":fs,"height":math.ceil(len(rows)*fs*1.33)}
    return None

def card_rects(n):
    # Editorial hero + compact row, or a 2-column grid. More room for imagery.
    top=visual_bottom(n)+16
    left=62; width=956; gap=14; y=top+70; h=VISUAL_BOTTOM-y-16
    if n<=2:
        step=(h-gap*(n-1))//n
        return [(left,y+i*(step+gap),width,step) for i in range(n)]
    cell=(width-gap)//2; row=(h-gap)//2
    if n==3:return [(left,y,width,row),(left,y+row+gap,cell,row),(left+cell+gap,y+row+gap,cell,row)]
    return [(left+(i%2)*(cell+gap),y+(i//2)*(row+gap),cell,row) for i in range(n)]

def card_content(value,label,rect):
    x,y,w,h=rect
    if w>600:
        v=fit_block(value,420,h-20,82,25,3)
        l=fit_block(label,426,h-20,36,21,3)
        if v and l:return (v,l,(x+27,y+h//2,4),(x+488,y+h//2,4))
    else:
        v=fit_block(value,w-44,int(h*.52),65,25,2)
        l=fit_block(label,w-44,int(h*.38),31,21,2)
        if v and l:return (v,l,(x+22,y+12,7),(x+22,y+int(h*.59),7))
    return None

def fit_stats(stats):
    # Drop an entire pathological optional card rather than output a false/truncated value.
    data=[(clean(v),clean(l)) for v,l in stats[:4] if clean(v) and clean(l)]
    while data:
        bad=[i for i,(pair,rect) in enumerate(zip(data,card_rects(len(data)))) if not card_content(*pair,rect)]
        if not bad:break
        data=[pair for i,pair in enumerate(data) if i not in bad]
    return data

def comparison_values(scene,stats,category):
    # Charts only for explicitly comparable, same-unit literal numeric quantities.
    if scene.get("stat_style")!="comparison" or str(category).upper() not in ("TECH","SPORTS","MONEY","FINANCE","AI","FACT","LIFE","SCIENCE","BUSINESS","EDUCATION"):return None
    if len(stats)<2:return None
    unit=clean(scene.get("comparison_unit"))
    if not unit or len(unit)>24:return None
    values=[]
    for value,_ in stats:
        match=re.fullmatch(r"(\d+(?:,\d{3})*(?:\.\d+)?)\s*"+re.escape(unit),value,re.I)
        if not match:return None
        try:v=float(match.group(1).replace(",",""))
        except ValueError:return None
        if not math.isfinite(v) or v<0:return None
        values.append(v)
    return values if max(values)>0 else None

def timeline_dates(scene,stats):
    # Chronology only when the plan explicitly supplies exact, ordered dates.
    if scene.get("stat_style")!="timeline" or len(stats)<2:return False
    from datetime import date
    dates=[]
    for value,_ in stats:
        try:
            if re.fullmatch(r"[12]\d{3}",value): dates.append(date(int(value),1,1))
            elif re.fullmatch(r"[12]\d{3}-\d{2}-\d{2}",value):dates.append(date.fromisoformat(value))
            else:return False
        except ValueError:return False
    return dates==sorted(dates) and len(set(dates))>1

def reveal_shape(x,y,w,h,color,end,start,ms=180,layer=1):
    return event(layer,start,end,"TitleCard",rf"{{\an7\pos({x},{y})\bord0\shad0\c{color}\fscx0\t(0,{ms},\fscx100)\p1}}m 0 0 l {w} 0 {w} {h} 0 {h}")

def safe_font(text,ideal,width,minimum=32):
    return max(minimum,min(ideal,int(width/max(1,units(text)))))

def stamp(s):
    q=max(0,int(round(s*100)))
    return f"{q//360000}:{q//6000%60:02}:{q//100%60:02}.{q%100:02}"

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: KaraokeSub,Noto Sans Devanagari,64,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,5,65,160,0,1
Style: TitleCard,DejaVu Sans,76,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: CatTag,DejaVu Sans,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: HandleTag,DejaVu Sans,27,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""

def event(layer,start,end,style,body):
    return f"Dialogue: {layer},{stamp(start)},{stamp(end)},{style},,0,0,0,,{body}\n" if end>start else ""

def shape(x,y,w,h,color,end,layer=0,start=0,alpha="00"):
    return event(layer,start,end,"TitleCard",
        rf"{{\an7\pos({x},{y})\bord0\shad0\c{color}\1a&H{alpha}&\p1}}m 0 0 l {w} 0 {w} {h} 0 {h}")

def positioned(text,x,y,fs,end,start=0,style="TitleCard",align=7,colour="&HFFFFFF&",layer=3,extra=""):
    return event(layer,start,end,style,rf"{{\an{align}\pos({x},{y})\fs{fs}\c{colour}{extra}}}"+text)

def smart_caption_events(line,speech,total,accent_colour,words_at=None):
    words=clean(line).split()
    if not words:return ""
    speech=max(.04,min(float(speech),float(total)))
    weights=[max(2,units(w)) for w in words];times=[];t=0
    for w in weights:
        end=t+speech*w/sum(weights);times.append((t,end));t=end
    if words_at and len(words_at)==len(words):
        try:
            raw=[(max(0.,float(a)),min(speech,float(b))) for a,b in words_at]
            if all(math.isfinite(a) and math.isfinite(b) and a<b and (i==0 or a>=raw[i-1][1]-.04) for i,(a,b) in enumerate(raw)):
                times=raw
        except (TypeError,ValueError):pass
    events="";i=0
    while i<len(words):
        take=1
        while take<4 and i+take<len(words) and units(" ".join(words[i:i+take+1]))<=17:take+=1
        chunk=words[i:i+take]
        # For an exceptionally long token, wrap and read the full token on 2 lines,
        # rather than allow unbounded ASS text. Plan length is already capped.
        rows=wrap(" ".join(chunk),17,2)
        fs=min(72,min(safe_font(row,72,850,28) for row in rows))
        for j in range(take):
            # Use colour only; no scale jumps (would invalidate measured bounds).
            if len(rows)==1 and len(chunk)>1:
                display=" ".join(r"{\c"+accent_colour+"}"+w+r"{\c&HFFFFFF&}" if n==j else w for n,w in enumerate(chunk))
            else:display=r"\N".join(rows)
            a,b=times[i+j];b=min(b,speech,total)
            if i+j+1<len(words):b=min(b,times[i+j+1][0])
            events+=positioned(display,490,1590,fs,b,a,"KaraokeSub",5,layer=2)
        i+=take
    return events

# Canonical 1080x1920 safe regions shared by preview and full resolution.
VISUAL_TOP,VISUAL_BOTTOM,STATS_VISUAL_BOTTOM=142,1446,728
CAPTION_TOP,CAPTION_BOTTOM=1500,1770
CAPTION_LANE=(CAPTION_TOP,CAPTION_BOTTOM)

def visual_bottom(stats=0):
    # One detail leaves more space for the photo; four details need the full card stack.
    n=min(4,max(0,int(stats)))
    return {0:VISUAL_BOTTOM,1:1110,2:970,3:930,4:930}[n]
BG="&H201810&" # ASS BGR: dark blue-black
PANEL="&H2A2118&"
MUTED="&HBCB6AC&"

def layout_contract(stats=False,quote=False,reference=False):
    # Region intersections are intentional only inside the dedicated panel, never between
    # the foreground visual and captions. Reference geometry is fixed by ref_video.py.
    visual=(70,1500) if reference else (VISUAL_TOP,visual_bottom(stats) if not quote else VISUAL_BOTTOM)
    header=(0,70 if reference else VISUAL_TOP)
    cards=(visual_bottom(stats)+22,1446) if stats and not quote and not reference else None
    assert header[1]<=visual[0] and visual[1]<=CAPTION_TOP
    if cards:assert visual[1]<=cards[0]<=cards[1]<=CAPTION_TOP
    return {"header":list(header),"visual":list(visual),"information":list(cards) if cards else None,
            "caption":list(CAPTION_LANE),"collision_free_regions":True,"reference":bool(reference)}

def smart_ass(scene,total,speech,*,title=None,category=None,handle="",accent_colour="&HEBCF85&",words=None,caption=True,stats=None,quote=None,follow=None,reference=False,visual_label="",has_logo=False,credit="",closing=False):
    stats=fit_stats(stats or [])
    layout_contract(len(stats),bool(quote),reference)
    text=HEADER
    header_height=70 if reference else VISUAL_TOP
    text+=shape(0,0,1080,header_height,BG,total)
    text+=shape(54,27,7,37,accent_colour,total)
    b=clean(handle)[:35];cat=clean(category).upper()[:24]
    if b:text+=positioned(b,78,29,safe_font(b,32,610,17),total,style="CatTag")
    if cat and not has_logo:
        text+=positioned(cat,1006,33,safe_font(cat,29,285,16),total,style="CatTag",align=9,colour=accent_colour)
    if not reference:
        text+=shape(54,109,972,2,MUTED,total,alpha="BC")
        text+=reveal_shape(54,109,118,4,accent_colour,total,0,220)
        if title:
            title=(wrap(clean(title).upper(),52,1) or [""])[0]
            text+=positioned(title,78,73,safe_font(title,29,910,16),min(total,2.8),style="TitleCard")
        if visual_label:
            text+=positioned(clean(visual_label)[:48],68,1464,safe_font(clean(visual_label),24,880,16),total,style="HandleTag",colour=MUTED)

    # Dark caption lane above platform controls. Highlight words without resizing.
    text+=shape(0,CAPTION_TOP,1080,420,BG,total)
    text+=reveal_shape(64,1513,86,4,accent_colour,total,0,160)
    if caption:
        text+=smart_caption_events(scene.get("line",""),speech,total,accent_colour,words)
    if stats and not reference and not quote:
        n=len(stats); top=visual_bottom(n)+16
        text+=shape(0,top,1080,VISUAL_BOTTOM-top,BG,total)
        quantities=comparison_values(scene,stats,category)
        heading="COMPARISON" if quantities else "TIMELINE" if timeline_dates(scene,stats) else "KEY DETAILS"
        text+=positioned(heading,68,top+18,28,total,style="CatTag",colour=accent_colour)
        for i,((value,label),(x,y,w,h)) in enumerate(zip(stats,card_rects(n))):
            v,l,vpos,lpos=card_content(value,label,(x,y,w,h))
            # All cards visible within first ~0.3s even in a short scene.
            # The literal data remains unchanged; animate its reveal, never fake a count.
            start=min(i*.09,total*.12)
            ms=max(40,min(180,int((total-start)*350)))
            text+=shape(x,y,w,h,PANEL,total,start=start)
            text+=reveal_shape(x,y,w,4,accent_colour,total,start,ms)
            anim=rf"\fad({ms},0)"
            text+=positioned(r"\N".join(v["rows"]),vpos[0],vpos[1],v["fs"],total,start,align=vpos[2],colour=accent_colour,extra=anim)
            text+=positioned(r"\N".join(l["rows"]),lpos[0],lpos[1],l["fs"],total,start,style="HandleTag",align=lpos[2],extra=anim)
            if quantities:
                full=w-44; bw=max(1,round(full*quantities[i]/max(quantities))) if quantities[i]>0 else 0
                text+=shape(x+22,y+h-8,full,3,MUTED,total,start=start,alpha="A0")
                if bw:text+=reveal_shape(x+22,y+h-8,bw,3,accent_colour,total,start,ms+100)
    if quote and not reference:
        rows=wrap(quote,32,12)
        fs=min(60,int(1010/max(1,len(rows))/1.35),min(safe_font(x,60,865,20) for x in rows)) if rows else 20
        text+=shape(0,VISUAL_TOP,1080,VISUAL_BOTTOM-VISUAL_TOP,BG,total)
        text+=shape(76,265,8,100,accent_colour,total)
        text+=positioned("QUOTE",106,270,34,total,style="CatTag",colour=accent_colour)
        text+=positioned(r"\N".join(rows),510,825,fs,total,style="KaraokeSub",align=5)
    # CTA/credit lower in the caption lane, not over spoken captions. No second large brand.
    if reference and visual_label:
        text+=positioned(clean(visual_label)[:64],68,1715,safe_font(clean(visual_label),24,850,16),total,style="HandleTag",colour=MUTED)
    elif credit:
        b="Source: "+clean(credit)[:85]
        text+=positioned(b,68,1715,safe_font(b,24,850,14),total,style="HandleTag",colour=MUTED)
    elif follow and not reference and not closing:
        b="Follow "+clean(follow).lstrip("@")[:28]
        text+=positioned(b,68,1715,safe_font(b,26,850,16),total,max(0,total-1.25),"HandleTag",colour=accent_colour)
    if closing and not reference:
        # Contextual sign-off: retain the spoken takeaway and source; no extra scene or CTA.
        tail=max(0,total-1.20)
        text+=reveal_shape(66,1754,826,3,accent_colour,total,tail,280)
        if not credit and handle:
            text+=positioned(clean(handle)[:35],68,1715,25,total,tail,"HandleTag",colour=accent_colour,extra=r"\fad(160,0)")
    return text

def panel_dims(w,h,stats=False):
    top=round(h*VISUAL_TOP/1920)//2*2
    bottom=round(h*(visual_bottom(stats))/1920)//2*2
    return top,bottom-top

def safe_visual_filter(w,h,*,stats=False):
    top,ph=panel_dims(w,h,stats)
    return (f"scale={w}:{ph}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
            f"pad={w}:{h}:(ow-iw)/2:{top}+({ph}-ih)/2:color=0x101820,setsar=1")

def compose_still(img,out,w,h,allow_cover=False):
    # One-time foreground fit + ambient blurred side fill. No text erased or source cropped.
    # Blur is decorative behind the complete sharp original, not applied to the foreground.
    if allow_cover:
        try:
            probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","json",str(img)],timeout=8))["streams"][0]
            ratio=(probe["width"]/probe["height"])/(w/h)
            if .91<=ratio<=1/.91:
                ff("-i",img,"-vf",f"scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,crop={w}:{h},setsar=1","-frames:v",1,out,timeout=60)
                return "bounded AI cover"
        except (OSError,ValueError,KeyError,IndexError,ZeroDivisionError,subprocess.SubprocessError):pass
    graph=(f"[0:v]split=2[b][f];[b]scale={w}:{h}:force_original_aspect_ratio=increase:force_divisible_by=2,"
           f"crop={w}:{h},gblur=sigma=44,eq=brightness=-0.20:saturation=0.84[bg];"
           f"[f]scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2[fg];"
           "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[v]")
    ff("-i",img,"-filter_complex",graph,"-map","[v]","-frames:v",1,out,timeout=60)
    return "ambient fit"

def motion_policy(index,frames,scan,category,stats=False,reference=False,allow_motion=True):
    # All source/unknown-text footage stays protected. Only generated, clear stills
    # (or explicitly allowed caller) move; no zoom to hide lettering.
    if reference or not allow_motion or scan.get("status")!="clear":
        return "1","0","0","protected hold"
    n=max(1,frames-1);t=f"min(on/{n},1)";ease=f"({t}*{t}*(3-2*{t}))"
    sensitive=str(category).upper() in ("CRIME","BREAKING","FACT","NEWS")
    limit=(.045 if sensitive else .065) if stats else (.065 if sensitive else .095)
    cx="iw/2-iw/zoom/2";cy="ih/2-ih/zoom/2"
    mode=(index-1)%4
    if frames>=90:
        # Continuous two-phase move; no abrupt jump or fake motion reconstruction.
        arc=f"sin(PI*{t})"
        return f"1+{limit}*(.25+.75*{arc})",f"(iw-iw/zoom)*(.25+.5*{ease})",cy,"push–drift–release"
    if mode==0:return f"1+{limit}*{ease}",cx,cy,"editorial push"
    if mode==1:return f"1+{limit}*(1-{ease})",cx,cy,"editorial pull"
    if mode==2:return f"1+{limit}",f"(iw-iw/zoom)*(.2+.6*{ease})",cy,"horizontal drift"
    return f"1+{limit}",cx,f"(ih-ih/zoom)*(.8-.6*{ease})","vertical drift"

def ff(*args,timeout=360):
    p=subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-filter_threads","2","-filter_complex_threads","2",*map(str,args)],
                    capture_output=True,timeout=timeout)
    if p.returncode:raise RuntimeError("Studio FFmpeg: "+p.stderr.decode(errors="replace")[-1500:])

def ocr_image(img):
    """Transient local OCR; only detection and normalized boxes, never save recognized text."""
    try:
        with tempfile.TemporaryDirectory() as d:
            thumbnail=Path(d)/"scan.png"
            ff("-i",img,"-vf","scale=720:720:force_original_aspect_ratio=decrease","-frames:v",1,thumbnail,timeout=12)
            tess=["tesseract",str(thumbnail),"stdout","--psm","11"]
            tessdata=Path.home()/".newsreel/tessdata"
            if (tessdata/"eng.traineddata").is_file():
                tess+=["--tessdata-dir",str(tessdata),"-l","eng+hin" if (tessdata/"hin.traineddata").is_file() else "eng"]
            p=subprocess.run(tess+["tsv"],capture_output=True,text=True,timeout=7)
            if p.returncode:return {"status":"unknown","boxes":0}
            boxes=[]
            # Thumbnail geometry is obtained from the TSV page row.
            page_w=page_h=0
            for row in p.stdout.splitlines()[1:]:
                f=row.split("\t",11)
                if len(f)==12 and f[0]=="1":page_w,page_h=int(f[8]),int(f[9])
                if len(f)==12 and f[0]=="5" and float(f[10])>=48 and len(f[11].strip())>=2 and page_w and page_h:
                    x,y,w,h=map(int,f[6:10]);boxes.append([round(x/page_w,4),round(y/page_h,4),round(w/page_w,4),round(h/page_h,4)])
            return {"status":"text" if boxes else "clear","boxes":len(boxes),"normalized_boxes":boxes[:80]}
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired):
        return {"status":"unknown","boxes":0}

def image_label(job,name):
    if (Path(job)/(name+".generated.json")).is_file():return "AI ILLUSTRATION"
    try:
        credit=(Path(job)/(name+".credit.txt")).read_text(encoding="utf-8").lower()
        if "ai-generated" in credit or "ai generated" in credit or "illustration" in credit or "gemini" in credit or "chatgpt" in credit:return "ILLUSTRATIVE VISUAL"
    except OSError:pass
    if (Path(job)/(name+".fallback")).exists():return "ILLUSTRATIVE VISUAL"
    return "STORY VISUAL"

def intro_ass(plan,brand,duration,mode,visual_label="",credit="",logo=False):
    title=clean(plan.get("title_en") or plan.get("title") or "STORY UPDATE").upper()[:120]
    cat=clean(plan.get("category") or plan.get("mode") or brand.get("default_category") or "UPDATE").upper()[:32]
    detail=clean(plan.get("intro_detail") or "")
    if not detail:detail="Original commentary" if plan.get("mode") else clean((plan.get("scenes") or [{}])[0].get("caption_en",""))
    if detail.casefold()==title.casefold() or mode=="quick":detail=""
    a=accent(cat);text=HEADER
    text+=shape(0,0,1080,142,BG,duration)
    text+=shape(54,28,7,37,a,duration)
    b=clean(brand.get("handle",""))[:35]
    if b:text+=positioned(b,78,30,safe_font(b,34,680,18),duration,style="CatTag")
    elif not logo:text+=positioned(cat,78,30,safe_font(cat,34,680,18),duration,style="CatTag",colour=a)
    text+=shape(54,109,972,2,MUTED,duration,alpha="BC")
    text+=event(1,0,duration,"TitleCard",rf"{{\an7\pos(54,109)\c{a}\fscx0\t(0,240,\fscx100)\p1}}m 0 0 l 182 0 182 5 0 5")
    # Larger hero artwork + compact editorial title block. Context follows title,
    # rather than being forced to a distant bottom line.
    text+=shape(0,1240,1080,680,BG,duration)
    if visual_label:text+=positioned(clean(visual_label)[:48],62,1253,24,duration,style="HandleTag",colour=MUTED)
    text+=positioned(cat,62,1303,safe_font(cat,32,900,19),duration,style="CatTag",colour=a)
    text+=reveal_shape(62,1348,130,5,a,duration,0,180)
    fit=fit_block(title,950,260,102,34,3)
    if not fit:
        # Keep the full title when possible; the provider has a 3–5 word contract.
        fit=fit_block(title,950,280,80,22,5)
    if not fit:fit={"rows":wrap(title,24,4),"fs":42,"height":224}
    fs=fit["fs"]; rows=fit["rows"]; y0=1371
    font=r"\fnNoto Sans Devanagari" if is_indic(title) else ""
    for i,row in enumerate(rows):
        y=y0+int(i*fs*1.20)
        move=rf"{{\an7\move(62,{y+12},62,{y},0,150)\fs{fs}{font}}}"
        text+=event(3,0,duration,"TitleCard",move+row)
    detail_y=min(1690,y0+fit["height"]+14)
    if detail:
        d=fit_block(detail,924,90,38,22,2)
        if d:text+=positioned(r"\N".join(d["rows"]),62,detail_y,d["fs"],duration,style="HandleTag",colour=MUTED)
    if credit:
        c="Source: "+clean(credit)[:110]
        text+=positioned(c,62,1810,safe_font(c,24,900,14),duration,style="HandleTag",colour=MUTED)

    return text

def prepend(job,body,plan,visual,brand,*,width=1080,height=1920,visual_label="",credit="",logo=None,cover=None,source_at=None):
    """Return added duration. Atomic replacement of only the supplied staging MP4.
    Body timeline/SFX/reference timing is already finished; intro shifts ALL body streams together.
    """
    job=Path(job).resolve();body=Path(body).resolve();visual=Path(visual).resolve()
    cfg=settings(job);n=INTRO_FRAMES[cfg["intro"]]
    if not n:return 0.
    dur=n/FPS
    data=json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=nb_frames,duration","-of","json",str(body)]))
    v=data["streams"][0];body_n=int(v["nb_frames"]) if v.get("nb_frames") not in (None,"N/A") else round(float(v["duration"])*FPS)
    total_n=n+body_n;body_sec=body_n/FPS;final_sec=total_n/FPS
    with tempfile.TemporaryDirectory(prefix="studio-intro-") as tmp:
        temp=Path(tmp); old=Path.cwd();os.chdir(temp)
        try:
            still=temp/"intro.jpg"
            pre=["-ss",max(0.,float(source_at))] if source_at is not None else []
            ff(*pre,"-i",visual,"-frames:v",1,"-q:v",2,still)
            if not still.is_file():raise ValueError("Intro visual unavailable")
            has_logo=bool(logo and Path(logo).is_file())
            Path("intro.ass").write_text(intro_ass(plan,brand,dur,cfg["intro"],visual_label,credit,has_logo),encoding="utf-8")
            # Clean navy title area and full contained visual below it; no text censorship.
            top=round(height*142/1920)//2*2;bottom=round(height*1240/1920)//2*2;ph=bottom-top
            composed=temp/"intro_panel.png";compose_still(still,composed,width,ph)
            sfx=Path(__file__).resolve().parent/"intro_whoosh.wav"
            sound=cfg["intro_sfx"] and sfx.is_file()
            inputs=["-i",composed]
            if sound:inputs+=["-i",sfx]
            else:inputs+=["-f","lavfi","-i","anullsrc=r=48000:cl=mono"]
            base=(f"[0:v]zoompan=z=1:x=0:y=0:d={n}:s={width}x{ph}:fps=25,"
                  f"pad={width}:{height}:0:{top}:color=0x101820,setsar=1[base]")
            if has_logo:
                inputs+=["-i",Path(logo).resolve()]
                base+=f";[base]ass=intro.ass[design];[2:v]scale={round(width*.115)}:{round(height*.032)}:force_original_aspect_ratio=decrease[logo];[design][logo]overlay=W-w-{round(width*.06)}:{round(height*.014)}[v]"
            else:base+=";[base]ass=intro.ass[v]"
            af=f"[1:a]aresample=48000,aformat=channel_layouts=mono,volume=0.7,apad,atrim=duration={dur:.4f},afade=t=out:st={max(0,dur-.12):.4f}:d=0.12[a]"
            intro=temp/"intro.mp4"
            ff(*inputs,"-filter_complex",base+";"+af,"-map","[v]","-map","[a]","-r",FPS,"-t",dur,
               "-c:v","libx264","-threads",2,"-preset","veryfast","-crf",19,"-pix_fmt","yuv420p","-c:a","aac","-ar",48000,"-ac",1,intro)
            if cover:
                ff("-ss",min(.40,dur/2),"-i",intro,"-frames:v",1,"-q:v",2,Path(cover).resolve())
            # Join exact video lengths and encode audio once. Re-encode video for
            # consistent decoder parameters across Android/preview/main render.
            out=body.with_name(body.stem+".with_intro.mp4")
            try:
                graph=(f"[0:v]settb=1/25,setpts=N,trim=end_frame={n},format=yuv420p[v0];"
                       f"[1:v]settb=1/25,setpts=N,trim=end_frame={body_n},format=yuv420p[v1];"
                       f"[0:a]aresample=48000,aformat=channel_layouts=mono,apad,atrim=duration={dur},asetpts=PTS-STARTPTS[a0];"
                       f"[1:a]aresample=48000,aformat=channel_layouts=mono,apad,atrim=duration={body_sec},asetpts=PTS-STARTPTS[a1];"
                       "[v0][v1]concat=n=2:v=1:a=0,settb=1/25,setpts=N[v];[a0][a1]concat=n=2:v=0:a=1[a]")
                ff("-i",intro,"-i",body,"-filter_complex",graph,
                   "-map","[v]","-map","[a]","-r",FPS,"-frames:v",total_n,"-t",final_sec,"-c:v","libx264","-threads",2,"-preset","veryfast","-crf",20,"-pix_fmt","yuv420p",
                   "-c:a","aac","-ar",48000,"-ac",1,"-movflags","+faststart",out,timeout=900)
                out.replace(body)
            finally:
                if out.exists():out.unlink()
        finally:os.chdir(old)
    return dur
