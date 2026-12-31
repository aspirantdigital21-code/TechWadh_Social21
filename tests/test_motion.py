"""Motion renderer tests. No provider calls. --render exercises actual FFmpeg."""
import json
import sys
import tempfile
from pathlib import Path
import subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import motion
from PIL import Image

def scene(kind, items, title="Test motion", unit=""):
    return {"line":"यह एक उदाहरण है और अब प्रक्रिया समझिए।","caption_en":title,
            "visual":"Original animated graphic","motion":{"type":kind,"title":title,"subtitle":"Example only","items":[dict(label=a,value=b,detail=c) for a,b,c in items],"unit":unit}}
def check():
    source="Illustration: 15 min and 45 min; 2025 and 2026."
    items=[("First","15 min","First detail"),("Second","45 min","Second detail")]
    scenes=[scene(k,items,unit="min") for k in sorted(motion.TYPES)]
    plan={"title_en":"Original example","category":"TECH","scenes":scenes}
    actual,notes=motion.normalize(plan,source)
    assert len(actual)==len(motion.TYPES)
    assert next(x for x in actual if x["type"]=="comparison")["values"]==[15,45]
    for s in actual:
        for p in [0,.25,.6,1]:
            im=motion.draw_scene(s,"tech",p,2,"Original example")
            assert im.size==(720,1280)
    out,_=motion.normalize({"category":"TECH","scenes":[scene("metrics",[("Invented","9999 min","")])]},source)
    assert out[0]["type"]=="spotlight"
    out,_=motion.normalize({"category":"CRIME","scenes":[scene("form",items)]},source)
    assert out[0]["type"]=="spotlight"
    out,_=motion.normalize({"category":"TECH","scenes":[scene("timeline",[("First","2025",""),("Second","2026","")])]},source)
    assert out[0]["type"]=="timeline"
    assert motion.metric_text("45 min",1)=="45 min"
    assert motion.metric_text("45 min",.5)=="22 min"
    a=motion.subtitles(actual[0],2,2.2,None,"tech")
    assert "Dialogue:" in a and "यह" in a
    assert "Dialogue:" in motion.subtitles({"line":"अ"*100},2,2.2,None,"tech")
    assert motion.draw_scene({"type":"clip","title":"Provided video","subtitle":"","items":[]},"tech",1,1,"Test",clipframe=Image.new("RGB",(524,510),"red")).size==(720,1280)
    print("PASS all ten procedural layouts, animation frames, strict grounded numbers, comparison/timeline, sensitive fallback, caption and clip compositing")
def render():
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        p={"job":root.name,"title_en":"Example motion","category":"TECH","scenes":[scene("form",[("Task","Weekly review",""),("Time","Friday","")]),scene("metrics",[("Example","15 min","")])]}
        (root/"plan.json").write_text(json.dumps(p))
        (root/"article.txt").write_text("Example timing: 15 min.")
        (root/"job_settings.json").write_text(json.dumps({"studio":{"profile":"premium","intro":"quick"}}))
        # Synthetic visual-only test clip. No music, external assets or personal data.
        subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","testsrc2=s=320x240:r=25:d=0.5","-c:v","libx264",str(root/"motion_clip_02.mp4")],check=True)
        (root/"motion_clips.json").write_text('{"2":"motion_clip_02.mp4"}')
        for n in (1,2):
            # Test-only tone exercises actual speech-duration machinery.
            subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i","sine=frequency=440:duration=1.1","-ar","48000",str(root/f"s{n:02}.wav")],check=True)
        motion.main(root,True)
        assert (root/"motion_preview.status").read_text()=="OK"
        motion.main(root,False)
        assert (root/"render.status").read_text()=="OK"
        r=json.loads((root/"motion_layout.json").read_text())
        assert r["scenes"][1]["type"]=="clip"
        assert (root/"cover.jpg").stat().st_size>1000
        assert "provided footage" in (root/"caption.txt").read_text()
        print("PASS real preview and full H.264/AAC render, Hindi libass captions, clip shorter than narration, credits, cover, timing")
if __name__=="__main__":
    check()
    if "--render" in sys.argv:render()
