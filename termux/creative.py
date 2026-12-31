"""InfoReel 6.0 — data-only shot compiler and renderer.
No model-supplied HTML, SVG, shell, JavaScript, URLs, or asset paths.
All coordinates use a 720x1280 logical canvas. Keyframes follow actual speech.
"""
import argparse, collections, fcntl, hashlib, json, math, os, re, shutil, subprocess, tempfile, unicodedata, wave, sys
from pathlib import Path
import xml.etree.ElementTree as E
import render as legacy
import premium
import motion
VERSION='6.0.0'; FPS=25; W=720; H=1280
HEX=re.compile(r'^#[0-9a-fA-F]{6}$'); IDENT=re.compile(r'^[A-Za-z][A-Za-z0-9_-]{0,31}$')
KINDS={'rect','circle','ellipse','ring','line','path','text','icon'}
ICONS={'phone','mail','calendar','bank','coin','person','document','check','lock','globe','sun','star','play','camera','chat','search','folder','gear','clock','warning','arrow','bolt','heart','cloud','eye','cart','laptop','robot','shield','pin','book','wifi','chart','atom','box'}
EASE={'linear','smooth','in','out','bounce'}
SOUNDS={'whoosh':'whoosh.mp3','impact':'boom.mp3','cash':'sfx_cash.mp3','alert':'sfx_alert.mp3'}
FONTS={'sans':'DejaVu Sans','serif':'DejaVu Serif','mono':'DejaVu Sans Mono','hindi':'Noto Sans Devanagari'}
CAPS={'top':(46,100),'bottom':(1070,1134)}

def read(p,default=None):
    try:return json.loads(Path(p).read_text(encoding='utf8'))
    except (ValueError,OSError):return default

def atomic(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.creative.tmp');tmp.write_text(v if isinstance(v,str) else json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8');tmp.replace(p)

def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def fd(p):return motion.file_digest(p)
def ff(*args,cwd=None):return subprocess.run(['ffmpeg','-nostdin','-v','error','-y',*map(str,args)],cwd=cwd,check=True,capture_output=True,text=True)
def need(test,msg):
    if not test:raise ValueError(msg)
def num(v,lo,hi,name):
    need(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi,'Invalid '+name);return float(v)
def txt(v,n,name,empty=False):
    need(isinstance(v,str) and len(v)<=n and (empty or v.strip()) and not any(unicodedata.category(c).startswith('C') for c in v) and not re.search(r'https?://|javascript:|<\s*/?\w',v,re.I),'Invalid '+name);return v.strip()
def color(v,name):need(isinstance(v,str) and HEX.fullmatch(v),'Invalid '+name);return v.lower()
def keys(d,allowed,name):need(isinstance(d,dict), 'Expected object in '+name);extra=set(d)-set(allowed.split());need(not extra, 'Unsupported field in '+name+': '+', '.join(sorted(extra)))
def asrgb(c):return tuple(int(c[i:i+2],16)/255 for i in (1,3,5))
def lumin(c):
    r,g,b=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in asrgb(c)];return .2126*r+.7152*g+.0722*b
def contrast(a,b):
    x,y=sorted([lumin(a),lumin(b)]);return (y+.05)/(x+.05)
def shot_path(job,i):return job/f'creative_shot_{i:02}.json'
def timing_path(job):return job/'creative_timing.json'
def plan(job):
    p=read(job/'plan.json');need(isinstance(p,dict) and 1<=len(p.get('scenes',[]))<=16,'Missing valid narration plan');return p

def timings(line,speech,word_times):
    words=line.split();need(words,'Missing narration');w=[max(2,premium.units(x)) for x in words];total=sum(w);starts=[];v=0
    for a in w:starts.append(v/total*speech);v+=a
    mode='estimated'
    if word_times and len(word_times)==len(words):
        try:
            pairs=[(float(a),float(b)) for a,b in word_times]
            if all(0<=a<b<=speech+.08 and (i==0 or a>=pairs[i-1][0]) for i,(a,b) in enumerate(pairs)):
                starts=[a for a,b in pairs];mode='provider'
        except (ValueError,TypeError):pass
    return {'words':words,'starts':starts,'timing':mode}

def prepare(job):
    p=plan(job);folder=job/'creative_audio';folder.mkdir(exist_ok=True);old=read(timing_path(job),{});oldmap={x['index']:x for x in old.get('scenes',[]) if isinstance(x,dict) and 'index' in x};scenes=[]
    intro=premium.INTRO_FRAMES[premium.settings(job)['intro']]
    if intro:
        path=folder/'s00.wav'
        with wave.open(str(path),'wb') as f:f.setparams((1,2,48000,0,'NONE',''));f.writeframes(b'\0\0'*(intro*48000//FPS))
        scenes.append({'index':0,'line':'','speech':intro/FPS,'duration':intro/FPS,'frames':intro,'words':[],'starts':[],'timing':'none','voice_hash':fd(path)})
    for i,s in enumerate(p['scenes'],1):
        audio=legacy.find_audio(job,f's{i:02}');line=s['line'];wav=folder/f's{i:02}.wav';side=audio.with_suffix('.words.json');sig=digest([fd(audio),line,fd(side) if side.exists() else '',VERSION]);o=oldmap.get(i)
        if o and o.get('voice_hash')==sig and wav.is_file() and wav.stat().st_size>44:row=o
        else:
            speech,total=legacy.prepare_clean_audio(audio,wav,.18);row={'index':i,'line':line,'speech':speech,'duration':total,'frames':round(total*FPS),'voice_hash':sig,**timings(line,speech,legacy.word_times(audio))}
        scenes.append(row)
    for row in scenes:
        i=row['index'];row['design_hash']=digest([row['voice_hash'],p.get('title_en'),p.get('intro_detail'),p.get('creative_direction'),p.get('facts'),p['scenes'][i-1].get('visual') if i else 'intro'])
    out={'version':VERSION,'plan_hash':digest(p),'scenes':scenes};atomic(timing_path(job),out);return out

def time_at(row,t):
    if isinstance(t,str) and re.fullmatch(r'w\d{1,2}',t):
        i=int(t[1:]);need(i<len(row['starts']),'Word cue outside narration: '+t);return row['starts'][i]/row['duration']
    return num(t,0,1,'keyframe at (0–1 or w0 etc)')

def state(obj,t):
    base={k:obj[k] for k in ('x','y','scale','rotate','opacity','reveal')};tracks=obj['keys']
    for k in base:
        pts=[(0,base[k],'smooth')]+[(v['at'],v[k],v['ease']) for v in tracks if k in v]
        for a,b in zip(pts,pts[1:]):
            if t<=b[0]:
                u=1 if b[0]<=a[0] else max(0,min(1,(t-a[0])/(b[0]-a[0])))
                e=b[2];u=u if e=='linear' else 1-(1-u)**3 if e=='out' else u**3 if e=='in' else min(1.08,1-(1-u)**3+math.sin(u*math.pi)*.14) if e=='bounce' else u*u*(3-2*u)
                base[k]=a[1]+(b[1]-a[1])*u;break
        else:base[k]=pts[-1][1]
    return base

def sbox(o,st):
    w,h=o['w']*st['scale']/2,o['h']*st['scale']/2;a=math.radians(st['rotate']);dx=abs(math.cos(a))*w+abs(math.sin(a))*h;dy=abs(math.sin(a))*w+abs(math.cos(a))*h
    return st['x']-dx,st['y']-dy,st['x']+dx,st['y']+dy

def overlap(a,b):return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
def label_width(s,fs,font):
    # Conservative average width; actual renderer is tested in raster QA as well.
    return sum(.42 if c.isspace() else .99 if ord(c)>127 and not unicodedata.category(c).startswith('M') else 0 if unicodedata.category(c).startswith('M') else .74 if c.isupper() else .61 for c in s)*fs

def normalize(raw,row,source,title):
    keys(raw,'index concept background caption objects camera transition sfx','shot');need(raw.get('index')==row['index'],'Wrong scene index')
    idx=row['index'];concept=txt(raw.get('concept'),140,'visual concept');bg=raw.get('background');keys(bg,'colors angle','background');cols=bg.get('colors');need(isinstance(cols,list) and 1<=len(cols)<=3,'Background needs 1–3 colors');cols=[color(c,'background color') for c in cols];angle=num(bg.get('angle',90),0,360,'gradient angle')
    cap=raw.get('caption',{});keys(cap,'position style accent','caption');pos=cap.get('position','bottom');sty=cap.get('style','outline');need(pos in CAPS and sty in ('outline','pill','minimal'),'Invalid caption style');ac=color(cap.get('accent','#ffcf70'),'caption accent')
    objs=raw.get('objects');need(isinstance(objs,list) and 3<=len(objs)<=45,'Use 3–45 objects');seen=set();out=[];moving=0;meaningful=0
    for item in objs:
        keys(item,'id kind x y w h fill stroke sw radius icon text font size weight rotate scale opacity reveal points keys','object')
        id=item.get('id');kind=item.get('kind');need(isinstance(id,str) and IDENT.fullmatch(id) and id not in seen,'Each object needs a unique safe ID');seen.add(id);need(kind in KINDS,'Unsupported object kind')
        o={'id':id,'kind':kind,'x':num(item.get('x'),-720,1440,id+' x'),'y':num(item.get('y'),-1280,2560,id+' y'),'w':num(item.get('w'),2,720,id+' w'),'h':num(item.get('h'),2,1280,id+' h'),'scale':num(item.get('scale',1),.02,4,id+' scale'),'rotate':num(item.get('rotate',0),-360,360,id+' rotate'),'opacity':num(item.get('opacity',1),0,1,id+' opacity'),'reveal':num(item.get('reveal',1),0,1,id+' reveal')}
        o['fill']=color(item.get('fill','#ffffff'),id+' fill') if item.get('fill')!='none' else 'none';o['stroke']=color(item.get('stroke','#ffffff'),id+' stroke') if item.get('stroke','none')!='none' else 'none';o['sw']=num(item.get('sw',3),.2,30,id+' stroke width');o['radius']=num(item.get('radius',0),0,180,id+' radius')
        if kind=='icon':need(item.get('icon') in ICONS,'Unknown icon: '+str(item.get('icon')));o['icon']=item['icon']
        if kind in ('line','path'):
            pts=item.get('points');need(isinstance(pts,list) and 2<=len(pts)<=80,'Line/path requires 2–80 normalized points');o['points']=[[num(p[0],-1,1,'point x'),num(p[1],-1,1,'point y')] for p in pts if isinstance(p,list) and len(p)==2];need(len(o['points'])==len(pts),'Bad path points')
        if kind=='text' or 'text' in item:
            t=txt(item.get('text',''),72,id+' text');need(not re.search(r'\b(?:illustrative|placeholder|step one|lorem ipsum|demonstrated)\b',t,re.I),'Internal/filler text: '+t)
            # Only source/script numbers or the explicit title; no invented metrics.
            if re.search(r'\d',t):need(motion.sourced(t,source+'\n'+row['line']+'\n'+title),'Unverified numeric text: '+t)
            o['text']=t;o['font']=item.get('font','hindi' if re.search('[\u0900-\u097f]',t) else 'sans');need(o['font'] in FONTS,'Unsupported font');o['size']=num(item.get('size',38),20,100,id+' font size');o['weight']=num(item.get('weight',700),400,900,'font weight')
            need(label_width(t,o['size'],o['font'])<=o['w']*.99 and o['size']*1.3<=o['h'],'Text too large for its bounds: '+id)
            if kind=='text':need(o['fill']!='none' and max(contrast(o['fill'],c) for c in cols)>=3,'Low label contrast: '+id)
        track=item.get('keys',[]);need(isinstance(track,list) and len(track)<=12,'Too many keyframes');o['keys']=[]
        for k in track:
            keys(k,'at x y scale rotate opacity reveal ease','keyframe');at=time_at(row,k.get('at'));z={'at':at,'ease':k.get('ease','smooth')};need(z['ease'] in EASE,'Unsupported easing')
            for name,limits in {'x':(-720,1440),'y':(-1280,2560),'scale':(.02,4),'rotate':(-360,360),'opacity':(0,1),'reveal':(0,1)}.items():
                if name in k:z[name]=num(k[name],*limits,id+' '+name)
            if any(a in z for a in ('x','y','scale','rotate','reveal')):meaningful+=1
            o['keys'].append(z)
        o['keys'].sort(key=lambda k:k['at']);need(all(a['at']<b['at'] for a,b in zip(o['keys'],o['keys'][1:])),'Duplicate keyframe time: '+id)
        moving+=bool(track);out.append(o)
    need(moving>=1 and meaningful>=1,'Scene needs real object movement, not just a text fade')
    movement=0
    for o in out:
        ss=[state(o,t) for t in (0,.15,.3,.45,.6,.75,.9,1)]
        if o['kind']=='text':continue
        if max(st['opacity'] for st in ss)<.2:continue
        movement+=sum(abs(a['x']-b['x'])+abs(a['y']-b['y'])+abs(a['rotate']-b['rotate'])+100*abs(a['scale']-b['scale'])+100*abs(a['reveal']-b['reveal']) for a,b in zip(ss,ss[1:]))
    need(movement>=30,'Not enough meaningful object movement (text fades do not count)')
    cam=raw.get('camera',{});keys(cam,'zoom x y pan_x pan_y','camera');cam={'pan_x':num(cam.get('pan_x',0),-70,70,'camera pan x'),'pan_y':num(cam.get('pan_y',0),-100,100,'camera pan y'),'zoom':num(cam.get('zoom',1),1,1.12,'camera zoom'),'x':num(cam.get('x',360),120,600,'camera focus x'),'y':num(cam.get('y',640),200,1000,'camera focus y')}
    transition=raw.get('transition','cut');need(transition in ('cut','fade','push','zoom'),'Invalid transition')
    sr=raw.get('sfx',[]);need(isinstance(sr,list) and len(sr)<=3,'At most 3 SFX cues');sfx=[]
    for c in sr:
        keys(c,'at kind','sound cue');need(c.get('kind') in SOUNDS,'Unknown sound cue');sfx.append({'at':time_at(row,c.get('at')),'kind':c['kind']})
    # Test text safe areas across the whole motion; labels may intentionally overlap their own icon/shape, but not other labels.
    for t in [i/16 for i in range(17)]+[k['at'] for o in out for k in o['keys']]:
        text_boxes=[];z=1+(cam['zoom']-1)*t;px=cam['pan_x']*t;py=cam['pan_y']*t
        for oi,o in enumerate(out):
            st=state(o,t)
            if st['opacity']<.45 or 'text' not in o:continue
            b=sbox(o,st);b=(px+cam['x']+(b[0]-cam['x'])*z,py+cam['y']+(b[1]-cam['y'])*z,px+cam['x']+(b[2]-cam['x'])*z,py+cam['y']+(b[3]-cam['y'])*z)
            need(b[0]>=18 and b[2]<=702 and b[1]>=24 and b[3]<=1165,'Text leaves safe area: '+o['id'])
            if idx:need(not (b[1]<CAPS[pos][1]+35 and b[3]>CAPS[pos][0]-25),'Text in caption lane: '+o['id'])
            for other,bb in text_boxes:need(overlap(b,bb)<.15*min((b[2]-b[0])*(b[3]-b[1]),(bb[2]-bb[0])*(bb[3]-bb[1])),'Text collision: '+o['id']+' / '+other)
            # A later opaque shape may hide a label; a background shape below it is intentional.
            for front in out[oi+1:]:
                if front['kind'] not in ('rect','circle','ellipse','icon'):continue
                fs=state(front,t)
                if fs['opacity']<.65:continue
                bb=sbox(front,fs);bb=(px+cam['x']+(bb[0]-cam['x'])*z,py+cam['y']+(bb[1]-cam['y'])*z,px+cam['x']+(bb[2]-cam['x'])*z,py+cam['y']+(bb[3]-cam['y'])*z)
                need(overlap(b,bb)<.35*(b[2]-b[0])*(b[3]-b[1]),'Foreground object hides text: '+front['id']+' / '+o['id'])
            text_boxes.append((o['id'],b))
    if idx==0:
        labels=' '.join(o.get('text','') for o in out).casefold();need(labels.strip(),'Intro needs the title')
        expected=set(re.findall(r'\w+',title.casefold()))
        need(expected.issubset(set(re.findall(r'\w+',labels))),'Intro must show the actual video title (can split across text objects)')
    return {'index':idx,'concept':concept,'background':{'colors':cols,'angle':angle},'caption':{'position':pos,'style':sty,'accent':ac},'objects':out,'camera':cam,'transition':transition,'sfx':sfx}

# Signatures deliberately ignore text content, IDs and palette: relabeling or recoloring is not novelty.
def fingerprint(shot):
    bag=collections.Counter()
    for o in shot['objects']:
        if o['opacity']<.05 and not o['keys']:continue
        t=state(o,.7);k=o.get('icon',o['kind']);bag[f'{k}:{round(t["x"]/120)}:{round(t["y"]/160)}:{round(o["w"]/100)}:{round(o["h"]/100)}']+=1
        if o['keys']:bag[f'anim:{k}:{"xy" if any("x" in p or "y" in p for p in o["keys"]) else "scale"}']+=1
    return dict(bag)
def sim(a,b):
    k=set(a)|set(b);return sum(min(a.get(x,0),b.get(x,0)) for x in k)/max(1,sum(max(a.get(x,0),b.get(x,0)) for x in k))
def ledger_path(job):return job.parent/'assets'/'creative_history.json'
def prior(job):
    h=read(ledger_path(job),[]);return [x for x in h if isinstance(x,dict) and x.get('job')!=job.name][-20:] if isinstance(h,list) else []
def checked(job,row,raw,earlier=()):
    p=plan(job);source=(job/'article.txt').read_text(encoding='utf8');title=str(p.get('title_en',''))
    try:s=normalize(raw,row,source,title)
    except ValueError as original:
        from creative_repair import repair
        s,notes=repair(raw,row,title,sys.modules[__name__],source)
        # Keep raw response intact and save an audit next to it. History, source
        # grounding, and final render checks still apply below.
        report=job/f'creative_repair_{row["index"]:02}.json'
        value={'raw_hash':digest(raw),'initial_error':str(original),'changes':list(dict.fromkeys(notes)),'normalized':s}
        if read(report)!=value:atomic(report,value)
    f=fingerprint(s)
    for hist in prior(job):
        for prev in hist.get('shots',[]):
            if prev.get('index',-1)==0 and row['index']!=0:continue
            if (s['concept'].casefold()==str(prev.get('concept','')).casefold() or sim(f,prev.get('fingerprint',{}))>=.84):raise ValueError('Repeated visual composition from recent reel: '+str(prev.get('concept',''))[:100])
    for prev in earlier:
        if row['index'] and prev['index'] and sim(f,fingerprint(prev))>=.87:raise ValueError('Repeated composition within this reel; change objects and geometry')
    return s

def saved_shot(job,row,earlier=()):
    envelope=read(shot_path(job,row['index']));need(isinstance(envelope,dict) and envelope.get('design_hash')==row['design_hash'],'Missing or stale shot for current narration');return checked(job,row,envelope.get('shot'),earlier)

# Fixed symbolic artwork is a reusable primitive library, not a layout library.
def el(tag,**a):return E.Element(tag,{k.replace('_','-'):str(v) for k,v in a.items() if v is not None})
def add(parent,tag,**a):n=el(tag,**a);parent.append(n);return n
def icon(g,name,c,stroke):
    # normalized viewBox -50..50, scalable independently in every shot.
    d={
      'phone':'M -25 -44 H 25 Q 32 -44 32 -36 V 36 Q 32 44 25 44 H -25 Q -32 44 -32 36 V -36 Q -32 -44 -25 -44 Z M -9 -35 H 9 M -6 35 H 6',
      'mail':'M -43 -29 H 43 V 29 H -43 Z M -43 -29 L 0 4 L 43 -29 M -43 29 L -13 -2 M 43 29 L 13 -2',
      'calendar':'M -42 -35 H 42 V 39 H -42 Z M -42 -12 H 42 M -20 -43 V -23 M 20 -43 V -23 M -24 3 H -16 M -4 3 H 4 M 16 3 H 24 M -24 18 H -16 M -4 18 H 4 M 16 18 H 24',
      'bank':'M -45 -15 L 0 -43 L 45 -15 Z M -38 -5 H 38 M -30 0 V 32 M -10 0 V 32 M 10 0 V 32 M 30 0 V 32 M -45 38 H 45',
      'coin':'M -12 -18 H 12 M -12 -7 H 12 M -5 -18 Q 20 -18 9 -3 H -12 L 16 20',
      'person':'M -17 -22 A 17 17 0 1 0 17 -22 A 17 17 0 1 0 -17 -22 M -43 42 Q -41 4 0 4 Q 41 4 43 42 Z',
      'document':'M -32 -43 H 12 L 34 -20 V 43 H -32 Z M 12 -43 V -20 H 34 M -18 -7 H 20 M -18 8 H 20 M -18 23 H 10',
      'check':'M -36 0 L -9 27 L 36 -29', 'lock':'M -24 -7 V -20 A 24 24 0 0 1 24 -20 V -7 M -34 -7 H 34 V 39 H -34 Z M 0 9 V 22',
      'globe':'M -42 0 A 42 42 0 1 0 42 0 A 42 42 0 1 0 -42 0 M 0 -42 Q -46 0 0 42 Q 46 0 0 -42 M -42 0 H 42 M -35 -23 H 35 M -35 23 H 35',
      'sun':'M 0 -47 V -33 M 0 33 V 47 M -47 0 H -33 M 33 0 H 47 M -33 -33 L -23 -23 M 23 23 L 33 33 M -33 33 L -23 23 M 23 -23 L 33 -33 M -25 0 A 25 25 0 1 0 25 0 A 25 25 0 1 0 -25 0',
      'star':'M 0 -46 L 13 -15 L 46 -14 L 20 8 L 28 42 L 0 23 L -28 42 L -20 8 L -46 -14 L -13 -15 Z',
      'play':'M -23 -36 L 37 0 L -23 36 Z','camera':'M -42 -28 H -15 L -8 -39 H 9 L 18 -28 H 42 V 34 H -42 Z M -19 2 A 19 19 0 1 0 19 2 A 19 19 0 1 0 -19 2',
      'chat':'M -43 -34 H 43 V 23 H -10 L -35 43 V 23 H -43 Z M -24 -7 H 24 M -24 7 H 8',
      'search':'M -40 -10 A 30 30 0 1 0 20 -10 A 30 30 0 1 0 -40 -10 M 14 14 L 42 42',
      'folder':'M -44 -25 H -10 L 1 -13 H 44 V 35 H -44 Z','gear':'M -35 0 A 35 35 0 1 0 35 0 A 35 35 0 1 0 -35 0 M -12 0 A 12 12 0 1 0 12 0 A 12 12 0 1 0 -12 0 M 0 -47 V -35 M 0 35 V 47 M -47 0 H -35 M 35 0 H 47',
      'clock':'M -43 0 A 43 43 0 1 0 43 0 A 43 43 0 1 0 -43 0 M 0 -28 V 0 L 20 12',
      'warning':'M 0 -44 L 46 35 H -46 Z M 0 -16 V 9 M 0 22 V 24','arrow':'M -42 0 H 41 M 15 -26 L 41 0 L 15 26',
      'bolt':'M 9 -47 L -38 9 H -7 L -15 46 L 38 -12 H 8 Z','heart':'M 0 37 C -80 -8 -35 -66 0 -24 C 35 -66 80 -8 0 37 Z',
      'cloud':'M -33 32 H 32 A 17 17 0 0 0 35 -2 Q 26 -42 0 -25 Q -27 -42 -35 -4 Q -56 0 -33 32 Z',
      'eye':'M -47 0 Q 0 -52 47 0 Q 0 52 -47 0 Z M -10 0 A 10 10 0 1 0 10 0 A 10 10 0 1 0 -10 0',
      'cart':'M -48 -35 H -32 L -19 19 H 33 L 45 -21 H -27 M -10 37 A 4 4 0 1 0 -2 37 A 4 4 0 1 0 -10 37 M 24 37 A 4 4 0 1 0 32 37 A 4 4 0 1 0 24 37',
      'laptop':'M -39 -35 H 39 V 24 H -39 Z M -46 36 H 46 L 39 24 H -39 Z','robot':'M -37 -20 H 37 V 34 H -37 Z M 0 -20 V -38 M -3 -38 H 3 M -18 -2 H -10 M 10 -2 H 18 M -19 19 H 19',
      'shield':'M 0 -44 L 37 -29 V 2 Q 34 25 0 45 Q -34 25 -37 2 V -29 Z M -19 -1 L -5 13 L 21 -15',
      'pin':'M 0 46 Q -62 -18 -28 -37 Q 0 -57 28 -37 Q 62 -18 0 46 Z M -11 -15 A 11 11 0 1 0 11 -15 A 11 11 0 1 0 -11 -15',
      'book':'M 0 -31 Q -20 -48 -43 -38 V 32 Q -20 22 0 42 Q 20 22 43 32 V -38 Q 20 -48 0 -31 V 42',
      'wifi':'M -46 -22 Q 0 -63 46 -22 M -31 -6 Q 0 -34 31 -6 M -16 11 Q 0 -4 16 11 M 0 29 V 31',
      'chart':'M -43 -40 V 40 H 43 M -29 20 L -8 -4 L 11 7 L 40 -29','atom':'M -43 0 A 43 15 0 1 0 43 0 A 43 15 0 1 0 -43 0 M -22 -37 A 15 43 -30 1 0 22 37 A 15 43 -30 1 0 -22 -37 M 22 -37 A 15 43 30 1 0 -22 37 A 15 43 30 1 0 22 -37',
      'box':'M -42 -22 L 0 -44 L 42 -22 V 23 L 0 44 L -42 23 Z M -42 -22 L 0 0 L 42 -22 M 0 0 V 44'}[name]
    if name=='coin':add(g,'circle',cx=0,cy=0,r=43,fill=c,stroke=stroke,stroke_width=4)
    add(g,'path',d=d,fill='none',stroke=stroke if stroke!='none' else c,stroke_width=4.5,stroke_linecap='round',stroke_linejoin='round')

def svg(shot,t,ow,oh):
    root=el('svg',xmlns='http://www.w3.org/2000/svg',width=ow,height=oh,viewBox='0 0 720 1280');bg=shot['background'];cols=bg['colors']
    if len(cols)>1:
        a=math.radians(bg['angle']);d=add(root,'defs');gr=add(d,'linearGradient',id='bg',x1=.5-.5*math.cos(a),y1=.5-.5*math.sin(a),x2=.5+.5*math.cos(a),y2=.5+.5*math.sin(a))
        for i,c in enumerate(cols):add(gr,'stop',offset=i/(len(cols)-1),stop_color=c)
    add(root,'rect',x=0,y=0,width=W,height=H,fill=cols[0] if len(cols)==1 else 'url(#bg)')
    cam=shot['camera'];z=1+(cam['zoom']-1)*t;cx,cy=cam['x'],cam['y'];trans=shot['transition'];f=min(1,t*8)
    off=(1-f)*64 if trans=='push' else 0;g=add(root,'g',transform=f'translate({off+cam["pan_x"]*t} {cam["pan_y"]*t}) translate({cx} {cy}) scale({z*(.97+.03*f) if trans=="zoom" else z}) translate({-cx} {-cy})',opacity=f if trans=='fade' else 1)
    for o in shot['objects']:
        s=state(o,t);w,h=o['w'],o['h'];kind=o['kind'];q=add(g,'g',transform=f'translate({s["x"]} {s["y"]}) rotate({s["rotate"]}) scale({s["scale"]})',opacity=s['opacity']);attrs={'fill':o['fill'],'stroke':o['stroke'],'stroke_width':o['sw'],'stroke_linecap':'round','stroke_linejoin':'round'}
        if kind=='rect':add(q,'rect',x=-w/2,y=-h/2,width=w,height=h,rx=min(o['radius'],w/2,h/2),**attrs)
        elif kind in ('circle','ellipse','ring'):add(q,'ellipse',cx=0,cy=0,rx=w/2,ry=h/2,**({**attrs,'fill':'none'} if kind=='ring' else attrs))
        elif kind in ('line','path'):
            xy=[(x*w/2,y*h/2) for x,y in o['points']];length=sum(math.hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(xy,xy[1:]));extra={'stroke_dasharray':f'{length} {length}','stroke_dashoffset':length*(1-s['reveal'])} if s['reveal']<.999 else {}
            add(q,'polyline',points=' '.join(f'{x},{y}' for x,y in xy),**attrs,**extra)
        elif kind=='icon':icon(add(q,'g',transform=f'scale({w/100} {h/100})'),o['icon'],o['fill'],o['stroke'])
        if 'text' in o:add(q,'text',x=0,y=o['size']*.35,fill=o['fill'] if kind=='text' else (o['stroke'] if o['stroke']!='none' else '#ffffff'),font_family=FONTS[o['font']],font_size=o['size'],font_weight=int(o['weight']),text_anchor='middle').text=o['text']
    if shot['index'] and shot['caption']['style']=='pill':
        y=CAPS[shot['caption']['position']][0]+32;dark=lumin(cols[0])<.42
        add(root,'rect',x=42,y=y-36,width=636,height=72,rx=25,fill='#081626' if dark else '#f8f5e9',opacity=.92)
    return E.tostring(root,encoding='unicode')

def backend():
    # Probe a real SVG render; merely having a binary/package is not sufficient.
    code='<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><rect width="64" height="64" fill="#e49048"/></svg>'
    forced=os.environ.get('INFOREEL_SVG_BACKEND','')
    with tempfile.TemporaryDirectory(prefix='ir6-') as a:
        a=Path(a);f=a/'test.svg';f.write_text(code);out=a/'test.png'
        if forced in ('','ffmpeg-librsvg'):
            try:ff('-c:v','librsvg','-i',f,'-frames:v',1,out);need(out.stat().st_size>80,'probe failed');return 'ffmpeg-librsvg'
            except (OSError,ValueError,subprocess.SubprocessError):pass
        if forced in ('','ctypes-librsvg'):
            try:
                from creative_svg import Raster
                Raster().render(code,64,64,out);need(out.stat().st_size>80,'native probe failed');return 'ctypes-librsvg'
            except (OSError,AttributeError,ValueError):pass
        if forced in ('','rsvg-convert') and shutil.which('rsvg-convert'):
            try:subprocess.run(['rsvg-convert','-o',str(out),str(f)],check=True,capture_output=True,timeout=15);need(out.stat().st_size>80,'probe failed');return 'rsvg-convert'
            except (OSError,ValueError,subprocess.SubprocessError):pass
    raise ValueError('SVG renderer unavailable. Run bash termux/creative_setup.sh; old modes still work.')

def caption_ass(row,shot):
    c=shot['caption'];pos=c['position'];bg=shot['background']['colors'][0];dark=lumin(bg)<.42;fg='&H00FFFFFF' if dark else '&H001C1821';outline='&H00121820' if dark else '&H00FFFFFF';accent=c['accent'].lstrip('#');ac='&H'+accent[4:]+accent[2:4]+accent[:2]+'&'
    if contrast(c['accent'],bg)<2.2:ac=fg+'&'
    style=c['style'];border=1;ol=.4 if style=='pill' else 3 if style=='outline' else 1;y=CAPS[pos][0]+32
    head=f'''[Script Info]\nScriptType: v4.00+\nPlayResX: 720\nPlayResY: 1280\nWrapStyle: 2\nScaledBorderAndShadow: yes\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\nStyle: Cap,Noto Sans Devanagari,42,{fg},{fg},{outline},{outline},1,0,0,0,100,100,0,0,{border},{ol},0,5,36,36,0,1\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n'''
    words=[premium.clean(w) for w in row['words']];starts=row['starts'];i=0
    while i<len(words):
        j=i+1
        while j<len(words) and j-i<3 and premium.units(' '.join(words[i:j+1]))<=20:j+=1
        chunk=words[i:j];fs=max(20,min(50,int(610/max(1,premium.units(' '.join(chunk))))))
        for k in range(i,j):
            start=starts[k] if k else 0;end=starts[k+1] if k+1<len(words) else row['duration'];line=' '.join(('{\\c'+ac+'}'+w+'{\\c'+fg+'&}') if i+a==k else w for a,w in enumerate(chunk))
            if end>start:head+=f'Dialogue: 0,{premium.stamp(start)},{premium.stamp(end)},Cap,,0,0,0,,{{\\an5\\pos(360,{y})\\fs{fs}}}{line}\n'
        i=j
    return head

def mix_sfx(job,row,shot,folder,audio):
    files=[];assets=job.parent/'assets';cfg=read(job/'job_settings.json',{})
    if cfg.get('creative_sfx',True) is False:return audio
    if row['index']==0 and not premium.settings(job)['intro_sfx']:return audio
    for cue in shot['sfx']:
        p=assets/SOUNDS[cue['kind']]
        if p.is_file():files.append((p,round(cue['at']*row['duration']*1000)))
    if not files:return audio
    args=['-i',audio];filters=[];labels=['[0:a]']
    for i,(p,delay) in enumerate(files,1):args+=['-i',p];filters.append(f'[{i}:a]aformat=channel_layouts=mono,volume=0.10,adelay={delay}:all=1[fx{i}]');labels.append(f'[fx{i}]')
    out=folder/'mix.wav';ff(*args,'-filter_complex',';'.join(filters)+f';{"".join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=.92[out]','-map','[out]','-ar',48000,'-ac',1,'-t',row['duration'],out);return out

def raster_qa(path,row,shot):
    # Pixel proof: sample the actual encoded visual area (exclude caption lanes).
    samples=[];duration=row['duration']
    for frac in (.18,.40,.65,.87):
        t=min(duration-.04,max(0,duration*frac))
        cmd=['ffmpeg','-nostdin','-v','error','-ss',str(t),'-i',str(path),'-frames:v','1','-vf','crop=iw:ih*0.72:0:ih*0.12,scale=72:92:flags=area','-pix_fmt','gray','-f','rawvideo','pipe:1']
        pix=subprocess.run(cmd,check=True,capture_output=True,timeout=45).stdout;need(len(pix)==72*92,'Could not sample rendered scene');samples.append(pix)
    spreads=[max(x)-min(x) for x in samples];changes=[sum(abs(a-b) for a,b in zip(x,y))/len(x) for x,y in zip(samples,samples[1:])]
    need(max(spreads)>25,'Rendered shot is almost blank; redesign this shot')
    # Content motion, not caption highlights. Warn rather than reject a subtle but valid shot after graph motion check.
    need(max(changes)>=.12,'Rendered shot has almost no visible motion; redesign this shot')
    return {'luma_ranges':spreads,'mean_pixel_change':changes,'warning':'Subtle motion; review recommended' if max(changes)<.65 else None}

def render_part(job,row,shot,folder,preview,be,svg_renderer=None,caption_renderer=None):
    svg_renderer=svg_renderer or svg;caption_renderer=caption_renderer or caption_ass
    folder.mkdir(exist_ok=True);ow,oh=(540,960) if preview else (1080,1920);out=folder/'part.mp4';audio=job/'creative_audio'/f's{row["index"]:02}.wav';assets=job.parent/'assets';cfg=read(job/'job_settings.json',{});sfxhash=[fd(assets/SOUNDS[x['kind']]) if (assets/SOUNDS[x['kind']]).exists() else '' for x in shot['sfx']]
    sig=digest([VERSION,row,shot,preview,be,fd(audio),sfxhash,cfg.get('creative_sfx',True),premium.settings(job)['intro_sfx']])
    if out.exists() and read(folder/'signature.json',{}).get('sig')==sig and out.stat().st_size>800:return out
    for abandoned in folder.glob('frames-*'):
        if abandoned.is_dir():shutil.rmtree(abandoned)
    with tempfile.TemporaryDirectory(prefix='frames-',dir=folder) as tmp:
        tmp=Path(tmp);frames=row['frames'];ext='svg' if be=='ffmpeg-librsvg' else 'png';raster=None
        if be=='ctypes-librsvg':
            from creative_svg import Raster
            raster=Raster()
        for i in range(frames):
            f=tmp/f'{i:05}.svg';f.write_text(svg_renderer(shot,i/max(1,frames-1),ow,oh),encoding='utf8')
            if raster:raster.render(f.read_bytes(),ow,oh,f.with_suffix('.png'));f.unlink()
            elif be=='rsvg-convert':subprocess.run(['rsvg-convert','-o',str(f.with_suffix('.png')),str(f)],check=True,capture_output=True,timeout=30);f.unlink()
        ass=folder/'captions.ass';ass.write_text(caption_renderer(row,shot),encoding='utf8');mix=mix_sfx(job,row,shot,folder,audio);part=folder/'partial.mp4';inp=['-c:v','librsvg'] if ext=='svg' else []
        vf='setsar=1'+(',ass=captions.ass' if row['index'] else '')
        ff('-framerate',FPS,*inp,'-i',str(tmp/f'%05d.{ext}'),'-i',mix,'-vf',vf,'-map','0:v:0','-map','1:a:0','-c:v','libx264','-preset','ultrafast' if preview else 'veryfast','-crf',25 if preview else 20,'-threads',2,'-filter_threads',1,'-pix_fmt','yuv420p','-c:a','aac','-ar',48000,'-ac',1,'-b:a','128k','-t',row['duration'],part,cwd=folder)
        try:report=raster_qa(part,row,shot)
        except ValueError as e:
            atomic(job/'creative_failed_shot.json',{'index':row['index'],'design_hash':row['design_hash'],'error':str(e)});raise
        atomic(folder/'quality.json',report)
        part.replace(out);atomic(folder/'signature.json',{'sig':sig})
    return out

def render(job,preview):
    be=backend();tim=prepare(job);shots=[];parts=[];cache=job/('creative_preview_cache' if preview else 'creative_final_cache');cache.mkdir(exist_ok=True);progress=job/'creative_progress.json';duration=0
    for row in tim['scenes']:shots.append(saved_shot(job,row,shots))
    for j,(row,shot) in enumerate(zip(tim['scenes'],shots),1):
        atomic(progress,{'scene':j,'of':len(shots),'concept':shot['concept']});parts.append(render_part(job,row,shot,cache/f's{row["index"]:02}',preview,be));duration+=row['duration']
    concat=cache/'concat.txt';concat.write_text(''.join(f"file '{p.relative_to(cache).as_posix()}'\n" for p in parts));pending=cache/'assembled.mp4';ff('-f','concat','-safe','0','-i',concat,'-c','copy','-movflags','+faststart',pending)
    if preview:
        info=legacy.probe(pending);v=next(x for x in info['streams'] if x['codec_type']=='video');need((v['width'],v['height'])==(540,960),'Bad preview');pending.replace(job/'creative_preview.mp4');return
    cfg=read(job/'job_settings.json',{});p=plan(job);bgm=legacy.pick_bgm(p) if cfg.get('creative_bgm',False) else None
    if bgm:
        mixed=cache/'mixed.mp4';ff('-i',pending,'-stream_loop','-1','-i',bgm,'-filter_complex','[0:a]asplit=2[v][duck];[1:a]volume=0.10[b];[b][duck]sidechaincompress=threshold=0.03:ratio=6:attack=50:release=350[d];[v][d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=.95[a]','-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-t',duration,'-movflags','+faststart',mixed);pending=mixed
    legacy.validate(pending,duration);cover=cache/'cover.jpg';ff('-ss',min(.7,tim['scenes'][0]['duration']*.65),'-i',pending,'-frames:v',1,'-q:v',2,cover);cover.replace(job/'cover.jpg');legacy.write_social_caption(job,p,'')
    atomic(job/'creative_layout.json',{'version':VERSION,'backend':be,'duration':duration,'shots':[{'index':s['index'],'concept':s['concept'],'fingerprint':fingerprint(s),'timing':r['timing']} for r,s in zip(tim['scenes'],shots)],'quality':'Strict structural and text-safe-area validation; human/vision quality not guaranteed.'})
    hist=prior(job);hist.append({'job':job.name,'shots':[{'index':s['index'],'concept':s['concept'],'fingerprint':fingerprint(s)} for s in shots]});atomic(ledger_path(job),hist[-20:]);pending.replace(job/'final.mp4')

def main_render(job,preview):
    status=job/('motion_preview.status' if preview else 'render.status');lockname=digest(str(job.resolve()))+'.creative.lock'
    with (Path(tempfile.gettempdir())/lockname).open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        atomic(status,'RUNNING')
        try:render(job,preview);atomic(status,'OK')
        except Exception as e:atomic(status,'ERROR '+str(e)[-1200:]);raise

def action(job,command,args):
    if command=='prepare':return prepare(job)
    if command=='check':
        i=int(args[0]);rows=read(timing_path(job))['scenes'];row=next(r for r in rows if r['index']==i);previous=[]
        for r in rows:
            if r['index']>=i:break
            previous.append(saved_shot(job,r,previous))
        s=saved_shot(job,row,previous);result={'concept':s['concept'],'fingerprint':fingerprint(s)}
        report=read(job/f'creative_repair_{i:02}.json',{})
        raw=read(shot_path(job,i),{}).get('shot')
        if report.get('raw_hash')==digest(raw):result['repairs']=report.get('changes',[])
        return result
    if command=='api':
        import commentary
        # Uses existing configured Gemini key, never logged or embedded in project.
        name=args[0];need(re.fullmatch(r'creative_prompt_\d{2}\.txt',name),'Bad API prompt file');return commentary.gemini(job,(job/name).read_text(encoding='utf8'))
    raise ValueError('Unknown action')

def benchmark(out):
    import time
    be=backend();start=time.monotonic();out=Path(out).resolve();out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='creative-bench-') as d:
        p=Path(d);ext='svg' if be=='ffmpeg-librsvg' else 'png';raster=None
        if be=='ctypes-librsvg':
            from creative_svg import Raster
            raster=Raster()
        for i in range(50):
            root=el('svg',xmlns='http://www.w3.org/2000/svg',width=1080,height=1920,viewBox='0 0 720 1280');add(root,'rect',width=720,height=1280,fill='#12213b');add(root,'circle',cx=100+520*i/49,cy=610,r=62,fill='#f6ae6c');add(root,'text',x=360,y=200,text_anchor='middle',font_family='Noto Sans Devanagari',font_size=54,fill='#ffffff').text='हिंदी रेंडर टेस्ट';f=p/f'{i:05}.svg';f.write_text(E.tostring(root,encoding='unicode'))
            if raster:raster.render(f.read_bytes(),1080,1920,f.with_suffix('.png'))
            elif ext=='png':subprocess.run(['rsvg-convert','-o',str(f.with_suffix('.png')),str(f)],check=True,capture_output=True,timeout=30)
        inp=['-c:v','librsvg'] if ext=='svg' else [];ff('-framerate',25,*inp,'-i',str(p/f'%05d.{ext}'),'-f','lavfi','-i','anullsrc=r=48000:cl=mono','-t',2,'-c:v','libx264','-threads',2,'-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',out)
        legacy.validate(out,2)
    print(json.dumps({'backend':be,'seconds':round(time.monotonic()-start,2),'frames':50,'resolution':'1080x1920','output':str(out)}))

if __name__=='__main__':
    import sys
    if len(sys.argv)==2 and sys.argv[1]=='--probe':print(backend())
    elif len(sys.argv)==3 and sys.argv[1]=='--benchmark':benchmark(sys.argv[2])
    elif len(sys.argv)>=3 and sys.argv[1]=='render':main_render(Path(sys.argv[2]).resolve(),'--preview' in sys.argv[3:])
    else:
        command,jobpath,result,*args=sys.argv[1:];job=Path(jobpath).resolve()
        try:atomic(Path(result),{'status':'OK','data':action(job,command,args)})
        except Exception as e:atomic(Path(result),{'status':'ERROR','error':str(e)[:1500]})
