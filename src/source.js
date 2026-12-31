function ocrCurrentScreen(topRatio, bottomRatio) {
  ensureProjection();
  var shot = safeCaptureScreen();
  var top = Math.floor(shot.height * topRatio);
  var bottom = Math.floor(shot.height * bottomRatio);
  var crop = images.clip(shot, 0, top, shot.width, Math.max(100, bottom - top));
  var base = job + "/ocr";
  if (files.exists(base + ".txt")) files.remove(base + ".txt");
  images.save(crop, base + ".png");
  crop.recycle();
  invoke("tesseract", [base + ".png", base, "-l", "hin+eng", "--tessdata-dir", C.home + "/.newsreel/tessdata", "--psm", "6"]);
  return waitFor(function() {
    return files.exists(base + ".txt") ? files.read(base + ".txt").trim() : false;
  }, 45000, "OCR timed out", 600);
}
function source() {
  var pkg = currentPackage(), ins = /inshorts|newsinshorts/i.test(pkg), seen = {}, chunks = [];
  if (pkg === "com.openai.chatgpt" || pkg === "com.google.android.apps.bard" ||
      pkg === context.getPackageName() || /launcher|systemui/i.test(pkg))
    fail("पहले koi bhi article, post ya image खोलें, फिर Reel दबाएँ।");
  var isMediaOrSocial = /instagram|gallery|photos|miui\.gallery|facebook|katana|twitter|android\.x|whatsapp|telegram|reddit/i.test(pkg);
  function collect() {
    var all = collection(packageName(pkg).visibleToUser(true));
    all.forEach(function(n) {
      var s = String(n.text() || n.desc() || "").trim(), y = n.bounds().centerY() / device.height;
      if (s.length >= 18 && !seen[s] && !UI_JUNK_RX.test(s) && (!ins || (y >= C.articleTop && y < C.articleBottom))) {
        seen[s] = true;
        chunks.push(s);
      }
    });
  }
  collect();
  if (!ins && /chrome|firefox|browser|edge|brave/i.test(pkg)) {
    for (var i = 0; i < 7; i++) {
      var before = chunks.length;
      swipe(device.width * 0.44, device.height * 0.77, device.width * 0.44, device.height * 0.34, 450);
      sleep(550);
      if (currentPackage() !== pkg) break;
      collect();
      if (chunks.length === before) break;
    }
  }
  save(job + "/source-label.txt", ins ? "Inshorts" : "");
  var body = chunks.join("\n").slice(0, 8000);
  // InShorts: capture publisher / share / original links visible on screen for reference discovery
  if (ins) {
    try {
      var pubLinks = [];
      var nodes = collection(packageName(pkg).visibleToUser(true));
      nodes.forEach(function(n) {
        var t = String(n.text() || n.desc() || "").trim();
        if (/^https?:\/\//i.test(t) && !/inshorts\.com\/(?:app)?$/i.test(t)) {
          pubLinks.push(t);
        }
        try {
          var href = n.attr ? String(n.attr("href") || "") : "";
          if (/^https?:\/\//i.test(href)) pubLinks.push(href);
        } catch (e2) {}
      });
      if (pubLinks.length) {
        var uniq = [];
        var seenL = {};
        pubLinks.forEach(function(u) { if (!seenL[u]) { seenL[u] = 1; uniq.push(u); } });
        save(job + "/publisher_links.json", JSON.stringify({ links: uniq.slice(0, 8) }, null, 2));
        // Prefer non-inshorts publisher as page to fetch for video candidates
        var best = null;
        for (var pi = 0; pi < uniq.length; pi++) {
          if (!/inshorts/i.test(uniq[pi])) { best = uniq[pi]; break; }
        }
        if (best) {
          try {
            phase("Fetching publisher page for reference...");
            var pubText = linkText(best);
            if (pubText && pubText.length > 80) {
              // Keep original Inshorts body; append publisher text for richer context
              body = body + "\n\n[Publisher]\n" + pubText.slice(0, 8000);
            }
          } catch (fe) {
            log("Publisher fetch soft-fail: " + fe);
            // Do not fail the whole job — offer manual fallback later in reference flow
            save(job + "/publisher_fetch_error.txt", String(fe));
          }
        }
      }
    } catch (e) { log("Inshorts publisher scan: " + e); }
  }

  // Auto-OCR: runs on Inshorts if short, on gallery/media posts if text is scarce, or any screen with < 120 chars
  var isGallery = /gallery|photos|miui\.gallery/i.test(pkg);
  if ((ins && body.length < 100) || isGallery || (isMediaOrSocial && body.trim().length < 220) || body.trim().length < 110) {
    try {
      phase("Reading text from post/image (OCR)...");
      var ocrText = ins ? ocrCurrentScreen(C.articleTop, C.articleBottom) : ocrCurrentScreen(0.06, 0.90);
      if (ocrText && ocrText.length > 25) {
        if (!body || body.length < 60) body = ocrText;
        else if (body.toLowerCase().indexOf(ocrText.slice(0, 40).toLowerCase()) < 0) body = ocrText + "\n\n" + body;
      }
    } catch (e) { log("OCR fallback error: " + String(e)); }
  }
  body = body.trim().slice(0, 16000);
  if (body.length < 45) fail("Post/Image text insufficient. Open a clearer post or article.");
  return body;
}

function linkText(url) {
  // Canonical metadata contract: article.txt + article.meta.json
  var out = job + "/article_fetch.txt", st = job + "/article.status";
  files.remove(st);
  if (files.exists(job + "/article.meta.json")) files.remove(job + "/article.meta.json");
  files.remove(out); files.remove(out.replace(/\.txt$/, ".meta.json"));
  invoke("python", [C.home + "/.newsreel/fetch.py", url, out, st]);
  var s = waitFor(function() { return files.exists(st) ? files.read(st) : false; }, 45000, "Link fetch timed out", 700);
  if (s !== "OK") fail(s);
  // Also persist original requested URL if meta missing page_url
  try {
    var metaF = job + "/article.meta.json";
    var fetchedMeta=out.replace(/\.txt$/, ".meta.json");
    if(files.exists(fetchedMeta))save(metaF,files.read(fetchedMeta));
    if (files.exists(metaF)) {
      var m = JSON.parse(files.read(metaF));
      if (!m.original_url) m.original_url = url;
      save(metaF, JSON.stringify(m, null, 2));
    } else {
      save(metaF, JSON.stringify({ original_url: url, page_url: url, videos: [] }, null, 2));
    }
  } catch (e) { log("meta persist: " + e); }
  return files.read(out);
}
function savePhotoImage(img) {
  if(!img)fail("Selected photo could not be decoded");
  var dest=job+"/photo.png",tmp=job+"/photo.part.png";
  try {
    if(img.getWidth()<32||img.getHeight()<32)fail("Photo is too small or damaged");
    images.save(img,tmp,"png",100);
    if(!files.isFile(tmp))fail("Photo could not be saved");
    android.system.Os.rename(tmp,dest);
  }finally{img.recycle();}
  return dest;
}
function capturePhoto() {
  while(true){
    checkpoint();
    var recent=listImages().filter(function(p){return p.indexOf("/NewsReel/")<0;}).sort(function(a,b){return new java.io.File(b).lastModified()-new java.io.File(a).lastModified();}).slice(0,6);
    var rows=["Use photo currently open on screen","Choose photo from Android gallery","Manual file path"].concat(recent.map(function(p){return {text:files.getName(p),thumbnail:p};}));
    var pick=sheet("Photo input — select source",rows);
    if(pick<0)fail("Photo selection cancelled — Resume to choose again.");
    try{
      if(pick===0){
        ensureProjection();sleep(350);
        var shot=safeCaptureScreen(),w=shot.getWidth(),h=shot.getHeight();
        var crop=images.clip(shot,0,Math.floor(h*.06),w,Math.floor(h*.84));
        savePhotoImage(crop);return;
      }
      var path=null,temp=null;
      if(pick===1){temp=job+"/photo_gallery.img";path=pickGallery("image",temp);}
      else if(pick===2)path=dialogs.rawInput("Photo file path","/sdcard/Pictures/");
      else path=recent[pick-3];
      if(!path||!files.isFile(path)){toast("No valid photo selected — try again");continue;}
      try{savePhotoImage(images.read(path));return;}finally{if(temp)files.remove(temp);}
    }catch(e){checkpoint();dialogs.alert("Photo input",sanitizeLog(e)+"\nChoose a different source or cancel to pause.");}
  }
}
function ensurePhotoArticle(){
  checkpoint();
  if(!files.isFile(job+"/photo.png"))capturePhoto();
  if(!files.isFile(job+"/photo.png"))fail("Photo was not saved; Resume to select again.");
  // Both fresh capture and resumed capture must enter the same analysis stage.
  if(!files.isFile(job+"/article.txt"))readPhoto();
  if(!files.isFile(job+"/article.txt"))fail("Photo analysis not approved — Resume.");
}
function attachmentVisible(){
  try{return nodes().some(function(n){return /remove (?:attachment|image|photo)|attached (?:photo|image|file)|photo\.png|हटाएं.*(?:फ़ोटो|इमेज|अटैच)|attachment preview/i.test(label(n));});}catch(e){return false;}
}
function sharePhoto() {
  var shared=false;
  try {
    freshChat();
    var I=android.content.Intent,intent=new I(I.ACTION_SEND),uri=app.getUriForFile(job+"/photo.png");
    intent.setType("image/png");intent.putExtra(I.EXTRA_STREAM,uri);intent.setClipData(android.content.ClipData.newRawUri("InfoReel photo",uri));
    intent.setPackage(active.pkg);intent.addFlags(I.FLAG_GRANT_READ_URI_PERMISSION|I.FLAG_ACTIVITY_NEW_TASK);
    context.startActivity(intent);
    waitFor(function(){return providerAvailable()&&editor();},20000,"Provider photo composer unavailable");
    sleep(1000);shared=true;
    if(attachmentVisible())return true;
  }catch(e){checkpoint();phase("Photo sharing unavailable: "+sanitizeLog(e).slice(0,160));}
  var action=sheet("Photo attachment · "+active.name,[(shared?"Photo is attached — analyze now":"Open provider and attach manually"),"Attach manually (if preview is missing)","Use offline OCR / manual description"]);
  if(action<0)fail("Photo analysis cancelled — Resume.");
  if(action===2)return false;
  if(!shared||action===1){
    try{freshChat();}catch(e){checkpoint();dialogs.alert("Provider unavailable","Use offline OCR or write the photo description.");return false;}
    dialogs.alert("Attach photo",active.name+" chat mein + dabakar photo attach karo: "+job+"/photo.png. Attachment visible hone ke baad OK dabao.");
    waitFor(function(){return providerAvailable()&&editor();},120000,"Provider input unavailable");
    if(!attachmentVisible()&&!dialogs.confirm("Confirm attachment","Kya photo actually composer mein attached hai?"))return false;
  }
  return true;
}
function photoResponse(raw,tag){
  var str=String(raw||"");
  // Scan each object, tolerate JSON rendered inside markdown and split nodes.
  for(var i=0;i<str.length;i++){
    if(str.charAt(i)!=="{")continue;
    var depth=0,quoted=false,escaped=false;
    for(var j=i;j<str.length;j++){
      var c=str.charAt(j);
      if(quoted){if(escaped)escaped=false;else if(c==="\\")escaped=true;else if(c==='"')quoted=false;}
      else if(c==='"')quoted=true;
      else if(c==="{")depth++;
      else if(c==="}"&&--depth===0){
        try{var result=JSON.parse(str.slice(i,j+1));if(result&&String(result.request_id)===String(tag)&&typeof result.photo_type==="string"&&(typeof result.text==="string"||typeof result.seen==="string"))return result;}catch(e){}
        break;
      }
    }
  }
  return null;
}
function analyzePhotoProvider(){
  if(!sharePhoto())return null;
  var tag=files.getName(job)+"-photo-"+Date.now();
  send("Analyze ONLY the actually attached photo, never invent an image. Ignore phone UI, status bar, buttons, menus, usernames and like counts. "+
    "Return JSON with request_id "+JSON.stringify(tag)+", photo_type (quote, news, product, place, meme, private, or missing), text (exact readable words), seen (one sentence describing the photo), look (only medium and palette). "+
    "If no photo is attached, use missing. If it is a private chat, ID, bank screen or personal document use private and do not copy any personal information. Do not identify people from their faces.");
  return waitFor(function(){
    if(!providerPollReady())return false;
    var arr=nodes().map(label);
    for(var i=arr.length-1;i>=0;i--){var r=photoResponse(arr[i],tag);if(r)return r;}
    return photoResponse(arr.join("\n"),tag)||photoResponse(arr.join(" "),tag)||false;
  },120000,"Photo analysis response missing or unreadable",900);
}
function analyzePhotoOffline(){
  var output=job+"/photo_ocr",txt=output+".txt";
  files.remove(txt);
  invoke("tesseract",[job+"/photo.png",output,"-l","hin+eng","--tessdata-dir",C.home+"/.newsreel/tessdata","--psm","6"]);
  waitFor(function(){return files.isFile(txt);},60000,"Offline OCR unavailable",700);
  sleep(500);return cleanPhotoText(files.read(txt));
}
function manualPhotoResult(ocr){
  if(!dialogs.confirm("Photo privacy","Use only a public/authorized photo. Do not create a reel from private chats, IDs, bank or personal documents."))fail("Photo privacy not approved");
  var types=["news","quote","product","place","meme"],pick=sheet("Photo type",types);
  if(pick<0)fail("Photo analysis cancelled — Resume.");
  var description=dialogs.rawInput("Describe the photo / correct extracted text",ocr||"");
  if(description===null||!String(description).trim())fail("Photo description required — Resume.");
  return {photo_type:types[pick],text:String(description).trim(),seen:"User-reviewed photo description",look:"",manual:true};
}
function readPhoto(){
  var r=readJson(job+"/photo_analysis.json",null);
  if(!r){
    while(true){
      checkpoint();setBadge("READ");phase("Reading saved source photo");
      var choice=sheet("Read photo",["Analyze using "+active.name,"Offline Hindi/English OCR","Enter description manually","Choose a different photo"]);
      if(choice<0)fail("Photo analysis cancelled — Resume.");
      if(choice===0){
        try{r=analyzePhotoProvider();}
        catch(e){checkpoint();if(/cancelled|privacy|session time limit/i.test(String(e)))throw e;dialogs.alert("Photo analysis failed",sanitizeLog(e)+"\nRetry, use OCR or enter description.");}
        if(r&&String(r.photo_type)==="missing"){r=null;toast("Provider did not receive photo — attach again or use OCR.");}
      }else if(choice===1){
        var text="";
        try{text=analyzePhotoOffline();}catch(e){checkpoint();dialogs.alert("OCR unavailable",sanitizeLog(e)+"\nYou can type the description.");}
        r=manualPhotoResult(text);
      }else if(choice===2)r=manualPhotoResult("");
      else if(choice===3){capturePhoto();files.remove(job+"/photo_analysis.json");continue;}
      if(r){save(job+"/photo_analysis.json",JSON.stringify(r,null,2));break;}
    }
  }
  reviewPhotoResult(r);
}
function reviewPhotoResult(r){
  r.text=cleanPhotoText(r.text);
  r.look=String(r.look||"").split(/[,;.]/).filter(function(x){return !/\b(bar|bars|interface|ui|frame|framed|screenshot|button|icon)s?\b/i.test(x);}).join(",");
  var types=["quote","news","product","place","meme"];
  var kind=String(r.photo_type||"").toLowerCase(),note=String(r.note||"");
  if(kind==="private")fail("Private photo/document detected. Choose a different authorized public image in a new job.");
  if(types.indexOf(kind)<0)kind="news";
  while(true){
    checkpoint();
    var c=sheet("Photo · "+kind+" · "+String(r.text||r.seen||"").slice(0,140),["Approve photo and create script","Change type","Add instructions","Correct photo text","Review full extracted text"]);
    if(c<0)fail("Photo review cancelled — Resume.");
    if(c===0){if(!String(r.text||"").trim()&&!String(r.seen||"").trim()){toast("Provide photo description first");continue;}break;}
    if(c===1){var t=sheet("Photo type",types);if(t>=0)kind=types[t];}
    if(c===2){var x=dialogs.rawInput("What should this reel explain?",note);if(x!==null)note=String(x).trim();}
    if(c===3){var e=dialogs.rawInput("Photo text / description",String(r.text||""));if(e!==null)r.text=String(e);}
    if(c===4)dialogs.alert("Extracted photo text",String(r.text||"")+"\n\nVisible: "+String(r.seen||""));
    r.photo_type=kind;r.note=note;save(job+"/photo_analysis.json",JSON.stringify(r,null,2));
  }
  save(job+"/photo.json",JSON.stringify({kind:kind,text:String(r.text||""),look:String(r.look||""),seen:String(r.seen||""),note:note}));
  save(job+"/article.txt","Source is a photo ("+kind+").\nWritten in it: "+String(r.text||"")+"\nVisible: "+String(r.seen||"")+(note?"\nUser request: "+note:""));
  save(job+"/source-label.txt","Photo");
}
function cleanPhotoText(t) {
  return String(t || "").split("\n").filter(function(l) {
    var x = l.trim();
    return x && !/^\d{1,2}[:.]\d{2}(\s*[AP]M)?$/i.test(x) && !/^\d+\s*%$/.test(x) &&
      !/^((january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}(,?\s*\d{4})?|\d{1,2}[\/-]\d{1,2}[\/-]\d{2,4})$/i.test(x);
  }).join("\n");
}
function photoStyle() {
  var f = job + "/photo.json";
  if (!files.exists(f)) return "";
  var p = JSON.parse(files.read(f));
  var styles = {
    quote: " PHOTO MODE QUOTE (overrides the news storytelling arc): tell a short emotional story that leads to this quote; the last lines say the quote faithfully; category QUOTE; mood calm; no news facts.",
    news: " PHOTO MODE NEWS: say only what the photo itself shows or states.",
    product: " PHOTO MODE PRODUCT: explain the product and its features; no invented claims.",
    place: " PHOTO MODE PLACE: a did-you-know style reel using only facts you are sure of.",
    meme: " PHOTO MODE MEME: light and funny, kind to any person shown."
  };
  return (styles[p.kind] || "") + " REFERENCE PHOTO RULE: the photo is only a mood reference, not a template. Borrow just this medium and palette: " + p.look +
    ". Each scene visual must show what ITS OWN line says, with its own subject, action, place, camera angle and lighting. Do not repeat the photo's objects or layout unless that line talks about them, and no two scenes may share the same main object or setting.";
}
