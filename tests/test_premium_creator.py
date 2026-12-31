"""Smart Creator (hybrid) preview and final end-to-end with synthetic visuals."""
from pathlib import Path
import tempfile,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import commentary as c, premium as p
with tempfile.TemporaryDirectory() as td:
    root=Path(td);job=root/"123";job.mkdir()
    src=root/"source.mp4"
    c.ff("-f","lavfi","-i","testsrc2=s=180x320:r=25:d=6","-c:v","libx264","-threads",2,src)
    c.atomic(job/"video_input.json",{"kind":"local","path":str(src),"rights_confirmed":True,"credit":"Synthetic test clip"})
    info=c.import_source(job)
    cfg={"video_mode":"creator","creator_style":"witty","creator_visuals":"hybrid","creator_language":"english","creator_audio":False,"creator_heavy":False,"length":{"sec":15,"scenes":3},"captions":True,"source_volume":0,"allow_crop":False,
        "studio":{"smart_layout":True,"intro":"premium","intro_sfx":True,"timeline_approval":False}}
    c.atomic(job/"job_settings.json",cfg);c.atomic(job/"brand.snapshot.json",{"handle":"Test Brand"})
    c.atomic(job/"video_analysis.json",{"source_sha256":info["sha256"],"duration":info["duration"],"summaries":["Pattern"],"shots":[{"start":0,"end":6,"visual":"Pattern","focus_x":.5,"focus_y":.5}],"claims":[]})
    scenes=[]
    for i,kind in enumerate(("source","ai","split"),1):
        scenes.append({"original_id":i,"line":"The plot just switched.","caption_en":"","source_start":(i-1)*1.6,"source_end":i*1.6,"focus_x":.5,"focus_y":.5,
            "reason":"Original test","visual_kind":kind,"visual_prompt":"Original conceptual pattern illustration","camera":"push" if i==1 else "pull","grade":"vivid","layout":"full_bleed","effect":"none","transition":"cut" if i==1 else "wipe","punch":"PLOT TWIST" if i==1 else "","sfx":"none","fit":"fit","speed":"auto"})
        if kind!="source":c.ff("-f","lavfi","-i","testsrc=s=180x320:r=1","-frames:v",1,job/f"creator_{i:02}.png")
        c.ff("-f","lavfi","-i","sine=frequency=550:sample_rate=48000:duration=1.0","-c:a","pcm_s16le",job/f"s{i:02}.wav")
    plan={"job":job.name,"source_sha256":info["sha256"],"title_en":"Original pattern reaction","mode":"creator","category":"COMMENTARY","creative_angle":"Original perspective on a synthetic pattern","creative_style":"witty","music_mood":"none","scenes":scenes}
    c.atomic(job/"video_plan.json",plan)
    t=c.timeline(job);assert t["creator"] and not any(x.get("needs_edit") for x in t["scenes"])
    prev=c.render_video(job,True);c.verify_output(Path(prev["path"]),t["final_total"],540,960)
    c.atomic(job/"video_approval.json",{"signature":t["signature"],"mode":"automatic"})
    result=c.render_video(job);c.verify_output(Path(result["path"]),t["final_total"],1080,1920)
    assert "illustrations" in (job/"caption.txt").read_text() and "Synthetic test clip" in (job/"caption.txt").read_text()
    print("PASS premium Creator source + AI + split preview/final, caption lane, intro and exact frame count",flush=True)
