#!/usr/bin/env python3
import json,sys,tempfile,subprocess,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as td:
    d=Path(td)
    (d/"assets").mkdir();(d/"assets/reference_mode.json").write_text('{"mode":"off"}')
    (d/"123").mkdir();(d/"123/job_settings.json").write_text('{"reference_mode":"manual"}')
    (d/"456").mkdir();(d/"456/job_settings.json").write_text('{}');(d/"456/final.mp4").write_bytes(b"fixture")
    for action,name in [("--health","health.json"),("--backup","backup.json")]:
        subprocess.run([sys.executable,str(root/"termux/studio.py"),action,str(d),str(d/name)],check=True)
    health=json.loads((d/"health.json").read_text())
    assert "ffmpeg version" in health["FFmpeg"].lower() and "ffprobe version" in health["FFprobe"].lower()
    assert health["Storage"].startswith("read/write OK")
    print("PASS actual Termux-style health command and storage verification")
    backup=json.loads((d/"backup.json").read_text());assert backup["status"]=="OK"
    with zipfile.ZipFile(backup["path"]) as z:
        assert z.testzip() is None and "assets/reference_mode.json" in z.namelist() and "123/job_settings.json" in z.namelist()
        assert "456/final.mp4" not in z.namelist()
    print("PASS actual backup ZIP, restoreable files, completed jobs excluded")
