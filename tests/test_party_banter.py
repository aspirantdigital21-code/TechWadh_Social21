"""Offline tests for viral party creator: cold-open, layouts, quality gates, Hindi ASS."""
import sys,tempfile,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import creator
analysis={"source_sha256":"fixture","duration":6,"content_type":"dance","energy_arc":"builds-then-drops",
          "best_opening":{"t":0.2,"why":"entry"},"best_payoff":{"t":5.0,"why":"final pose"},
          "highlights":[{"t":1.0,"kind":"move","note":"spin"},{"t":2.5,"kind":"expression","note":"laugh"}],
          "shots":[{"start":0,"end":6,"visual":"Friends dance","energy":"high","expression":"playful","joke_potential":"move"}]}
cfg={"video_mode":"creator","creator_style":"party","creator_language":"hinglish","creator_visuals":"source","length":{"sec":15},"creator_audio":True}
job=Path("/fixture/job")
p=creator.plan_prompt(job,cfg,analysis)
assert "COLD OPEN" in p or "cold open" in p.lower()
assert "ABSOLUTE BAN" in p
assert "full_bleed" in p and "layout" in p
assert "18+" in p or "adult" in p.lower()
assert "sexual" in p.lower()
assert "Use visual_kind only ['source']" in p or "visual_kind only ['source']" in p
for style in ("auto","witty"):
    assert "CREATOR VOICE" in creator.plan_prompt(job,dict(cfg,creator_style=style),analysis)
for style in ("serious","explainer"):
    assert "COLD OPEN" not in creator.plan_prompt(job,dict(cfg,creator_style=style),analysis)

def scene(**kw):
    base={"line":"भाई ये मूव पर्सनल था!","punch":"पर्सनल था","visual_kind":"source","camera":"push",
          "grade":"vivid","effect":"none","transition":"cut","sfx":"whoosh","sfx_at":0.15,
          "layout":"full_bleed","source_start":0,"source_end":1.2,"focus_x":0.5,"focus_y":0.5,"reason":"hook"}
    base.update(kw);return base

plan={"mode":"creator","creative_style":"party","creative_angle":"Savage dance-floor reaction on the spin entry",
      "music_mood":"upbeat","scenes":[
        scene(),
        scene(line="नो कैप फ्लोर रेडी नहीं था",punch="UNLOCKED",camera="track",layout="punch_inset",
              source_start=1.5,source_end=3.5,effect="speed_ramp",sfx="boom"),
        scene(line="डांस फ्लोर का सीईओ कौन है",punch="CEO",camera="pull",layout="full_bleed",
              source_start=4.0,source_end=5.8,sfx="cash")]}
assert creator.validate(job,plan,cfg) is plan
assert plan.get("music_mood")=="upbeat"

# Reject robotic
bad={"mode":"creator","creative_style":"party","creative_angle":"x"*20,
     "scenes":[scene(line="Direct stare, quick chin drop.")]}
try:
    creator.validate(job,bad,cfg); raise AssertionError("robotic should fail")
except ValueError as e:
    assert "Robotic" in str(e) or "movement" in str(e).lower()

# Reject weak intro
weak={"mode":"creator","creative_style":"party","creative_angle":"x"*20,
      "scenes":[scene(line="देखिए ये वीडियो में डांस है")]}
try:
    creator.validate(job,weak,cfg); raise AssertionError("weak open should fail")
except ValueError as e:
    assert "Cold-open" in str(e) or "cold" in str(e).lower()

# Reject long cold open
long={"mode":"creator","creative_style":"party","creative_angle":"x"*20,
      "scenes":[scene(source_end=3.0), scene(line="ok",source_start=3,source_end=5,camera="pull")]}
try:
    creator.validate(job,long,cfg); raise AssertionError("long open should fail")
except ValueError as e:
    assert "cold-open" in str(e).lower() or "too long" in str(e).lower()

# Reject all-static
static={"mode":"creator","creative_style":"party","creative_angle":"x"*20,
        "scenes":[scene(camera="static",source_end=1.2), scene(line="b",camera="static",source_start=2,source_end=4)]}
try:
    creator.validate(job,static,cfg); raise AssertionError("static should fail")
except ValueError as e:
    assert "static" in str(e).lower() or "push" in str(e).lower()

# Hindi kinetic punch
t={"duration":2,"speech":1.5,"visual_kind":"source","reordered":False}
ass=creator.overlay_ass(None,scene(),t,cfg,"Fixture")
assert "CreatorHindiPunch" in ass and "पर्सनल था" in ass
assert "\\fscx80" in ass or "\\fscx92" in ass  # kinetic scale present

print("PASS viral party: cold-open, layouts, robotic/weak/static gates, kinetic punch, upbeat mood")
