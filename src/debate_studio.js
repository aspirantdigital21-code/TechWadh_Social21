// Dual-Voice Debate / Podcast Studio 1.0 (120 Themes · 10 Engines · Sarvam/ElevenLabs/Edge)
function isDebateStudioJob(dir){ return !!(dir && readJson(dir+"/input.json",{}).debate_studio); }
function debateStudioInputMenu(){
  while(true){
    var sum = typeof modeControlsSummary==="function" ? modeControlsSummary("debate_studio") : "Auto (All)";
    var c = sheet("Debate / Podcast 1.0 · " + sum, [
      "Topic / debate",
      "Article link",
      "Controls [" + sum + "]"
    ]);
    if (c < 0) return;
    if (c === 2){
      if (typeof openModeControlsDialog==="function") openModeControlsDialog("debate_studio");
      continue;
    }
    var input = { debate_studio: true, motion_graphics: true };
    var t = dialogs.rawInput(c === 0 ? "Debate topic likho (e.g. AI vs Human Jobs)" : "Article URL paste karo", "");
    if (t === null || !String(t).trim()) return;
    if (c === 0) input.topic = String(t).trim(); else input.url = String(t).trim();
    runJob(false, input);
    return;
  }
}
