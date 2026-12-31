"""Mock existing TTS transport. Verify English vs legacy Hindi request language."""
import base64, json,sys,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import tts
class Response:
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self):return json.dumps({"audios":[base64.b64encode(b"fixture"*200).decode()]}).encode()
with tempfile.TemporaryDirectory() as d:
    for lang,want in [(None,"hi-IN"),("english","en-IN")]:
        cfg=dict(tts.DEFAULT_CFG,sarvam_key="fixture")
        if lang:cfg["narration_language"]=lang
        with patch.object(tts.urllib.request,"urlopen",return_value=Response()) as req:
            out=Path(d)/"voice.mp3";tts.run_sarvam("original test",out,cfg)
            assert json.loads(req.call_args.args[0].data)["target_language_code"]==want
            assert out.stat().st_size>1000
            print("PASS selected TTS language",want)
