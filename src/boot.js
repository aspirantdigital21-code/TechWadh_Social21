// --- Boot & Modern Floating Capsule ---
if (!auto.service) { toast("Enable AutoJs6 Accessibility and run again."); exit(); }
if (!floaty.checkPermission()) { floaty.requestPermission(); toast("Allow overlay and run again."); exit(); }
var lock = new java.io.RandomAccessFile(new java.io.File(context.getFilesDir(), "newsreel.lock"), "rw");
var held = null;
try { held = lock.getChannel().tryLock(); } catch (e) {}
if (!held) { toast("InfoReel already open"); exit(); }
events.on("exit", function() { cleanup(); if (bar) bar.close(); held.release(); lock.close(); });

var density = context.getResources().getDisplayMetrics().density;
bar = floaty.rawWindow(
  <frame padding="3">
    <horizontal id="pill" gravity="center" paddingLeft="13" paddingRight="14" paddingTop="9" paddingBottom="9" alpha="0.96">
      <frame id="dot" w="9" h="9" marginRight="8"/>
      <text id="label" text="REEL" textSize="12sp" textStyle="bold" textColor="#FFFFFF" letterSpacing="0.08"/>
    </horizontal>
  </frame>
);
ui.run(function() {
  try {
    bar.pill.setElevation(8 * density);
    stylePill("idle", "REEL");
  } catch (e) {}
});

var positionPrefs = storages.create("newsreel-toolbar");
var viewConfig = android.view.ViewConfiguration.get(context);
var dragSlop = Number(viewConfig.getScaledTouchSlop());
var holdMillis = Number(android.view.ViewConfiguration.getLongPressTimeout());

function constrain(v, m) { return Math.round(Math.max(0, Math.min(v, Math.max(0, m)))); }
function positionButton(x, y) {
  var w = bar.pill.getWidth() || Math.ceil(92 * density), h = bar.pill.getHeight() || Math.ceil(42 * density);
  bar.setPosition(constrain(x, device.width - w), constrain(y, device.height - h));
}
positionButton(positionPrefs.get("x", 12), positionPrefs.get("y", Math.floor(device.height * 0.25)));

var menuOpen=false;
function inputMenu() {
  if(menuOpen||busy)return;menuOpen=true;
  threads.start(function() {try{
    var c = sheet("Reel kisse banani hai?", ["📄  Full article (khula page)", "🖼  Photo (screen par khuli)", "✍  Topic likho", "🔗  Web link", "▶  Resume pending reel", "🎬  Video Commentary / Remix", "✨  Motion Graphics Studio", "🎨  Dynamic Creative Studio 6.0", "🎬  Adaptive Visual Studio 6.2", "🚀  Viral UI Studio 4.0", "🕵️  Documentary Evidence Board 2.0", "✏️  Minimal Sketch / Chalkboard 1.0", "🎙 Debate / Podcast 1.0", "⚔️  Versus Studio (Map & Compare)"]);
    if (c === 0) runJob(false);
    if (c === 1) runJob(false, { photo: true });
    if (c === 2 || c === 3) {
      var t = dialogs.rawInput(c === 2 ? "Reel ka topic likho" : "Link paste karo", "");
      if (t !== null && String(t).trim()) runJob(false, c === 2 ? String(t).trim() : { url: String(t).trim() });
    }
    if(c===4){if(selectPending())runJob(true);}
    if(c===5)runJob(false,{video_commentary:true});
    if(c===6)motionInputMenu();
    if(c===7)creativeInputMenu();
    if(c===8)adaptiveInputMenu();
    if(c===9)uiStudioInputMenu();
    if(c===10)docStudioInputMenu();
    if(c===11)sketchStudioInputMenu();
        if(c===12)debateStudioInputMenu();
        if(c===13)versusStudioInputMenu();
  }finally{menuOpen=false;}});
}
function toolbarMenu() {
  if(menuOpen||busy)return;menuOpen=true;
  threads.start(function() {var createAfter=false;try{
    var prefs = storages.create("newsreel-v1"), pending = prefs.get("pending", "");
    var stage = "";
    try {
      if (pending && files.exists(pending + "/stage.txt")) stage = files.read(pending + "/stage.txt").trim();
      else if (pending && files.exists(pending + "/final.mp4")) stage = "done";
      else if (pending && files.exists(pending + "/plan.json")) stage = "scripted";
      else if (pending) stage = "started";
    } catch (e) {}
    var pendingLabel = pending
      ? ("Resume · " + files.getName(pending) + (stage ? " · " + stage : ""))
      : "Resume / manage pending (none)";
    // Stable action IDs — never rely on fragile index offsets alone
    var items = [
      { id: "create", label: "Create new reel" },
      { id: "resume", label: pendingLabel },
      { id: "ref_settings", label: "Reference settings" },
      { id: "video_ai", label: "Video analysis API settings" },
      { id: "provider", label: "AI provider (ChatGPT / Gemini)" },
      { id: "images", label: "Image source settings" },
      { id: "voice", label: "Voice settings" },
      { id: "brand", label: "Branding and captions" },
      { id: "studio_settings", label: "Approvals, smart captions & intro" },
      { id: "edit_script", label: "Edit pending script" },
      { id: "regen", label: "Regenerate selected assets" },
      { id: "completed", label: "Completed reels" },
      { id: "diagnostics", label: "Diagnostics and logs" },
      { id: "cleanup", label: "Backup and cleanup" },
      { id: "discard", label: "Discard pending job" },
      { id: "close", label: "Close toolbar" }
    ];
    var choice = sheet("Studio", items.map(function(it) { return it.label; }));
    if (choice < 0) return;
    var action = items[choice] ? items[choice].id : "";
    if (action === "create" && !busy) createAfter=true;
    else if(action==="resume"&&!busy)managePending();
    else if(action==="video_ai"&&!busy)videoAiSettings();
    else if (action === "ref_settings" && !busy) {
      var rs = sheet("Reference mode", ["Automatic (default)", "Manual only", "Off (no reference)"]);
      if (rs >= 0) {
        var rcfg = { mode: rs === 0 ? "auto" : (rs === 1 ? "manual" : "off") };
        files.ensureDir(C.root + "/assets/");
        save(C.root + "/assets/reference_mode.json", JSON.stringify(rcfg, null, 2));
        toast("Reference: " + rcfg.mode);
      }
    }
    else if (action === "provider" && !busy) {
      pending=selectPending();if(!pending)return;
      var c=sheet("Switch AI Engine",["ChatGPT","Google Gemini"]);
      if(c>=0){var key=c===1?"gemini":"chatgpt";save(pending+"/provider.txt",key);var cfg=readJson(pending+"/job_settings.json",null);if(cfg){cfg.provider=key;save(pending+"/job_settings.json",JSON.stringify(cfg));}toast(isVideoJob(pending)?"Commentary script provider saved; existing approved script retained":"Switched; affected images checked on Resume");}
    }
    else if (action === "images" && !busy) imageModeMenu();
    else if (action === "voice" && !busy) voiceSettingsMenu();
    else if (action === "brand" && !busy) brandSettingsMenu();
    else if (action === "studio_settings" && !busy) studioSettingsMenu();
    else if (action === "edit_script" && !busy) {if(selectPending())editPendingScriptLine();}
    else if (action === "regen" && !busy) {if(selectPending())regenerateImagesMenu();}
    else if(action==="completed"&&!busy)completedMenu();
    else if(action==="diagnostics"&&!busy)diagnosticsMenu();
    else if(action==="cleanup"&&!busy)backupMenu();
    else if(action==="discard"&&!busy){var d=selectPending();if(d&&dialogs.confirm("Discard job?","Keep files but hide from pending list.")){save(d+"/discarded","1");prefs.remove("pending");}}
    else if (action === "close") exit();
  }finally{menuOpen=false;if(createAfter)inputMenu();}});
}

var gesture = null;
var holdBuzz = new java.lang.Runnable({ run: function() { if (gesture && !gesture.drag) buzz(45); } });
bar.pill.setOnTouchListener(new android.view.View.OnTouchListener({
  onTouch: function(view, event) {
    var action = event.getActionMasked(), x = event.getRawX(), y = event.getRawY();
    if (action === 0) {
      gesture = { x: x, y: y, originX: bar.getX(), originY: bar.getY(), time: event.getEventTime(), drag: false };
      ui.run(function() { try { bar.pill.setScaleX(0.94); bar.pill.setScaleY(0.94); } catch (e) {} });
      buzz(18); view.postDelayed(holdBuzz, holdMillis);
      return true;
    }
    if (!gesture) return true;
    var dx = x - gesture.x, dy = y - gesture.y;
    if (action === 2 || action === 1) {
      if (dx * dx + dy * dy > dragSlop * dragSlop) gesture.drag = true;
      if (gesture.drag) positionButton(gesture.originX + dx, gesture.originY + dy);
    }
    if (gesture.drag || action === 1 || action === 3) view.removeCallbacks(holdBuzz);
    if (action === 1) {
      var ended = gesture; gesture = null;
      ui.run(function() { try { bar.pill.setScaleX(1); bar.pill.setScaleY(1); } catch (e) {} });
      if (ended.drag) { positionPrefs.put("x", bar.getX()); positionPrefs.put("y", bar.getY()); }
      else if (event.getEventTime() - ended.time >= holdMillis) {if(busy){pauseRequested=true;setBadge("PAUSE WAIT");toast("Pausing after current safe step");}else toolbarMenu();}
      else if (!busy) inputMenu();
    } else if (action === 3 || action === 5) {
      gesture = null;
      ui.run(function() { try { bar.pill.setScaleX(1); bar.pill.setScaleY(1); } catch (e) {} });
    }
    return true;
  }
}));
var lastVol = 0;
try { events.observeKey(); events.onKeyDown("volume_down", function() { var t = Date.now(); if (busy && t - lastVol < 700) {pauseRequested=true;setBadge("PAUSE WAIT");toast("Pausing after current safe step");} lastVol = t; }); } catch (e) { log("Use AutoJs6 Stop to interrupt"); }
setInterval(function() {}, 1000);
