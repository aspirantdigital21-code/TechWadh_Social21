"""Real source-only MP4 integration: offline synthetic footage/audio, not live AI."""
import base64, io, json, math, subprocess, sys, tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import commentary as c
import render as r

def ok(msg): print("PASS",msg,flush=True)
def reject(fn,msg):
    try: fn()
    except (ValueError,FileNotFoundError): ok(msg)
    else: raise AssertionError(msg)

def fixture(root,w,h):
    job=root/"12345"; job.mkdir()
    src=root/"original.mp4"
    # Original color-changing synthetic clip with audio, generated specifically for testing.
    c.ff("-f","lavfi","-i",f"testsrc2=size={w}x{h}:rate=25:duration=4",
         "-f","lavfi","-i","sine=frequency=230:sample_rate=48000:duration=4",
         "-c:v","libx264","-threads","2","-c:a","aac","-shortest",src)
    cfg={"kind":"local","path":str(src),"rights_confirmed":True,"credit":"Synthetic source test / owner",
         "allow_source_audio":True}
    c.atomic(job/"video_input.json",cfg)
    info=c.import_source(job)
    assert (info["width"],info["height"])==(w,h) and info["has_audio"]
    c.atomic(job/"job_settings.json",{"video_mode":"commentary","length":{"sec":3,"scenes":2},"captions":True,"allow_crop":True,"source_volume":0})
    ins=c.inspect(job);chunk=ins["chunks"][0]
    assert chunk["start"]==0 and abs(chunk["end"]-info["duration"])<.001 and Path(chunk["file"]).is_file()
    assert c.analysis_prompt(chunk,True).find(chunk["id"])>=0
    # Explicit mock analysis validates contract/coverage; real media inspection above.
    a={"analysis_id":chunk["id"],"summary":"Synthetic test pattern","shots":[{"start":0,"end":chunk["end"],"visual":"Moving test pattern","speech":"No speech, synthetic tone","text":"none","uncertainty":"none","focus_x":.5,"focus_y":.5}],"claims":[]}
    reject(lambda:c.validate_analysis(dict(a,analysis_id="wrong"),chunk),"wrong analysis id rejected")
    invalid=dict(a,shots=[dict(a["shots"][0],end=1)])
    reject(lambda:c.validate_analysis(invalid,chunk),"incomplete coverage rejected")
    c.atomic(job/"video_analysis"/"manual_01.json",a)
    c.analyze_chunk(job,1,"manual")
    combined=c.combine(job);assert combined["shots"][0]["end"]==info["duration"]
    plan={"job":job.name,"source_sha256":info["sha256"],"title_en":"Source Only Test","mode":"commentary","scenes":[
        {"line":"यह पहला दृश्य है","caption_en":"First","source_start":2,"source_end":2.4,"reason":"Test freeze","fit":"fit","speed":1},
        {"line":"यह पहले का दृश्य है","caption_en":"Second","source_start":0,"source_end":1.6,"reason":"Test replay","fit":"blur" if w>h else "fill","focus_x":.1,"focus_y":.8,"speed":"auto"}]}
    reject(lambda:c.validate_plan(job,dict(plan,source_sha256="bad"),info),"wrong source hash rejected")
    bad=dict(plan,scenes=[dict(plan["scenes"][0],source_end=999)])
    reject(lambda:c.validate_plan(job,bad,info),"out-of-range trim rejected")
    c.atomic(job/"video_plan_candidate.json",plan)
    saved=c.save_plan(job,"manual")
    assert "fit" not in saved["scenes"][1] and "speed" not in saved["scenes"][0]
    # Simulate the user's explicit approved editor changes.
    c.atomic(job/"video_plan.json",plan)
    if w==h:
        cfg=c.read(job/"job_settings.json"); cfg.update(allow_privacy_blur=True,source_volume=.12)
        c.atomic(job/"job_settings.json",cfg)
        plan["scenes"][0]["privacy_blur"]=[.05,.05,.30,.20]
        c.atomic(job/"video_plan.json",plan)
    # API transport contract: no live credentials/network used.
    (root/"assets").mkdir()
    c.atomic(root/"assets"/"video_ai.json",{"api_key":"test-only","model":"gemini-test"})
    def fake(req,timeout):
        body=json.loads(req.data)
        parts=body["contents"][0]["parts"]
        assert req.get_header("X-goog-api-key")=="test-only"
        assert base64.b64decode(parts[0]["inlineData"]["data"])==Path(chunk["file"]).read_bytes()
        assert parts[0]["videoMetadata"]["fps"]==4 and chunk["id"] in parts[1]["text"]
        return io.BytesIO(json.dumps({"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":json.dumps(a)}]}}]}).encode())
    with patch.object(c.urllib.request,"urlopen",fake):
        assert c.analyze_chunk(job,1,"api")["analysis_id"]==chunk["id"]
    ok("Gemini API sends real proxy bytes, fps and timestamp prompt (mock transport)")
    for i in (1,2):
        c.ff("-f","lavfi","-i",f"sine=frequency={500+i*80}:sample_rate=48000:duration=1.3",
             "-c:a","pcm_s16le",job/f"s{i:02}.wav")
    return job,info

for w,h in [(320,180),(180,320),(240,240)]:
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); job,info=fixture(root,w,h)
        t=c.timeline(job); assert t["fps"]==25 and t["scenes"][0]["freeze"]>.5 and t["scenes"][1]["reordered"]
        assert sum(x["frames"] for x in t["scenes"])==round(t["total"]*25)
        reject(lambda:c.render_video(job),"approval required before export")
        # Test preview file and signature. No reference/image assets are present.
        res=c.render_video(job,True); assert Path(res["path"]).is_file() and c.read(job/"video_preview.json")["signature"]==t["signature"]
        c.atomic(job/"video_approval.json",{"signature":t["signature"]})
        # Verify signature invalidation on changes, then restore approval.
        cfg=c.read(job/"job_settings.json"); c.atomic(job/"job_settings.json",dict(cfg,captions=False))
        reject(lambda:c.render_video(job),"changed settings invalidate approval")
        c.atomic(job/"job_settings.json",cfg)
        res=c.render_video(job)
        assert Path(res["path"]).is_file() and (job/"cover.jpg").is_file()
        r.validate(job/"final.mp4",t["total"])
        assert "Synthetic source test / owner" in (job/"caption.txt").read_text()
        assert all("Synthetic source test / owner" in (job/f"{x}.txt").read_text() for x in ("youtube","instagram","facebook"))
        assert not list(job.glob("s*.png")) and not list(job.glob("s*.jpg"))
        ok(f"actual {w}x{h} source -> 1080x1920 H.264/AAC preview + final, freeze/replay labels, source credits"+(", authorized source audio mix + privacy blur" if w==h else ""))
        # Source file corruption invalidates source analysis.
        with c.source(job).open("ab") as f: f.write(b"x")
        reject(lambda:c.timeline(job),"changed source invalidates timeline")
print("COMMENTARY INTEGRATION PASSED",flush=True)
