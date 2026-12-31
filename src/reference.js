// --- Reference clip: automatic detection + local/manual fallback + narration timing ---
var PANEL = null; // AI panel size while a reference-window image is being made
function loadRefMeta() {
  var f = job + "/reference.json";
  try { if (job && files.exists(f)) return JSON.parse(files.read(f)); } catch (e) {}
  return null;
}
function runHelper(script, args, outJson, timeoutMs) {
  checkpoint();
  if (files.exists(outJson)) files.remove(outJson);
  invoke("python", [C.home + "/.newsreel/" + script].concat(args));
  return waitFor(function() {
    if (!files.exists(outJson)) return false;
    try { return JSON.parse(files.read(outJson)); } catch (e) { return false; }
  }, timeoutMs, "Termux step timed out: " + script, 800);
}
function ask(label, value) {
  var v = dialogs.rawInput(label, String(value));
  if (v === null) return value;
  return String(v).trim();
}
function isHttpUrl(s) {
  return /^https?:\/\/[^\s/?#]+(?:[/?#][^\s]*)?$/i.test(String(s || "").trim());
}
function looksLikeVideoUrl(s) {
  s = String(s || "").trim();
  if (!s) return false;
  if (/\.(mp4|webm|m3u8|mov)(\?|$)/i.test(s)) return true;
  if (/youtube\.com|youtu\.be|vimeo\.com|twitter\.com|x\.com|instagram\.com|fb\.watch|facebook\.com\/.*\/videos/i.test(s)) return true;
  return false;
}
/** Collect candidate reference URLs from article text, OCR, publisher HTML, OG/JSON-LD, and screen nodes. */
function detectReferenceCandidates() {
  var found = [], seen = {};
  function add(u, kind, meta) {
    u = String(u || "").trim();
    if (!u) return;
    if (seen[u]) { if (meta) ["title","thumbnail","duration","source"].forEach(function(k){ if(meta[k]) seen[u][k]=meta[k]; }); return; }
    if (!isHttpUrl(u) && !files.isFile(u)) return;
    var c = { url: u, kind: kind || "url" };
    if (meta) ["title","thumbnail","duration","source"].forEach(function(k){ if(meta[k]) c[k]=meta[k]; });
    seen[u] = c; found.push(c);
  }
  // Article body / topic text (also contains URLs appended by fetch.py video hunter)
  try {
    var body = files.exists(job + "/article.txt") ? files.read(job + "/article.txt") : "";
    var urlRx = /https?:\/\/[^\s<>"')\]]+/gi, m;
    while ((m = urlRx.exec(body))) {
      var u = m[0].replace(/[.,;:!?)]+$/, "");
      if (looksLikeVideoUrl(u) || /inshorts|news|article|story/i.test(u)) add(u, "article");
    }
  } catch (e) {}
  // Canonical article.meta.json from fetch.py (OG video, JSON-LD, source tags, publisher links)
  // Also accept legacy article.txt.meta.json / link.txt.meta.json for upgrade compatibility
  try {
    var metaCandidates = [
      job + "/article.meta.json",
      job + "/article.txt.meta.json",
      job + "/link.txt.meta.json"
    ];
    for (var mi = 0; mi < metaCandidates.length; mi++) {
      var metaF = metaCandidates[mi];
      if (!files.exists(metaF)) continue;
      var meta = JSON.parse(files.read(metaF));
      if (meta.page_url) add(meta.page_url, "publisher_page");
      if (meta.resolved_url && meta.resolved_url !== meta.page_url) add(meta.resolved_url, "publisher_page");
      if (meta.original_url) add(meta.original_url, "original_link");
      (meta.videos || []).forEach(function(v) {
        if (v && v.url) add(v.url, v.kind || "html_video", v);
      });
      break;
    }
  } catch (e) {}
  // Saved publisher links from Inshorts scan
  try {
    var plF = job + "/publisher_links.json";
    if (files.exists(plF)) {
      var pl = JSON.parse(files.read(plF));
      (pl.links || []).forEach(function(u) { if (u) add(u, "inshorts_publisher"); });
    }
  } catch (e) {}
  // Inshorts / news publisher original link from on-screen nodes
  try {
    var pkg = currentPackage();
    var nodes = collection(packageName(pkg).visibleToUser(true));
    nodes.forEach(function(n) {
      var t = String(n.text() || n.desc() || "").trim();
      if (isHttpUrl(t)) add(t, "screen");
      try {
        var href = n.attr ? String(n.attr("href") || "") : "";
        if (isHttpUrl(href)) add(href, "href");
      } catch (e2) {}
    });
  } catch (e) {}
  // Relevance: prefer direct video and publisher pages over random links
  found.sort(function(a, b) {
    function score(c) {
      var s = 0;
      if (/\.(mp4|webm|m3u8)(\?|$)/i.test(c.url)) s += 5;
      if (/og_video|jsonld|source_tag|video_src|html_video/i.test(c.kind)) s += 4;
      if (/iframe|youtube|vimeo/i.test(c.url + c.kind)) s += 3;
      if (/publisher/i.test(c.kind)) s += 2;
      return -s;
    }
    return score(a) - score(b);
  });
  return found;
}
/** Try to resolve a playable local file from URL via Termux helper (yt-dlp / direct). */
function tryDownloadReference(url) {
  phase("Reference video download: " + String(url).slice(0, 60));
  save(job + "/ref_download.json", JSON.stringify({ url: url }));
  var meta = runHelper("ref_video.py", ["--download", job, job + "/ref_download.json", job + "/ref_dl_meta.json"],
    job + "/ref_dl_meta.json", 300000);
  if (meta && meta.status === "OK" && meta.local_path && files.isFile(meta.local_path)) return meta.local_path;
  if (meta && meta.error) toast("Download fail: " + sanitizeLog(meta.error).slice(0, 80));
  return null;
}
function getReferenceMode() {
  var cfg = readJson(job ? job + "/job_settings.json" : "", {});
  var global = readJson(C.root + "/assets/reference_mode.json", {mode:"auto"});
  return /^(auto|manual|off)$/.test(cfg.reference_mode) ? cfg.reference_mode : (/^(auto|manual|off)$/.test(global.mode) ? global.mode : "auto");
}
function skipReference(reason) {
  save(job + "/reference.json", JSON.stringify({ skipped:true, reason:reason }));
  files.remove(job + "/ref_draft.json");
}
function pauseReference(message) { fail("Paused: " + message + " — Resume to continue."); }
function probeReference(cfg) {
  save(job + "/ref_cfg.json", JSON.stringify(cfg));
  return runHelper("ref_video.py", ["--probe", job, job + "/ref_cfg.json", job + "/ref_probe.json"],job + "/ref_probe.json",120000);
}
function processReference(cfg) {
  checkpoint(); phase("Reference preview");
  save(job + "/ref_draft.json", JSON.stringify(cfg));
  save(job + "/ref_cfg.json", JSON.stringify(cfg));
  return runHelper("ref_video.py", [job,job + "/ref_cfg.json",job + "/ref_meta.json"],job + "/ref_meta.json",600000);
}
function refDefaults(path) { return {input:path,start_time:0,end_time:null,crop:[0,0,100,100],panel_scale:1,blur:true,blur_strength:28,fit_mode:"fill",reel_start:null}; }
function approveReference(meta,cfg) {
  cfg.start_time=meta.start_time; cfg.end_time=meta.end_time;
  meta.approved=true; meta.approved_config=cfg;
  meta.reel_start=cfg.reel_start == null ? null : Number(cfg.reel_start);
  meta.timing_mode=meta.reel_start == null ? "narration" : "manual";
  save(job + "/reference.json",JSON.stringify(meta,null,2));
  files.remove(job + "/ref_draft.json");
  return meta;
}
function previewReference(cfg) {
  var meta = null, probe = probeReference(cfg);
  if (!probe || probe.status !== "OK") { dialogs.alert("Cannot open clip",String(probe && probe.error || "Invalid video"));files.remove(job+"/ref_draft.json"); return "replace"; }
  while (true) {
    checkpoint();
    if (!meta) {
      meta=processReference(cfg);
      if (meta.status !== "OK") { dialogs.alert("Preview failed",String(meta.error)); meta=null; }
    }
    var c=sheet("Reference preview · "+(meta ? meta.selected_duration+"s · "+meta.orientation : "adjust clip"),[
      "Play processed preview (external player)", "Approve exact preview", "Trim start / end", "Crop: "+cfg.crop.join(","),
      "Panel size: "+cfg.panel_scale+"×", "Fit / Fill: "+cfg.fit_mode, "Blur: "+(cfg.blur ? cfg.blur_strength : "OFF"),
      "Narration anchor / manual reel start", "Describe footage", "Reset editing", "Replace source", "Explicitly skip reference"]);
    if (c<0) { save(job+"/ref_draft.json",JSON.stringify(cfg)); pauseReference("Reference approval cancelled"); }
    if (c===0 && meta) { try { viewMedia(meta.preview_video,"Return to preview editor"); } catch(e) { dialogs.alert("Play preview",meta.preview_video); } }
    if (c===1 && meta) { approveReference(meta,cfg); return "approved"; }
    if (c===2) {
      var trim=sliderSheet("Trim · maximum 20 seconds",[{label:"Start (s)",min:0,max:probe.duration,step:.04,value:cfg.start_time},{label:"End (s)",min:0,max:probe.duration,step:.04,value:cfg.end_time==null?Math.min(probe.duration,cfg.start_time+20):cfg.end_time}]);
      if(trim){ if(trim[1]<=trim[0] || trim[1]-trim[0]>20.001) toast("Choose a positive clip up to 20s"); else {cfg.start_time=trim[0];cfg.end_time=trim[1];meta=null;} }
    }
    if(c===3) {
      var crop=sliderSheet("Crop percentages",["Left","Top","Width","Height"].map(function(k,i){return {label:k,min:i<2?0:10,max:i<2?90:100,step:1,value:cfg.crop[i]};}));
      if(crop){if(crop[0]+crop[2]>100||crop[1]+crop[3]>100)toast("Crop must stay within video");else{cfg.crop=crop;meta=null;}}
    }
    if(c===4){var size=sliderSheet("Panel size",[{label:"Scale",min:.75,max:1.25,step:.05,value:cfg.panel_scale}]);if(size){cfg.panel_scale=size[0];meta=null;}}
    if(c===5){var f=sheet("Reference framing",["Fit — show entire crop","Fill — cover panel"]);if(f>=0){cfg.fit_mode=f===0?"fit":"fill";meta=null;}}
    if(c===6){var blur=sheet("Privacy blur",["Enable / adjust strength","Disable blur"]);if(blur===0){var v=sliderSheet("Blur",[{label:"Strength",min:6,max:50,step:2,value:cfg.blur_strength}]);if(v){cfg.blur=true;cfg.blur_strength=v[0];meta=null;}}else if(blur===1&&dialogs.confirm("Disable blur?","Only if safe and permitted to show identifiable people.")){cfg.blur=false;meta=null;}}
    if(c===7){var rs=dialogs.rawInput("Reel start (seconds); blank = narration auto",cfg.reel_start==null?"":String(cfg.reel_start));if(rs!==null){if(!rs.trim())cfg.reel_start=null;else if(isFinite(Number(rs))&&Number(rs)>=0)cfg.reel_start=Number(rs);else toast("Invalid start");}}
    if(c===8){var d=dialogs.rawInput("Footage description",cfg.description||"");if(d!==null){cfg.description=d;meta=null;}}
    if(c===9){var reset=refDefaults(cfg.input);["source_url","source_title","source_publisher","description"].forEach(function(k){reset[k]=cfg[k];});cfg=reset;meta=null;}
    if(c===10){files.remove(job+"/ref_draft.json");return "replace";}
    if(c===11){skipReference("explicit_skip");return "skipped";}
    save(job+"/ref_draft.json",JSON.stringify(cfg));
  }
}
function candidateThumbnail(c){
  if(!c.thumbnail||!isHttpUrl(c.thumbnail))return null;
  var key=String(c.thumbnail).split("").reduce(function(a,b){return ((a*31+b.charCodeAt(0))|0);},0);
  var dest=job+"/candidate_"+key+".jpg";
  if(files.isFile(dest))return dest;
  try{var r=http.get(c.thumbnail,{headers:{"User-Agent":"InfoReel"},timeout:5000});if(r.statusCode===200){var b=r.body.bytes();if(b.length<2000000){files.writeBytes(dest,b);return dest;}}}catch(e){}
  return null;
}
function handleReferenceFlow() {
  var done=loadRefMeta(), mode=getReferenceMode();
  if (mode==="off") { if(!done||!done.skipped)skipReference("mode_off"); return; }
  if(done&&(done.approved||done.skipped))return;
  var draft=readJson(job+"/ref_draft.json",null), candidates=[], count=5;
  if(draft&&files.isFile(draft.input)){
    var resumeChoice=sheet("Unapproved reference draft",["Continue editing","Select another source"]);
    if(resumeChoice<0)pauseReference("Draft retained");
    if(resumeChoice===0&&previewReference(draft)!=="replace")return;
  }
  if(mode==="auto")candidates=detectReferenceCandidates();
  while(true){
    checkpoint();
    var rows=[], actions=[];
    function add(label,type,meta){rows.push(label);actions.push({type:type,meta:meta});}
    candidates.slice(0,count).forEach(function(c){add({text:(c.title||c.kind)+" · "+(c.source||c.url)+(c.duration?" · "+c.duration+(typeof c.duration==="number"?"s":""):""),thumbnail: candidateThumbnail(c)},"url",c);});
    if(count<candidates.length)add("Show more candidates","more");
    if(mode==="auto")add("Retry discovery","retry");
    add("Manual video URL","manual"); add("Gallery — select video","gallery"); add("Local file path (fallback)","local"); add("Explicitly skip — normal reel","skip");
    var i=sheet("Reference footage · "+mode,rows);
    if(i<0)pauseReference("Reference selection cancelled");
    var action=actions[i], path=null, url=null, c=action.meta||{};
    if(action.type==="more"){count+=5;continue;}
    if(action.type==="retry"){
      var sources=detectReferenceCandidates(), refreshed=[];
      for(var j=0;j<sources.length&&j<8;j++){
        var item=sources[j];if(!/publisher|original_link|article/.test(item.kind)||looksLikeVideoUrl(item.url))continue;
        try{var res=runHelper("fetch.py",["--videos",item.url,job+"/ref_retry.json",job+"/ref_retry.status"],job+"/ref_retry.json",45000);if(res.status==="OK")refreshed=refreshed.concat(res.videos||[]);}catch(e){checkpoint();}
      }
      var byUrl={};candidates=[];
      refreshed.concat(sources).forEach(function(v){if(!byUrl[v.url]){byUrl[v.url]=1;candidates.push(v);}});
      count=5;continue;
    }
    if(action.type==="skip"){skipReference("explicit_skip");return;}
    if(action.type==="url"||action.type==="manual"){
      url=action.type==="url"?c.url:dialogs.rawInput("Authorized video / public page URL","");
      if(url===null)continue;
      if(!isHttpUrl(url)||!/^https?:\/\/[^\s/]+/i.test(url)){toast("Invalid URL — choose again");continue;}
      if(!dialogs.confirm("Use this footage?","Only select media you own or have permission to use. "+url))continue;
      path=tryDownloadReference(url); if(!path){toast("Download failed — retry or choose local");continue;}
    }
    if(action.type==="gallery")path=pickGallery("video",job+"/ref_gallery_"+Date.now()+".mp4");
    if(action.type==="local")path=dialogs.rawInput("Local video path","/sdcard/Download/");
    if(!path||!files.isFile(path)){toast("No valid file selected — choose again");continue;}
    var cfg=refDefaults(path);
    if(url){cfg.source_url=url;cfg.source_title=c.title;cfg.source_publisher=c.source;}
    if(previewReference(cfg)!=="replace")return;
  }
}
function recoverReference() {
  var old=loadRefMeta();
  if(!old||!old.approved)return;
  if(files.exists(job+"/ref_processed.mp4")&&old.approved_config&&old.processed_hash){
    var verify=runHelper("ref_video.py",["--verify",job,job+"/reference.json",job+"/ref_verify.json"],job+"/ref_verify.json",120000);
    if(verify.status==="OK"&&verify.match)return;
  }
  var cfg=old.approved_config||readJson(job+"/ref_cfg.json",null)||refDefaults(old.input_path);
  ["crop","start_time","end_time","panel_scale","blur","blur_strength","fit_mode","source_url","source_title","source_publisher","description"].forEach(function(k){if(old[k]!=null)cfg[k]=old[k];});
  cfg.reel_start=old.timing_mode==="manual"?old.reel_start:null;
  if(!files.isFile(cfg.input)&&old.source_url)cfg.input=tryDownloadReference(old.source_url);
  if(!cfg.input||!files.isFile(cfg.input)){
    old.approved=false;save(job+"/reference.json",JSON.stringify(old));invalidateReferenceImages();handleReferenceFlow();return;
  }
  // Revoke approval before changing media; a crash can never approve a replaced clip.
  old.approved=false;save(job+"/reference.json",JSON.stringify(old));
  var meta=processReference(cfg);
  if(meta.status==="OK"&&old.source_hash&&old.source_hash===meta.source_hash&&JSON.stringify(old.layout)===JSON.stringify(meta.layout)&&old.selected_duration===meta.selected_duration&&
      ["crop","panel_scale","blur","blur_strength","fit_mode","start_time","end_time"].every(function(k){return JSON.stringify(old[k])===JSON.stringify(meta[k]);})){
    meta=approveReference(meta,cfg);meta.reel_start=old.reel_start;meta.timing_mode=old.timing_mode;meta.timing_signature=old.timing_signature;save(job+"/reference.json",JSON.stringify(meta));return;
  }
  invalidateReferenceImages();
  dialogs.alert("Reference changed","Source or layout needs new approval.");
  if(previewReference(cfg)==="replace")handleReferenceFlow();
}
function frame(sec){return Math.round(Number(sec)*25);}
function applyNarrationReferenceTiming(plan) {
  var ref=loadRefMeta();if(!ref||!ref.approved)return;
  phase("Reference timing");
  var t=runHelper("render.py",["--timeline",job,"--audio-only"],job+"/timeline.json",300000);
  if(!t||t.error||!t.scenes||!t.scenes.length||t.fps!==25)pauseReference("Audio timeline unavailable; retry, no duration estimate");
  var total=frame(t.total), len=frame(ref.selected_duration), idx=pickNarrationAnchor(plan,ref);
  var manual=ref.timing_mode==="manual", start=manual?frame(ref.reel_start):(idx>=0?frame(t.scenes[idx].start):null);
  var signature=JSON.stringify([t.scenes,plan.scenes.map(function(s){return s.line;}),len,ref.source_hash]);
  if(ref.timing_signature===signature&&ref.reel_start!=null&&frame(ref.reel_start)>=0&&frame(ref.reel_start)+len<=total)return;
  while(true){
    var valid=start!==null&&isFinite(start)&&start>=0&&start+len<=total;
    var title="Placement · "+(start===null?"choose anchor":(start/25).toFixed(2)+"–"+((start+len)/25).toFixed(2)+"s")+" / "+t.total+"s";
    var opts=valid?["Approve shown placement"]:["Overflow / no anchor — select a correction"];
    opts=opts.concat(["Choose another narration line","Trim clip to available frames","Approve adjusted placement (end-align)","Manual start","Explicitly skip reference"]);
    var c=sheet(title,opts);
    if(c<0)pauseReference("Timing not approved");
    if(c===0&&valid){ref.reel_start=start/25;ref.timing_mode=manual?"manual":"narration";ref.narration_scene=idx>=0?idx+1:null;ref.narration_line=idx>=0?plan.scenes[idx].line:"";ref.timing_signature=signature;save(job+"/reference.json",JSON.stringify(ref,null,2));return;}
    if(c===1){var picked=sheet("Choose narration anchor",plan.scenes.map(function(s,i){return (t.scenes[i].start)+"s · "+s.line;}));if(picked>=0){idx=picked;start=frame(t.scenes[idx].start);manual=false;}}
    if(c===2){
      var available=total-(start===null?0:start);
      if(available<1){toast("Choose an earlier anchor first");continue;}
      var cfg=ref.approved_config||readJson(job+"/ref_cfg.json",null);
      if(!cfg){pauseReference("Missing approved trim configuration");}
      cfg.end_time=Math.min(cfg.end_time,cfg.start_time+Math.min(available,len)/25);cfg.reel_start=start===null?0:start/25;
      ref.approved=false;save(job+"/reference.json",JSON.stringify(ref));invalidateReferenceImages();
      var result=previewReference(cfg);
      if(result==="replace"){handleReferenceFlow();return applyNarrationReferenceTiming(plan);}
      return applyNarrationReferenceTiming(plan);
    }
    if(c===3){if(len>total){toast("Clip is longer than reel — trim first");continue;}start=total-len;manual=true;idx=-1;}
    if(c===4){var raw=dialogs.rawInput("Manual start seconds",start===null?"":String(start/25));if(raw!==null&&raw.trim()&&isFinite(Number(raw))&&Number(raw)>=0){start=frame(raw);manual=true;idx=-1;}}
    if(c===5){skipReference("timing_explicit_skip");invalidateReferenceImages();return;}
  }
}
/** Score scenes for reference footage narration (Hindi + English). Returns index or -1 if uncertain. */
function pickNarrationAnchor(plan, ref) {
  if (plan.reference_anchor != null) {
    var a = Number(plan.reference_anchor);
    if (a >= 1 && a <= plan.scenes.length && Math.floor(a)===a) return a - 1;
  }
  // Explicit per-scene flag from script planner
  for (var i = 0; i < plan.scenes.length; i++) {
    if (plan.scenes[i].is_reference_anchor || plan.scenes[i].reference_anchor) return i;
  }
  var en = /video|clip|footage|camera|cctv|recording|reel|shot|viral|watch|visual|screen|caught|captured/i;
  var hi = /वीडियो|क्लिप|फुटेज|कैमरा|सीसीटीवी|रिकॉर्ड|शॉट|वायरल|देखो|दिखा|दृश्य|फिल्मा|पकड़|कैद/;
  var desc = String((ref && (ref.description || ref.source_url || ref.input_path)) || "").toLowerCase();
  var scores = plan.scenes.map(function(s, idx) {
    var blob = [s.line, s.visual, s.search_query, s.caption_en, s.label, s.icon].join(" ");
    var score = 0;
    if (en.test(blob)) score += 3;
    if (hi.test(blob)) score += 4;
    if (s.type === "event") score += 1;
    if (desc && blob.toLowerCase().indexOf(desc.slice(0, 12)) >= 0) score += 2;
    // Prefer body scenes over pure hook/outro
    if (idx === 0) score -= 1;
    if (idx === plan.scenes.length - 1) score -= 1;
    return score;
  });
  var best = -1, bestScore = 0;
  for (var j = 0; j < scores.length; j++) {
    if (scores[j] > bestScore) { bestScore = scores[j]; best = j; }
  }
  // Uncertain if no strong signal
  if (bestScore < 3) return -1;
  return best;
}
