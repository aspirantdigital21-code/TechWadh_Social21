// 5.1.8 requires matching Termux helpers. A visible shared marker is written only after installation.
function ensureStudioRuntime(){
  var path=C.root+"/.studio_version";
  if(!files.exists(path)||String(files.read(path)).trim()!=="5.1.8")
    fail("InfoReel 5.1.8 Termux helpers required. Run: bash termux/update.sh in the extracted InfoReel folder, then Resume.");
}
function studioExportMatches(dir){
  var c=readJson(dir+"/job_settings.json",{}),s=c.studio;
  if(!s||!s.profile)return true;
  var r=readJson(dir+"/studio_layout.json",null);
  return !!(r&&r.renderer_version==="5.1.8"&&r.profile===s.profile);
}
function verifyStudioExport(dir){
  if(!studioExportMatches(dir))
    fail("Studio export profile mismatch. Confirm matching Termux helpers; saved job and media are preserved. Resume to rebuild from saved assets.");
}
function recoverStudioExport(dir){
  if(!files.exists(dir+"/final.mp4")||studioExportMatches(dir))return;
  if(files.exists(dir+"/render.status")&&files.read(dir+"/render.status")==="RUNNING")return;
  if(!dialogs.confirm("Rebuild using selected Studio profile?","Existing output was produced with a different renderer/profile. Keep the old MP4 as a backup and render again using saved media?"))fail("Saved existing export. Resume when ready.");
  var dest=dir+"/final.previous."+Date.now()+".mp4";
  if(!new java.io.File(dir+"/final.mp4").renameTo(new java.io.File(dest)))fail("Could not back up existing MP4; no files removed.");
  ["render.status","video_result_render.json","video_approval.json","video_preview.json","video_timeline.json"].forEach(function(n){files.remove(dir+"/"+n);});
  phase("Previous MP4 backed up; rebuilding from saved media");
}
function titleFolder(dir) {
  try {
    var title = String(JSON.parse(files.read(dir + "/plan.json")).title_en || "");
    var name = title.replace(/[^A-Za-z0-9\u0900-\u097f]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 40);
    var id = Number(files.getName(dir));
    if (!name || !id) return dir;
    var stamp = String(new java.text.SimpleDateFormat("ddMMM_HHmm", java.util.Locale.US).format(new java.util.Date(id)));
    var base = C.root + "/" + name + "_" + stamp, dest = base;
    for (var i = 2; files.exists(dest); i++) dest = base + "_" + i;
    return new java.io.File(dir).renameTo(new java.io.File(dest)) ? dest : dir;
  } catch (e) { log("Folder rename skipped: " + e); return dir; }
}
function render() {
  var status = job + "/render.status", out = job + "/final.mp4";
  recoverStudioExport(job);
  if (!(files.exists(out) && files.exists(status) && files.read(status) === "OK")) {
    if (files.exists(status) && files.read(status) !== "RUNNING") files.remove(status);
    invoke("python", [C.home + "/.newsreel/render.py", job]);
    var lastBeat = Date.now(), warned = false;
    waitFor(function() {
      if (!files.exists(status)) return false;
      var s = files.read(status);
      if (s.indexOf("ERROR") === 0) fail(s);
      if (s === "RUNNING" && !warned && Date.now() - lastBeat > 240000) {
        toast("Render still running in Termux..."); warned = true;
      }
      return s === "OK" && files.exists(out);
    }, C.renderWait, "Termux render pending. Check render.status; Resume safely.", 1200);
  }
  verifyStudioExport(job);
  job = titleFolder(job);
  out = job + "/final.mp4";
  storages.create("newsreel-v1").remove("pending");
  media.scanFile(out);
  phase("Final MP4 + cover.jpg + caption.txt तैयार!");
  setBadge("DONE"); completedActions(job);
}
function pipeline(resume, topic) {
  if ((topic && topic.video_commentary) || (resume && isVideoJob(storages.create("newsreel-v1").get("pending","")))) { commentaryPipeline(resume); return; }
  started = Date.now(); job = "";
  if (!files.exists(C.root + "/.ready")) fail("Run the Termux installer first.");
  var prefs = storages.create("newsreel-v1"), pending = prefs.get("pending", "");
  if(resume){
    if(!pending||!files.isDir(pending)||files.exists(pending+"/discarded"))fail("No pending job");
    job=pending;active=chooseProvider(job);
    if(!files.exists(job+"/job_settings.json"))snapshotJob({length:lengthCfg()||LENGTHS[1],provider:active.key,reference_mode:getReferenceMode()});
  }else{
    var config=configureNewJob(topic&&topic.versus_studio?"versus_studio":topic&&topic.sketch_studio?"sketch_studio":topic&&topic.doc_studio?"doc_studio":topic&&topic.ui_studio?"ui_studio":topic&&topic.adaptive_visual?"adaptive":topic&&topic.dynamic_creative?"creative":!!(topic&&topic.motion_graphics)); if(!config)fail("Cancelled — no job created");
    active=PROVIDERS[config.provider];job=C.root+"/"+Date.now();files.ensureDir(job+"/");
    save(job+"/input.json",JSON.stringify(topic||{article:true}));
    snapshotJob(config);
    prefs.put("pending",job);
    if(topic&&topic.url)save(job+"/source_url.txt",topic.url);
    if(typeof topic==="string"){save(job+"/topic.txt",topic);save(job+"/article.txt",topic);}
    else if(topic&&topic.motion_graphics&&topic.topic){save(job+"/topic.txt",topic.topic);save(job+"/article.txt",topic.topic);}
  }
  ensureStudioRuntime();
  var versusStudio=typeof isVersusStudioJob==="function"&&isVersusStudioJob(job),debateStudio=typeof isDebateStudioJob==="function"&&isDebateStudioJob(job),sketchStudio=typeof isSketchStudioJob==="function"&&isSketchStudioJob(job),docStudio=typeof isDocStudioJob==="function"&&isDocStudioJob(job),uiStudio=typeof isUiStudioJob==="function"&&isUiStudioJob(job),motion=typeof isMotionJob==="function"&&isMotionJob(job),creative=typeof isCreativeJob==="function"&&isCreativeJob(job);
  if(sketchStudio)sketchStudioReady();else if(docStudio)docStudioReady();else if(uiStudio)uiStudioReady();else if(creative){creativeReady();if(typeof isAdaptiveJob==="function"&&isAdaptiveJob(job)&&!files.exists(C.root+"/.adaptive_version"))fail("Run bash termux/adaptive_setup.sh first; existing modes are unchanged.");}else if(motion)motionReady();
  resetProviderWindowSession();
  phase(sketchStudio?"Minimal Sketch / Chalkboard 1.0 · 14 Engines":docStudio?"Documentary Evidence Board 2.0 · Investigative Studio":uiStudio?"Viral UI Studio 4.0 · 21 Engines":creative?(typeof isAdaptiveJob==="function"&&isAdaptiveJob(job)?"Adaptive Visual Studio 6.2":"Dynamic Creative Studio · unique visual direction"):motion?"Motion Graphics Studio · procedural animations":"Visual profile · "+studioSummary(studioJobCfg()));
  if(files.exists(job+"/render.status")&&["RUNNING","OK"].indexOf(files.read(job+"/render.status"))>=0){if(sketchStudio)finishSketchStudio();else if(docStudio)finishDocStudio();else if(uiStudio)finishUiStudio();else if(creative)finishCreative();else if(motion)finishMotion();else render();return;}
  checkpoint();
  var sourcePath = job + "/article.txt", planPath = job + "/plan.json", tag = files.getName(job);
  if (!files.exists(sourcePath)) {
    setBadge("READ");
    var input=readJson(job+"/input.json",{});
    if(input.photo||files.exists(job+"/photo.png"))ensurePhotoArticle();
    else if(input.url)save(sourcePath,linkText(input.url));
    else if(typeof input==="string")save(sourcePath,input);
    else save(sourcePath,source());
  }
  if(!motion)handleReferenceFlow();
  checkpoint();
  if (!files.exists(planPath)) {
    setBadge("PLAN"); phase((sketchStudio?"Minimal Sketch script & diagrams (":docStudio?"Documentary dossier script & exhibits (":uiStudio?"Viral UI script & components (":motion?"Motion graphics script & choreography (":"Cinema script & captions (") + active.name + ")");
    save(planPath, JSON.stringify(creative?creativeMakeScript(files.read(sourcePath),tag,resume):makePlan(files.read(sourcePath), tag, resume), null, 2));
  }
  var p = valid(files.read(planPath), tag);
  if (!p) fail("Invalid plan.json; check job ID and scene fields.");
  save(job + "/script.txt", p.scenes.map(function(s) { return s.line; }).join("\n\n"));
  reviewScript(p,sourcePath);
  save(planPath,JSON.stringify(p,null,2));
  save(job+"/script.txt",p.scenes.map(function(s){return s.line;}).join("\n\n"));
  for (var i = 0; i < p.scenes.length; i++) {
    checkpoint(); var prefix = sceneBase(i);
    p.scenes[i].last = i === p.scenes.length - 1;
    var voiceSig=JSON.stringify([p.scenes[i].line,voiceIdentity(loadVoiceCfg())]);
    if(sceneAudioPath(prefix)&&(!files.exists(prefix+".voice.sig")||files.read(prefix+".voice.sig")!==voiceSig))clearVoice(prefix);
    if (!sceneAudioPath(prefix)) {
      setBadge("VOX " + (i + 1)); phase("Voice " + (i + 1) + "/" + p.scenes.length);
      narrateSmart(p.scenes[i].line, prefix, tag + "-" + i);
      save(prefix+".voice.sig",voiceSig);
    }
  }
  if(sketchStudio){sketchStudioReview(p);checkpoint();finishSketchStudio();return;}
  if(docStudio){docStudioReview(p);checkpoint();finishDocStudio();return;}
  if(uiStudio){uiStudioReview(p);checkpoint();finishUiStudio();return;}
  if(creative){if(files.exists(job+"/motion_preview.status")&&files.read(job+"/motion_preview.status")==="RUNNING")creativeWait(true);var rows=creativeDesign(p);creativeReview(p,rows);checkpoint();finishCreative();return;}
  if(motion){motionReview(p);checkpoint();finishMotion();return;}
  recoverReference();
  checkpoint();
  applyNarrationReferenceTiming(p);
  var slots = imageSlots(p);
  for(var k=0;k<slots.length;k++){
    checkpoint();var slot=slots[k],sig=slotSignature(p,slot);
    if(sceneImagePath(slot.prefix)&&(!files.exists(slot.prefix+".image.sig")||files.read(slot.prefix+".image.sig")!==sig))clearImage(slot.prefix);
    if(!sceneImagePath(slot.prefix))makeImage(p,slot,tag,1);
    save(slot.prefix+".image.sig",sig);
  }
  previewImages(p, slots, tag);
  if (files.exists(job + "/photo.json")) {
    var shot = JSON.parse(files.read(job + "/photo.json"));
    if (shot.kind === "quote") { p.category = "QUOTE"; p.quote = shot.text; save(planPath, JSON.stringify(p, null, 2)); }
  }
  checkpoint(); setBadge("MP4"); phase("Final Studio MP4 export");
  render(); prefs.remove("pending");
}
function sceneBase(i) { return job + "/s" + ("0" + (i + 1)).slice(-2); }
function imageSlots(p) {
  var ref = loadRefMeta(), slots = [];
  if (!ref || !ref.approved) return p.scenes.map(function(s, i) { return { i: i, prefix: sceneBase(i), panel: null }; });
  phase("Narration se timeline ban rahi hai...");
  var t = runHelper("render.py", ["--timeline", job], job + "/timeline.json", 300000);
  if (t.error) fail(t.error);
  t.scenes.forEach(function(x, i) {
    if (x.normal) slots.push({ i: i, prefix: sceneBase(i), panel: null });
    if (x.ref) slots.push({ i: i, prefix: sceneBase(i) + "r", panel: ref.layout.ai_panel });
  });
  return slots;
}
function makeImage(p, slot, tag, attempt) {
  var i = slot.i, prefix = slot.prefix, scene = p.scenes[i], mode = loadImgCfg().mode;
  PANEL = slot.panel;
  try {
    checkpoint(); files.remove(prefix + ".card"); files.remove(prefix + ".fallback");
    if (attempt === 1 && (mode === "web" || (mode === "hybrid" && i < 2))) {
      setBadge("WEB " + (i + 1));
      try{if(fetchWebImage(scene,i,prefix))return;}
      catch(e){checkpoint();phase("Web image stage unavailable; continuing with AI — "+sanitizeLog(e).slice(0,120));}
    }
    setBadge("IMG " + (i + 1)); phase("AI Image scene " + (i + 1) + (slot.panel ? " (clip panel)" : "") + " (" + active.name + ")");
    var generated=picture(scene,i,prefix,tag,false,attempt,p);
    if(!generated){
      checkpoint();clearImage(prefix);
      phase("Scene "+(i+1)+": provider unavailable — use local editorial card");
      textCard(scene,p.category,prefix);
      save(prefix+".fallback","local_card");
      if(!sceneImagePath(prefix))fail("Local card could not be saved; check storage.");
    }
  } finally { PANEL = null; }
}
function cardMetrics(W,H){
  var margin=Math.max(24,Math.round(Math.min(W,H)*.06));
  return {margin:margin,textWidth:Math.max(120,W-margin*2),fontSize:Math.max(28,Math.min(92,Math.round(Math.min(W,H)*.08)))};
}
function textCard(scene, category, prefix) {
  var G = android.graphics, W = PANEL ? PANEL.width : 1080, H = PANEL ? PANEL.height : 1920;
  var bmp = G.Bitmap.createBitmap(W, H, G.Bitmap.Config.ARGB_8888), c = new G.Canvas(bmp);
  var bg = new G.Paint();
  bg.setShader(new G.LinearGradient(0, 0, W, H, G.Color.parseColor("#1B2438"), G.Color.parseColor("#05070B"), G.Shader.TileMode.CLAMP));
  c.drawRect(0, 0, W, H, bg);
  var metrics=cardMetrics(W,H), margin=metrics.margin, textWidth=metrics.textWidth, fontSize=metrics.fontSize;
  var accent = new G.Paint(1); accent.setColor(G.Color.parseColor("#FFD726"));
  var barW = Math.min(220, Math.round(W * 0.24)), barH = Math.max(6, Math.round(H * 0.012));
  try{drawEditorialSymbol(c,G,W,H,symbolicSceneConcept(scene,{category:category},0).kind);}catch(e){log("Local card symbol unavailable; keeping headline card");}
  var barY = Math.round(H * 0.28);
  c.drawRect((W - barW) / 2, barY, (W + barW) / 2, barY + barH, accent);
  var tp = new android.text.TextPaint(1);
  tp.setColor(G.Color.WHITE); tp.setTypeface(G.Typeface.DEFAULT_BOLD);
  var headline = String(scene.label || scene.caption_en || category || "UPDATE").toUpperCase();
  var layout, tries = 0;
  do {
    tp.setTextSize(fontSize);
    layout = new android.text.StaticLayout(headline, tp, textWidth, android.text.Layout.Alignment.ALIGN_CENTER, 1.12, 0, false);
    if (layout.getHeight() <= H * 0.45) break;
    fontSize = Math.max(22, fontSize - 4);
    tries++;
  } while (tries < 14);
  var textY = barY + barH + Math.round(H * 0.04);
  if (textY + layout.getHeight() > H - margin) textY = Math.max(margin, H - margin - layout.getHeight());
  c.save(); c.translate(margin, textY); layout.draw(c); c.restore();
  var out = new java.io.FileOutputStream(prefix + ".png");
  try { bmp.compress(G.Bitmap.CompressFormat.PNG, 100, out); } finally { out.close(); bmp.recycle(); }
  files.write(prefix + ".card", "1");
}
function previewImages(p,slots,tag){
  if(!studioJobCfg().scene_approval){phase("Scene assets verified — auto continue");return;}
  while(true){
    checkpoint();
    var items=["Approve all scenes and render"].concat(slots.map(function(x){return {text:"Scene "+(x.i+1)+(x.panel?" · reference panel":" · normal")+(files.exists(x.prefix+".fallback")?" · "+(files.read(x.prefix+".fallback")==="local_card"?"Local fallback":"Symbolic illustration"):"")+" — "+p.scenes[x.i].line,thumbnail:sceneImagePath(x.prefix)};}));
    var c=sheet("Scene-wise review",items);if(c===0)return;if(c<0)pauseReference("Scene review cancelled");
    var slot=slots[c-1], i=slot.i, prefix=slot.prefix;
    var a=sheet("Scene "+(i+1),["View image","Play individual narration","Regenerate selected image (AI)","Replace from gallery","Edit visual prompt / search query","Edit narration line","Adjust generated image framing / original","Back"]);
    if(a===0)viewMedia(sceneImagePath(prefix),"Return to scene review");
    if(a===1){var audio=sceneAudioPath(sceneBase(i));if(audio)viewMedia(audio,"Return to scene review");else toast("Audio not yet available");}
    if(a===2){clearImage(prefix);makeImage(p,slot,tag,2);save(prefix+".image.sig",slotSignature(p,slot));}
    if(a===3){
      var dest=job+"/gallery_"+Date.now()+".img", picked=pickGallery("image",dest);
      if(picked){var img=images.read(picked);if(img){var temp=prefix+".replacement.png";images.save(img,temp,"png",100);img.recycle();if(new java.io.File(temp).length()>1000){clearImage(prefix);android.system.Os.rename(temp,prefix+".png");save(prefix+".image.sig",slotSignature(p,slot));}else{files.remove(temp);toast("Selected image too small");}}else toast("Invalid image");files.remove(dest);}
    }
    if(a===6)editGeneratedFrame(prefix);
    if(a===4||a===5){if(editScene(p,i,a===5)){save(job+"/plan.json",JSON.stringify(p,null,2));if(a===5)pauseReference("Narration changed; resume to rebuild timings and affected assets");else{makeImage(p,slot,tag,1);save(prefix+".image.sig",slotSignature(p,slot));}}}
  }
}
function voiceIdentity(c){var a=[c.engine,c.voice_speed,c.sarvam_model,c.sarvam_speaker,c.sarvam_pace,c.elevenlabs_voice,c.elevenlabs_model,c.edge_voice,c.edge_rate];if(c.narration_language)a.push(c.narration_language);return a;}
function clearVoice(prefix){[".mp3",".wav",".tts.status",".words.json",".voice.sig",".tts.txt",".tts.err"].forEach(function(x){files.remove(prefix+x);});}
function clearImage(prefix){[".png",".jpg",".jpeg",".webp",".img",".sig",".image.sig",".credit.txt",".fallback",".card",".q.txt",".generated.json",".frame.cfg.json",".frame.result.json"].forEach(function(x){files.remove(prefix+x);});}
function invalidateReferenceImages(){(files.listDir(job)||[]).forEach(function(n){if(/^s\d+r\./.test(n))files.remove(job+"/"+n);});files.remove(job+"/timeline.json");}
function slotSignature(p,slot){var ref=slot.panel?loadRefMeta():null;return JSON.stringify([p.scenes[slot.i],p.category,active.key,loadImgCfg().mode,slot.panel,ref?ref.source_hash:null,ref?ref.crop:null]);}
function editScene(p,i,line){
  var s=p.scenes[i],base=sceneBase(i),changed=false;
  if(line){var value=dialogs.rawInput("Hindi narration",s.line);if(value!==null&&/[\u0900-\u097f]/.test(value)&&value.length<=300&&value!==s.line){s.line=value.trim();clearVoice(base);changed=true;}}
  else{var prompt=dialogs.rawInput("Visual prompt",s.visual);if(prompt!==null&&prompt.trim().length>=12&&prompt!==s.visual){s.visual=prompt.trim();changed=true;}var q=dialogs.rawInput("Web search query",s.search_query||"");if(q!==null&&q!==s.search_query){s.search_query=q.trim();changed=true;}}
  if(changed){clearImage(base);clearImage(base+"r");files.remove(job+"/timeline.json");files.remove(job+"/script_approved.json");files.remove(job+"/render.status");}
  return changed;
}
function reviewScript(p,sourcePath){
  if(!studioJobCfg().script_approval){phase("Validated script — auto continue");return;}
  function sig(){return JSON.stringify(p.scenes.map(function(s){return [s.line,s.visual,s.search_query];}));}
  if(readJson(job+"/script_approved.json",{}).signature===sig())return;
  while(true){
    checkpoint();
    var c=sheet("Review script",["Approve script","Read source"].concat(p.scenes.map(function(s,i){return "Scene "+(i+1)+" · "+s.line;})));
    if(c===0){save(job+"/script_approved.json",JSON.stringify({signature:sig()}));return;}
    if(c<0)pauseReference("Script not approved");
    if(c===1){dialogs.alert("Source",files.read(sourcePath).slice(0,3000));continue;}
    var a=sheet("Edit scene "+(c-1),["Edit narration","Edit visual / search prompt"]);
    if(a>=0&&editScene(p,c-2,a===0))save(job+"/plan.json",JSON.stringify(p,null,2));
  }
}
function cleanup() {
  if (speech) { speech.stop(); speech.shutdown(); speech = null; }
  device.cancelKeepingAwake();
}
function runJob(resume, topic) {
  if (busy) return; busy = true; pauseRequested=false;
  threads.start(function() {
    try {
      ui.run(function() { bar.setTouchable(true); bar.pill.setAlpha(0.82); });
      device.keepScreenOn(3600000); sleep(450); pipeline(resume, topic);
    } catch (e) {
      var safe=sanitizeLog(e);setBadge("PAUSED");log(safe); if(job)files.append(job+"/progress.log",safe+"\n");
      dialogs.alert("InfoReel paused",safe+"\n"+job);
      if(job&&files.isDir(job)&&!files.exists(job+"/final.mp4")&&(!files.exists(job+"/render.status")||files.read(job+"/render.status")!=="RUNNING")){
        var stopChoice=sheet("Job safely stopped",["Keep pending / resume later","Cancel job (keep files)"]);
        if(stopChoice===1&&dialogs.confirm("Cancel this job?","Files are preserved; job is removed from pending queue.")){
          save(job+"/discarded","1");storages.create("newsreel-v1").remove("pending");
        }
      }
    } finally {
      cleanup(); ui.run(function() { bar.pill.setAlpha(0.96); bar.setTouchable(true); }); busy = false; pauseRequested=false;
    }
  });
}

function drawEditorialSymbol(canvas,G,W,H,kind){
  var scale=Math.min(W,H)*.20,x=W*.5,y=H*.15;
  var paint=new G.Paint(3);paint.setColor(G.Color.parseColor("#55FFD726"));paint.setStrokeWidth(Math.max(3,scale*.065));paint.setStrokeCap(G.Paint.Cap.ROUND);paint.setStyle(G.Paint.Style.STROKE);
  canvas.save();canvas.translate(x,y);
  if(kind==="cricket"){
    canvas.drawRoundRect(-scale*.48,-scale*.23,scale*.18,scale*.10,scale*.07,scale*.07,paint);
    canvas.drawLine(scale*.18,-scale*.065,scale*.48,-scale*.065,paint);
    canvas.drawCircle(scale*.29,scale*.27,scale*.12,paint);
  }else if(kind==="entertainment"){
    canvas.drawRoundRect(-scale*.48,-scale*.28,scale*.48,scale*.28,scale*.06,scale*.06,paint);
    var path=new G.Path();path.moveTo(-scale*.13,-scale*.17);path.lineTo(scale*.19,0);path.lineTo(-scale*.13,scale*.17);path.close();canvas.drawPath(path,paint);
  }else if(kind==="finance"){
    canvas.drawLine(-scale*.45,scale*.35,scale*.45,scale*.35,paint);
    [-.30,0,.30].forEach(function(v,i){canvas.drawLine(scale*v,scale*.25,scale*v,scale*(.05-i*.18),paint);});
  }else if(kind==="technology"){
    canvas.drawRoundRect(-scale*.33,-scale*.47,scale*.33,scale*.47,scale*.08,scale*.08,paint);canvas.drawLine(-scale*.12,scale*.34,scale*.12,scale*.34,paint);
  }else{
    canvas.drawRoundRect(-scale*.40,-scale*.33,scale*.40,scale*.33,scale*.06,scale*.06,paint);
    for(var n=0;n<3;n++)canvas.drawLine(-scale*.26,scale*(-.16+n*.16),scale*.26,scale*(-.16+n*.16),paint);
  }
  canvas.restore();
}
