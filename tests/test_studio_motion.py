from pathlib import Path
import sys, tempfile, json, re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"termux"))
import premium as p, render as r
with tempfile.TemporaryDirectory() as d:
    j=Path(d)
    (j/"article.txt").write_text("Illustration example: 6 girls and 3 boys; 9 total and 13 total across the report.")
    (j/"plan.json").write_text("{}")
    (j/"article.meta.json").write_text(json.dumps({"resolved_url":"https://www.example.org/news/42"}))
    s={"type":"data","line":"एक मिसाल के रूप में पूरे शब्द दिखेंगे","stats":[{"value":"9","label":"TRACED IN TAMIL NADU"},{"value":"13","label":"TOTAL INFANTS TRACED"},{"value":"6 Girls / 3 Boys","label":"TAMIL NADU SPLIT"}]}
    vals=r.checked_stats(j,s,True)
    assert vals[2]==("6 Girls / 3 Boys","TAMIL NADU SPLIT"),vals
    assert r.editorial_source(j)=="example.org"
    ass=p.smart_ass(s,3.2,3,category="CRIME",stats=vals,credit=r.editorial_source(j),closing=True)
    assert "6 Girls / 3 Boys" in ass.replace(r"\N"," ")
    assert "example.org" in ass and r"\fad(" in ass and r"\t(0," in ass
    # 4-card layout and exact text fit; reject instead of silently truncating.
    for n in range(1,5):
        pairs=[("6 Girls / 3 Boys","TOTAL INFANTS TRACED")]*n
        assert p.fit_stats(pairs)==pairs
        for pair,rect in zip(pairs,p.card_rects(n)):
            v,l,*_=p.card_content(*pair,rect)
            assert " ".join(v["rows"])==pair[0] and " ".join(l["rows"])==pair[1]
            assert rect[1]+rect[3]<p.CAPTION_TOP
        assert p.layout_contract(n)["collision_free_regions"]
    assert not p.fit_stats([("X"*200,"LABEL")])
    pairs=[("12 km","ROUTE A"),("8 km","ROUTE B")]
    hint={"stat_style":"comparison","comparison_unit":"km"}
    assert p.comparison_values(hint,pairs,"TECH")==[12,8]
    assert not p.comparison_values(hint,pairs,"CRIME")
    assert not p.comparison_values(hint,[("12 km","A"),("8 miles","B")],"TECH")
    assert not p.comparison_values(hint,[("12–18 km","A"),("8 km","B")],"TECH")
    assert p.timeline_dates({"stat_style":"timeline"},[("2024","FIRST"),("2025-02-01","NEXT")])
    assert not p.timeline_dates({"stat_style":"timeline"},[("2025","FIRST"),("2024","NEXT")])
    assert p.motion_policy(1,100,{"status":"text"},"TECH",allow_motion=True)[3]=="protected hold"
    assert p.motion_policy(1,100,{"status":"clear"},"TECH",allow_motion=True)[3]=="push–drift–release"
    assert p.motion_policy(1,100,{"status":"clear"},"TECH",allow_motion=False)[3]=="protected hold"
    print("PASS exact full value, adaptive 1–4 card fit, source domain, animated reveal, safe comparison/timeline and protected motion")
