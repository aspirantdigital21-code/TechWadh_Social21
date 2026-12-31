"""Backend validation of automatic app video analysis: offline, no live provider."""
import sys, tempfile, json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import commentary as c

def checked(fn, message):
    try: fn()
    except ValueError: print("PASS",message)
    else: raise AssertionError(message)

with tempfile.TemporaryDirectory() as td:
    job=Path(td)/"123";job.mkdir();folder=job/"video_analysis";folder.mkdir()
    sha="video-source-hash";chunk={"index":1,"id":"chunk-id","start":0,"end":2,"file":"/test.mp4"}
    c.atomic(job/"video_inspection.json",{"source_sha256":sha,"chunks":[chunk],"duration":2,"has_audio":False})
    rec={"analysis_id":"chunk-id","request_id":"request-1","provider":"gemini","state":"sent"}
    data={"analysis_id":"chunk-id","request_id":"request-1","media_received":True,"summary":"Actual synthetic test footage",
          "shots":[{"start":0,"end":2,"visual":"Test pattern","speech":"unavailable","text":"none","uncertainty":"none"}],"claims":[]}
    attempt=folder/"app_attempt_01.json";response=folder/"app_01.json"
    with patch.object(c,"verified_source",return_value={"sha256":sha,"duration":2,"has_audio":False}):
        c.atomic(attempt,dict(rec,state="prepared"));c.atomic(response,data)
        checked(lambda:c.analyze_chunk(job,1,"app"),"unsubmitted app request rejected")
        c.atomic(attempt,rec);c.atomic(response,dict(data,request_id="wrong"))
        checked(lambda:c.analyze_chunk(job,1,"app"),"stale app nonce rejected")
        c.atomic(response,dict(data,media_received=False))
        checked(lambda:c.analyze_chunk(job,1,"app"),"app missing actual media rejected")
        c.atomic(response,dict(data,shots=[dict(data["shots"][0],end=1)]))
        checked(lambda:c.analyze_chunk(job,1,"app"),"incomplete timestamp coverage rejected")
        c.atomic(response,data)
        result=c.analyze_chunk(job,1,"app")
        assert result["analysis_method"]=="app" and result["app_provider"]=="gemini"
        combined=c.combine(job)
        assert combined["analysis_sources"]==[{"chunk":1,"method":"app","provider":"gemini"}]
        print("PASS app JSON validated, source mapping and method provenance retained")
        c.atomic(attempt,dict(rec,provider="chatgpt"))
        assert c.analyze_chunk(job,1,"app")["app_provider"]=="chatgpt"
        print("PASS selected ChatGPT video-capable app uses the same backend")
print("APP ANALYSIS CONTRACT PASSED")
