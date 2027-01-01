// Dual-Voice Debate / Podcast Studio 1.0 (120 Themes · 10 Engines · Dynamic Speakers)
function isDebateStudioJob(dir){ return !!(dir && readJson(dir+"/input.json",{}).debate_studio); }
function getDebateSpeakers(){
  var st = storages.create("newsreel-v1");
  return {
    a: String(st.get("debate_speaker_a", "Aarav") || "Aarav").trim(),
    b: String(st.get("debate_speaker_b", "Priya") || "Priya").trim()
  };
}
function debateStudioInputMenu(){
  while(true){
    var sum = typeof modeControlsSummary==="function" ? modeControlsSummary("debate_studio") : "Auto (All)";
    var sp = getDebateSpeakers();
    var c = sheet("Debate / Podcast 1.0 · " + sum, [
      "Topic / debate",
      "Article link",
      "Speakers: " + sp.a + " vs " + sp.b,
      "Controls [" + sum + "]"
    ]);
    if (c < 0) return;
    if (c === 2){
      var a = dialogs.rawInput("Speaker A ka naam (e.g. Aarav / Rohit / Host)", sp.a);
      if (a !== null && String(a).trim()) storages.create("newsreel-v1").put("debate_speaker_a", String(a).trim());
      var b = dialogs.rawInput("Speaker B ka naam (e.g. Priya / Neha / Guest)", sp.b);
      if (b !== null && String(b).trim()) storages.create("newsreel-v1").put("debate_speaker_b", String(b).trim());
      continue;
    }
    if (c === 3){
      if (typeof openModeControlsDialog==="function") openModeControlsDialog("debate_studio");
      continue;
    }
    var spNow = getDebateSpeakers();
    var input = {
      debate_studio: true,
      motion_graphics: true,
      speaker_a: spNow.a,
      speaker_b: spNow.b
    };
    var t = dialogs.rawInput(c === 0 ? "Debate topic likho (e.g. AI vs Human Jobs)" : "Article URL paste karo", "");
    if (t === null || !String(t).trim()) return;
    if (c === 0) input.topic = String(t).trim(); else input.url = String(t).trim();
    runJob(false, input);
    return;
  }
}
