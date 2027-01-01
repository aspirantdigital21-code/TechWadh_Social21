function editPendingScriptLine() {
  var prefs = storages.create("newsreel-v1"), pending = prefs.get("pending", "");
  if(isVideoJob(pending)){toast("Resume Video Commentary to use its dedicated source-only editor");return;}
  if (!pending || !files.exists(pending + "/plan.json")) { toast("No pending plan.json found."); return; }
  if((files.exists(pending+"/render.status")&&files.read(pending+"/render.status")==="RUNNING")||(files.exists(pending+"/motion_preview.status")&&files.read(pending+"/motion_preview.status")==="RUNNING")){toast("Render in progress; resume first");return;}
  var plan = JSON.parse(files.read(pending + "/plan.json"));
  var idx=sheet("Edit scene",plan.scenes.map(function(s,i){return "Scene "+(i+1)+" · "+s.line;}));
  if(idx<0)return;
  var c=sheet("Edit scene",["Narration line","Visual prompt / search query"]);
  if(c<0)return;
  var prev=job;job=pending;
  try{if(editScene(plan,idx,c===0)){save(pending+"/plan.json",JSON.stringify(plan,null,2));toast("Updated — Resume to rebuild affected assets");}}finally{job=prev;}
}
function cleanOldTempFiles() {
  var dirs = files.listDir(C.root), removed = 0;
  var prefs = storages.create("newsreel-v1"), pending = prefs.get("pending", "");
  for (var i = 0; i < dirs.length; i++) {
    var d = C.root + "/" + dirs[i];
    if (!files.isDir(d) || dirs[i] === "assets") continue;
    if (pending && d === pending) continue;
    if (!files.exists(d + "/final.mp4")) continue;
    var items = files.listDir(d);
    for (var j = 0; j < items.length; j++) {
      var name = items[j];
      if ((/\.(png|jpe?g|webp|img|wav|mp3|sig|tmp|part|status|fallback)$/i.test(name) && name !== "cover.jpg") ||
          /(\.tts\.txt|\.q\.txt|\.words\.json|_clean\.tmp\.png)$/i.test(name) ||
          /^ref_(raw\.mp4|processed\.mp4|preview\.mp4|preview_layout\.png|detect\.json|download\.json|cfg\.json|meta\.json|dl_meta\.json|sample\.ass)$/i.test(name) ||
          name === "encoding.mp4" || name === "ref_preview.mp4" || name === "timeline.json") {
        files.remove(d + "/" + name); removed++;
      }
    }
  }
  toast("Cleaned " + removed + " temp files.");
}

function regenerateImagesMenu() {
  var prefs = storages.create("newsreel-v1"), pending = prefs.get("pending", "");
  if(isVideoJob(pending)){toast("Resume Video Commentary to use its dedicated source-only editor");return;}
  if(isMotionJob(pending)){toast("Motion graphics have no generated scene images. Resume for motion preview editing.");return;}
  if (!pending || !files.exists(pending + "/plan.json")) { toast("No pending plan."); return; }
  if(files.exists(pending+"/render.status")&&files.read(pending+"/render.status")==="RUNNING"){toast("Render in progress; resume first");return;}
  var plan = JSON.parse(files.read(pending + "/plan.json"));
  var slots=[];
  plan.scenes.forEach(function(s,i){var base=pending+"/s"+("0"+(i+1)).slice(-2);[base,base+"r"].forEach(function(p){if(sceneImagePath(p))slots.push({prefix:p,text:"Scene "+(i+1)+(p===base?" normal":" reference panel"),thumbnail:sceneImagePath(p)});});});
  var c=sheet("Regenerate selected asset",slots);
  if(c>=0){clearImage(slots[c].prefix);toast("Selected image cleared; Resume to regenerate");}
}

function pendingJobs(){
  return (files.listDir(C.root)||[]).filter(function(n){var d=C.root+"/"+n;return files.isDir(d)&&!files.exists(d+"/final.mp4")&&!files.exists(d+"/discarded")&&(files.exists(d+"/input.json")||files.exists(d+"/job_settings.json")||files.exists(d+"/article.txt")||files.exists(d+"/plan.json"));}).map(function(n){return C.root+"/"+n;}).sort().reverse();
}
function selectPending(){
  var all=pendingJobs();if(!all.length){toast("No pending jobs");return null;}
  var pick=sheet("Pending jobs",all.map(function(d){var p=readJson(d+"/plan.json",{}),cfg=readJson(d+"/job_settings.json",{});return (p.title_en||files.getName(d))+" · "+(cfg.length?cfg.length.sec+"s · ":"")+(files.exists(d+"/stage.txt")?files.read(d+"/stage.txt").slice(0,90):"saved");}));
  if(pick<0)return null;storages.create("newsreel-v1").put("pending",all[pick]);return all[pick];
}
function managePending(){
  var selected=selectPending();if(!selected)return;
  if(isVideoJob(selected)){manageVideoPending(selected);return;}
  if(typeof isSketchStudioJob==="function"&&isSketchStudioJob(selected)){if((files.exists(selected+"/render.status")&&files.read(selected+"/render.status")==="RUNNING")||(files.exists(selected+"/motion_preview.status")&&files.read(selected+"/motion_preview.status")==="RUNNING")){runJob(true);return;}var msk=sheet("Pending Minimal Sketch Studio",["Resume / review sketch preview","Edit narration","Studio approvals / intro"]);if(msk===0)runJob(true);if(msk===1)editPendingScriptLine();if(msk===2)studioSettingsMenu(selected);return;}
  if(typeof isDocStudioJob==="function"&&isDocStudioJob(selected)){if((files.exists(selected+"/render.status")&&files.read(selected+"/render.status")==="RUNNING")||(files.exists(selected+"/motion_preview.status")&&files.read(selected+"/motion_preview.status")==="RUNNING")){runJob(true);return;}var md=sheet("Pending Documentary Board",["Resume / review documentary preview","Edit narration","Studio approvals / intro"]);if(md===0)runJob(true);if(md===1)editPendingScriptLine();if(md===2)studioSettingsMenu(selected);return;}
  if(typeof isUiStudioJob==="function"&&isUiStudioJob(selected)){if((files.exists(selected+"/render.status")&&files.read(selected+"/render.status")==="RUNNING")||(files.exists(selected+"/motion_preview.status")&&files.read(selected+"/motion_preview.status")==="RUNNING")){runJob(true);return;}var mu=sheet("Pending Viral UI Studio",["Resume / review UI preview","Edit narration","Studio approvals / intro"]);if(mu===0)runJob(true);if(mu===1)editPendingScriptLine();if(mu===2)studioSettingsMenu(selected);return;}
  if(typeof isCreativeJob==="function"&&isCreativeJob(selected)){if((files.exists(selected+"/render.status")&&files.read(selected+"/render.status")==="RUNNING")||(files.exists(selected+"/motion_preview.status")&&files.read(selected+"/motion_preview.status")==="RUNNING")){runJob(true);return;}var adaptive6=typeof isAdaptiveJob==="function"&&isAdaptiveJob(selected);var m6=sheet(adaptive6?"Pending Adaptive Visual Studio":"Pending Dynamic Creative",["Resume / review creative shots","Edit narration","Studio approvals / intro","Switch app / Gemini API route"].concat(adaptive6?["Switch ChatGPT / Gemini app"]:[]));if(m6===0)runJob(true);if(m6===1)editPendingScriptLine();if(m6===2)studioSettingsMenu(selected);if(m6===3){var route=sheet("Creative AI route",["AI app","Gemini API"]),cfg6=readJson(selected+"/job_settings.json",{});if(route===0||(route===1&&readJson(C.root+"/assets/video_ai.json",{}).api_key)){cfg6.creative_method=route===0?"app":"api";save(selected+"/job_settings.json",JSON.stringify(cfg6));}else if(route===1)dialogs.alert("API key required","Configure Gemini API settings first.");}if(m6===4&&adaptive6){var ap=sheet("App provider",["ChatGPT","Google Gemini"]);if(ap>=0){var ak=ap===0?"chatgpt":"gemini",acfg=readJson(selected+"/job_settings.json",{});acfg.provider=ak;acfg.creative_method="app";save(selected+"/job_settings.json",JSON.stringify(acfg,null,2));save(selected+"/provider.txt",ak);}}return;}
  if(isMotionJob(selected)){if((files.exists(selected+"/render.status")&&files.read(selected+"/render.status")==="RUNNING")||(files.exists(selected+"/motion_preview.status")&&files.read(selected+"/motion_preview.status")==="RUNNING")){runJob(true);return;}var m=sheet("Pending Motion Graphics",["Resume / review motion preview","Edit narration","Studio approvals / intro"]);if(m===0)runJob(true);if(m===1)editPendingScriptLine();if(m===2)studioSettingsMenu(selected);return;}
  if(files.exists(selected+"/render.status")&&files.read(selected+"/render.status")==="RUNNING"){if(dialogs.confirm("Render in progress","Resume/wait for export?"))runJob(true);return;}
  var c=sheet("Pending job · "+files.getName(selected),["Resume","Review saved settings","Edit script / visual","Regenerate selected image","Change reference mode / reselect","Discard (keep files)","Studio approvals / intro for this job"]);
  if(c===0)runJob(true);
  if(c===1){
    var cfg=readJson(selected+"/job_settings.json",{}),v=readJson(selected+"/voice.snapshot.json",{}),im=readJson(selected+"/image.snapshot.json",{});
    dialogs.alert("Saved job settings",JSON.stringify({duration:cfg.length,provider:cfg.provider,image_mode:im.mode,voice:v.engine,voice_speed:v.voice_speed,reference_mode:cfg.reference_mode},null,2));
  }
  if(c===2)editPendingScriptLine();
  if(c===3)regenerateImagesMenu();
  if(c===4){
    var cfg=readJson(selected+"/job_settings.json",null);
    if(!cfg){toast("Resume legacy job once to migrate settings");return;}
    var mode=sheet("Reference mode for this job",["Auto","Manual","Off"]);
    if(mode>=0&&dialogs.confirm("Reconfigure reference?","Current selection/approval will be cleared; normal images and narration are retained.")){
      cfg.reference_mode=["auto","manual","off"][mode];save(selected+"/job_settings.json",JSON.stringify(cfg,null,2));
      files.remove(selected+"/reference.json");files.remove(selected+"/ref_draft.json");files.remove(selected+"/ref_processed.mp4");
      var prev=job;job=selected;try{invalidateReferenceImages();}finally{job=prev;}
      toast("Saved. Resume to select / approve reference.");
    }
  }
  if(c===6)studioSettingsMenu(selected);
  if(c===5&&dialogs.confirm("Discard?","Job is hidden from pending list; files are retained.")){save(selected+"/discarded","1");storages.create("newsreel-v1").remove("pending");}
}
function shareReel(path){
  try{
    var I=android.content.Intent, intent=new I(I.ACTION_SEND), uri=app.getUriForFile(path);
    intent.setType("video/mp4");intent.putExtra(I.EXTRA_STREAM,uri);intent.addFlags(I.FLAG_GRANT_READ_URI_PERMISSION);
    var chooser=I.createChooser(intent,"Share reel");chooser.addFlags(I.FLAG_ACTIVITY_NEW_TASK);context.startActivity(chooser);
  }catch(e){dialogs.alert("Sharing unavailable","Open "+path+" in Gallery / Files and share from there.");}
}
function openReelFolder(dir){
  try{
    var relative=dir.replace(/^\/sdcard\//,""), uri=android.provider.DocumentsContract.buildDocumentUri("com.android.externalstorage.documents","primary:"+relative);
    var intent=new android.content.Intent(android.content.Intent.ACTION_VIEW);
    intent.setDataAndType(uri,"vnd.android.document/directory");intent.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK|android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION);context.startActivity(intent);
  }catch(e){setClip(dir);dialogs.alert("Folder path copied",dir+"\nOpen in your file manager.");}
}
function completedActions(dir){
  while(true){
    var c=sheet("Completed · "+files.getName(dir),["Play final MP4","Share MP4","View cover","Copy caption (with credits)","Open folder"]);
    if(c<0)return;
    if(c===0)viewMedia(dir+"/final.mp4","Return to completed reel");
    if(c===1)shareReel(dir+"/final.mp4");
    if(c===2){if(files.isFile(dir+"/cover.jpg"))viewMedia(dir+"/cover.jpg","Return to completed reel");else toast("Cover not generated; check cover_error.log");}
    if(c===3){if(files.isFile(dir+"/caption.txt")){setClip(files.read(dir+"/caption.txt"));toast("Caption copied");}else toast("Caption missing");}
    if(c===4)openReelFolder(dir);
  }
}
function completedMenu(){
  var all=(files.listDir(C.root)||[]).filter(function(n){return files.isFile(C.root+"/"+n+"/final.mp4");});
  all.sort(function(a,b){return Number(new java.io.File(C.root+"/"+b+"/final.mp4").lastModified())-Number(new java.io.File(C.root+"/"+a+"/final.mp4").lastModified());});
  if(!all.length){toast("No completed reels");return;}
  var c=sheet("Completed reels",all.map(function(n){return {text:n,thumbnail:C.root+"/"+n+"/cover.jpg"};}));if(c>=0)completedActions(C.root+"/"+all[c]);
}
function diagnosticsMenu(){
  started=Date.now();
  var rows=["AutoJs6 accessibility: "+(auto.service?"OK":"MISSING"),"Overlay: "+(floaty.checkPermission()?"OK":"MISSING")];
  try{var data=runHelper("studio.py",["--health",C.root,C.root+"/health.json"],C.root+"/health.json",45000);Object.keys(data).forEach(function(k){rows.push(k+": "+data[k]);});}
  catch(e){rows.push("Termux command round trip FAILED: "+sanitizeLog(e));}
  var c=sheet("Diagnostics",[{text:rows.join("\n")},"View sanitized pending log","Copy diagnostics"]);
  if(c===1){var path=selectPending();if(path){var logs=[];(files.listDir(path)||[]).filter(function(n){return n==="progress.log"||n==="render.status"||/\.tts\.err$|error\.log$/.test(n);}).forEach(function(n){logs.push(n+"\n"+sanitizeLog(files.read(path+"/"+n),path).slice(-4000));});dialogs.alert("Sanitized logs",logs.join("\n\n").slice(-12000)||"No log");}}
  if(c===2){setClip(rows.join("\n"));toast("Copied");}
}
function backupMenu(){
  var c=sheet("Backup and cleanup",["Backup settings and pending jobs (private ZIP)","Clean temporary assets of completed reels"]);
  if(c===1)cleanOldTempFiles();
  if(c===0&&dialogs.confirm("Backup contains private files","Includes API settings and pending job media. Store securely; do not share the ZIP.")){
    started=Date.now();
    try{var info=runHelper("studio.py",["--backup",C.root,C.root+"/backup_result.json"],C.root+"/backup_result.json",1200000);dialogs.alert("Backup",info.status==="OK"?info.path:String(info.error));}
    catch(e){dialogs.alert("Backup failed",sanitizeLog(e));}
  }
}
