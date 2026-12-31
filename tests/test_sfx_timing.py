"""Normalize only optional Creator cue position; preserve mandatory validation."""
import copy,json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import creator as cr
import commentary as c

for v in [0,.15,.5,1]:
    assert cr.normalize_sfx_at(v)==(v,None)
    s={"sfx_at":v}
    assert cr.repair_scene_sfx(s)==v and s=={"sfx_at":v}
assert cr.repair_scene_sfx({})==.15
for v,x in [("0.4",.4),("50%",.5),(" 75 % ",.75),("0%",0),("100%",1)]:
    assert cr.normalize_sfx_at(v)==(x,cr.SFX_CONVERTED_NOTICE)
for v in [None, True,False,-1,1.01,15,2.4,"2 seconds","15",{},[],float("nan"),float("inf"),float("-inf"),10**1000,"NaN%","101%",""]:
    s={"sfx_at":v}
    assert cr.repair_scene_sfx(s)==.15
    assert s=={"sfx_at":.15,"_sfx_at_notice":cr.SFX_FALLBACK_NOTICE}
    assert cr.repair_scene_sfx(s)==.15 and s["_sfx_at_notice"]==cr.SFX_FALLBACK_NOTICE
print("PASS valid, missing, string, percentage, seconds/out-of-range, non-finite, boolean and malformed SFX timing")
with tempfile.TemporaryDirectory() as tmp:
    job=Path(tmp)/"test-job";job.mkdir()
    info={"sha256":"source-sha","duration":10}
    cfg={"video_mode":"creator","creator_style":"serious","creator_visuals":"source","creator_language":"english","length":{"sec":10,"scenes":3}}
    c.atomic(job/"job_settings.json",cfg)
    c.atomic(job/"video_analysis.json",dict(info,source_sha256=info["sha256"],shots=[]))
    p={"job":job.name,"source_sha256":info["sha256"],"script_request_id":"exact-request","title_en":"An original fixture","mode":"creator","creative_style":"serious","creative_angle":"Original editorial commentary","scenes":[{"line":"A striking moment.","source_start":0,"source_end":2,"reason":"Original fixture","sfx":"whoosh","sfx_at":.15}]}
    assert c.validate_plan(job,copy.deepcopy(p),info)==p
    prompt=c.plan_prompt(job)
    assert "optional JSON NUMBER in the closed range 0 to 1" in prompt and "Do NOT use seconds" in prompt
    for value,expected in [(15,.15),("50%",.5),(None,.15),([], .15),(.7,.7)]:
        src=copy.deepcopy(p);src["scenes"][0]["sfx_at"]=value
        c.atomic(job/"video_plan_candidate.json",src)
        with patch.object(c,"verified_source",return_value=info):
            got=c.save_plan(job,"manual")
            assert got["scenes"][0]["sfx_at"]==expected
            assert got["scenes"][0]["line"]==p["scenes"][0]["line"]
            assert got["script_request_id"]==p["script_request_id"]
            assert c.read(job/"video_plan.json")==got
            assert c.read(job/"video_plan_candidate.json")==src
            with patch.object(c,"gemini",return_value=copy.deepcopy(src)):
                assert c.save_plan(job,"api")==got
    print("PASS manual saved-candidate recovery and mocked API import use the same actual plan validation")
    for k,v in [("job","wrong"),("source_sha256","wrong")]:
        bad=copy.deepcopy(p);bad[k]=v;c.atomic(job/"video_plan_candidate.json",bad)
        with patch.object(c,"verified_source",return_value=info):
            try:c.save_plan(job,"manual")
            except ValueError as e:assert "different job/source" in str(e)
            else:raise AssertionError("Wrong source identity accepted")
    for k,v in [("effect","arbitrary command"),("source_end",20),("sfx","unknown"),("original_id",0)]:
        bad=copy.deepcopy(p);bad["scenes"][0][k]=v;bad["scenes"][0]["sfx_at"]=15
        try:c.validate_plan(job,bad,info)
        except ValueError:pass
        else:raise AssertionError("Invalid required field accepted: "+k)
    print("PASS strict identity, clip bounds, SFX enum and Creator effect/ID handling remain enforced")
# Inspect the effective FFmpeg graph: absolute cue time uses scene frame
# offset + actual speech-sized duration, not source-video time.
class GraphCapture:
    def ff(self,*args,**kwargs):
        self.graph=args[args.index("-filter_complex")+1]
for timeline_value,raw_value,delay in [(.15,50,2300),(.5,15,3000),(None,"75%",3500),(None,"22 seconds",2300)]:
    cap=GraphCapture()
    scene={"sfx_file":"fixture.wav","start_frame":50,"duration":2}
    if timeline_value is not None:scene["sfx_at"]=timeline_value
    t={"scenes":[scene],"total":4}
    assert cr.mix_audio(cap,Path("."),{"scenes":[{"sfx_at":raw_value}]},t,"fixture.mp4","output.mp4")
    assert f"adelay={delay}:all=1" in cap.graph,cap.graph
print("PASS actual mixer builds frame-relative FFmpeg cue delay; legacy raw fallback is safe")
print("SFX TIMING REGRESSION PASSED")
