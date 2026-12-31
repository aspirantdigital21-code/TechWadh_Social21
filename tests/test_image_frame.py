"""Actual image framing, original preservation and provenance/caption regression."""
import json,sys,tempfile,subprocess,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import image_frame as f,render as r
def ff(*args):
    return subprocess.run(["ffmpeg","-nostdin","-v","error","-y",*map(str,args)],check=True,capture_output=True).stdout
def check(c,name):
    assert c,name
    print("PASS",name)
with tempfile.TemporaryDirectory() as d:
    job=Path(d);src=job/"original.png";dest=job/"s01.png"
    # Synthetic red corner, not a downloaded vendor mark; image framing only.
    ff("-f","lavfi","-i","color=c=blue:s=600x1000","-vf","drawbox=x=540:y=945:w=50:h=45:color=red:t=fill","-frames:v",1,"-threads",1,src)
    before=hashlib.sha256(src.read_bytes()).hexdigest()
    v=f.frame_image({"input":str(src),"output":str(dest),"bottom_percent":8,"right_percent":0})
    check(v["width"]==600 and v["height"]==920,"actual 8-percent bottom margin")
    data=ff("-i",dest,"-frames:v",1,"-pix_fmt","rgb24","-f","rawvideo","-")
    check(max(data[0::3])<50,"synthetic bottom-corner mark outside framed pixels")
    check(hashlib.sha256(src.read_bytes()).hexdigest()==before,"original bytes preserved")
    v=f.frame_image({"input":str(src),"output":str(dest),"bottom_percent":4,"right_percent":10})
    check(v["width"]==540 and v["height"]==960,"adjustable right/bottom margin")
    try:f.frame_image({"input":str(src),"output":str(src)})
    except ValueError:check(True,"in-place processing rejected")
    else:raise AssertionError("source would be overwritten")
    (job/"s01.generated.json").write_text(json.dumps({"provider":"gemini","symbolic":True}))
    (job/"s02.png").write_bytes(dest.read_bytes());(job/"s02.fallback").write_text("local_card")
    (job/"photo.json").write_text('{"kind":"news"}')
    plan={"title_en":"Test","category":"TEST","scenes":[{"line":"यह परीक्षण है","label":"APPROVED SUBJECT","caption_en":"OLD"},{"line":"दूसरी पंक्ति है"}]}
    r.write_social_caption(job,plan,"")
    caption=(job/"caption.txt").read_text()
    check("Google Gemini" in caption and "symbolic illustration" in caption,"generated image origin credited")
    check("InfoReel editorial illustration" in caption and "user-provided photo" in caption,"local fallback and photo source credited")
    check(r.fallback_visual_caption(plan["scenes"][0])=="APPROVED SUBJECT","separate approved caption for symbolic fallback")
