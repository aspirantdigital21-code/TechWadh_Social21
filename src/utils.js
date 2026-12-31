function waitFor(fn, ms, message, intervalMs) {
  var step = Math.max(200, Number(intervalMs) || 400);
  var end = Date.now() + ms;
  while (Date.now() < end) {
    if (Date.now() - started > 3600000) fail("Session time limit; use Resume.");
    var result = fn();
    if (result) return result;
    sleep(step);
  }
  fail(message);
}
function save(p, s) {
  var f = new java.io.File(p + ".tmp");
  files.write(String(f), String(s));
  android.system.Os.rename(String(f), p);
}
function phase(s) {
  s=sanitizeLog(s); log(s); toast(s);
  if(!pauseRequested)setBadge(s);
  if(job)save(job+"/stage.txt",s);
  if (job) files.append(job + "/progress.log", new Date().toISOString() + " " + s + "\n");
}
function isProviderPkg(pkg) {
  if (!pkg) return false;
  for (var i = 0; i < active.pkgs.length; i++) if (pkg === active.pkgs[i]) return true;
  return false;
}
function collection(q) {
  var a = [], l = q.find();
  for (var i = 0; i < l.size(); i++) a.push(l.get(i));
  return a;
}
function nodes() { return providerNodes(false); }
function label(n) { return String(n.desc() || n.text() || "").trim(); }
function match(rx) {
  var list = nodes();
  for (var i = list.length - 1; i >= 0; i--) if (rx.test(label(list[i]))) return list[i];
  return null;
}
function tap(n) {
  if(!n)return false;
  if(typeof avoidProviderBadge==="function")avoidProviderBadge();
  var original = n;
  for (var i = 0; n && i < 4; i++, n = n.parent()) if (n.clickable() && n.click()) return true;
  var r = original.bounds();
  return providerClick(r.centerX(), r.centerY());
}
function invoke(exe, args) {
  var intent = new android.content.Intent("com.termux.RUN_COMMAND");
  intent.setClassName(C.term, "com.termux.app.RunCommandService");
  var a = java.lang.reflect.Array.newInstance(java.lang.Class.forName("java.lang.String"), args.length);
  for (var i = 0; i < args.length; i++) a[i] = String(args[i]);
  var k = "com.termux.RUN_COMMAND_";
  intent.putExtra(k + "PATH", C.bin + exe);
  intent.putExtra(k + "ARGUMENTS", a);
  intent.putExtra(k + "WORKDIR", C.home);
  intent.putExtra(k + "BACKGROUND", true);
  if (!context.startService(intent)) fail("Termux RunCommandService unavailable");
}
function sceneImagePath(prefix) {
  var exts = [".png", ".jpg", ".jpeg", ".webp", ".img"];
  for (var i = 0; i < exts.length; i++) {
    if (files.exists(prefix + exts[i])) return prefix + exts[i];
  }
  return null;
}
function sceneAudioPath(prefix) {
  if (files.exists(prefix + ".mp3")) return prefix + ".mp3";
  if (files.exists(prefix + ".wav")) return prefix + ".wav";
  return null;
}


function readJson(p, def){try{if(p&&files.exists(p))return JSON.parse(files.read(p));}catch(e){}return def;}
var pauseRequested=false;
function checkpoint(){if(pauseRequested)fail("Paused at safe checkpoint — Resume to continue");}
function sanitizeLog(s,dir){
  dir=dir||job;
  s=String(s).replace(/https?:\/\/[^\s]+/gi,function(u){return u.split("?")[0].split("#")[0];}).replace(/(?:Bearer\s+|(?:api[_ -]?key|token|authorization|xi-api-key|subscription-key)\s*[:=]\s*)[^\s,;]+/gi,"[REDACTED]");
  [VOICE_CFG,IMG_CFG,C.root+"/assets/video_ai.json",dir+"/voice.snapshot.json",dir+"/image.snapshot.json"].forEach(function(p){var c=readJson(p,{});Object.keys(c).forEach(function(k){if(/key|token|secret/i.test(k)&&c[k])s=s.split(String(c[k])).join("[REDACTED]");});});return s;
}
