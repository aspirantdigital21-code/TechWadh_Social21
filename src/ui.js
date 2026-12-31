// --- Modern Floating Pill UI Helpers ---
function makePillDrawable(bgHex, strokeHex, strokeDp, radiusDp) {
  var gd = new android.graphics.drawable.GradientDrawable();
  gd.setShape(android.graphics.drawable.GradientDrawable.RECTANGLE);
  gd.setColors([android.graphics.Color.parseColor(bgHex), android.graphics.Color.parseColor("#F505070B")]);
  gd.setCornerRadius(radiusDp * density);
  if (strokeHex && strokeDp > 0) {
    gd.setStroke(Math.max(1, Math.round(strokeDp * density)), android.graphics.Color.parseColor(strokeHex));
  }
  return gd;
}

function makeDotDrawable(colorHex) {
  var gd = new android.graphics.drawable.GradientDrawable();
  gd.setShape(android.graphics.drawable.GradientDrawable.OVAL);
  gd.setColor(android.graphics.Color.parseColor(colorHex));
  return gd;
}

function stylePill(state, text) {
  if (!bar) return;
  var palette = {
    idle:    { bg: "#EB12161F", stroke: "#FFD726", dot: "#FFD726", txt: "#FFFFFF" },
    read:    { bg: "#EB121A26", stroke: "#38BDF8", dot: "#38BDF8", txt: "#E0F2FE" },
    ref:     { bg: "#EB1A1826", stroke: "#A78BFA", dot: "#A78BFA", txt: "#EDE9FE" },
    dl:      { bg: "#EB18201F", stroke: "#2DD4BF", dot: "#2DD4BF", txt: "#CCFBF1" },
    plan:    { bg: "#EB1A1429", stroke: "#C084FC", dot: "#C084FC", txt: "#F3E8FF" },
    tts:     { bg: "#EB10221C", stroke: "#34D399", dot: "#34D399", txt: "#D1FAE5" },
    time:    { bg: "#EB1A1A22", stroke: "#818CF8", dot: "#818CF8", txt: "#E0E7FF" },
    img:     { bg: "#EB261910", stroke: "#FB923C", dot: "#FB923C", txt: "#FFEDD5" },
    mp4:     { bg: "#EB26121A", stroke: "#F43F5E", dot: "#F43F5E", txt: "#FFE4E6" },
    done:    { bg: "#EB0F2418", stroke: "#4ADE80", dot: "#4ADE80", txt: "#DCFCE7" },
    pause:   { bg: "#EB221C10", stroke: "#FBBF24", dot: "#FBBF24", txt: "#FEF3C7" },
    error:   { bg: "#EB2A1215", stroke: "#F87171", dot: "#F87171", txt: "#FEE2E2" }
  };
  var p = palette[state] || palette.idle;
  ui.run(function() {
    try {
      bar.pill.setBackgroundDrawable(makePillDrawable(p.bg, p.stroke, 1.5, 22));
      bar.dot.setBackgroundDrawable(makeDotDrawable(p.dot));
      bar.label.setText(text);
      bar.label.setTextColor(android.graphics.Color.parseColor(p.txt));
    } catch (e) {}
  });
}

/** Map processing phase text to color-coded pill states. Never show unknown phases as idle REEL. */
function setBadge(txt) {
  var raw = String(txt || "REEL");
  var upper = raw.toUpperCase();
  var st = "idle";
  var label = upper.length > 14 ? upper.slice(0, 13) + "…" : upper;
  if (/^REEL$|^IDLE$/i.test(raw.trim())) { st = "idle"; label = "REEL"; }
  else if (/^AI ANALYZING VIDEO|^ANALYZE|^VIDEO SCENE DETECTION|^SCAN$/i.test(upper)){st="read";label="ANALYZE";}
  else if (/^IMPORTING SOURCE VIDEO|^UPLOADING ACTUAL VIDEO/i.test(upper)){st="dl";label="IMPORT";}
  else if (/PAUSE|PAUSED|WAIT/i.test(upper)) { st = "pause"; label = "PAUSED"; }
  else if (/DOWNLOAD|YT-?DLP|FETCH/i.test(upper)) { st = "dl"; label = "DOWNLOAD"; }
  else if (/TIMELINE|TIMING|ANCHOR|LAYOUT/i.test(upper)) { st = "time"; label = "TIMING"; }
  else if (/READ|ARTICLE|OCR|SOURCE/i.test(upper)) { st = "read"; label = upper.indexOf("READ") === 0 ? upper : "READING"; }
  else if (/FIND.*REF|REFERENCE|CANDIDATE|PREVIEW/i.test(upper)) { st = "ref"; label = /PREVIEW/i.test(upper) ? "PREVIEW" : "FIND REF"; }
  else if (/DOWNLOAD|YT-?DLP|FETCH/i.test(upper)) { st = "dl"; label = "DOWNLOAD"; }
  else if (/SCRIPT|PLAN|LLM|GPT|GEMINI/i.test(upper) && !/TIMELINE|TIME|IMG|IMAGE|VISUAL|CARD|VOICE|TTS/i.test(upper)) { st = "plan"; label = /SCRIPT/i.test(upper) ? "SCRIPT" : "PLAN"; }
  else if (/TTS|VOX|VOICE|VOICEOVER|SARVAM|ELEVEN/i.test(upper)) { st = "tts"; label = upper.match(/VO[A-Z]*\s*\d/i) ? upper.slice(0, 12) : "VOICE"; }
  else if (/TIMELINE|TIMING|ANCHOR|LAYOUT/i.test(upper)) { st = "time"; label = "TIMING"; }
  else if (/IMG|IMAGE|WEB|VISUAL|CARD/i.test(upper)) { st = "img"; label = /WEB/i.test(upper) ? "WEB IMG" : "IMAGES"; }
  else if (/RENDER|MP4|FFMPEG|ENCODE/i.test(upper)) { st = "mp4"; label = "RENDER"; }
  else if (/DONE|COMPLETE|READY|FINAL/i.test(upper)) { st = "done"; label = "DONE"; }
  else if (/PAUSE|PAUSED|WAIT/i.test(upper)) { st = "pause"; label = "PAUSED"; }
  else if (/ERROR|FAIL|RETRY/i.test(upper)) { st = "error"; label = /RETRY/i.test(upper) ? "RETRY" : "ERROR"; }
  else { st = "plan"; label = label || "…"; }
  stylePill(st, label);
}

function hideOverlay() {
  if (!bar) return;
  ui.run(function() { try { bar.pill.setAlpha(0); bar.setTouchable(false); } catch (e) {} });
  sleep(200);
}
function showOverlay() {
  if (!bar) return;
  ui.run(function() { try { bar.pill.setAlpha(busy ? 0.82 : 0.96); bar.setTouchable(true); } catch (e) {} });
}
function safeCaptureScreen() {
  hideOverlay();
  try { return captureScreen(); } finally { showOverlay(); }
}

// Preserve the user's badge access, but never cover a compact provider window.
function avoidProviderBadge(){
  try{
    if(!bar||!busy||(typeof gesture!=="undefined"&&gesture))return;
    var w=providerWindow();if(!w||!isFloatingState(w.state))return;
    var r=w.bounds,x=Number(bar.getX()),y=Number(bar.getY()),bw=Math.max(Number(bar.pill.getWidth())||0,Math.ceil(100*density)),bh=Math.max(Number(bar.pill.getHeight())||0,Math.ceil(42*density)),pad=Math.ceil(12*density);
    var current={left:x,top:y,right:x+bw,bottom:y+bh};
    if(!areaOf(intersectRect(current,r)))return;
    var spots=[[r.left-bw-pad,y],[r.right+pad,y],[x,r.bottom+pad],[x,r.top-bh-pad]];
    for(var i=0;i<spots.length;i++){
      var xx=Math.max(0,Math.min(device.width-bw,spots[i][0])),yy=Math.max(pad,Math.min(device.height-bh-pad,spots[i][1]));
      if(!areaOf(intersectRect({left:xx,top:yy,right:xx+bw,bottom:yy+bh},r))){
        positionButton(xx,yy);return;
      }
    }
  }catch(e){}
}
