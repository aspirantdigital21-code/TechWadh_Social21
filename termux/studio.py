"""Local Termux round-trip diagnostics and private backups."""
import json, os, shutil, subprocess, sys, time, zipfile
from pathlib import Path

def cmd(*args):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=8)
        return ((p.stdout or p.stderr).splitlines() or ["NO MATCH / NO OUTPUT"])[0][:240] if p.returncode==0 else "ERROR ("+str(p.returncode)+")"
    except Exception as e:return "UNAVAILABLE: "+type(e).__name__

def health(root):
    info={"Python":sys.version.split()[0],"FFmpeg":cmd("ffmpeg","-version"),"FFprobe":cmd("ffprobe","-version"),"yt-dlp":cmd("yt-dlp","--version"),"Hindi font":cmd("fc-list",":lang=hi","family"),"English font":cmd("fc-match","DejaVu Sans"),"Termux service":"OK (Python round trip)"}
    try:
        import premium
        info["Studio renderer"]=premium.VERSION
    except Exception:info["Studio renderer"]="Unavailable — run termux/update.sh"
    try:
        probe=root/".health_probe";probe.write_text("test");probe.unlink()
        info["Storage"]="read/write OK; %.1f GiB free"%(shutil.disk_usage(root).free/2**30)
    except OSError:info["Storage"]="ERROR: write or disk check failed"
    return info

def backup(root):
    folder=root/"backups";folder.mkdir(exist_ok=True)
    dest=folder/("InfoReel_private_"+time.strftime("%Y%m%d_%H%M%S")+".zip")
    temp=dest.with_suffix(".tmp")
    try:
        with zipfile.ZipFile(temp,"w",zipfile.ZIP_DEFLATED,allowZip64=True) as z:
            for d in root.iterdir():
                if not d.is_dir() or d.name=="backups":continue
                if d.name!="assets" and ((d/"final.mp4").exists() or (d/"discarded").exists() or not any((d/n).exists() for n in ("job_settings.json","plan.json","article.txt"))):continue
                for f in d.rglob("*"):
                    if f.is_file() and not f.is_symlink() and not f.name.endswith((".tmp",".part")):z.write(f,f.relative_to(root))
        temp.replace(dest);return {"status":"OK","path":str(dest),"bytes":dest.stat().st_size}
    finally:temp.unlink(missing_ok=True)

if __name__=="__main__":
    mode,root,out=sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3])
    try:result=health(root) if mode=="--health" else backup(root) if mode=="--backup" else {"status":"ERROR","error":"Unknown command"}
    except Exception as e:result={"status":"ERROR","error":str(e)}
    tmp=out.with_suffix(".tmp");tmp.write_text(json.dumps(result));tmp.replace(out)
