"""Production renderer validation and distinct original fixture treatments.
No live AI provider output is implied."""
import copy, json, math, sys, tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'termux'))
import adaptive as a
import creative as c

def O(id,kind,x,y,w,h,fill='#ffffff',**k):return dict(id=id,kind=kind,x=x,y=y,w=w,h=h,fill=fill,**k)
def T(id,x,y,w,h,text,size,fill='#172539',**k):return O(id,'text',x,y,w,h,fill,text=text,size=size,**k)
def G(id,x,y,w,h,**k):return O(id,'group',x,y,w,h,'none',**k)
def K(at,**k):return dict(at=at,**k)
def P(id,x,y,w,h,commands,fill,stroke='none',**k):return O(id,'path',x,y,w,h,fill,commands=commands,stroke=stroke,**k)
def shot(i,concept,colors,objs,caption=1120,texture='grain',**kw):
    return dict(index=i,concept=concept,background=dict(colors=colors,type='radial',texture=texture),caption=dict(y=caption,style='outline',accent='#ffe0a5'),objects=objs,**kw)
def device_layers(x=360,y=650):
    return [G('hero',x,y,482,790,carry=True,keys=[K(.1,scale=.97),K(.8,scale=1.035)]),
            O('body','device',0,0,476,780,'#37546a',parent='hero',material='metal',radius=54,shadow=.9),
            O('screen','rect',0,0,410,675,'#f5f7ef',parent='hero',radius=31),
            O('screen_head','rect',0,-286,390,70,'#e4eae6',parent='hero',radius=21)]
def phishing1():
    objs=[T('head',360,111,650,125,'The bait looks real',72,'#14283b',font='serif'),
          O('wash','ellipse',360,710,675,700,'#cbd9d4',opacity=.48,material='matte',depth=-.3)]+device_layers()
    objs += [T('head2',-104,-286,165,46,'Inbox',28,'#263b48',parent='hero',align='left'),
             O('rule','rect',0,-225,359,5,'#c9d6cf',parent='hero',radius=2),
             O('fake_note','rect',0,-98,370,166,'#ffffff',parent='hero',radius=22,material='paper',shadow=.7,keys=[K(.08,y=-170,opacity=0),K(.45,y=-98,opacity=1,ease='out')]),
             O('sender','ellipse',-143,-140,47,47,'#bbd4c4',parent='hero'),
             O('sendico','icon',-143,-140,27,27,'#25645b',stroke='#25645b',parent='hero',icon='bank'),
             T('sendername',28,-140,228,45,'Bank alert',26,'#233846',parent='hero',align='left'),
             T('notetxt',0,-80,300,69,'Verify your account',29,'#182b39',parent='hero',align='left'),
             O('cta','rect',0,46,330,70,'#bc492e',parent='hero',radius=18,material='matte'),
             T('cta_text',0,46,320,57,'ACT NOW',29,'#ffffff',parent='hero'),
             O('mail','envelope',-133,810,224,150,'#fae7b7',material='paper',shadow=.8,rotate=-15,keys=[K(.04,x=-133,opacity=0),K(.45,x=116,y=810,opacity=1,rotate=-8),K(.85,x=176,y=760,rotate=8)]),
             O('line','rect',0,170,310,8,'#c0cdc3',parent='hero',radius=4),
             O('line2','rect',-36,201,238,8,'#c0cdc3',parent='hero',radius=4)]
    return shot(1,'A trustworthy looking phone becomes a delivery mechanism for the fake notice',['#f6efda','#d7e4e0'],objs,camera={'zoom':1.015,'pan_x':8,'pan_y':-8},transition='cut')

def phishing2():
    objs=[T('head',360,108,650,125,'Look twice at the link',60,'#29394c',font='serif'),
          O('wash','ellipse',335,700,640,675,'#c6d9d6',opacity=.5,material='matte')]+device_layers(360,640)
    objs += [T('head2',0,-287,345,45,'SIMULATED LOGIN',24,'#263b48',parent='hero',align='left'),
             O('login','rect',0,-44,356,338,'#ffffff',radius=20,parent='hero',material='paper',shadow=.5),
             T('loginhead',0,-150,305,56,'Sign in',38,'#263b48',parent='hero',align='left'),
             O('field','rect',0,-40,310,64,'#e1e9e5',radius=12,parent='hero'),
             T('fieldtxt',0,-40,286,51,'Password',25,'#354d5b',parent='hero',align='left'),
             O('cta','rect',0,65,310,67,'#cb5b38',radius=14,parent='hero',material='matte'),
             T('cta_text',0,65,296,54,'CONTINUE',27,'#ffffff',parent='hero'),
             O('lens','ring',588,310,200,200,'none',stroke='#e27042',sw=14,keys=[K(.15,x=595,y=300),K(.55,x=460,y=360),K(.89,x=355,y=363)]),
             O('handle','rect',646,390,32,120,'#e27042',radius=14,rotate=-40,keys=[K(.15,x=650,y=390),K(.55,x=520,y=445),K(.89,x=420,y=448)]),
             T('note',360,1084,610,61,'Check the actual sender',36,'#22394b')]
    return shot(2,'The same device persists while a magnifier inspects the imitation screen',['#f5eddc','#d5ded7'],objs,caption=1160,camera={'zoom':1.01,'pan_x':0,'pan_y':-4},transition='match')
def phishing3():
    objs=[T('head',360,110,650,125,'Stop before you tap',66,'#18313c',font='serif'),
         O('halo','ellipse',360,650,630,690,'#91c3b3',material='matte',opacity=.28)]+device_layers(360,590)
    # Keep same device and transform the content to a protection state.
    objs += [O('screen2','rect',0,0,410,675,'#173d3b',parent='hero',radius=32,gradient=['#254f51','#122e33']),
             O('shieldbig','shield',0,-46,270,305,'#68b7a5',parent='hero',gradient=['#b4e0bd','#68b7a5','#237f76'],material='metal',shadow=.8,keys=[K(.02,scale=.45,opacity=.5),K(.72,scale=1,opacity=1,ease='out')]),
             T('verify',0,177,350,105,'Open the app yourself',35,'#eaf7e9',parent='hero'),
             O('accent','ellipse',109,1002,120,120,'#e7be6b',material='metal',shadow=.4,keys=[K(.8,x=160,y=975,scale=1.15)]),
             O('key','lock',109,1002,54,66,'#45655b',material='metal',keys=[K(.8,x=160,y=975,scale=1.15)])]
    return shot(3,'Persistent phone transforms from a threat to a safe independent verification',['#f5eddc','#c3dfd4'],objs,camera={'zoom':1.015,'pan_x':3,'pan_y':0},transition='match')
def phishing_alt():
    objs=[T('headline',350,140,618,190,'A message is a trap',82,'#f7e8ce',font='serif',align='left'),
          O('orb','sphere',365,580,568,568,'#32708b',gradient=['#648e9c','#193d58','#10243b'],shadow=.65),
          O('inner','ellipse',360,580,450,450,'#132b43',opacity=.8),
          G('parcel',125,518,240,200,carry=True,keys=[K(.08,x=18,y=518,rotate=-18),K(.6,x=345,y=576,rotate=3),K(.9,x=530,y=700,rotate=12)]),
          O('letter','envelope',0,0,226,154,'#f3d18e',parent='parcel',material='paper',shadow=.8),
          O('seal','ellipse',22,0,50,50,'#a7434e',parent='parcel',material='metal'),
          O('dots','particles',366,588,480,460,'#f4c47e',count=27,seed=19,opacity=.85),
          P('stream',360,760,460,240,[['M',-1,-.5],['C',-.4,-1,.3,.8,1,.62]],'none','#d6bf86',sw=8,reveal=0,keys=[K(.3,reveal=0),K(.9,reveal=1)]),
          T('payoff',360,980,600,129,'Pause. Verify independently.',44,'#f7e8ce',font='sans')]
    return shot(1,'Abstract editorial envelope crossing a material tunnel into a red danger seal',['#112332','#223754'],objs,caption=1130,camera={'zoom':1.05,'pan_x':-13,'pan_y':10},transition='fade')

def science1():
    objs=[T('h1',350,127,630,165,'Why the sky is blue',70,'#133d63',font='serif',align='left'),
          O('solar','sphere',70,438,275,275,'#f8c76b',gradient=['#fff1b7','#f1a85c','#d88349'],shadow=.3,keys=[K(.8,x=100,y=404,scale=1.06)]),
          O('molecule','sphere',400,655,345,345,'#9cceeb',gradient=['#e9fcff','#5a9fd0','#387bb4'],shadow=.75,keys=[K(.45,scale=.90),K(.65,scale=1.07)]),
          O('core','ellipse',400,655,128,128,'#f8eeda',opacity=.94,material='metal'),
          P('incoming',223,542,300,245,[['M',-1,-.8],['C',-.3,-.35,.1,.1,1,.95]],'none','#fff3b4',sw=19,reveal=0,keys=[K(.1,reveal=0),K(.55,reveal=1)]),
          O('glow','ellipse',400,655,450,450,'#a7d8ee',opacity=.16,keys=[K(.6,scale=1.3,opacity=.34),K(1,scale=1.5,opacity=.09)]),
          T('desc',360,994,640,100,'Blue light scatters in air',41,'#173b5a')]
    for j,(x,y) in enumerate(((615,370),(645,635),(590,900),(225,850),(175,660),(330,335))):
        dx=x-400;dy=y-655
        # Curves generated from safe normalized points, not a copied asset.
        w=max(abs(dx),50);h=max(abs(dy),50)
        start=(-dx/w,-dy/h);end=(dx/w,dy/h)
        pts=[['M',*start],['C',start[0]*.5,start[1]*.2,end[0]*.3,end[1]*.9,*end]]
        objs.append(P('ray'+str(j),400+dx/2,655+dy/2,w,h,pts,'none','#276ac3',sw=7,reveal=0,keys=[K(.34+j*.025,reveal=0),K(.88,reveal=1)]))
    return shot(1,'A close-up luminous atmospheric molecule sends short blue paths into separate directions',['#e6f4f6','#88bce6'],objs,caption=1140,texture='none',camera={'zoom':1.05,'pan_y':-10})
def finance1():
    objs=[T('h1',350,138,630,180,'Time does the heavy lifting',65,'#203c30',font='serif',align='left'),
          O('base','ellipse',350,873,630,170,'#cfd9ba',material='matte',shadow=.3),
          O('trunk','rect',355,710,75,340,'#9b7450',radius=25,material='matte',scale=.35,keys=[K(.72,scale=1)]),
          P('bough',346,560,330,350,[['M',0,1],['Q',-.25,.0,-1,-.8],['L',-.75,-1],['Q',-.1,-.3,0,.5],['Q',.35,-.55,1,-.7],['L',1,-.45],['Q',.45,-.2,.1,1],['Z']],'#98724e',keys=[K(.1,scale=.3),K(.8,scale=1)]),
          O('crown1','sphere',245,480,285,280,'#568560',gradient=['#b1c690','#477c55','#20543f'],shadow=.5,scale=.2,keys=[K(.3,scale=.2),K(.78,scale=1)]),
          O('crown2','sphere',459,460,306,300,'#64905e',gradient=['#bcd28b','#5d915d','#2a6546'],shadow=.4,scale=.2,keys=[K(.35,scale=.2),K(.82,scale=1)]),
          O('crown3','sphere',357,349,302,268,'#7da26a',gradient=['#d0dc9b','#7ca467','#40794f'],shadow=.4,scale=.2,keys=[K(.42,scale=.2),K(.92,scale=1)]),
          O('coin','coin',102,740,130,130,'#d6a552',material='metal',shadow=.8,keys=[K(.12,x=60,y=565),K(.62,x=160,y=850,rotate=20)]),
          T('foot',360,1005,630,98,'Growth takes patience',45,'#244332',font='serif')]
    return shot(1,'An editorial compound growth tree emerges from the seed of a small contribution',['#f7efd8','#d2e3c6'],objs,caption=1140,camera={'zoom':1.02,'pan_y':-12})

def fixture_job(root,name,title,lines,shots,metaphor,language):
    job=root/name;job.mkdir(parents=True,exist_ok=True);p={'job':name,'title_en':title,'category':'TECH' if 'phish' in name else 'FACT','mood':'calm','facts':[],'scenes':[{'line':l,'caption_en':'','visual':s['concept']} for l,s in zip(lines,shots)]}
    c.atomic(job/'plan.json',p);(job/'article.txt').write_text('\n'.join(lines),encoding='utf8');c.atomic(job/'job_settings.json',{'studio':{'intro':'off'},'creative_bgm':False,'creative_sfx':False})
    for i,l in enumerate(lines,1):
        f=job/f'voice{i}.txt';f.write_text(l)
        c.ff('-f','lavfi','-i',f'flite=textfile={f}:voice=slt','-ar',48000,'-ac',1,job/f's{i:02}.wav')
    ph=a.prepare(job,True)['plan_hash'];tr={'concept':title,'metaphor':metaphor,'visual_language':language,'motion':'meaningful object movement, subject close-up','palette':['#f4eddb','#2b4c4c'],'anchor':'hero','medium':'vector','beats':[{'action':s['concept'],'composition':s['concept'],'camera':'slow directed'} for s in shots]}
    a.choose_treatment(job,{'treatments':[tr]},ph);tim=a.prepare(job)
    for row,s in zip(tim['scenes'],shots):
        c.atomic(c.shot_path(job,row['index']),{'design_hash':row['design_hash'],'shot':s})
    return job,tim
def tests(root,render=False):
    root.mkdir(parents=True,exist_ok=True)
    cases=[
        ('phish_editorial','Spot the fake',['A fake message can look like a real bank alert.','Look closely at the login screen before trusting the link.','Open the official app yourself instead of tapping the alert.'],[phishing1(),phishing2(),phishing3()],'Persistent illustrated device moves from trust to protection','warm editorial paper, oversized phone, soft material shadows'),
        ('phish_abstract','A message is a trap',['A phishing message is bait. Pause and verify independently.'],[phishing_alt()],'An envelope crosses an abstract material tunnel','deep sculptural blue gold, dimensional particle motion'),
        ('science','Why the sky is blue',['Blue light scatters strongly in the air, making the sky look blue.'],[science1()],'A luminous atmospheric scattering sphere','bright sky, colored curved rays, sun and atmospheric depth'),
        ('finance','Time and growth',['Small regular investments can grow over time, but returns are not guaranteed.'],[finance1()],'A coin seed grows into an illustrated tree','warm botanical paper, organic branch geometry, muted green')]
    outs=[]
    for name,title,lines,shots,meta,lang in cases:
        job,tim=fixture_job(root,name,title,lines,shots,meta,lang)
        ss=a.all_shots(job,tim['scenes']);print(name,[s['quality'] for s in ss],flush=True)
        if name=='phish_editorial':
            assert ss[1]['entry'].get('hero') and ss[2]['entry'].get('hero')
            assert ss[1]['quality']['continuity_matches']==['hero']
            v=copy.deepcopy(shots[0]);v['objects'][0]['text']='99 invented cases'
            try:a.norm(job,tim['scenes'][0],v)
            except ValueError as e:assert 'Unverified numerical' in str(e)
            else:raise AssertionError('Invented number accepted')
            v=copy.deepcopy(shots[0]);v['objects'][0]['javascript']='evil'
            try:a.norm(job,tim['scenes'][0],v)
            except ValueError:pass
            else:raise AssertionError('Unsafe field accepted')
        if render:
            a.main_render(job,False);assert (job/'render.status').read_text()=='OK'
            part=job/'adaptive_final_cache/s01/part.mp4';stamp=part.stat().st_mtime_ns
            a.main_render(job,False);assert part.stat().st_mtime_ns==stamp
            outs.append(job/'final.mp4');print('rendered',name,flush=True)
        # actual still from same production graph and actual raster backend
        s=ss[0];code=a.svg(job,s,.73,540,960);f=job/'proof.svg';f.write_text(code,encoding='utf8')
        be=a.probe()
        if be=='ffmpeg-librsvg':c.ff('-c:v','librsvg','-i',f,'-frames:v',1,job/'proof.png')
        elif be=='ctypes-librsvg':
            from creative_svg import Raster
            Raster().render(code,540,960,job/'proof.png')
        else:
            import subprocess
            subprocess.run(['rsvg-convert','-o',str(job/'proof.png'),str(f)],check=True)
    if render:
        concat=root/'demo_concat.txt';concat.write_text(''.join("file '"+str(p.resolve())+"'\n" for p in outs));c.ff('-f','concat','-safe',0,'-i',concat,'-c','copy','-movflags','+faststart',root/'demo.mp4')
    print('PASS four topic-specific creative treatments, same topic variation, 3-scene continuity, safe graph, actual SVG raster'+(', full MP4 and cached Resume' if render else ''),flush=True)
if __name__=='__main__':
    tests(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(tempfile.mkdtemp(prefix='adaptive-')), '--render' in sys.argv)
