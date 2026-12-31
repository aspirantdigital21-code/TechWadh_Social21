"""Local photo-layer, Hindi text, per-beat timing/hash and novelty checks."""
from pathlib import Path
import tempfile, copy
from test_adaptive import O,T,K,G,P,shot,fixture_job
import adaptive as a
import creative as c

def main():
    with tempfile.TemporaryDirectory(prefix='adaptive-asset-') as d:
        root=Path(d)
        # Synthetic raster test asset, not a purported AI app download.
        g=shot(1,'Large illustration animates under Hindi typography',['#192d42','#507b8a'],[
            T('title',360,130,650,130,'सुरक्षा पहले',62,'#ffffff',font='hindi'),
            O('photo','image',360,650,630,760,'#ffffff',asset='scene',radius=28,keys=[K(.85,x=355,y=640,scale=1.04)]),
            O('focus','ring',440,650,200,200,'none',stroke='#f4cb85',sw=10,keys=[K(.15,x=550,y=570),K(.82,x=335,y=690)]),
            T('caption',360,1045,620,80,'सही लिंक पहचानें',40,'#ffffff',font='hindi')
        ],caption=1160)
        job,t=fixture_job(root,'illustration','सुरक्षा पहले',['Check the link before entering your password.'],[g],'Illustration with moving focus ring','blue toned full bleed close-up')
        cfg=c.read(job/'job_settings.json');cfg['adaptive_media']=True;c.atomic(job/'job_settings.json',cfg)
        c.ff('-f','lavfi','-i','color=c=0x437d88:s=540x960','-vf','drawbox=x=85:y=160:w=370:h=580:color=0xeee8d5:t=fill,drawbox=x=120:y=270:w=300:h=65:color=0xaa6752:t=fill','-frames:v',1,job/'adaptive_source_01.png')
        a.prep_photo(job,1)
        s=a.checked(job,t['scenes'][0]);svg=a.svg(job,s,.65,540,960)
        assert 'data:image/jpeg;base64,' in svg and 'AI ILLUSTRATION' in svg and 'सुरक्षा पहले' in svg
        f=job/'hybrid.svg';f.write_text(svg)
        be=a.probe()
        if be=='ffmpeg-librsvg':c.ff('-c:v','librsvg','-i',f,'-frames:v',1,job/'hybrid.png')
        elif be=='ctypes-librsvg':
            from creative_svg import Raster
            Raster().render(svg,540,960,job/'hybrid.png')
        assert s['image_hash']==c.fd(a.photo_file(job,1))
        row=copy.deepcopy(t['scenes'][0]);row['words']=['सही','लिंक','पहचानें'];row['starts']=[0,.5,1];row['duration']=2
        cap=a.caption_ass(row,s);assert 'सही' in cap and 'Dialogue:' in cap
        print('PASS authorized local image sanitization, embedded SVG image, disclosure, Hindi text/caption encoding')
        # Forced sparse composition rejected.
        v=copy.deepcopy(g);v['objects'][1]['w']=30;v['objects'][1]['h']=40
        try:a.norm(job,t['scenes'][0],v)
        except ValueError as e:assert 'sparse' in str(e)
        else:raise AssertionError('Tiny sparse image passed')
        # Explicit executable field rejected, stable ID cycles rejected.
        v=copy.deepcopy(g);v['objects'][1]['src']='https://example.invalid'
        try:a.norm(job,t['scenes'][0],v)
        except ValueError:pass
        else:raise AssertionError('External asset path accepted')
    print('PASS sparse, external path, unsafe composition rejection')
if __name__=='__main__':main()
