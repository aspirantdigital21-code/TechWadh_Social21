"""Data-only deterministic repair. A repaired graph must pass the original validator."""
import copy, math, re, unicodedata

FIELDS='x y scale rotate opacity reveal'.split()
LIMITS={'x':(-720,1440),'y':(-1280,2560),'w':(2,720),'h':(2,1280),'scale':(.02,4),'rotate':(-360,360),'opacity':(0,1),'reveal':(0,1),'sw':(.2,30),'radius':(0,180),'size':(20,100),'weight':(400,900)}

def numeric(v):
    if isinstance(v,str) and re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)',v.strip()):v=float(v)
    return float(v) if type(v) in (int,float) and math.isfinite(v) else None

def bounded(v,lo,hi):
    n=numeric(v)
    return min(hi,max(lo,n)) if n is not None else v

def setval(o,k,v,notes):
    if o.get(k)!=v:
        o[k]=v;notes.append(str(o.get('id','scene'))+' '+k)

def data_fields(o,names,notes):
    if not isinstance(o,dict):return
    for k in list(o):
        if k not in names.split():
            if re.search(r'code|script|html|svg|url|href|src|asset|command|eval|exec|function',k,re.I):raise ValueError('Unsafe unsupported field: '+k)
            o.pop(k);notes.append('ignored '+k)

def repair(raw,row,title,core,source):
    d=copy.deepcopy(raw);notes=[]
    if not isinstance(d,dict):raise ValueError('Shot is not an object')
    data_fields(d,'index concept background caption objects camera transition sfx',notes)
    concept=d.get('concept')
    if isinstance(concept,str):
        cleaned=' '.join(''.join(' ' if unicodedata.category(c).startswith('C') else c for c in concept).split())
        if len(cleaned)>140:
            short=cleaned[:140];cleaned=short.rsplit(' ',1)[0] if ' ' in short[100:] else short
        setval(d,'concept',cleaned,notes)
    for o in d.get('objects',[]):
        if not isinstance(o,dict):continue
        data_fields(o,'id kind x y w h fill stroke sw radius icon text font size weight rotate scale opacity reveal points keys',notes)
        for k,(lo,hi) in LIMITS.items():
            if k in o:setval(o,k,bounded(o[k],lo,hi),notes)
        if o.get('kind')=='text' and isinstance(o.get('text'),str):
            fs=numeric(o.get('size',38));w=numeric(o.get('w'));h=numeric(o.get('h'))
            if fs is not None and w is not None and h is not None:
                unit=core.label_width(o['text'],1,o.get('font','sans'))
                if unit*fs<=w*.99 and fs*1.3<=h:fs=None
            if fs is not None and w is not None and h is not None:
                # Keep label words untouched, expand box or shrink font within permitted bounds.
                fs=max(20,min(fs,100,650/max(unit,1)))
                w=min(680,max(w,unit*fs/.98+2));h=max(h,fs*1.36)
                setval(o,'size',fs,notes);setval(o,'w',w,notes);setval(o,'h',min(1280,h),notes)
        track=o.get('keys',[])
        if isinstance(track,list):
            mapped={}
            for k in track:
                if not isinstance(k,dict):raise ValueError('Keyframe is not an object')
                for old,new in [('time','at'),('t','at'),('rotation','rotate'),('easing','ease')]:
                    if old in k and new not in k:k[new]=k.pop(old);notes.append('keyframe '+old+' to '+new)
                if 'scale' not in k and ('w' in k or 'h' in k):
                    ratios=[]
                    for dim in ('w','h'):
                        a,b=numeric(k.get(dim)),numeric(o.get(dim))
                        if a is not None and b is not None and b>0:ratios.append(a/b)
                    if ratios and (len(ratios)==1 or abs(ratios[0]-ratios[1])<=.15):k['scale']=sum(ratios)/len(ratios)
                data_fields(k,'at x y scale rotate opacity reveal ease',notes)
                if 'at' not in k:notes.append('ignored untimed keyframe');continue
                if isinstance(k['at'],str) and not re.fullmatch(r'w\d{1,2}',k['at']):
                    q=numeric(k['at'])
                    if q is not None:k['at']=q;notes.append('numeric keyframe timing')
                if type(k['at']) in (int,float) and math.isfinite(k['at']):k['at']=min(1,max(0,k['at']))
                try:t=core.time_at(row,k['at'])
                except ValueError:notes.append('ignored invalid keyframe cue');continue
                for name in FIELDS:
                    if name in k:k[name]=bounded(k[name],*LIMITS[name])
                if 'ease' in k and k['ease'] not in core.EASE:k['ease']='smooth';notes.append('keyframe easing')
                if not any(name in k for name in FIELDS):continue
                if t in mapped:notes.append('merged simultaneous keyframes');mapped[t].update(k)
                else:mapped[t]=k
            o['keys']=[mapped[t] for t in sorted(mapped)]
    for key,fields in [('background','colors angle'),('caption','position style accent'),('camera','zoom x y pan_x pan_y')]:
        v=d.get(key,{})
        if isinstance(v,dict):data_fields(v,fields,notes)
    bg=d.get('background',{})
    if 'angle' in bg:setval(bg,'angle',bounded(bg['angle'],0,360),notes)
    cam=d.get('camera',{})
    for k,lo,hi in [('zoom',1,1.12),('x',120,600),('y',200,1000),('pan_x',-70,70),('pan_y',-100,100)]:
        if k in cam:setval(cam,k,bounded(cam[k],lo,hi),notes)
    sfx=d.get('sfx',[])
    if isinstance(sfx,list):
        kept=[]
        for s in sfx:
            if not isinstance(s,dict):continue
            data_fields(s,'at kind',notes)
            try:core.time_at(row,s.get('at'))
            except ValueError:notes.append('ignored invalid optional sound cue');continue
            if s.get('kind') in core.SOUNDS:kept.append(s)
        d['sfx']=kept[:3]
    # Revalidate after every targeted fix. No generic scene substitution.
    pattern=r'^(Text leaves safe area|Text in caption lane|Text collision|Foreground object hides text|Text too large for its bounds|Low label contrast): (.+)$'
    for _ in range(12):
        try:return core.normalize(d,row,source,title),notes
        except ValueError as e:
            msg=str(e);m=re.search(pattern,msg)
            if not m:raise
            issue,ids=m.groups();parts=ids.split(' / ');name=parts[-1] if issue=='Foreground object hides text' else parts[0]
            obj=next((o for o in d['objects'] if o.get('id')==name and o.get('kind')=='text'),None)
            if obj is None:raise
            if issue=='Foreground object hides text':
                d['objects'].remove(obj);d['objects'].append(obj);notes.append(name+' raised above obstruction');continue
            if issue=='Low label contrast':
                cols=d['background']['colors'];obj['fill']=max(('#ffffff','#10131b'),key=lambda col:min(core.contrast(col,b) for b in cols));notes.append(name+' label contrast');continue
            fs=float(obj.get('size',38));unit=core.label_width(obj['text'],1,obj.get('font','sans'))
            obj['size']=max(20,min(fs,630/max(1,unit)))
            obj['w']=max(2,unit*obj['size']/.98+2);obj['h']=max(2,obj['size']*1.36)
            obj['scale']=1;obj['rotate']=0
            for kf in obj.get('keys',[]):
                for f in ('scale','rotate','x','y'):kf.pop(f,None)
            obj['keys']=[k for k in obj.get('keys',[]) if any(f in k for f in FIELDS)]
            if issue=='Text too large for its bounds':notes.append(name+' fit to text bounds');continue
            x0=float(obj['x']);y0=float(obj['y']);pos=d.get('caption',{}).get('position','bottom');hw=obj['w']/2;hh=obj['h']/2
            lower=32+hh;upper=1150-hh
            if row['index'] and pos=='bottom':upper=1038-hh
            if row['index'] and pos=='top':lower=143+hh
            candidates=[]
            for dy in (0,-36,36,-72,72,-120,120,-180,180,-250,250,-340,340):
                for dx in (0,-50,50,-100,100):
                    x=max(24+hw,min(696-hw,x0+dx));y=max(lower,min(upper,y0+dy));candidates.append((abs(x-x0)+abs(y-y0),x,y))
            selected=False
            for _,x,y in sorted(set(candidates)):
                obj['x']=x;obj['y']=y
                try:return core.normalize(d,row,source,title),notes+[name+' repositioned safely']
                except ValueError as ee:
                    other=str(ee)
                    if other!=msg and name not in other and re.match(pattern,other):
                        selected=True;break
            if selected:notes.append(name+' repositioned safely');continue
            if any(d.get('camera',{}).get(k,v)!=v for k,v in [('zoom',1),('pan_x',0),('pan_y',0)]):
                d['camera'].update(zoom=1,pan_x=0,pan_y=0);obj['x']=x0;obj['y']=y0;notes.append('camera stabilized for readable text');continue
            raise ValueError(msg)
    raise ValueError('Text repair could not resolve all collisions safely')
