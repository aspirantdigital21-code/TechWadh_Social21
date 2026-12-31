from pathlib import Path
import tempfile,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'termux'))
import premium as p,render as r
def put(f,x):f.write_text(json.dumps(x))
with tempfile.TemporaryDirectory() as d:
 b=Path(d);j=b/'test';j.mkdir();r.ASSETS_DIR=b/'assets';r.ASSETS_DIR.mkdir();r.BRAND_CFG=r.ASSETS_DIR/'brand.json'
 put(j/'job_settings.json',{'studio':{'intro':'quick','intro_sfx':True,'smart_layout':True}})
 put(j/'brand.snapshot.json',{'handle':'TEST'})
 put(j/'plan.json',{'job':'test','title_en':'PREMIUM STUDIO','category':'TECH','scenes':[{'line':'यह परीक्षण है','caption_en':'Test','type':'event','visual':'Original test'} for _ in range(4)]})
 p.ff('-f','lavfi','-i','testsrc2=s=540x960','-frames:v',1,j/'s01.png')
 p.ff('-f','lavfi','-i','testsrc2=s=180x112','-frames:v',1,j/'logo.snapshot.png')
 p.ff('-f','lavfi','-i','sine=frequency=500:duration=0.6','-c:a','pcm_s16le',j/'s01.wav')
 for i in range(2,5):
  for ext in ('png','wav'):(j/f's{i:02}.{ext}').write_bytes((j/f's01.{ext}').read_bytes())
 r.write_timeline(j);r.main(j)
 assert (j/'render.status').read_text()=='OK'
 assert (j/'final.mp4').stat().st_size>500 and (j/'cover.jpg').stat().st_size>500
 print('PASS basic smart layout with logo, branded intro and cover')
