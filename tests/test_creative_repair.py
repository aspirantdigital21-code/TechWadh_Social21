"""Regression fixtures reproduce the four reported Gemini validation errors.
They are synthesized, not the user's actual JSON."""
import copy, tempfile, time, sys
from pathlib import Path
from test_creative import agent, agent2, fixture
import creative as c
from creative_repair import repair

def invalid_variants():
    r=fixture();a=agent()
    v=copy.deepcopy(a);v['concept']='A long animated creative visual that shows a realistic original conceptual flow of mail, tasks, calendar, and automation. '*3
    yield v,'Invalid visual concept'
    v=copy.deepcopy(a);obj=next(o for o in v['objects'] if o['id']=='leftBranch');obj['id']='inbox_divider';obj['h']=1
    yield v,'Invalid inbox_divider h'
    v=copy.deepcopy(a);obj=v['objects'][1];obj['id']='label_title_hi';obj['text']='एक अनुरोध से सही काम';obj['size']=65;obj['w']=100;obj['h']=35
    yield v,'Text too large for its bounds'
    v=copy.deepcopy(a);v['objects'][3]['keys'][0].update(w=320,h=320,rotation=8,easing='ease-in-out')
    yield v,'Unsupported field in keyframe'
    v=copy.deepcopy(a);v['objects'][0]['y']=1100
    yield v,'Text in caption lane'
    v=copy.deepcopy(a);v['objects'][0]['y']=164
    yield v,'Text collision'

def main():
    row=fixture()
    for v,error in invalid_variants():
        try:c.normalize(v,row,'source','Title')
        except ValueError as e:
            assert error in str(e),(error,str(e))
        else:raise AssertionError(error+' not reproduced')
        graph,notes=repair(v,row,'Title',c,'source')
        assert notes and graph['objects']
        assert [o.get('text') for o in graph['objects'] if o.get('text')]==[o.get('text') for o in v['objects'] if o.get('text')]
        assert len(graph['objects'])==len(v['objects'])
        print('PASS local recovery:',error,'—',len(notes),'changes')
    for field in ('script','asset_url'):
        v=copy.deepcopy(agent());v['objects'][3]['keys'][0][field]='do not execute'
        try:repair(v,row,'Title',c,'source')
        except ValueError:pass
        else:raise AssertionError('Unsafe field accepted')
    v=copy.deepcopy(agent());v['objects'][0]['text']='50 MILLION';v['objects'][3]['keys'][0]['extra']=1
    try:repair(v,row,'Title',c,'source')
    except ValueError as e:assert 'Unverified numeric text' in str(e)
    else:raise AssertionError('Ungrounded text accepted')
    with tempfile.TemporaryDirectory() as t:
        job=Path(t)/'pending';job.mkdir();v=copy.deepcopy(agent2())
        v['concept']='An editorial animated inbox sorting concept with a moving scanning beam and separate destination for the task '*3
        v['objects'][5]['h']=1
        v['objects'][1]['w']=80
        v['objects'][8]['keys'][0]['rotation']=5
        p={'title_en':'AI Agent','scenes':[{'line':'The agent sorts the inbox','caption_en':'Inbox','visual':'An inbox sorting engine'}]}
        c.atomic(job/'plan.json',p);(job/'article.txt').write_text('The agent sorts the inbox');c.atomic(job/'job_settings.json',{'studio':{'intro':'off'},'creative_sfx':False,'creative_bgm':False})
        c.ff('-f','lavfi','-i','anullsrc=r=48000:cl=mono','-t','2.8',job/'s01.wav')
        # use fixture tone to ensure the audio cleaner sees non-silent narration
        c.ff('-f','lavfi','-i','sine=frequency=440:sample_rate=48000','-t','2.8',job/'s01.wav')
        row=c.prepare(job)['scenes'][0];envelope={'design_hash':row['design_hash'],'shot':v};c.atomic(c.shot_path(job,1),envelope)
        result=c.action(job,'check',['1']);assert result['repairs'];assert c.read(c.shot_path(job,1))==envelope
        before=c.fd(job/'s01.wav');c.main_render(job,True);assert (job/'motion_preview.status').read_text()=='OK'
        part=job/'creative_preview_cache/s01/part.mp4';stamp=part.stat().st_mtime_ns
        c.main_render(job,True);assert part.stat().st_mtime_ns==stamp and c.fd(job/'s01.wav')==before
        print('PASS saved pending-job recovery, audit, actual preview and cache reuse (no provider call)')
        # Same composition must remain rejected by novelty gate.
        normalized=c.saved_shot(job,row)
        c.atomic(c.ledger_path(job),[{'job':'older','shots':[{'index':1,'concept':'other','fingerprint':c.fingerprint(normalized)}]}])
        try:c.saved_shot(job,row)
        except ValueError as e:assert 'Repeated visual composition' in str(e)
        else:raise AssertionError('Repeat bypassed')
        print('PASS novelty gate remains enabled')
if __name__=='__main__':main()
