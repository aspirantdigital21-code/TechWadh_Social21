function fetchWebImage(scene, index, prefix) {
  var q = String(scene.search_query || scene.caption_en || scene.visual || "").trim();
  if (!q) return false;
  var qFile = prefix + ".q.txt";
  var outJpg = prefix + ".jpg";
  var usedFile = job + "/used_urls.json";
  var statusFile = prefix + ".img.status";
  if (files.exists(statusFile)) files.remove(statusFile);
  // Layout-aware preferred orientation for web/hybrid: match panel aspect instead of always portrait.
  var orient = "portrait";
  if (PANEL && PANEL.width && PANEL.height) {
    var ar = PANEL.width / PANEL.height;
    if (ar > 1.2) orient = "landscape";
    else if (ar > 0.85) orient = "square";
    else orient = "portrait";
  }
  save(qFile, q.replace(/\n/g, " ") + "\n" + String(scene.subject || "").replace(/\n/g, " ").trim() + "\n" + String(scene.subject_type || "") + "\n" + String(scene.app || "").replace(/\n/g, " ") + "\n" + orient + "\n" + (PANEL ? (PANEL.width + "x" + PANEL.height) : "1080x1920"));
  files.remove(prefix + ".credit.txt");
  phase("Scene " + (index + 1) + ": fetching real web image (" + orient + ")...");
  invoke("python", [C.home + "/.newsreel/imgsearch.py", qFile, outJpg, usedFile, statusFile]);
  try {
    var st = waitFor(function() {
      return files.exists(statusFile) ? files.read(statusFile).trim() : false;
    }, 75000, "Web image search timed out", 600);
    if (st.indexOf("OK:web:") === 0 && files.exists(outJpg)) {
      phase("Scene " + (index + 1) + " real web image cleaned & saved!");
      return true;
    }
    log(sanitizeLog("Web image failed (" + st + "), falling back to AI"));
  } catch (e) {
    log(sanitizeLog(String(e) + " — falling back to AI"));
  }
  return false;
}

function chooseProvider(existingJob) {
  var pFile = existingJob ? existingJob + "/provider.txt" : "";
  if (pFile && files.exists(pFile)) {
    var saved = String(files.read(pFile)).trim();
    if (PROVIDERS[saved]) return PROVIDERS[saved];
  }
  var choice = sheet("Choose AI Engine", ["ChatGPT", "Google Gemini"]);
  if (choice < 0) fail("Cancelled by user.");
  return choice === 1 ? PROVIDERS.gemini : PROVIDERS.chatgpt;
}
function listImages() {
  var out = [];
  function walk(dir, depth) {
    if (!files.isDir(dir)) return;
    var items = files.listDir(dir);
    for (var j = 0; j < items.length; j++) {
      var name = items[j], full = dir + "/" + name;
      if (/\.(png|jpe?g|webp)$/i.test(name)) out.push(full);
      else if (depth < 2 && name.charAt(0) !== "." && files.isDir(full)) walk(full, depth + 1);
    }
  }
  ["/sdcard/Download", "/sdcard/Downloads", "/sdcard/Pictures", "/sdcard/DCIM", "/sdcard/Movies/Gemini"].forEach(function(d) { walk(d, 0); });
  return out;
}
function snapshotRecentDownloads() {
  var snap = {};
  listImages().forEach(function(p) { var f=new java.io.File(p);snap[p]=String(f.lastModified())+":"+String(f.length()); });
  return snap;
}
function findNewDownloadedImage(beforeSnap, minTimeMs) {
  var newestPath = null, newestTime = 0;
  listImages().forEach(function(full) {
    var f = new java.io.File(full), m = Number(f.lastModified());
    if (beforeSnap[full]===String(f.lastModified())+":"+String(f.length())) return;
    if (f.length() > 15000 && m >= newestTime && m >= (minTimeMs || 0)) { newestTime = m; newestPath = full; }
  });
  if (!newestPath) return null;
  var size = new java.io.File(newestPath).length();
  sleep(700);
  return new java.io.File(newestPath).length() === size ? newestPath : null;
}
function tryDirectDownloadFromViewer(prefix) {
  return fastDirectDownload(prefix,findImageNode(nodes()));
}

// Generated images have an explicit provenance record and a preserved original.
// Reframe only the Gemini-generated copy. Existing web/gallery logos are untouched.
function generatedMeta(prefix){return readJson(prefix+".generated.json",null);}
function generatedOriginal(prefix,meta){
  return job+"/originals/"+files.getName(prefix)+"."+meta.extension;
}
function reframeGenerated(prefix,meta,bottom,right){
  var src=generatedOriginal(prefix,meta);
  if(!files.isFile(src))fail("Original generated image is missing");
  var dest=prefix+".png",cfgPath=prefix+".frame.cfg.json",resultPath=prefix+".frame.result.json";
  save(cfgPath,JSON.stringify({input:src,output:dest,bottom_percent:bottom,right_percent:right}));
  var result=runHelper("image_frame.py",[cfgPath,resultPath],resultPath,75000);
  if(!result||result.status!=="OK"||!files.isFile(dest))fail("Reframe failed: "+String(result&&result.error||"unknown"));
  [".jpg",".jpeg",".webp",".img"].forEach(function(ext){files.remove(prefix+ext);});
  meta.bottom_percent=bottom;meta.right_percent=right;meta.framed=true;
  save(prefix+".generated.json",JSON.stringify(meta));
  return true;
}
function finalizeGeneratedImage(path,prefix,provider,symbolic){
  var ext=String(path).match(/\.(png|jpe?g|webp)$/i);
  if(!ext)fail("Unsupported downloaded image");
  // Verify that the downloaded file really decodes before keeping it.
  var photo=images.read(path);
  if(!photo)fail("Downloaded image is unreadable");
  try{if(photo.getWidth()<64||photo.getHeight()<64)fail("Downloaded image too small");}
  finally{photo.recycle();}
  var meta={provider:provider,extension:ext[1].toLowerCase(),symbolic:!!symbolic,bottom_percent:0,right_percent:0,framed:false};
  files.ensureDir(job+"/originals/");
  var original=generatedOriginal(prefix,meta);
  var origTemp=original+".part";files.remove(origTemp);files.copy(path,origTemp);if(!files.isFile(origTemp))fail("Cannot preserve original generated image");android.system.Os.rename(origTemp,original);
  save(prefix+".generated.json",JSON.stringify(meta));
  // Gemini usually places a visible corner mark near the bottom-right.
  // Frame a conservative bottom margin; never silently alter original source.
  if(provider==="gemini"){
    try{reframeGenerated(prefix,meta,8,0);}
    catch(e){checkpoint();phase("Gemini margin not applied; original retained — adjust during scene review");}
  }
  if(symbolic)save(prefix+".fallback","symbolic");
}
function editGeneratedFrame(prefix){
  var meta=generatedMeta(prefix);
  if(!meta){
    var existing=sceneImagePath(prefix);
    if(!existing||files.exists(prefix+".credit.txt")||files.exists(prefix+".card")){toast("This is not a recorded generated image");return;}
    if(!dialogs.confirm("Older scene image","Only continue if this image was generated by Gemini for your reel. Preserve the original, then adjust its edge framing?"))return;
    var ext=existing.match(/\.(png|jpe?g|webp)$/i);if(!ext){toast("Unsupported image format");return;}
    meta={provider:"gemini",extension:ext[1].toLowerCase(),symbolic:files.exists(prefix+".fallback"),bottom_percent:0,right_percent:0,framed:false};
    files.ensureDir(job+"/originals/");
    var original=generatedOriginal(prefix,meta);files.copy(existing,original);
    if(!files.isFile(original)){toast("Cannot preserve original");return;}
    save(prefix+".generated.json",JSON.stringify(meta));
  }
  while(true){
    var c=sheet("Generated image framing",["Adjust bottom/right margin · "+meta.bottom_percent+"% / "+meta.right_percent+"%","View original image","View current scene image","Restore original framing","Back"]);
    if(c<0||c===4)return;
    if(c===1)viewMedia(generatedOriginal(prefix,meta),"Return to framing");
    if(c===2)viewMedia(sceneImagePath(prefix),"Return to framing");
    if(c===0){
      var values=sliderSheet("Crop visible edge margin",[{label:"Bottom (%)",min:0,max:20,step:1,value:meta.bottom_percent},{label:"Right (%)",min:0,max:15,step:1,value:meta.right_percent}]);
      if(values)try{reframeGenerated(prefix,meta,values[0],values[1]);toast("Framing updated");}catch(e){checkpoint();dialogs.alert("Reframe failed",sanitizeLog(e));}
    }
    if(c===3){
      var original=generatedOriginal(prefix,meta);
      if(files.isFile(original)){
        var target=prefix+"."+meta.extension;
        var temp=target+".restore";
        files.copy(original,temp);if(!files.isFile(temp)){toast("Cannot restore original");continue;}
        android.system.Os.rename(temp,target);
        [".png",".jpg",".jpeg",".webp",".img"].forEach(function(ext){if(prefix+ext!==target)files.remove(prefix+ext);});
        meta.bottom_percent=0;meta.right_percent=0;meta.framed=false;save(prefix+".generated.json",JSON.stringify(meta));
      }
    }
  }
}
