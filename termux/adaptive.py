"""Adaptive Visual Studio 6.2: data-only visual director + layered scene compositor.
No model-provided SVG/XML, shell, JS, paths, URLs or network requests in rendering.
Existing Dynamic 6.0 jobs retain their own renderer.
"""
import base64, collections, copy, fcntl, hashlib, json, math, os, random, re, sys, tempfile, unicodedata
from pathlib import Path
import xml.etree.ElementTree as ET
import creative as c

VERSION='6.2.0'
W,H=720,1280
KINDS=set('group rect ellipse ring line path text icon device window envelope lock shield coin sphere particles image'.split())
# These units are individually composable artwork, not full-screen layouts.
LIMITS={'x':(-1440,2160),'y':(-2560,3840),'w':(2,1440),'h':(2,2560),'scale':(.04,4),'rotate':(-720,720),'opacity':(0,1),'reveal':(0,1)}
EASE=c.EASE
ID=re.compile(r'^[A-Za-z][A-Za-z0-9_-]{0,31}$')
FONT={'sans':'DejaVu Sans','serif':'DejaVu Serif','mono':'DejaVu Sans Mono','hindi':'Noto Sans Devanagari'}
CUE=re.compile(r'^w(\d{1,2})$')
BAD=re.compile(r'https?://|javascript:|<\s*/?\w',re.I)
SAFE_FIELDS=set('id parent kind x y w h scale rotate opacity reveal keys fill stroke sw radius material gradient shadow clip text size weight font align icon points commands carry count seed asset depth'.split())
TRACK_FIELDS=set('at x y scale rotate opacity reveal ease'.split())
EFFECTS={'flat','matte','glass','metal','paper'}
SHAPES={'rect','ellipse','ring','device','window','envelope','lock','shield','coin','sphere','image','particles','path','line','icon'}
def clean(v,n,default=''):
    if not isinstance(v,str):return default
    s=' '.join(''.join(' ' if unicodedata.category(x).startswith('C') else x for x in v).split())
    c.need(not BAD.search(s),'Unsupported markup/link in text')
    return s[:n].strip() or default
def val(v,lo,hi,default):
    if isinstance(v,str):
        try:v=float(v)
        except ValueError:return default
    return min(hi,max(lo,float(v))) if type(v) in (int,float) and math.isfinite(v) else default
def pick(v,opts,default):return v if isinstance(v,str) and v in opts else default
def col(v,default='#ffffff',none=False):
    if none and v=='none':return v
    if isinstance(v,str) and re.fullmatch(r'#[0-9a-fA-F]{3}',v):v='#'+''.join(i*2 for i in v[1:])
    return v.lower() if isinstance(v,str) and c.HEX.fullmatch(v) else default
def fields(v,allowed,name):
    c.need(isinstance(v,dict),name+' must be an object')
    for k in v:
        if k not in allowed and re.search(r'code|script|html|svg|url|href|src|command|eval|exec|function|file',k,re.I):
            raise ValueError('Unsupported executable/external field '+k)
def cue(row,v):
    if isinstance(v,str) and CUE.fullmatch(v):
        idx=int(CUE.fullmatch(v)[1])
        if 0<=idx<len(row['starts']):return row['starts'][idx]/row['duration']
        return None
    if isinstance(v,str):
        try:v=float(v)
        except ValueError:return None
    if type(v) in (int,float) and math.isfinite(v) and 0<=v<=1:return float(v)
    return None

def normal_treatment(v,n):
    fields(v,{'concept','metaphor','visual_language','palette','motion','anchor','beats','medium'},'treatment')
    palette=v.get('palette',[])
    c.need(isinstance(palette,list) and len(palette)>=2,'Director needs a palette')
    beats=v.get('beats',[]);c.need(isinstance(beats,list) and len(beats)==n,'Director needs one action per narration beat')
    b=[]
    for i,x in enumerate(beats,1):
        c.need(isinstance(x,dict),'Director beat missing')
        action=clean(x.get('action'),240);c.need(action,'Director beat needs a specific action')
        b.append({'index':i,'action':action,'composition':clean(x.get('composition'),140),'camera':clean(x.get('camera'),100),'continuity':clean(x.get('continuity'),120),'image_prompt':clean(x.get('image_prompt'),400)})
    out={k:clean(v.get(k),160) for k in ('concept','metaphor','visual_language','motion')}
    c.need(all(out.values()),'Director treatment incomplete')
    out.update(palette=[col(x) for x in palette[:5]],anchor=clean(v.get('anchor'),32),medium=pick(v.get('medium'),{'vector','hybrid'},'vector'),beats=b)
    return out

def ledger(job):return job.parent/'assets'/'adaptive_history.json'
def history(job):
    v=c.read(ledger(job),[]);return [x for x in v if isinstance(x,dict) and x.get('job')!=job.name][-20:] if isinstance(v,list) else []
def terms(s):return set(re.findall(r'[\w]+',str(s).casefold()))
def similarity(a,b):
    aa,bb=terms(a),terms(b);return len(aa&bb)/max(1,len(aa|bb))
def treatment_fingerprint(v):return ' '.join([v['metaphor'],v['visual_language'],v['motion']])
def choose_treatment(job,raw,ph):
    n=len(c.plan(job)['scenes']);vs=raw.get('treatments',[]) if isinstance(raw,dict) else []
    c.need(isinstance(vs,list) and len(vs)>=1,'No director treatments')
    options=[]
    for v in vs[:3]:
        try:options.append(normal_treatment(v,n))
        except (ValueError,TypeError):continue
    c.need(options,'No complete creative treatment')
    hist=history(job)
    def score(v):
        prior=max((similarity(treatment_fingerprint(v),h.get('direction','')) for h in hist),default=0)
        unique=len(set(b['composition'].casefold() for b in v['beats']))/len(v['beats'])
        # This ranks alternatives by novelty and shot variety. It is not a beauty score.
        return 1-prior+.25*unique
    chosen=max(options,key=score)
    c.need(max((similarity(treatment_fingerprint(chosen),h.get('direction','')) for h in hist),default=0)<.84,'Director repeated recent metaphor and composition language; regenerate treatment')
    result={'version':VERSION,'plan_hash':ph,'title':str(c.plan(job).get('title_en','')),'line_hashes':[c.digest(x['line']) for x in c.plan(job)['scenes']],'chosen':chosen,'options':options,'ranking':[round(score(v),3) for v in options]}
    c.atomic(job/'adaptive_treatment.json',result);return result
def treatment(job):
    d=c.read(job/'adaptive_treatment.json',{});c.need(isinstance(d.get('chosen'),dict),'Creative treatment missing');return d['chosen']

def prepare(job,base_only=False):
    d=c.prepare(job)
    if base_only:return d
    tr=treatment(job);c.need(c.read(job/'adaptive_treatment.json',{}).get('plan_hash')==d['plan_hash'],'Creative treatment is stale')
    for r in d['scenes']:
        # Preserve audio and shot caches of old jobs by never changing creative.py's version.
        r['design_hash']=c.digest([VERSION,r['design_hash'],{k:v for k,v in tr.items() if k!='beats'},tr['beats'][r['index']-1] if r['index'] else 'intro'])
    c.atomic(job/'adaptive_timing.json',d);return d
def photo_file(job,i):
    p=job/f'adaptive_asset_{i:02}.jpg'
    return p if p.is_file() and p.stat().st_size>500 else None
def prep_photo(job,i):
    # Only a known local job image from user/selected AI app. No path in the scene graph.
    prefix=job/f'adaptive_source_{i:02}'
    src=next((prefix.with_suffix(ext) for ext in ('.png','.jpg','.jpeg','.webp','.img') if prefix.with_suffix(ext).is_file()),None)
    c.need(src is not None,'Missing approved illustration asset')
    info=c.legacy.probe(src);v=next((s for s in info['streams'] if s['codec_type']=='video'),{})
    c.need(0<int(v.get('width',0))<=10000 and 0<int(v.get('height',0))<=10000,'Invalid illustration dimensions')
    dst=job/f'adaptive_asset_{i:02}.jpg';tmp=job/f'adaptive_asset_{i:02}.tmp.jpg'
    c.ff('-i',src,'-frames:v',1,'-vf',"scale=720:1000:force_original_aspect_ratio=decrease",'-q:v',5,tmp);tmp.replace(dst)
    return {'hash':c.fd(dst)}

def geometry(o,t):
    base={k:o[k] for k in ('x','y','scale','rotate','opacity','reveal')}
    proxy={**base,'keys':o['keys']}
    return c.state(proxy,t)

def norm_object(item,row,source,title,default):
    fields(item,SAFE_FIELDS,'object')
    id=item.get('id');kind=item.get('kind')
    c.need(isinstance(id,str) and ID.fullmatch(id),'Object missing safe ID')
    c.need(isinstance(kind,str) and kind in KINDS,'Unsupported visual kind: '+str(kind))
    o={'id':id,'kind':kind,'parent':clean(item.get('parent'),32),'carry':item.get('carry') is True}
    for k,(lo,hi) in LIMITS.items():o[k]=val(item.get(k),lo,hi,default.get(k,1))
    o['fill']=col(item.get('fill'),'#f4f2ed',True);o['stroke']=col(item.get('stroke'),'none',True);o['sw']=val(item.get('sw'),.2,36,2)
    o['radius']=val(item.get('radius'),0,300,18);o['material']=pick(item.get('material'),EFFECTS,'flat');o['shadow']=val(item.get('shadow'),0,1,0)
    o['clip']=item.get('clip') is True;o['depth']=val(item.get('depth'),-1,1,0)
    grad=item.get('gradient')
    if isinstance(grad,list) and len(grad)>=2:o['gradient']=[col(x) for x in grad[:3]]
    if kind=='text':
        text=clean(item.get('text'),2000);c.need(text and len(text)<=120,'Text missing or too long: '+id)
        c.need(not re.search(r'\b(?:placeholder|lorem ipsum|illustrative interface|step one|demonstrated)\b',text,re.I),'Internal text visible: '+id)
        if re.search(r'\d',text):c.need(c.motion.sourced(text,source+'\n'+row['line']+'\n'+title),'Unverified numerical text: '+text)
        o.update(text=text,font=pick(item.get('font'),FONT,'hindi' if re.search('[\u0900-\u097f]',text) else 'sans'),size=val(item.get('size'),18,116,44),weight=val(item.get('weight'),400,900,700),align=pick(item.get('align'),{'left','center','right'},'center'))
        # Fit words without truncating the label. Multi-line fitting is intentional, not a fallback card.
        words=text.split();lines=[];line=''
        maxw=o['w']*.94;size=o['size']
        # Prefer actual text splitting, then shrink only if necessary.
        for _ in range(30):
            lines=[];line=''
            for word in words:
                candidate=(line+' '+word).strip()
                if line and c.label_width(candidate,size,o['font'])>maxw:lines.append(line);line=word
                else:line=candidate
            if line:lines.append(line)
            if max((c.label_width(x,size,o['font']) for x in lines),default=0)<=maxw and len(lines)*size*1.23<=o['h'] and len(lines)<=3:break
            size=max(18,size-2)
        c.need(lines and len(lines)<=3 and len(lines)*size*1.23<=o['h'] and max(c.label_width(x,size,o['font']) for x in lines)<=maxw,'Label cannot fit legibly: '+id)
        o['size']=size;o['lines']=lines
    if kind=='icon':
        ic=item.get('icon');c.need(isinstance(ic,str) and ic in c.ICONS,'Unknown icon; use drawn artwork or supported icon: '+str(ic));o['icon']=ic
    if kind in ('line','path'):
        pts=item.get('points')
        cmds=item.get('commands')
        if kind=='path' and isinstance(cmds,list) and 2<=len(cmds)<=80:
            paths=[]
            for entry in cmds:
                c.need(isinstance(entry,list) and entry and entry[0] in ('M','L','Q','C','Z'),'Bad vector command')
                op=entry[0];n={'M':2,'L':2,'Q':4,'C':6,'Z':0}[op];c.need(len(entry)==n+1,'Bad vector command length')
                c.need(all(type(x) in (int,float) and math.isfinite(x) for x in entry[1:]),'Bad vector coordinates')
                paths.append([op]+[val(x,-1,1,0) for x in entry[1:]])
            c.need(paths[0][0]=='M','Path must start with M');o['commands']=paths
        else:
            c.need(isinstance(pts,list) and 2<=len(pts)<=80,'Path needs local points or commands')
            c.need(all(isinstance(p,list) and len(p)==2 for p in pts),'Invalid points')
            o['points']=[[val(x,-1,1,0) for x in p] for p in pts]
    if kind=='particles':
        o['count']=int(val(item.get('count'),6,48,24));o['seed']=int(val(item.get('seed'),0,100000,17))
    if kind=='image':c.need(item.get('asset')=='scene','Only approved scene image is permitted');o['asset']='scene'
    tracks={}
    track=item.get('keys',[]);c.need(isinstance(track,list),'Keyframes must be a list')
    for k in track[:16]:
        fields(k,TRACK_FIELDS|{'time','t','rotation','easing','w','h'},'keyframe')
        t=cue(row,k.get('at',k.get('time',k.get('t'))))
        if t is None:continue
        v={'at':t,'ease':pick(k.get('ease',k.get('easing')),EASE,'smooth')}
        for name in ('x','y','scale','rotate','opacity','reveal'):
            if name in k or name=='rotate' and 'rotation' in k:v[name]=val(k.get(name,k.get('rotation')),*LIMITS[name],o[name])
        if 'scale' not in v and 'w' in k:v['scale']=val(val(k['w'],2,1440,o['w'])/o['w'],.04,4,1)
        if len(v)>2:tracks.setdefault(t,{}).update(v)
    o['keys']=[tracks[t] for t in sorted(tracks)]
    return o

def descendants(objs):
    by={o['id']:o for o in objs};children=collections.defaultdict(list)
    for o in objs:
        if o['parent']:c.need(o['parent'] in by and by[o['parent']]['kind']=='group','Missing group parent for '+o['id'])
        children[o['parent']].append(o)
        seen={o['id']};p=o['parent']
        while p:
            c.need(p not in seen and len(seen)<=5,'Cyclic or excessive group nesting')
            seen.add(p);p=by[p]['parent']
    return children

def norm(job,row,raw,prior=None):
    fields(raw,{'index','concept','background','caption','camera','transition','objects','sfx','image_prompt'},'shot')
    c.need(raw.get('index')==row['index'],'Wrong scene number')
    p=c.plan(job);source=(job/'article.txt').read_text(encoding='utf8');title=str(p.get('title_en',''))
    concept=clean(raw.get('concept'),140,'Specific visual action for '+(row['line'][:80] or title))
    bg=raw.get('background',{});fields(bg,{'colors','angle','type','texture'},'background')
    cols=bg.get('colors',[]);cols=[col(v,'#151c2b') for v in cols[:3]] if isinstance(cols,list) and cols else ['#151c2b','#303b52']
    background={'colors':cols,'angle':val(bg.get('angle'),0,360,100),'type':pick(bg.get('type'),{'linear','radial','solid'},'linear'),'texture':pick(bg.get('texture'),{'none','grain','grid','dots'},'none')}
    cam=raw.get('camera',{});fields(cam,{'zoom','x','y','pan_x','pan_y','start_zoom'},'camera')
    camera={'zoom':val(cam.get('zoom'),.85,1.25,1),'start_zoom':val(cam.get('start_zoom'),.85,1.25,1),'x':val(cam.get('x'),100,620,360),'y':val(cam.get('y'),100,1180,640),'pan_x':val(cam.get('pan_x'),-120,120,0),'pan_y':val(cam.get('pan_y'),-140,140,0)}
    arr=raw.get('objects');c.need(isinstance(arr,list) and 3<=len(arr)<=80,'Use 3–80 purposeful visual layers')
    objs=[];seen=set()
    for x in arr:
        o=norm_object(x,row,source,title,{'x':360,'y':620,'w':240,'h':160,'scale':1,'rotate':0,'opacity':1,'reveal':1})
        c.need(o['id'] not in seen,'Duplicate object ID')
        if o['kind']=='group':o['fill']='none'
        seen.add(o['id']);objs.append(o)
    children=descendants(objs)
    c.need(any(o['kind'] not in ('text','group') for o in objs),'No graphical foreground')
    # Match named root anchors across scenes, not arbitrary morphing.
    entry={}
    if prior:
        prev={o['id']:o for o in prior['objects'] if not o['parent']}
        for o in objs:
            q=prev.get(o['id'])
            if o['carry'] and not o['parent'] and q and q['kind']==o['kind']:
                e=geometry(q,1);e['w']=q['w'];e['h']=q['h'];entry[o['id']]=e
    cap=raw.get('caption',{});fields(cap,{'y','style','accent','position'},'caption')
    preferred=val(cap.get('y'),90,1170,1120 if cap.get('position')!='top' else 104)
    caption={'y':preferred,'style':pick(cap.get('style'),{'outline','pill','minimal'},'pill'),'accent':col(cap.get('accent'),'#ffcf70')}
    sfx=[]
    for x in raw.get('sfx',[])[:3] if isinstance(raw.get('sfx'),list) else []:
        if isinstance(x,dict) and x.get('kind') in c.SOUNDS:
            t=cue(row,x.get('at'))
            if t is not None:sfx.append({'at':t,'kind':x['kind']})
    shot={'version':VERSION,'index':row['index'],'concept':concept,'background':background,'caption':caption,'objects':objs,'camera':camera,'entry':entry,'transition':pick(raw.get('transition'),{'cut','fade','push','zoom','match'},'cut'),'sfx':sfx}
    if any(o['kind']=='image' for o in objs):
        c.need(c.read(job/'job_settings.json',{}).get('adaptive_media') is True,'Image layer not enabled; use vector artwork')
        c.need(photo_file(job,row['index']) is not None,'Illustration requested but no approved scene asset or image prompt')
        shot['image_hash']=c.fd(photo_file(job,row['index']))
    # Resolve safe readable typography and select caption lane away from visual focus.
    autofit(shot)
    if not row['index']:
        labels=' '.join(o.get('text','') for o in objs)
        c.need(terms(title).issubset(terms(labels)),'Intro must show exact title; split into readable words')
    shot['quality']=graph_qa(shot)
    return shot

def camera_transform(shot,t):
    ca=shot['camera'];z=ca['start_zoom']+(ca['zoom']-ca['start_zoom'])*t
    return z,ca['x']*(1-z)+ca['pan_x']*t,ca['y']*(1-z)+ca['pan_y']*t
def local_state(shot,o,t):
    s=geometry(o,t);e=shot['entry'].get(o['id'])
    if e and t<.24:
        f=min(1,t/.24);f=f*f*(3-2*f)
        for k in ('x','y','scale','rotate','opacity','reveal'):s[k]=e[k]+(s[k]-e[k])*f
        s['sx']=(e['w']/o['w']+(1-e['w']/o['w'])*f);s['sy']=(e['h']/o['h']+(1-e['h']/o['h'])*f)
    else:s['sx']=s['sy']=1
    return s
def bounds(shot,t):
    # Group transforms are composed in the same order as SVG; conservative AABB.
    z,tx,ty=camera_transform(shot,t);children=descendants(shot['objects']);out={}
    def walk(parent,M,opacity):
        for o in children[parent]:
            s=local_state(shot,o,t);rad=math.radians(s['rotate']);co,si=math.cos(rad),math.sin(rad)
            a,b,d,e,x,y=M;xx=s['x'];yy=s['y'];sc=s['scale'];sx=sc*s['sx'];sy=sc*s['sy']
            N=(a*co*sx+b*si*sx,-a*si*sy+b*co*sy,d*co*sx+e*si*sx,-d*si*sy+e*co*sy,a*xx+b*yy+x,d*xx+e*yy+y)
            A,B,D,E,X,Y=N;w=o['w'];h=o['h']
            if o['kind']=='text':
                # Text block actual line width, not allocated empty designer rectangle.
                w=max(c.label_width(line,o['size'],o['font']) for line in o['lines'])+4;h=len(o['lines'])*o['size']*1.23
                if o['align']=='left':X+=A*(-o['w']/2+w/2);Y+=D*(-o['w']/2+w/2)
                if o['align']=='right':X+=A*(o['w']/2-w/2);Y+=D*(o['w']/2-w/2)
            dx=(abs(A)*w+abs(B)*h)/2;dy=(abs(D)*w+abs(E)*h)/2;alpha=opacity*s['opacity']
            out[o['id']]={'box':(X-dx,Y-dy,X+dx,Y+dy),'opacity':alpha,'kind':o['kind'],'center':(X,Y),'object':o}
            if o['kind']=='group':walk(o['id'],N,alpha)
    walk('',(z,0,0,z,tx,ty),1);return out
def area(b):return max(0,b[2]-b[0])*max(0,b[3]-b[1])
def inside(b):return c.overlap(b,(0,0,W,H))
def autofit(shot):
    # Check multiple actual animated states, and gently reposition standalone labels.
    for _ in range(5):
        err=[]
        for t in (0,.18,.36,.55,.74,.92,1):
            bs=bounds(shot,t);labels=[x for x in bs.values() if x['kind']=='text' and x['opacity']>.45]
            for x in labels:
                b=x['box'];o=x['object']
                if b[0]<15 or b[2]>705 or b[1]<24 or b[3]>1190:err.append((o,b))
        if not err:break
        changed=False
        for o,b in err:
            if o['parent'] or o['keys']:continue
            o['x']+=max(0,18-b[0])-max(0,b[2]-702);o['y']+=max(0,28-b[1])-max(0,b[3]-1186);changed=True
        if not changed:break
    # Caption lane dynamically chosen by collisions with labels / primary foreground.
    samples=[bounds(shot,t) for t in (.15,.45,.75,.95)]
    # Avoid lower UI chrome and reserve a wide two/three-word caption region.
    pref=shot['caption']['y'];candidates=[pref,104,230,425,790,970,1110,1160]
    def cost(y):
        box=(45,y-35,675,y+35);pen=0
        for bs in samples:
            for x in bs.values():
                if x['opacity']<.35 or x['kind']=='group':continue
                a=area(x['box']);over=c.overlap(box,x['box'])
                if x['kind']=='text':pen+=100*over/max(1,a)
                elif a<W*H*.58:pen+=over/max(1,area(box))*(1 if x['kind'] in ('rect','ellipse','path') else 2.8)
        return pen+abs(y-pref)/600
    shot['caption']['y']=min(candidates,key=cost)
    # Strict readable text bounds / collisions for visible labels. No raw UI markup.
    for t in (0,.2,.4,.6,.8,1):
        vals=list(bounds(shot,t).values());labels=[x for x in vals if x['kind']=='text' and x['opacity']>.65]
        for i,x in enumerate(labels):
            b=x['box'];c.need(inside(b)>=area(b)*.92,'Visible text outside frame: '+x['object']['id'])
            for y in labels[i+1:]:
                bb=y['box'];c.need(c.overlap(b,bb)<.28*max(1,min(area(b),area(bb))),'Text overlaps: '+x['object']['id']+' / '+y['object']['id'])
    if shot['index']:
        for bs in samples:
            lane=(45,shot['caption']['y']-30,675,shot['caption']['y']+30)
            for x in bs.values():
                if x['kind']=='text' and x['opacity']>.65:
                    c.need(c.overlap(lane,x['box'])<.25*max(1,area(x['box'])),'No clear caption lane')

def graph_qa(shot):
    # A grid union approximates foreground coverage, not aesthetics. Reject sparse tiny-icon slides.
    coverages=[];moves=0.;prior=None;meaningful=0.
    for t in (0,.15,.3,.45,.6,.75,.9,1):
        bs=bounds(shot,t);grid=set()
        for x in bs.values():
            o=x['object'];b=x['box']
            if x['kind'] in ('text','group','line','ring') or x['opacity']<.20 or area(b)>W*H*.78:continue
            # Exclude pure outline paths and decorative strokes from coverage.
            if o['fill']=='none' and x['kind'] in ('rect','ellipse','path'):continue
            for ix in range(12):
                for iy in range(20):
                    px=(ix+.5)*W/12;py=(iy+.5)*H/20
                    if b[0]<px<b[2] and b[1]<py<b[3]:grid.add((ix,iy))
        coverages.append(len(grid)/240)
        if prior:
            for id,x in bs.items():
                if id in prior and x['kind']!='text' and x['opacity']>.2:
                    y=prior[id];moves+=min(800,math.dist(x['center'],y['center']))
                    if x['kind'] not in ('group','text'):meaningful+=abs(inside(x['box'])-inside(y['box']))/(W*H)
        prior=bs
    c.need(max(coverages)>=.14 and sum(coverages)/len(coverages)>=.105,'Composition too sparse: use substantial subject/illustration layers; not tiny outline icons')
    c.need(moves>=48 or meaningful>=.12 or any(o['kind']=='path' and o['keys'] for o in shot['objects']),'No meaningful moving visual')
    return {'coverage_peak':round(max(coverages),3),'coverage_mean':round(sum(coverages)/len(coverages),3),'movement':round(moves,1),'area_change':round(meaningful,3),'continuity_matches':list(shot['entry']),'note':'Geometric heuristic, not a subjective art score'}
def fingerprint(shot):
    bag=collections.Counter()
    for x in bounds(shot,.65).values():
        o=x['object'];b=x['box']
        if x['opacity']>.25 and o['kind']!='group':
            k=o['kind'] if o['kind']!='icon' else o['icon'];xx,yy=x['center'];bag[f'{k}:{round(xx/120)}:{round(yy/160)}:{round((b[2]-b[0])/100)}:{round((b[3]-b[1])/100)}']+=1
    return dict(bag)

def checked(job,row,prior=None):
    e=c.read(c.shot_path(job,row['index']),{});c.need(e.get('design_hash')==row['design_hash'],'Stale or absent adaptive shot')
    s=norm(job,row,e.get('shot'),prior)
    f=fingerprint(s)
    for h in history(job):
        if any(c.sim(f,x.get('fingerprint',{}))>.88 for x in h.get('shots',[]) if x.get('index')==row['index'] or row['index']!=0 and x.get('index')!=0):raise ValueError('Repeated composition from a recent Adaptive reel; change visual idea and arrangement')
    return s

def el(tag,**kw):return c.el(tag,**kw)
def add(p,tag,**kw):return c.add(p,tag,**kw)
def shade(color,f):
    if color=='none':return color
    vals=[int(color[i:i+2],16) for i in (1,3,5)]
    return '#'+''.join(f'{int(max(0,min(255,v*f if f<=1 else v+(255-v)*(f-1)))):02x}' for v in vals)
def rect(g,x,y,w,h,fill,rx=0,stroke=None,sw=1,opacity=None):return add(g,'rect',x=x,y=y,width=w,height=h,rx=max(0,min(rx,w/2,h/2)),fill=fill,stroke=stroke,stroke_width=sw,opacity=opacity)
def ellipse(g,x,y,w,h,fill,stroke=None,sw=1,opacity=None):return add(g,'ellipse',cx=x,cy=y,rx=w/2,ry=h/2,fill=fill,stroke=stroke,stroke_width=sw,opacity=opacity)
def path(g,d,fill,stroke=None,sw=1,**kw):return add(g,'path',d=d,fill=fill,stroke=stroke,stroke_width=sw,stroke_linecap='round',stroke_linejoin='round',**kw)

def svg(job,shot,t,ow,oh):
    root=el('svg',xmlns='http://www.w3.org/2000/svg',width=ow,height=oh,viewBox='0 0 720 1280')
    defs=add(root,'defs');bg=shot['background'];cols=bg['colors']
    def grad(id,colors,angle=90,radial=False):
        if radial:g=add(defs,'radialGradient',id=id,cx='.35',cy='.27',r='.85')
        else:
            a=math.radians(angle);g=add(defs,'linearGradient',id=id,x1=.5-.5*math.cos(a),y1=.5-.5*math.sin(a),x2=.5+.5*math.cos(a),y2=.5+.5*math.sin(a))
        for k,colr in enumerate(colors):add(g,'stop',offset=k/max(1,len(colors)-1),stop_color=colr)
        return 'url(#'+id+')'
    fill=cols[0] if len(cols)==1 or bg['type']=='solid' else grad('background',cols,bg['angle'],bg['type']=='radial')
    rect(root,0,0,W,H,fill)
    if bg['texture']!='none':
        pat=add(defs,'pattern',id='tx',width=28,height=28,patternUnits='userSpaceOnUse')
        cc=shade(cols[0],1.75)
        if bg['texture']=='grid':path(pat,'M 0 28 V 0 H 28','none',cc,.5,opacity=.20)
        else:
            rng=random.Random(18)
            for j in range(8 if bg['texture']=='grain' else 1):ellipse(pat,rng.randrange(28),rng.randrange(28),1.4,1.4,cc,opacity=.24)
        rect(root,0,0,W,H,'url(#tx)')
    z,tx,ty=camera_transform(shot,t);f=min(1,t*8);trans=shot['transition'];off=(1-f)*40 if trans=='push' else 0
    main=add(root,'g',transform=f'translate({tx+off} {ty}) scale({z})',opacity=f if trans=='fade' else 1)
    children=descendants(shot['objects'])
    def render_node(parent,o):
        s=local_state(shot,o,t);kind=o['kind'];w,h=o['w'],o['h'];px=-w/2;py=-h/2
        # Parallax from explicit depth. Only the art director selects which objects have depth.
        xx=s['x']+o['depth']*shot['camera']['pan_x']*t*.22;yy=s['y']+o['depth']*shot['camera']['pan_y']*t*.22
        g=add(parent,'g',transform=f'translate({xx} {yy}) rotate({s["rotate"]}) scale({s["scale"]*s["sx"]} {s["scale"]*s["sy"]})',opacity=s['opacity'])
        color=o['fill'];stroke=o['stroke'];sw=o['sw'];r=o['radius'];mat=o['material'];fill=color
        if color!='none' and kind!='text':
            gc=o.get('gradient')
            if gc:fill=grad('g'+o['id'],gc,110,kind=='sphere')
            elif mat!='flat' or kind in ('sphere','coin','device','lock'):
                levels={'matte':(1.25,.83),'glass':(1.55,.73),'metal':(1.68,.65),'paper':(1.14,.91),'flat':(1.3,.74)}
                a,b=levels[mat];fill=grad('g'+o['id'],[shade(color,a),color,shade(color,b)],130,kind=='sphere')
        if o['shadow']>0 and kind not in ('text','path','line','icon','particles','group'):
            # Layered soft approximation, avoids expensive per-frame blur filters.
            for j in (3,2,1):
                ext=j*5;alpha=.07*o['shadow']*(4-j)
                if kind in ('ellipse','sphere','coin','ring'):ellipse(g,0,5+j*2,w+ext,h+ext,'#111626',opacity=alpha)
                else:rect(g,px-ext/2,py+8-ext/2,w+ext,h+ext,'#111626',r+ext/2,opacity=alpha)
        if kind=='group':
            if o['clip']:
                cp=add(defs,'clipPath',id='clip'+o['id']);rect(cp,px,py,w,h,'#ffffff',r)
                inner=add(g,'g',clip_path='url(#clip'+o['id']+')')
            else:inner=g
            for ch in children[o['id']]:render_node(inner,ch)
        elif kind=='rect':rect(g,px,py,w,h,fill,r,stroke,sw)
        elif kind in ('ellipse','ring','sphere','coin'):
            ellipse(g,0,0,w,h,'none' if kind=='ring' else fill,stroke,sw)
            if kind=='coin':
                ellipse(g,0,0,w*.83,h*.83,'none',shade(color,1.6),max(1,w*.022));ellipse(g,0,0,w*.71,h*.71,'none',shade(color,.72),max(1,w*.012))
            if kind=='sphere':ellipse(g,-w*.19,-h*.23,w*.25,h*.16,'#ffffff',opacity=.18)
        elif kind=='device':
            # Device body only. AI composes its own screen, labels, content and foreground.
            rect(g,px,py,w,h,fill,max(20,r),stroke,sw);rect(g,px+w*.043,py+h*.027,w*.914,h*.946,'#101925',max(14,r*.8))
            rect(g,px+w*.061,py+h*.039,w*.878,h*.922,shade(color,1.65),max(12,r*.65))
            rect(g,-w*.12,py+h*.046,w*.24,h*.017,'#101925',8)
            rect(g,-w*.16,py+h*.937,w*.32,h*.007,'#101925',5)
        elif kind=='window':
            rect(g,px,py,w,h,fill,r,stroke,sw);bar=min(52,h*.12)
            rect(g,px+2,py+2,w-4,bar,shade(color,.91),min(r,12))
            for i,cc in enumerate(('#ed746b','#efbe63','#67b6a1')):ellipse(g,px+22+20*i,py+bar/2,10,10,cc)
            rect(g,px+w*.25,py+bar*.27,w*.67,bar*.46,shade(color,1.65),8)
        elif kind=='envelope':
            rect(g,px,py,w,h,fill,r,stroke,sw)
            sc=shade(color,.69);path(g,f'M {px+2} {py+2} L 0 {h*.12} L {w/2-2} {py+2}','none',sc,max(2,sw))
            path(g,f'M {px+2} {h/2-2} L {-w*.17} {-h*.02} M {w/2-2} {h/2-2} L {w*.17} {-h*.02}','none',sc,max(2,sw))
        elif kind=='lock':
            path(g,f'M {-w*.26} {-h*.08} V {-h*.25} Q {-w*.26} {-h*.48} 0 {-h*.48} Q {w*.26} {-h*.48} {w*.26} {-h*.25} V {-h*.08}','none',shade(color,.72),w*.105)
            rect(g,px*.88,-h*.09,w*.88,h*.57,fill,r,stroke,sw);ellipse(g,0,h*.13,w*.12,w*.12,shade(color,.45));rect(g,-w*.029,h*.13,w*.058,h*.13,shade(color,.45),3)
        elif kind=='shield':
            d=f'M 0 {-h/2} Q {w*.29} {-h*.34} {w/2} {-h*.30} L {w*.42} {h*.18} Q {w*.31} {h*.38} 0 {h/2} Q {-w*.31} {h*.38} {-w*.42} {h*.18} L {-w/2} {-h*.30} Z'
            path(g,d,fill,stroke,sw);path(g,f'M {-w*.22} 0 L {-w*.05} {h*.15} L {w*.24} {-h*.17}','none',shade(color,1.8),max(3,w*.055))
        elif kind in ('path','line'):
            d='';length=0
            if 'commands' in o:
                for e in o['commands']:
                    d+=e[0]+' '+' '.join(str(v*(w/2 if i%2==0 else h/2)) for i,v in enumerate(e[1:]))+' '
                length=3*(w+h)
            else:
                xy=[(x*w/2,y*h/2) for x,y in o['points']];d='M '+' L '.join(f'{x} {y}' for x,y in xy);length=sum(math.dist(a,b) for a,b in zip(xy,xy[1:]))
            extra={'stroke_dasharray':f'{length} {length}','stroke_dashoffset':length*(1-s['reveal'])} if s['reveal']<.999 and stroke!='none' else {}
            path(g,d,fill,stroke,sw,**extra)
        elif kind=='icon':c.icon(add(g,'g',transform=f'scale({w/100} {h/100})'),o['icon'],fill,stroke if stroke!='none' else color)
        elif kind=='particles':
            rng=random.Random(o['seed'])
            for j in range(o['count']):
                x=(rng.random()-.5)*w*(.3+.7*t);y=(rng.random()-.5)*h+math.sin(t*math.tau+j)*h*.06
                d=3+rng.random()*9;ellipse(g,x,y,d,d,fill,opacity=.35+.6*rng.random())
        elif kind=='image':
            data=getattr(svg,'asset_cache',{})
            key=(str(job),shot['index'],shot['image_hash'])
            if key not in data:
                if len(data)>5:data.clear()
                data[key]=base64.b64encode(photo_file(job,shot['index']).read_bytes()).decode()
                svg.asset_cache=data
            cp=add(defs,'clipPath',id='img'+o['id']);rect(cp,px,py,w,h,'#fff',r)
            im=add(g,'image',x=px,y=py,width=w,height=h,preserveAspectRatio='xMidYMid slice',clip_path='url(#img'+o['id']+')')
            im.set('{http://www.w3.org/1999/xlink}href','data:image/jpeg;base64,'+data[key])
        elif kind=='text':
            anchor={'left':'start','right':'end','center':'middle'}[o['align']];x={'left':px,'right':w/2,'center':0}[o['align']];size=o['size'];lines=o['lines']
            for i,line in enumerate(lines):
                yy=(i-(len(lines)-1)/2)*size*1.23+size*.34
                add(g,'text',x=x,y=yy,text_anchor=anchor,font_family=FONT[o['font']],font_size=size,font_weight=int(o['weight']),fill=color if color!='none' else '#ffffff').text=line
    for o in children['']:render_node(main,o)
    # Add a visible disclosure on AI illustration backgrounds, never on sourced imagery.
    if shot.get('image_hash'):
        rect(root,24,28,156,30,'#111827',10,opacity=.91);add(root,'text',x=102,y=49,text_anchor='middle',font_family=FONT['sans'],font_size=13,font_weight=700,fill='#ffffff').text='AI ILLUSTRATION'
    return ET.tostring(root,encoding='unicode')

def caption_ass(row,shot):
    cap=shot['caption'];y=round(cap['y']);ac=cap['accent'].lstrip('#');color='&H'+ac[4:]+ac[2:4]+ac[:2]+'&'
    if c.contrast(cap['accent'],'#121826')<2.2:color='&H00FFFFFF&'
    # Shadow and stroke protect on variable backgrounds; not fixed opaque bar.
    st=cap['style'];border=3 if st=='pill' else 1;outline=7 if st=='pill' else 3.0
    head=f'''[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Cap,Noto Sans Devanagari,48,&H00FFFFFF,&H00FFFFFF,&H00201812,&H80201812,1,0,0,0,100,100,0,0,{border},{outline},1,5,36,36,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
'''
    i=0;words=[c.premium.clean(w) for w in row['words']];starts=row['starts']
    while i<len(words):
        j=i+1
        while j<len(words) and j-i<2 and c.premium.units(' '.join(words[i:j+1]))<=15:j+=1
        chunk=words[i:j];fs=max(35,min(59,int(620/max(1,c.premium.units(' '.join(chunk))))))
        for k in range(i,j):
            a=starts[k] if k else 0;b=starts[k+1] if k+1<len(words) else row['duration']
            if b>a:
                line=' '.join(('{\\c'+color+'}'+w+'{\\c&H00FFFFFF&}') if i+l==k else w for l,w in enumerate(chunk))
                head+=f'Dialogue: 0,{c.premium.stamp(a)},{c.premium.stamp(b)},Cap,,0,0,0,,{{\\an5\\pos(360,{y})\\fs{fs}}}{line}\n'
        i=j
    return head
def all_shots(job,rows,until=None):
    out=[]
    for r in rows:
        if until is not None and r['index']>until:break
        out.append(checked(job,r,out[-1] if out else None))
    return out
def render(job,preview=False):
    be=c.backend();tim=prepare(job);shots=all_shots(job,tim['scenes']);parts=[]
    cache=job/('adaptive_preview_cache' if preview else 'adaptive_final_cache');cache.mkdir(exist_ok=True);duration=0
    for j,(row,s) in enumerate(zip(tim['scenes'],shots),1):
        c.atomic(job/'creative_progress.json',{'scene':j,'of':len(shots),'concept':s['concept']})
        parts.append(c.render_part(job,row,s,cache/f's{row["index"]:02}',preview,be,svg_renderer=lambda shot,t,w,h:svg(job,shot,t,w,h),caption_renderer=caption_ass))
        duration+=row['duration']
    concat=cache/'concat.txt';concat.write_text(''.join(f"file '{x.relative_to(cache).as_posix()}'\n" for x in parts))
    pending=cache/'assembled.mp4';c.ff('-f','concat','-safe','0','-i',concat,'-c','copy','-movflags','+faststart',pending)
    if preview:pending.replace(job/'creative_preview.mp4');return
    cfg=c.read(job/'job_settings.json',{});p=c.plan(job);bgm=c.legacy.pick_bgm(p) if cfg.get('creative_bgm') else None
    if bgm:
        mixed=cache/'mixed.mp4';c.ff('-i',pending,'-stream_loop','-1','-i',bgm,'-filter_complex','[0:a]asplit=2[v][duck];[1:a]volume=0.10[b];[b][duck]sidechaincompress=threshold=0.03:ratio=6:attack=50:release=350[d];[v][d]amix=inputs=2:duration=first:normalize=0,alimiter=limit=.95[a]','-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-t',duration,mixed);pending=mixed
    c.legacy.validate(pending,duration)
    cover=cache/'cover.jpg';c.ff('-ss',min(.65,tim['scenes'][0]['duration']*.65),'-i',pending,'-frames:v',1,'-q:v',2,cover);cover.replace(job/'cover.jpg');c.legacy.write_social_caption(job,p,'')
    items=[{'index':s['index'],'concept':s['concept'],'fingerprint':fingerprint(s),'quality':s['quality'],'caption_y':s['caption']['y'],'timing':r['timing']} for r,s in zip(tim['scenes'],shots)]
    c.atomic(job/'creative_layout.json',{'version':VERSION,'backend':be,'duration':duration,'treatment':treatment(job),'shots':items,'quality':'Automated geometric and sampled pixel checks, not a guarantee of artistic quality.'})
    h=history(job);h.append({'job':job.name,'direction':treatment_fingerprint(treatment(job)),'shots':items});c.atomic(ledger(job),h[-20:]);pending.replace(job/'final.mp4')

def main_render(job,preview):
    status=job/('motion_preview.status' if preview else 'render.status')
    with (Path(tempfile.gettempdir())/(c.digest(str(job.resolve()))+'.adaptive.lock')).open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        c.atomic(status,'RUNNING')
        try:render(job,preview);c.atomic(status,'OK')
        except Exception as e:c.atomic(status,'ERROR '+str(e)[-1200:]);raise

def action(job,command,args):
    if command=='base_prepare':return prepare(job,True)
    if command=='select_treatment':
        ph=prepare(job,True)['plan_hash'];old=c.read(job/'adaptive_treatment.json',{})
        if old.get('plan_hash')==ph and old.get('chosen'):return old
        p=c.plan(job);lines=[c.digest(x['line']) for x in p['scenes']]
        # A line edit keeps the art treatment and unaffected shots. Only the edited beat
        # and downstream continuity-dependent part need rebuilding.
        if old.get('chosen') and old.get('title')==str(p.get('title_en','')) and len(old.get('line_hashes',[]))==len(lines)==len(old['chosen'].get('beats',[])):
            for i,(before,after) in enumerate(zip(old['line_hashes'],lines)):
                if before!=after:
                    old['chosen']['beats'][i]['action']=clean(p['scenes'][i].get('visual'),180)+' | Revised narration: '+clean(p['scenes'][i]['line'],100)
            old['line_hashes']=lines;old['plan_hash']=ph;c.atomic(job/'adaptive_treatment.json',old);return old
        raw=c.read(job/'adaptive_treatment_raw.json',{});c.need(raw.get('plan_hash')==ph,'No matching director response for current narration');return choose_treatment(job,raw.get('response'),ph)
    if command=='prepare':return prepare(job)
    if command=='asset':return prep_photo(job,int(args[0]))
    if command=='check':
        index=int(args[0]);rows=c.read(job/'adaptive_timing.json')['scenes'];shots=all_shots(job,rows,index);s=shots[-1]
        c.need(s['index']==index,'Unknown adaptive shot')
        return {'concept':s['concept'],'fingerprint':fingerprint(s),'quality':s['quality'],'anchor':[{'id':o['id'],'kind':o['kind'],'state':geometry(o,1),'w':o['w'],'h':o['h'],'fill':o['fill'],'material':o['material']} for o in s['objects'] if o['carry'] and not o['parent']],'caption_y':s['caption']['y']}
    if command=='api':return c.action(job,command,args)
    raise ValueError('Unknown adaptive operation')

def probe():
    be=c.backend()
    code='<svg xmlns="http://www.w3.org/2000/svg" width="160" height="240"><defs><linearGradient id="g"><stop stop-color="#f4d3a1"/><stop offset="1" stop-color="#457d92"/></linearGradient><clipPath id="c"><rect x="15" y="15" width="130" height="210" rx="15"/></clipPath></defs><rect width="160" height="240" fill="#142338"/><g clip-path="url(#c)" transform="translate(2 2)"><rect x="15" y="15" width="130" height="210" fill="url(#g)"/><path d="M 30 180 Q 87 10 135 145" fill="none" stroke="#fff" stroke-width="8"/></g></svg>'
    with tempfile.TemporaryDirectory(prefix='adaptive-probe-') as d:
        a=Path(d);f=a/'probe.svg';f.write_text(code);out=a/'probe.png'
        if be=='ctypes-librsvg':
            from creative_svg import Raster
            Raster().render(code,160,240,out)
        elif be=='rsvg-convert':
            import subprocess
            subprocess.run(['rsvg-convert','-o',str(out),str(f)],check=True,timeout=30)
        else:c.ff('-c:v','librsvg','-i',f,'-frames:v',1,out)
        c.need(out.stat().st_size>300,'Advanced SVG raster probe failed')
    return be
if __name__=='__main__':
    if len(sys.argv)==2 and sys.argv[1]=='--probe':print(probe())
    elif len(sys.argv)>=3 and sys.argv[1]=='render':main_render(Path(sys.argv[2]).resolve(),'--preview' in sys.argv[3:])
    else:
        command,j,result,*args=sys.argv[1:]
        try:c.atomic(Path(result),{'status':'OK','data':action(Path(j).resolve(),command,args)})
        except Exception as e:c.atomic(Path(result),{'status':'ERROR','error':str(e)[:1500]})
