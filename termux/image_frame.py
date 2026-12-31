"""Non-destructive reframe of a user-generated image for a reel.
The original file is retained; no source or watermark metadata is edited.
"""
import json, subprocess, sys
from pathlib import Path

def run(*args):
    return subprocess.run(list(map(str,args)), check=True, capture_output=True,text=True,timeout=45).stdout

def frame_image(cfg):
    source=Path(cfg["input"]);dest=Path(cfg["output"])
    if not source.is_file() or source.resolve()==dest.resolve():
        raise ValueError("Distinct existing source and output required")
    bottom=float(cfg.get("bottom_percent",8));right=float(cfg.get("right_percent",0))
    if not 0<=bottom<=20 or not 0<=right<=15:
        raise ValueError("Framing margin out of range")
    info=json.loads(run("ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height","-of","json",source))
    w,h=info["streams"][0]["width"],info["streams"][0]["height"]
    # Clip only the requested edge margins. No image-wide logo detection/erase.
    fw=max(2,int(w*(100-right)/100)//2*2);fh=max(2,int(h*(100-bottom)/100)//2*2)
    if fw<64 or fh<64:raise ValueError("Image too small")
    tmp=dest.with_name(dest.stem+".frame.tmp.png")
    try:
        run("ffmpeg","-nostdin","-v","error","-y","-i",source,"-vf",f"crop={fw}:{fh}:0:0","-frames:v","1","-c:v","png","-threads","1",tmp)
        if not tmp.is_file() or tmp.stat().st_size<100:raise ValueError("No framed image")
        tmp.replace(dest)
    finally:tmp.unlink(missing_ok=True)
    return {"status":"OK","width":fw,"height":fh,"bottom_percent":bottom,"right_percent":right}

if __name__=="__main__":
    cfg,out=map(Path,sys.argv[1:3])
    try:result=frame_image(json.loads(cfg.read_text()))
    except Exception as e:result={"status":"ERROR","error":str(e)[-240:]}
    tmp=out.with_suffix(".tmp");tmp.write_text(json.dumps(result));tmp.replace(out)
