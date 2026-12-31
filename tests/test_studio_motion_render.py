"""Actual motion graphics export with deliberately text-clear synthetic artwork."""
from pathlib import Path
import json,tempfile,sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import premium as p,render as r,commentary as c
def put(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False),encoding="utf-8")
with tempfile.TemporaryDirectory() as d:
    base=Path(d);job=base/"motion";job.mkdir()
    r.ASSETS_DIR=base/"assets";r.ASSETS_DIR.mkdir();r.BRAND_CFG=r.ASSETS_DIR/"brand.json"
    art=base/"art.png";p.ff("-f","lavfi","-i","testsrc2=s=864x1080:r=25","-frames:v",1,art)
    put(job/"job_settings.json",{"studio":{"profile":"premium","intro":"premium","intro_sfx":False}})
    put(job/"brand.snapshot.json",{"handle":"Studio Test"})
    put(job/"article.meta.json",{"resolved_url":"https://www.example.org/example"})
    (job/"article.txt").write_text("Synthetic QA source. This is a design test with values 9, 13, 6, 3, 250 and 500.")
    scenes=[]
    for i,secs in enumerate([4.0,1.4,1.4,1.1],1):
        (job/f"s{i:02}.png").write_bytes(art.read_bytes())
        put(job/f"s{i:02}.generated.json",{"provider":"gemini"})
        p.ff("-f","lavfi","-i",f"sine=frequency=500:sample_rate=48000:duration={secs}","-c:a","pcm_s16le",job/f"s{i:02}.wav")
        scene={"line":"यह केवल दृश्य और गति का परीक्षण है","caption_en":"EXAMPLE","visual":"Synthetic test art","type":"data" if i in (2,3) else "event"}
        if i==2:scene["stats"]=[{"value":"9","label":"EXAMPLE CHECKPOINTS"},{"value":"13","label":"EXAMPLE TOTAL"},{"value":"6 Girls / 3 Boys","label":"COMPLETE TEXT TEST"}]
        if i==3:scene.update({"stats":[{"value":"250 ml","label":"EXAMPLE A"},{"value":"500 ml","label":"EXAMPLE B"}],"stat_style":"comparison","comparison_unit":"ml"})
        scenes.append(scene)
    put(job/"plan.json",{"job":"motion","title_en":"MOTION GRAPHICS TEST","category":"TECH","intro_detail":"Synthetic layout sample","scenes":scenes})
    # Exercise real renderer's clear-OCR branch deterministically: artwork is a known
    # synthetic test pattern with no letters, not an OCR fixture. OCR actual test runs separately.
    p.ocr_image=lambda img:{"status":"clear","boxes":0}
    r.write_timeline(job);timeline=json.loads((job/"timeline.json").read_text())
    r.main(job)
    assert (job/"render.status").read_text()=="OK",(job/"render.status").read_text()
    c.verify_output(job/"final.mp4",timeline["total"]+1.52,1080,1920)
    report=json.loads((job/"studio_layout.json").read_text())
    assert report["scenes"][0]["presentation"]=="bounded AI cover",report
    assert report["scenes"][0]["motion"]=="push–drift–release",report
    assert report["scenes"][1]["stat_count"]==3
    assert report["scenes"][2]["stat_style"]=="comparison"
    # Test full video frames in the visual region only; captions/progress cannot fake motion.
    def visual(at):
        return subprocess.check_output(["ffmpeg","-v","error","-ss",str(at),"-i",str(job/"final.mp4"),"-frames:v","1","-vf","crop=800:1000:140:200,scale=48:60","-pix_fmt","rgb24","-f","rawvideo","-"])
    a,b=visual(1.80),visual(3.7)
    assert len(a)==len(b)==48*60*3 and sum(abs(x-y) for x,y in zip(a,b))/len(a)>1
    assert r.editorial_source(job)=="example.org"
    print("PASS actual 1080x1920 motion graphics full render, generated cover, long-scene motion, 3-card grid, comparison and exact duration")
