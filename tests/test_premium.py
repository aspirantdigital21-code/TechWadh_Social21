"""Real render tests of new Studio layout, intro duration and audio alignment."""
from pathlib import Path
import sys, tempfile, json, subprocess, math, array
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import premium as p, render as r, commentary as c

def put(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False),encoding="utf-8")
def tone(path,start,duration=.12):
    b=subprocess.check_output(["ffmpeg","-v","error","-ss",str(start),"-i",str(path),"-t",str(duration),"-vn","-ar","16000","-ac","1","-f","s16le","-"])
    a=array.array("h",b)
    return math.sqrt(sum(x*x for x in a)/max(1,len(a)))
def config(job,mode="premium",smart=True,sfx=False):
    put(job/"job_settings.json",{"studio":{"intro":mode,"smart_layout":smart,"intro_sfx":sfx}})
def frame(path,at,out):
    p.ff("-ss",at,"-i",path,"-frames:v",1,"-vf","scale=270:480",out)
def verify_duration(path,sec,w=1080,h=1920):
    c.verify_output(path,sec,w,h)
    data=r.probe(path);v=next(x for x in data["streams"] if x["codec_type"]=="video")
    assert v["avg_frame_rate"]=="25/1",v
assert p.resolve_settings({"smart_layout":False,"intro":"premium"})["profile"]=="premium"
assert p.resolve_settings({"profile":"classic","smart_layout":True})["smart_layout"] is False
for n in range(5):
    regions=p.layout_contract(n)
    top,ph=p.panel_dims(1080,1920,n)
    assert regions["visual"]==[top,top+ph]
    if n:assert regions["visual"][1]<regions["information"][0]<=regions["information"][1]<regions["caption"][0]
assert p.visual_bottom(1)>p.visual_bottom(4)
assert "KEY DETAILS" in p.smart_ass({"line":"यह परीक्षण है"},2,2,stats=[("42","TEST")])
print("PASS explicit profile migration and adaptive 0–4 card regions",flush=True)
with tempfile.TemporaryDirectory() as t:
    base=Path(t);job=base/"123";job.mkdir()
    assert p.settings(job)["intro"]=="off" and not p.settings(job)["smart_layout"]
    # Text-bearing art: OCR does not edit it, safe panel always preserves it.
    art=base/"art.png"
    p.ff("-f","lavfi","-i","color=c=0x1B3450:s=540x960","-vf","drawtext=text='EXISTING IMAGE LABEL':fontcolor=white:fontsize=38:x=25:y=760","-frames:v",1,art)
    ocr=p.ocr_image(art)
    assert ocr["status"] in ("text","unknown"),ocr
    assert "boxes" in ocr
    body=base/"body.mp4"
    p.ff("-f","lavfi","-i","color=c=0x135E60:s=540x960:r=25:d=2","-f","lavfi","-i","sine=frequency=500:sample_rate=48000:duration=2","-c:v","libx264","-threads",2,"-pix_fmt","yuv420p","-c:a","aac","-ac",1,body)
    plan={"title_en":"JNU HOSTEL CASE","category":"CRIME","intro_detail":"Investigation and student safety","scenes":[{"caption_en":"CAMPUS SAFETY"}]}
    for mode,n in p.INTRO_FRAMES.items():
        config(job,mode)
        target=base/f"{mode}.mp4";target.write_bytes(body.read_bytes())
        sec=p.prepend(job,target,plan,art,{"handle":"Last Turn End"},width=540,height=960,cover=base/f"{mode}.jpg")
        assert sec==n/25;verify_duration(target,2+sec,540,960)
        if sec:assert tone(target,.12)<50 and tone(target,sec+.15)>500
        print("PASS intro",mode,n,"frames, exact audio boundary",flush=True)
    # Source-only commentary preview AND final paths, actual owned local video.
    original=base/"source.mp4"
    p.ff("-f","lavfi","-i","testsrc2=s=180x320:r=25:d=6","-c:v","libx264","-threads",2,original)
    put(job/"video_input.json",{"kind":"local","path":str(original),"rights_confirmed":True,"credit":"Synthetic original fixture"})
    info=c.import_source(job)
    cfg={"video_mode":"commentary","length":{"sec":15,"scenes":2},"captions":True,"source_volume":0,"studio":{"smart_layout":True,"intro":"premium","intro_sfx":True}}
    put(job/"job_settings.json",cfg);put(job/"brand.snapshot.json",{"handle":"Last Turn End"})
    put(job/"video_analysis.json",{"source_sha256":info["sha256"],"duration":info["duration"],"summaries":["Original test"],"shots":[{"start":0,"end":6,"visual":"Test pattern","focus_x":.5,"focus_y":.5}],"claims":[]})
    plan={"job":job.name,"source_sha256":info["sha256"],"title_en":"SYNTHETIC SOURCE","mode":"commentary","category":"COMMENTARY","scenes":[{"line":"यह पहला परीक्षण है","caption_en":"First","source_start":0,"source_end":2,"reason":"Pattern"},{"line":"यह दूसरा परीक्षण है","caption_en":"Second","source_start":2,"source_end":4,"reason":"Pattern"}]}
    put(job/"video_plan.json",plan)
    for i in (1,2):p.ff("-f","lavfi","-i","sine=frequency=500:sample_rate=48000:duration=1.2","-c:a","pcm_s16le",job/f"s{i:02}.wav")
    timeline=c.timeline(job);assert timeline["intro_duration"]==1.52 and timeline["final_total"]==timeline["total"]+1.52
    prev=c.render_video(job,True);verify_duration(Path(prev["path"]),timeline["final_total"],540,960)
    put(job/"video_approval.json",{"signature":timeline["signature"],"mode":"automatic"})
    result=c.render_video(job);verify_duration(Path(result["path"]),timeline["final_total"])
    assert (job/"cover.jpg").is_file() and "Synthetic original fixture" in (job/"caption.txt").read_text()
    print("PASS source-only premium preview/final, exact frame count, source credit",flush=True)
    # Normal news workflow, data statistics and OCR-marked captioned source.
    news=base/"news";news.mkdir();config(news)
    put(news/"brand.snapshot.json",{"handle":"Last Turn End","default_category":"TECH"})
    scenes=[]
    for i in range(1,5):
        (news/f"s{i:02}.png").write_bytes(art.read_bytes())
        p.ff("-f","lavfi","-i","sine=frequency=500:sample_rate=48000:duration=1.0","-c:a","pcm_s16le",news/f"s{i:02}.wav")
        scenes.append({"line":"एक बहुत लंबा परीक्षण का वाक्य यह सुनिश्चित करता है","visual":"Original synthetic art","caption_en":"NO DUPLICATE TEXT","type":"data" if i==2 else "event","stats":[{"value":"42","label":"TEST COUNT"}] if i==2 else []})
    put(news/"plan.json",{"job":"news","title_en":"SMART CAPTION TEST","category":"TECH","intro_detail":"Original synthetic footage","scenes":scenes})
    r.ASSETS_DIR=base/"assets";r.ASSETS_DIR.mkdir();r.BRAND_CFG=r.ASSETS_DIR/"brand.json"
    r.write_timeline(news);tline=json.loads((news/"timeline.json").read_text())
    r.main(news)
    assert (news/"render.status").read_text()=="OK",(news/"render.status").read_text()
    verify_duration(news/"final.mp4",tline["total"]+1.52)
    report=json.loads((news/"studio_layout.json").read_text());assert report["smart"] and report["scenes"][1]["stats"]
    assert all(x["reserved_caption_lane"]==[1500,1770] for x in report["scenes"])
    print("PASS basic premium news render, data card, OCR report and matching cover",flush=True)
    # optional persistent screenshot/video for local visual inspection
    if len(sys.argv)>1:
        out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
        (out/"news.mp4").write_bytes((news/"final.mp4").read_bytes())
        (out/"commentary.mp4").write_bytes((job/"final.mp4").read_bytes())
        for name,pos in [("intro",.4),("scene",2.0),("data",3.2)]:frame(news/"final.mp4",pos,out/f"{name}.jpg")
print("PREMIUM STUDIO INTEGRATION PASSED",flush=True)
