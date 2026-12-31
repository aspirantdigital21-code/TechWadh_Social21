#!/usr/bin/env python3
"""Real 1080x1920 final MP4 exports, no network or Android required."""
import json, math, subprocess, sys, tempfile, wave
from array import array
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import render as r, ref_video as v, image_frame as im

def ff(*args):
    return subprocess.run(["ffmpeg","-nostdin","-y","-v","error","-threads","2",*map(str,args)],check=True,capture_output=True,timeout=300).stdout
def verify(cond,msg):
    if not cond:raise AssertionError(msg)
    print("PASS",msg,flush=True)
def frame(path,t,rect):
    x,y,w,h=rect
    return ff("-ss",t,"-i",path,"-frames:v","1","-vf",f"crop={w}:{h}:{x}:{y},scale=48:48","-pix_fmt","rgb24","-f","rawvideo","-")
def diff(a,b):return sum(abs(x-y) for x,y in zip(a,b))/len(a)
def tone_power(data,hz,rate=16000):
    a=sum(x*math.cos(2*math.pi*hz*i/rate) for i,x in enumerate(data))
    b=sum(x*math.sin(2*math.pi*hz*i/rate) for i,x in enumerate(data))
    return math.hypot(a,b)
def fixture(base,kind,premium=False):
    job=base/kind;job.mkdir()
    offset=1.52 if premium else 0
    if premium:
        (job/'job_settings.json').write_text(json.dumps({'studio':{'smart_layout':True,'intro':'premium','intro_sfx':False}}))
        (job/'brand.snapshot.json').write_text(json.dumps({'handle':'Last Turn End'}))
    scenes=[]
    for i in range(1,6):
        name=f"s{i:02}"
        duration=8 if kind=="landscape" else 1.8
        ff("-f","lavfi","-i",f"sine=frequency=500:duration={duration}:sample_rate=48000",job/(name+".wav"))
        for suffix,color,size in [("","0x1747A0","540x960"),("r","0xAA22CC","1080x720")]:
            ff("-f","lavfi","-i",f"color=c={color}:s={size}","-frames:v",1,"-threads",1,job/(name+suffix+".jpg"))
        (job/(name+"r.credit.txt")).write_text("Synthetic reference-panel fixture / Test credit")
        scenes.append({"line":"यह एक परीक्षण है और वीडियो में दृश्य बदलता है","visual":"Synthetic visual scene for tests","caption_en":f"TEST {i}","type":"event","label":"","icon":"newspaper"})
    if kind=="normal":
        original=job/"gemini_original.jpg"
        (job/"s02.jpg").replace(original)
        im.frame_image({"input":str(original),"output":str(job/"s02.png"),"bottom_percent":8,"right_percent":0})
        (job/"s02.generated.json").write_text(json.dumps({"provider":"gemini","symbolic":True}))
        (job/"s02.fallback").write_text("symbolic");scenes[1]["label"]="APPROVED SCENE LABEL"
        ff("-f","lavfi","-i","color=c=0x151B28:s=540x960","-frames:v",1,"-threads",1,job/"s03.png")
        (job/"s03.jpg").unlink();(job/"s03.fallback").write_text("local_card")
        (job/"photo.json").write_text('{"kind":"news"}')
    (job/"plan.json").write_text(json.dumps({"job":job.name,"title_en":"SYNTHETIC NEWS TEST","category":"TEST","scenes":scenes}))
    (job/"source_url.txt").write_text("https://example.test/article")
    meta=None
    if kind!="normal":
        size={"landscape":"640x360","portrait":"360x640","square":"480x480"}[kind]
        end=21 if kind=="landscape" else 4
        start_at=7 if kind=="landscape" else 1.92
        src=job/"input.mp4"
        ff("-f","lavfi","-i",f"testsrc2=s={size}:r=25:d={end+1}","-f","lavfi","-i",f"sine=frequency=3000:duration={end+1}:sample_rate=48000","-c:v","libx264","-threads",2,"-c:a","aac","-shortest",src)
        meta=v.process(job,{"input":str(src),"start_time":1,"end_time":end,"blur":False,"fit_mode":"fit" if kind=="portrait" else "fill","source_url":"https://example.test/authorized-footage"})
        meta.update(approved=True,reel_start=start_at,timing_mode="manual")
        (job/"reference.json").write_text(json.dumps(meta))
    r.write_timeline(job);timeline=json.loads((job/"timeline.json").read_text())
    verify("error" not in timeline and timeline["fps"]==25,kind+" frame planner")
    # Remove unused images: the renderer must obey the actual planner.
    for i,s in enumerate(timeline["scenes"],1):
        for suffix,needed in [("",s["normal"]),("r",s["ref"])]:
            if not needed:(job/f"s{i:02}{suffix}.jpg").unlink()
    if kind=="portrait":
        i=next(i for i,s in enumerate(timeline["scenes"],1) if s["ref"])
        n=f"s{i:02}r";original=job/(n+"_original.jpg")
        (job/(n+".jpg")).replace(original)
        im.frame_image({"input":str(original),"output":str(job/(n+".png")),"bottom_percent":8,"right_percent":0})
        (job/(n+".generated.json")).write_text(json.dumps({"provider":"gemini","symbolic":True}))
        (job/(n+".fallback")).write_text("symbolic")
        (job/(n+".credit.txt")).unlink()
    r.main(job);final=job/"final.mp4";stream=r.probe(final)["streams"]
    video=next(s for s in stream if s["codec_type"]=="video")
    verify(video["width"]==1080 and video["height"]==1920 and video["avg_frame_rate"]=="25/1",kind+" final dimensions/fps")
    verify(abs(float(video["duration"])-timeline["total"]-offset)<=.081,kind+" exact planned video duration")
    verify((job/"render.status").read_text()=="OK" and (job/"cover.jpg").stat().st_size>500,kind+" valid output and cover")
    caption=(job/"caption.txt").read_text()
    verify("example.test/article" in caption,kind+" source attribution")
    if kind=="normal":verify("Google Gemini" in caption and "InfoReel editorial illustration" in caption and "user-provided photo" in caption,"normal render preserves new image/photo provenance")
    if kind=="portrait":verify("Google Gemini" in caption,"portrait reference-panel generated provenance")
    if meta:
        panel=meta["layout"]["ref_panel"];rect=(panel["x"],panel["y"],panel["width"],panel["height"])
        t=meta["reel_start"]+.8+offset
        actual=frame(final,t,rect);expected=frame(job/"ref_processed.mp4",.8,(0,0,rect[2],rect[3]))
        verify(len(actual)==48*48*3 and diff(actual,expected)<12,kind+" moving reference displayed at planned time")
        verify(diff(frame(final,0.48+offset,rect),actual)>20 and diff(frame(final,meta["reel_start"]+meta["selected_duration"]+.4+offset,rect),actual)>20,kind+" normal visuals before and after reference")
        data=array("h",ff("-ss",t,"-i",final,"-t",.5,"-vn","-ar",16000,"-ac",1,"-f","s16le","-"))
        verify(tone_power(data,500)>10*tone_power(data,3000),kind+" source audio muted, narration retained")
        verify("authorized-footage" in caption and "Test credit" in caption,kind+" footage and panel photo credits")
    print("RENDERED",kind,video["duration"],flush=True)
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as d:
        base=Path(d);r.ASSETS_DIR=base/"assets";r.ASSETS_DIR.mkdir();r.BRAND_CFG=r.ASSETS_DIR/"brand.json"
        r.FONT_DIR=base/"fonts";r.FONT_DIR.mkdir();(r.FONT_DIR/"MaterialIcons-Regular.codepoints").write_text("")
        (r.FONT_DIR/"MaterialIcons-Regular.ttf").touch()
        if "--premium" in sys.argv:fixture(base,"portrait",premium=True)
        else:
            for kind in (sys.argv[1:] or ["landscape","portrait","square","normal"]):fixture(base,kind)
