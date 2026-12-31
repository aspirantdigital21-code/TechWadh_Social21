// --- Continuous Live Activity Toast HUD (Dynamic-Island Style, Non-Blocking) ---
// Wraps phase() and setBadge() so the user ALWAYS sees live progress, stage badge,
// and elapsed timer in a sleek floating capsule at the top of the screen.
(function() {
  var hud = null;
  var hudStage = "LIVE";
  var hudMsg = "Ready";
  var hudShown = false;
  var hudStart = 0;
  var hideAt = 0;
  var dotPulse = false;

  function makeRoundedBg(fillHex, strokeHex, radiusDp) {
    var gd = new android.graphics.drawable.GradientDrawable();
    gd.setColor(android.graphics.Color.parseColor(fillHex));
    gd.setCornerRadius(radiusDp * density);
    if (strokeHex) gd.setStroke(Math.max(1, Math.round(1.2 * density)), android.graphics.Color.parseColor(strokeHex));
    return gd;
  }

  function stageColor(stage) {
    var s = String(stage || "").toUpperCase();
    if (s.indexOf("DONE") >= 0) return "#10B981";
    if (s.indexOf("PAUSE") >= 0 || s.indexOf("ERR") >= 0) return "#F59E0B";
    if (s.indexOf("VOX") >= 0) return "#A855F7";
    if (s.indexOf("MP4") >= 0 || s.indexOf("RENDER") >= 0 || s.indexOf("PREVIEW") >= 0) return "#EC4899";
    if (s.indexOf("PLAN") >= 0 || s.indexOf("READ") >= 0) return "#38BDF8";
    return "#3B82F6";
  }

  function fmtElapsed(ms) {
    var sec = Math.max(0, Math.floor(ms / 1000));
    var m = Math.floor(sec / 60), s = sec % 60;
    return (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s;
  }

  function ensureHud() {
    if (hud) return hud;
    hud = floaty.rawWindow(
      <frame padding="4">
        <horizontal id="card" gravity="center_vertical" paddingLeft="12" paddingRight="14" paddingTop="8" paddingBottom="8" maxWidth="330dp">
          <frame id="dot" w="8" h="8" marginRight="8"/>
          <text id="badge" text="LIVE" textSize="10sp" textStyle="bold" textColor="#FFFFFF" paddingLeft="7" paddingRight="7" paddingTop="2" paddingBottom="2" marginRight="8"/>
          <text id="msg" text="Starting..." textSize="12sp" textColor="#F8FAFC" singleLine="true" ellipsize="end" layout_weight="1" maxWidth="195dp"/>
          <text id="timer" text="00:00" textSize="10sp" textColor="#94A3B8" marginLeft="8"/>
        </horizontal>
      </frame>
    );
    hud.setTouchable(false);
    ui.run(function() {
      try {
        hud.card.setBackground(makeRoundedBg("#EB0F172A", "#4438BDF8", 22));
        hud.card.setElevation(10 * density);
        hud.card.setVisibility(android.view.View.GONE);
      } catch (e) {}
    });
    return hud;
  }

  function refreshHud() {
    if (!hud) return;
    ui.run(function() {
      try {
        if (!hudShown) {
          hud.card.setVisibility(android.view.View.GONE);
          return;
        }
        var col = stageColor(hudStage);
        hud.card.setVisibility(android.view.View.VISIBLE);
        hud.dot.setBackground(makeRoundedBg(col, null, 6));
        hud.dot.setAlpha(dotPulse ? 1.0 : 0.45);
        hud.badge.setText(String(hudStage || "LIVE").slice(0, 10));
        hud.badge.setBackground(makeRoundedBg(col, null, 8));
        hud.msg.setText(String(hudMsg || "Working...").slice(0, 64));
        hud.timer.setText(hudStart ? fmtElapsed(Date.now() - hudStart) : "");
        var cw = hud.card.getWidth() || Math.round(300 * density);
        var x = Math.max(8, Math.round((device.width - cw) / 2));
        var y = Math.round(34 * density);
        hud.setPosition(x, y);
      } catch (e) {}
    });
  }

  function showLiveHud(stage, msg) {
    ensureHud();
    if (stage) hudStage = String(stage);
    if (msg) hudMsg = String(msg);
    if (!hudStart) hudStart = started || Date.now();
    hudShown = true;
    var up = String(hudStage).toUpperCase();
    if (up === "DONE" || up === "PAUSED") hideAt = Date.now() + 4500;
    else hideAt = 0;
    refreshHud();
  }

  // Hook existing phase() and setBadge() cleanly without touching src/ui.js
  if (typeof phase === "function") {
    var origPhase = phase;
    phase = function(text) {
      origPhase(text);
      try { showLiveHud(null, text); } catch (e) {}
    };
  }
  if (typeof setBadge === "function") {
    var origBadge = setBadge;
    setBadge = function(text) {
      origBadge(text);
      try {
        var up = String(text || "").toUpperCase();
        if (up === "REEL" || up === "IDLE") { hudShown = false; hudStart = 0; refreshHud(); }
        else showLiveHud(text, null);
      } catch (e) {}
    };
  }

  // 1-second heartbeat for live elapsed timer & pulsing status dot
  setInterval(function() {
    if (!hudShown) return;
    if (!busy && hideAt && Date.now() >= hideAt) {
      hudShown = false;
      hudStart = 0;
      refreshHud();
      return;
    }
    dotPulse = !dotPulse;
    refreshHud();
  }, 1000);

  events.on("exit", function() {
    try { if (hud) hud.close(); } catch (e) {}
  });
})();
