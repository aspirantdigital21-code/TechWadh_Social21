"""Offline real Creator preview/final render with all fixture assets original.
Tones here are test signals, not copyrighted music or commercial audio."""
import json,sys,tempfile,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import commentary as c
import creator as cr
def expect_fail(f):
    try:f()
    except (ValueError,FileNotFoundError):return
    raise AssertionError("Expected rejection")
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);job=root/"123";job.mkdir();assets=root/"assets";assets.mkdir()
    original=root/"source.mp4"
    c.ff("-f","lavfi","-i","testsrc2=size=320x180:rate=25:duration=15","-c:v","libx264","-threads","2",original)
    c.atomic(job/"video_input.json",{"kind":"local","path":str(original),"rights_confirmed":True,"credit":"Original synthetic test source"})
    info=c.import_source(job)
    cfg={"video_mode":"creator","creator_style":"witty","creator_visuals":"hybrid","creator_language":"english","creator_heavy":True,"allow_crop":False,"allow_creator_matte":True,"creator_audio":True,"creator_audio_credit":"Original fixture test signal","length":{"sec":15,"scenes":8},"captions":True,"source_volume":0}
    c.atomic(job/"job_settings.json",cfg)
    a={"source_sha256":info["sha256"],"duration":info["duration"],"summaries":["Synthetic pattern"],"shots":[{"start":0,"end":15,"visual":"Test pattern","focus_x":.5,"focus_y":.5}],"claims":[]}
    c.atomic(job/"video_analysis.json",a)
    assert "not a CCTV describer" in c.plan_prompt(job)
    assert "'ai'" in c.plan_prompt(job) and "cutout only with user matte" in c.plan_prompt(job).lower()
    items=[
        ("source","push","motion_blur","cut"),
        ("ai","parallax","glow","fade"),
        ("split","pan","glitch","wipe"),
        ("background","pull","perspective","whip"),
        ("cutout","static","none","flash"),
        ("source","track","stabilize","cut"),
        ("source","static","speed_ramp","cut"),
        ("source","static","interpolate","cut"),
    ]
    scenes=[]
    for i,(kind,camera,effect,transition) in enumerate(items,1):
        # Exact valid source anchor. Actual voice fixture is short enough to avoid forced freeze.
        s={"original_id":i,"line":"A vivid original test narration.","caption_en":"","source_start":(i-1)*1.6,"source_end":i*1.6,"focus_x":.5,"focus_y":.55,"reason":"Synthetic evidence fixture","visual_kind":kind,"visual_prompt":"Original contextual illustration of moving test pattern","camera":camera,"effect":effect,"transition":transition,"grade":["neutral","cinematic","warm","cool","vivid","mono"][i%6],"punch":"NO NOTES." if i==1 else "","sfx":"whoosh" if i==3 else "none","sfx_at":2.4 if i==3 else .3,"fit":"fit","speed":"auto"}
        scenes.append(s)
        if kind!="source":
            c.ff("-f","lavfi","-i","testsrc=size=180x320:rate=1","-frames:v","1","-threads","1",job/f"creator_{i:02d}.png")
        if kind=="cutout":
            c.ff("-f","lavfi","-i","color=black:s=320x180","-vf","drawbox=x=80:y=30:w=160:h=120:color=white:t=fill","-frames:v","1","-threads","1",job/f"creator_{i:02d}.matte.png")
        c.ff("-f","lavfi","-i","sine=frequency=550:sample_rate=48000:duration=1.12","-c:a","pcm_s16le",job/f"s{i:02}.wav")
    for name,dur,hz in [("bgm_upbeat.mp3",3,140),("whoosh.mp3",.2,650)]:
        c.ff("-f","lavfi","-i",f"sine=frequency={hz}:duration={dur}","-c:a","libmp3lame",assets/name)
    p={"job":job.name,"source_sha256":info["sha256"],"title_en":"Creator Test","mode":"creator","category":"COMMENTARY","creative_angle":"Original joke about a synthetic moving pattern","creative_style":"witty","music_mood":"upbeat","scenes":scenes}
    c.atomic(job/"video_plan.json",p);c.validate_plan(job,p,info)
    bad=json.loads(json.dumps(p));bad["scenes"][0]["effect"]="shell command"
    expect_fail(lambda:c.validate_plan(job,bad,info));bad=json.loads(json.dumps(p));bad["scenes"][0]["punch"]="SLOW MOTION";expect_fail(lambda:c.validate_plan(job,bad,info))
    cfg2=dict(cfg,creator_visuals="source");c.atomic(job/"job_settings.json",cfg2);expect_fail(lambda:c.validate_plan(job,p,info));c.atomic(job/"job_settings.json",cfg)
    t=c.timeline(job);assert t["creator"] and len(t["scenes"])==8 and all(not x.get("needs_edit") for x in t["scenes"])
    assert t["music"] and t["scenes"][2]["sfx_file"];assert t["scenes"][2]["sfx_at"]==.15 and any(cr.SFX_FALLBACK_NOTICE in n for n in t["notes"]);assert "AI ILLUSTRATION" in cr.overlay_ass(c,scenes[1],t["scenes"][1],cfg,"Test")
    ass=cr.overlay_ass(c,scenes[0],t["scenes"][0],cfg,"Test Source")
    assert "NO NOTES." in ass and "SLOW MOTION" not in ass and "SPEED ADJUSTED" not in ass
    # Actual intermediate preview per effect. No unconditional pass.
    for i,(ts,ss) in enumerate(zip(t["scenes"],scenes),1):
        out=job/"video_work"/f"preview_{i:02}.mp4"
        c.scene_video(job,ts,ss,out,True);c.verify_output(out,ts["duration"],540,960)
        print("PASS actual effect preview",ts["visual_kind"],ts["camera"],ts["effect"],ts["transition"],flush=True)
    if "xfade" in cr.filters():
        for i in (2,3,4):assert (job/"video_work"/f"preview_{i:02}_prev.jpg").stat().st_size>0
    # Full file render, including the local music bed and timed sound cue.
    c.atomic(job/"video_approval.json",{"signature":t["signature"]})
    res=c.render_video(job);c.verify_output(Path(res["path"]),t["total"],1080,1920)
    assert "Original synthetic test source" in (job/"caption.txt").read_text() and "illustrations" in (job/"caption.txt").read_text() and "Original fixture test signal" in (job/"caption.txt").read_text()
    print("PASS actual full Creator H.264/AAC MP4 and credits, 8 effect scenes",flush=True)
    # Asset change invalidates approved signature.
    q=job/"creator_02.png";q.write_bytes(q.read_bytes()+b"test");assert c.timeline(job)["signature"]!=t["signature"]
    print("PASS changed image invalidates approval",flush=True)
    import wave, math, array
    pulse=root/"pulse.wav"
    data=array.array("h",(int(12000*math.sin(i*.3)) if ((i/8000)-.20)% .5<.05 else 0 for i in range(8000*8)))
    with wave.open(str(pulse),"wb") as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(data.tobytes())
    offset=cr.beat_offset(pulse,[{"start_frame":k} for k in (0,25,50,75,100,125)])
    assert 0.08<=offset<=0.28,offset
    print("PASS onset-based bed alignment with fixed speech timing",flush=True)
print("CREATOR INTEGRATION PASSED")
