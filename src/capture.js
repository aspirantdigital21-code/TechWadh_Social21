function distance(a, b) {
  return Math.max(Math.abs(((a >> 16) & 255) - ((b >> 16) & 255)),
    Math.abs(((a >> 8) & 255) - ((b >> 8) & 255)), Math.abs((a & 255) - (b & 255)));
}
function findArtwork(grid, w, h) {
  var panels = [], group = null;
  function finish() {
    if (group && group.count >= 20) {
      var left = group.left.sort(function(a, b) { return a - b; });
      var right = group.right.sort(function(a, b) { return a - b; });
      var middle = Math.floor(left.length / 2);
      var r = { x: left[middle], y: group.start, right: right[middle] + 1, bottom: group.last + 1 };
      var width = r.right - r.x, height = r.bottom - r.y;
      var aspect = width / height;
      // Layout-aware: allow wider landscape panels (up to ~2.4) and shorter min height for AI strip panels
      var maxAspect = PANEL ? 2.6 : 2.2;
      var minAspect = PANEL ? 0.35 : 0.40;
      var minH = PANEL ? h * 0.08 : h * 0.12;
      if (width >= w * 0.28 && aspect >= minAspect && aspect <= maxAspect && height >= minH &&
          r.y >= Math.floor(h * 0.05) && r.bottom <= Math.ceil(h * 0.96) && group.count / height > 0.75 &&
          right[Math.floor(middle * 1.4)] - right[Math.floor(middle * 0.6)] < w * 0.10 &&
          left[Math.floor(middle * 1.4)] - left[Math.floor(middle * 0.6)] < w * 0.10 &&
          actualArt(grid, w, r)) panels.push(r);
    }
    group = null;
  }
  for (var y = Math.floor(h * 0.07); y < h * 0.94; y++) {
    var offset = y * w, bg = grid[offset + 1], first = -1, last = -1, count = 0, best = null;
    function span() {
      if (count && last - first + 1 > w * 0.30 && count / (last - first + 1) > 0.72 && (!best || last - first > best[1] - best[0])) best = [first, last];
      first = -1; last = -1; count = 0;
    }
    for (var x = 2; x < w - 2; x++) {
      if (distance(grid[offset + x], bg) > 23) {
        if (first < 0) first = x;
        last = x; count++;
      } else if (last >= 0 && x - last > 3) span();
    }
    span();
    if (best) {
      if (group && (Math.abs(best[0] - group.left[group.count - 1]) > w * 0.19 ||
          Math.abs(best[1] - group.right[group.count - 1]) > w * 0.19)) finish();
      if (!group) group = { start: y, last: y, count: 0, left: [], right: [] };
      group.last = y; group.count++; group.left.push(best[0]); group.right.push(best[1]);
    } else if (group && y - group.last > 2) finish();
  }
  finish();
  panels.sort(function(a, b) { return (b.right - b.x) * (b.bottom - b.y) - (a.right - a.x) * (a.bottom - a.y); });
  return panels[0] || null;
}
function actualArt(grid, w, r) {
  var bins = {}, values = 0, edges = 0, n = 0;
  for (var y = r.y + 2; y < r.bottom - 2; y += 2) {
    for (var x = r.x + 2; x < r.right - 2; x += 2) {
      var c = grid[y * w + x], bin = ((c >> 18) & 63) * 4096 + ((c >> 10) & 63) * 64 + ((c >> 2) & 63);
      if (!bins[bin]) { bins[bin] = 1; values++; }
      if (distance(c, grid[y * w + x + 1]) > 9) edges++;
      n++;
    }
  }
  return values > 34 && edges > n * 0.035;
}
function signature(grid, w, r) {
  var values = [];
  for (var y = 1; y <= 12; y++) for (var x = 1; x <= 12; x++) {
    var px = r.x + Math.floor((r.right - r.x) * x / 13), py = r.y + Math.floor((r.bottom - r.y) * y / 13);
    values.push(Number(grid[py * w + px]));
  }
  return values;
}
function alike(a, b) {
  if (!a || !b || a.length !== b.length) return false;
  var sum = 0;
  for (var i = 0; i < a.length; i++) sum += distance(a[i], b[i]);
  return sum / a.length < 4;
}
var projection = false;
function ensureProjection() {
  if (projection) return;
  if (!requestScreenCapture(false)) fail("Android screen capture permission required.");
  projection = true;
}
function viewerBounds(pixels, w, h, preview) {
  var best = null, lowest = Infinity, matches = 0, aspect = preview.w / preview.h;
  function score(width, top, shift) {
    var height = Math.round(width / aspect), left = Math.round((w - width) / 2) + shift;
    if (left < 0 || left + width > w || top < 0 || top + height > h) return;
    var sum = 0, good = 0, k = 0;
    for (var y = 1; y <= 12; y++) {
      var row = (top + Math.floor(height * y / 13)) * w + left;
      for (var x = 1; x <= 12; x++) {
        var d = distance(preview.sig[k++], pixels[row + Math.floor(width * x / 13)]);
        sum += Math.min(d, 100);
        if (d < 37) good++;
      }
    }
    var error = sum / 144;
    if (error < lowest) {
      lowest = error; matches = good; best = { x: left, y: top, right: left + width, bottom: top + height };
    }
  }
  for (var width = w; width >= Math.ceil(w * 0.76); width -= 2) {
    var height = Math.round(width / aspect);
    for (var top = 0; top <= h - height; top += 3) score(width, top, 0);
  }
  if (best) {
    var bw = best.right - best.x, bt = best.y;
    for (var dw = -2; dw <= 2; dw++) for (var dy = -3; dy <= 3; dy++) for (var dx = -1; dx <= 1; dx++) {
      if (bw + dw <= w) score(bw + dw, bt + dy, dx);
    }
  }
  return lowest < 29 && matches >= 98 ? best : null;
}
function findImageNode(list) {
  list = list || nodes();
  var areaRect=providerRect();if(!areaRect)return null;
  var best = null, bestArea = 0;
  for (var i = list.length - 1; i >= 0; i--) {
    var n = list[i], b = n.bounds();
    var bw = b.width(), bh = b.height();
    if (!providerBoundsMatch(rectFromNative(b),areaRect,.28,.14)) continue;
        var lbl = label(n), cls = String(n.className() || "");
    var isLabeledImg = active.image.test(lbl);
    var isImgView = /ImageView$/i.test(cls);
    if (!isLabeledImg && !isImgView) continue;
    var ratio = bw / Math.max(1, bh);
    // Accept landscape AI panels used for reference upper strip (up to ~2.5)
    if (ratio < 0.35 || ratio > 2.5) continue;
    var area = bw * bh;
    if (isLabeledImg) return { node: n, x: b.left, y: b.top, w: bw, h: bh, labeled: true };
    if (area > bestArea) { bestArea = area; best = { node: n, x: b.left, y: b.top, w: bw, h: bh, labeled: false }; }
  }
  return best;
}

// Match the actual action, not only a single English content description.
function downloadActionScore(n){
  var words=nodeWords(n).map(function(s){return s.trim().replace(/[_–—-]+/g," ").replace(/,?\s+button$/i,"").replace(/\s+/g," ");});
  var id=nodeId(n);
  if(words.some(function(v){return /^(?:download|save)(?: (?:the|this|generated|original|full size|full resolution|high resolution|image|picture|photo|to device|to gallery|button|file|as))+(?:[.!])?$/i.test(v);}))return 5;
  if(/(?:^|[\/_])(?:download|save)(?:_?(?:generated_?)?image|_?full_?size|_?original|_?photo)(?:_?(?:button|icon|action|btn))?$/i.test(id))return 4;
  if(words.some(function(v){return active.save.test(v)||/^(?:डाउनलोड|इमेज सेव|तस्वीर सेव)(?: करें)?$/i.test(v);}))return 3;
  return 0;
}
function findDownloadAction(list){
  var best=null,score=0;
  (list||nodes()).forEach(function(n){
    var s=downloadActionScore(n);
    if(s&&s>=score){best=n;score=s;}
  });
  return best;
}
function imageTargetRect(target){
  var a=providerRect();if(!a||!target)return null;
  var r={left:target.x,top:target.y,right:target.x+target.w,bottom:target.y+target.h};
  return providerBoundsMatch(r,a,.24,.10)?intersectRect(a,r):null;
}
function imageMenuAction(list,target,viewer){
  var a=providerRect(),r=imageTargetRect(target),best=null,score=-1;if(!a)return null;
  // In Gemini's compact chat the image ellipsis is on the image itself,
  // not the top-right corner of the whole application.
  list.forEach(function(n){
    var words=nodeWords(n),id=nodeId(n);
    if(!words.some(function(v){return /^(?:(?:image|photo|picture) (?:more )?options|more (?:image |photo )?options|more|options|overflow menu|\.\.\.|⋯)$/i.test(v.trim());})&&!/image.*(?:overflow|more|menu)|(?:overflow|more).*image/i.test(id))return;
    var b=rectFromNative(n.bounds()),x=(b.left+b.right)/2,y=(b.top+b.bottom)/2;
    var inImage=r&&x>=r.left+rectWidth(r)*.68&&x<=r.right+rectWidth(r)*.08&&y>=r.top-rectHeight(r)*.10&&y<=r.top+rectHeight(r)*.30;
    var inViewer=viewer&&x>a.left+rectWidth(a)*.68&&y<a.top+rectHeight(a)*.24;
    if(!inImage&&!inViewer)return;
    var v=(inImage?3:1)+(n.clickable()?1:0);
    if(v>=score){best=n;score=v;}
  });
  return best;
}
function waitDownloadAction(ms){
  var end=Date.now()+ms;
  do{checkpoint();var n=findDownloadAction(nodes());if(n)return n;sleep(250);}while(Date.now()<end);
  return null;
}
// Menu OCR is local (the already-installed Termux Tesseract). Only read
// the provider window or its own floating popup, never another app.
function parseDownloadMenuTsv(tsv){
  var rows=String(tsv||"").split(/\r?\n/),lines={};
  for(var i=1;i<rows.length;i++){
    var c=rows[i].split("\t");if(c.length<12||c[0]!=="5")continue;
    var word=c.slice(11).join(" ").trim(),conf=Number(c[10]),x=Number(c[6]),y=Number(c[7]),w=Number(c[8]),h=Number(c[9]);
    if(!word||conf<55||![x,y,w,h].every(function(v){return isFinite(v);})||w<=0||h<=0)continue;
    var key=c.slice(1,5).join(":"),line=lines[key]||{parts:[],conf:0};
    line.parts.push({word:word,x:x,y:y,w:w,h:h,conf:conf});line.conf+=conf;lines[key]=line;
  }
  var best=null,menuWords=0;
  Object.keys(lines).forEach(function(k){
    var phrase=lines[k].parts.map(function(v){return v.word;}).join(" ").trim();
    if(/^(?:share(?: image)?|copy(?: image| link)?|edit(?: image)?|report(?: image)?|open(?: image)?|save(?: image)?|download(?: full size| image)?)$/i.test(phrase))menuWords++;
  });
  Object.keys(lines).forEach(function(k){
    var a=lines[k];a.parts.sort(function(x,y){return x.x-y.x;});
    var text=a.parts.map(function(v){return v.word;}).join(" ").replace(/[-–—]+/g," ").trim();
    if(!/^(?:download|save)(?: (?:image|full size|original|photo|picture|full resolution|to device|to gallery|generated|the|this))*[.!]?$/i.test(text))return;
    var first=a.parts[0],avg=a.conf/a.parts.length;if(avg<70||first.conf<70)return;
    var score=a.parts.length*5+avg;
    if(!best||score>best.score)best={x:first.x+first.w/2,y:first.y+first.h/2,score:score};
  });
  return best&&menuWords>=2?best:null;
}
function menuCaptureRect(){
  var all=interactiveWindows(),w=selectProviderWindow(all,active.pkgs,device.width,device.height);
  if(!w||w.state==="mini")return null;
  var own=providerWindowsForActions(all,w),chosen=own[own.length-1]||w;
  if(all.some(function(a){return a.id!==chosen.id&&a.layer>chosen.layer&&(a.type===1||a.type===2)&&areaOf(intersectRect(a.bounds,chosen.bounds))>0;}))return null;
  return chosen.bounds;
}
function equalMenuRect(a,b){return a&&b&&Math.abs(a.left-b.left)<=3&&Math.abs(a.top-b.top)<=3&&Math.abs(a.right-b.right)<=3&&Math.abs(a.bottom-b.bottom)<=3;}
function downloadMenuOCR(){
  var r=menuCaptureRect();if(!r||!job||!projection)return false;
  var key=job+"/.download_menu_"+Date.now(),png=key+".png",tsv=key+".tsv",shot=null,crop=null,scaled=null;
  try{
    shot=safeCaptureScreen();
    if(!equalMenuRect(r,menuCaptureRect()))return false;
    var sx=shot.getWidth()/device.width,sy=shot.getHeight()/device.height;
    var l=Math.floor(r.left*sx),t=Math.floor(r.top*sy),w=Math.min(shot.getWidth()-l,Math.floor(rectWidth(r)*sx)),h=Math.min(shot.getHeight()-t,Math.floor(rectHeight(r)*sy));
    if(w<50||h<50)return false;
    crop=images.clip(shot,l,t,w,h);
    var scale=Math.max(1,Math.min(3,1100/w,1800/h)),sw=Math.round(w*scale),sh=Math.round(h*scale);
    scaled=images.resize(crop,[sw,sh]);
    images.save(scaled,png,"png",100);
    invoke("tesseract",[png,key,"-l","eng","--tessdata-dir",C.home+"/.newsreel/tessdata","--psm","11","tsv"]);
    var end=Date.now()+9000,raw="";
    while(Date.now()<end){
      checkpoint();sleep(300);
      if(!files.isFile(tsv))continue;
      var a=String(files.read(tsv));if(a.length>0&&a===raw)break;raw=a;
    }
    var hit=parseDownloadMenuTsv(raw);
    if(!hit||!equalMenuRect(r,menuCaptureRect()))return false;
    // Confirm the same menu location in screen coordinates after OCR.
    var x=(l+hit.x*w/sw)/sx,y=(t+hit.y*h/sh)/sy;
    if(providerClick(x,y)){log("Image download: local menu OCR");return true;}
  }catch(e){checkpoint();log("Compact menu OCR unavailable: "+sanitizeLog(e).slice(0,100));}
  finally{
    try{if(scaled)scaled.recycle();}catch(e){}
    try{if(crop)crop.recycle();}catch(e){}
    try{if(shot)shot.recycle();}catch(e){}
    try{files.remove(png);files.remove(tsv);}catch(e){}
  }
  return false;
}
function triggerImageDownload(target,allowViewer){
  var list=nodes(),button=findDownloadAction(list);
  if(button&&tap(button)){log("Image download: accessible action");return true;}
  var viewer=isViewerScreen(list)||(!editor()&&!!target);
  var menu=imageMenuAction(list,target,viewer);
  if(menu&&tap(menu)){
    button=waitDownloadAction(1800);
    if(button&&tap(button)){log("Image download: image menu");return true;}
    if(downloadMenuOCR())return true;
    // Only close a verified viewer/menu, never navigate the user's other app.
    if(!editor()&&isViewerScreen(nodes()))closeImageViewer();
  }
  var r=imageTargetRect(target);
  if(r&&active.key==="gemini"&&!viewer&&providerFrameSafe()){
    // Fallback for an unlabeled three-dot image control in compact Gemini.
    // The click is anchored to the detected current artwork, and only a
    // subsequently verified Save/Download action can initiate the download.
    if(providerClick(r.left+rectWidth(r)*.94,r.top+rectHeight(r)*.055)){
      button=waitDownloadAction(2000);
      if(button&&tap(button)){log("Image download: compact artwork menu");return true;}
      if(downloadMenuOCR())return true;
      if(!editor()&&isViewerScreen(nodes()))closeImageViewer();
    }
  }
  if(!allowViewer)return false;
  // Refresh the target in case the user moved/resized the floating window.
  var fresh=findImageNode(nodes())||frameCandidate(nodes(),null,false)||target;
  if(!viewer&&fresh)openViewerInstant(fresh);
  button=waitDownloadAction(2200);
  if(button&&tap(button)){log("Image download: viewer action");return true;}
  list=nodes();viewer=isViewerScreen(list)||(!editor()&&!!fresh);
  if(!viewer)return false;
  menu=imageMenuAction(list,null,true);
  if(menu){if(!tap(menu))return false;}
  else if(!providerRelativeClick(.91,.075))return false;
  button=waitDownloadAction(2100);
  if(button&&tap(button)){log("Image download: viewer menu");return true;}
  return downloadMenuOCR();
}
function copyNewImageDownload(prefix,before,startedAt){
  var downloaded=findNewDownloadedImage(before,startedAt);
  if(!downloaded)return null;
  var ext=downloaded.match(/\.(png|jpe?g|webp)$/i);if(!ext)return null;
  var destPath=prefix+ext[0].toLowerCase();files.copy(downloaded,destPath);return destPath;
}
function fastDirectDownload(prefix,target,before,startedAt) {
  before=before||snapshotRecentDownloads();startedAt=startedAt||Date.now()-2500;
  var prior=copyNewImageDownload(prefix,before,startedAt);if(prior)return prior;
  if(typeof avoidProviderBadge==="function")avoidProviderBadge();
  if(!triggerImageDownload(target,true)){log("Download button nahi mila");return null;}
  var deadline=Date.now()+40000;
  while(Date.now()<deadline){
    checkpoint();sleep(350);
    var downloaded=copyNewImageDownload(prefix,before,startedAt);
    if(downloaded)return downloaded;
  }
  log("Download dabaya, par nayi file nahi mili");return null;
}

function openViewerInstant(target) {
  if(!target)return false;
  var cx = Math.round(target.x + target.w / 2);
  var cy = Math.round(target.y + target.h / 2);
  if (target.node) {
    if (!tap(target.node)&&!providerClick(cx,cy))return false;
  } else {
    if(!providerClick(cx,cy))return false;
  }
  sleep(650);
  var deadline = Date.now() + 6500;
  while (Date.now() < deadline) {
    if (providerAvailable()) {
      var list = nodes();
      if (isViewerScreen(list) || match(active.save) || (!editor() && list.some(function(n) { return active.viewer.test(label(n)); }))) {
        return true;
      }
    }
    sleep(350);
  }
  return false;
}

function saveCleanCrop(prefix, box, sig) {
  var pngPath = prefix + ".png";
  var cleanShot = safeCaptureScreen();
  var sw = cleanShot.getWidth(), sh = cleanShot.getHeight();
  var x = Math.max(0, Math.min(sw - 10, Math.round(box.x)));
  var y = Math.max(0, Math.min(sh - 10, Math.round(box.y)));
  var w = Math.max(10, Math.min(sw - x, Math.round(box.w)));
  var h = Math.max(10, Math.min(sh - y, Math.round(box.h)));
  var crop = images.clip(cleanShot, x, y, w, h);
  var tmp = pngPath + ".part.png";
  try { images.save(crop, tmp, "png", 100); } finally { crop.recycle(); }
  if (Array.isArray(sig) && sig.length > 0) save(prefix + ".sig", JSON.stringify(sig));
  android.system.Os.rename(tmp, pngPath);
  return { w: w, h: h };
}

function frameCandidate(list, preview, hideBadge) {
  var areaRect=providerRect();
  if(!areaRect||!providerFrameSafe())return null;
  // Scan only the verified provider window, never the wallpaper or other app.
  var shot=safeCaptureScreen(),crop=null,small=null;
  try{
    var sw=shot.getWidth(),sh=shot.getHeight(),sx=sw/device.width,sy=sh/device.height;
    var left=Math.max(0,Math.floor(areaRect.left*sx)),top=Math.max(0,Math.floor(areaRect.top*sy));
    var cw=Math.min(sw-left,Math.floor(rectWidth(areaRect)*sx)),ch=Math.min(sh-top,Math.floor(rectHeight(areaRect)*sy));
    if(cw<100||ch<100)return null;
    var after=providerRect();
    if(!after||Math.abs(after.left-areaRect.left)>3||Math.abs(after.top-areaRect.top)>3||Math.abs(after.right-areaRect.right)>3||Math.abs(after.bottom-areaRect.bottom)>3||!providerFrameSafe())return null;
    crop=images.clip(shot,left,top,cw,ch);
    var w=Math.min(224,Math.max(120,cw)),h=Math.round(ch*w/cw);
    small=android.graphics.Bitmap.createScaledBitmap(crop.getBitmap(),w,h,true);
    var pixels=java.lang.reflect.Array.newInstance(java.lang.Integer.TYPE,w*h);
    small.getPixels(pixels,0,w,0,0,w,h);
    var r=preview?viewerBounds(pixels,w,h,preview):findArtwork(pixels,w,h);
    if(!r&&preview)r=findArtwork(pixels,w,h);
    if(!r&&!preview){
      var node=findImageNode(list);
      if(node)r={x:Math.max(0,Math.ceil((node.x*sx-left)*w/cw)),right:Math.min(w,Math.floor(((node.x+node.w)*sx-left)*w/cw)),y:Math.max(0,Math.ceil((node.y*sy-top)*h/ch)),bottom:Math.min(h,Math.floor(((node.y+node.h)*sy-top)*h/ch))};
    }
    if(!r)return null;
    var x=(left+Math.ceil((r.x+1)*cw/w))/sx,y=(top+Math.ceil((r.y+1)*ch/h))/sy;
    var width=(left+Math.floor((r.right-1)*cw/w))/sx-x,height=(top+Math.floor((r.bottom-1)*ch/h))/sy-y;
    if(preview){var trim=Math.round(height*.025);y+=trim;height-=trim;}
    if(width<Math.min(220,rectWidth(areaRect)*.28)||height<Math.min(PANEL?120:220,rectHeight(areaRect)*.14))return null;
    return {x:x,y:y,w:width,h:height,sig:signature(pixels,w,r)};
  }finally{
    try{if(small)small.recycle();}catch(e){}
    try{if(crop)crop.recycle();}catch(e){}
    try{shot.recycle();}catch(e){}
  }
}

function finishedControls(list) {
  return list.some(function(n) { return active.done.test(label(n)); });
}

function pictureAttempt(scene, index, prefix, tag, isFallback, attemptNum, planObj) {
  attemptNum = attemptNum || 1;
  ensureProjection();
  freshChat();
  waitFor(function() {
    return editor() && !finishedControls(nodes()) && !match(active.image);
  }, 12000, "A blank " + active.name + " chat could not be verified.");
  var marker = "NR" + tag + "SC" + (index + 1) + (isFallback ? "FB" : "") + "A" + attemptNum;
  var receipt = "DONE" + marker;
  phase("Scene " + (index + 1) + (isFallback ? " (symbolic)" : "") + ": generating in " + active.name);

  var brand = String(scene.brand || "");
  var hasStats = scene.type === "data" && scene.stats && scene.stats.length;
  var looks = {
    product: " Show the product itself: its screen, logo, brand colours and the feature.",
    event: " Realistic editorial illustration of the place and action. Accused, victims and real people only from behind or with faces blurred. No invented shop names, addresses or number plates.",
    data: hasStats ? " Clean background of the related objects with an empty middle area; no numbers, charts, captions or words at all." : " Complete detailed infographic with real month names and numbers taken from the line.",
    idea: " One clear object or action that explains the idea."
  };
  var smartVisual=studioJobCfg().smart_layout;
  var sensitiveVisual=smartVisual&&(/CRIME|BREAKING|INVESTIGATION|LEGAL|MISSING/i.test(String(planObj&&planObj.category||""))||/traffick|kidnap|abuse|suspect|accused|arrest|police|victim|minor|forensic|तस्करी|गिरफ्तार|आरोपी|पुलिस|पीड़ित/i.test(String(scene.visual||"")+" "+String(scene.line||"")));
  if(smartVisual)looks.data=" One clear editorial subject that illustrates the topic; no chart or lettering.";
  var imgCaption = (smartVisual || hasStats || index === 0) ? "" : String(scene.label || scene.caption_en || "");
  var logos = [].concat(scene.logos || [], brand ? [brand] : []).filter(function(x, i, a) { return x && a.indexOf(x) === i; });
  var must = " Context only, do not write this sentence in the image: \"" + scene.line + "\"." +
    (looks[scene.type] || "") +
    (imgCaption ? " Include one elegant, correctly spelled English caption \"" + imgCaption + "\" once only, in one compact line at 25 percent from the top, centred, using at most 70 percent of the width. No other headline anywhere." : "") +
    (logos.length && !sensitiveVisual ? " Include accurate logos of: " + logos.join(", ") + "." : "") +
    (smartVisual ? " No graphic symbols, badges or added text." : " No other text. Include small relevant icons only where they explain the line.") +
    " Premium cinematic editorial look, rich depth and lighting, one clear hero subject, complete and detailed with nothing blank or half-made. Indian context. No seasonal decoration unless the story is about it." +
    " Keep the bottom third calm for subtitles and keep everything important away from the edges." +
    (scene.last ? " Keep the lower middle plain." : "");
  if(smartVisual)must += " Premium Studio 3.0: deliver a clean text-free editorial illustration, one natural main subject, no illustrative badges, icons, headlines, labels, decorative lettering, statistics, subtitles or graphic overlay. Only natural scene details or actual product design may remain. Never fabricate records or official interfaces. For data scenes illustrate the topic, not an infographic. The renderer makes source-checked information cards and captions separately. Override any conflicting scene-idea instructions.";
  var layoutHint = "";
  var promptText = "Generate ONE ultra-crisp 9:16 vertical image (strictly 9:16 portrait, full-bleed, high production value). " +
    (isFallback ? "" : "Scene idea: " + scene.visual + ". ") + must +
    " Follow the text and logo rules above, not conflicting scene-idea instructions." +
    layoutHint +
    " After generating, reply on a separate line with only this receipt: " + receipt;

  if (PANEL) {
    var r = PANEL.width / PANEL.height;
    var shape = r > 1.55 ? "16:9" : r > 1.15 ? "4:3" : r < 0.75 ? "9:16" : "1:1";
    var idea = String(scene.visual || scene.caption_en || "").replace(/9\s*:\s*16|vertical|portrait|full[- ]bleed/gi, "");
    promptText = "Generate ONE image. Preferred aspect ratio " + shape +
      " (panel is about " + PANEL.width + "x" + PANEL.height + "). " +
      "Use the closest supported aspect ratio and keep the main subject centered with safe margins. " +
      "No text, letters or captions. Real people only from behind. Scene idea: " + idea +
      ". After generating, reply on a separate line with only this receipt: " + receipt;
  }
  if(isFallback)promptText=symbolicImagePrompt(scene,planObj,index,PANEL,receipt);
  if(scene.creator_image)promptText="Generate ONE original full-bleed 9:16 cinematic conceptual B-roll illustration. Scene idea: "+String(scene.visual)+". No text, logos, identifiable real people or claims of actual event imagery. Keep foreground distinct and important content centered; this is symbolic/illustrative, not a factual reconstruction. Reply separately with "+receipt+".";
  if(smartVisual&&!PANEL&&!scene.creator_image&&!isFallback){
    var target=hasStats?(scene.stats.length>=3?"4:3 landscape":"1:1 square"):"4:5 portrait";
    promptText=promptText.replace("9:16 vertical image (strictly 9:16 portrait, full-bleed, high production value)",target+" editorial illustration (closest supported aspect; important subject within central 80 percent, high production value)");
  }
  if(smartVisual)promptText+=" No added English/Hindi headlines, numeric infographics, labels or decorative icons, even if requested in scene idea. Preserve natural scene details and attribution. Do not add made-up signage.";
  if(sensitiveVisual)promptText+=" SENSITIVE NEWS RULE (overrides all other visual instructions): use symbolic objects, exterior architecture, unmarked generic equipment or anonymous people from behind. Do not portray an identifiable suspect, victim, or child as an actual participant. No badges, real police insignia, invented case number, fabricated record, evidentiary photo, medical report, fake official screen, currency transaction or purported reconstruction. No made-up official text. This is clearly conceptual editorial art, not documentation.";
  else if(!smartVisual&&active.key==="gemini"&&!scene.creator_image)promptText+=" Keep the bottom 12 percent as expendable background and keep all important artwork above it for reel framing.";
  send(promptText);
  var stable = null, since = 0, scrolled = 0, began = Date.now(), replyDone = false, refused = false;
  var detectedTarget = null;
  var result = null;
  try {
    // Fast Accessibility-first detection + 900ms throttled polling
    result = waitFor(function() {
      if (!providerPollReady()) return false;
      var list = nodes(), generating = false, complete = false;
      list.forEach(function(n) {
        var s = label(n);
        if (active.working.test(s) || active.stop.test(s)) generating = true;
        if (s.indexOf(receipt) >= 0) complete = true;
        if (REFUSAL_RX.test(s)) refused = true;
      });
      if (refused && !generating) return "REFUSED";
      if (complete || (!generating && finishedControls(list))) replyDone = true;
      if (generating) { stable = null; since = 0; return false; }

      if (!replyDone && Date.now() - began < 5000) return false;

      // 1) Instant UI-node check (works even on dark-on-dark images!)
      var nodeImg = findImageNode(list);
      if(!nodeImg&&replyDone&&findDownloadAction(list)) {detectedTarget=null;return "READY";}
      if (nodeImg) {
        if (!since) { since = Date.now(); return false; }
        var nodeHold = (replyDone || nodeImg.labeled) ? 300 : 1200;
        if (Date.now() - since < nodeHold) return false;
        detectedTarget = nodeImg;
        return "READY";
      }

      // 2) Fallback pixel-grid check
      var f = frameCandidate(list, null, false);
      if (!f) {
        stable = null; since = 0;
        return false;
      }
      if (!stable || !alike(stable, f.sig)) { stable = f.sig; since = Date.now(); return false; }
      var holdMs = replyDone ? 300 : 1200;
      if (Date.now() - since < holdMs) return false;
      detectedTarget = f;
      return "READY";
    }, C.imageWait, "Scene " + (index + 1) + " timed out.", 900);
  } catch (err) { throw err; }

  if(result==="REFUSED")fail("Provider refused the image request.");

  // Image is ready: full file download only, never a screen capture
  var baseline = snapshotRecentDownloads(), since = Date.now() - 2500, got = null;
  for (var t = 1; t <= 2 && !got; t++) {
    checkpoint();
    var currentTarget=findImageNode(nodes())||frameCandidate(nodes(),null,false)||detectedTarget;
    got=fastDirectDownload(prefix,currentTarget,baseline,since);
    if (!got && t < 2) {
      log("Download try " + t + " fail, dobara");
      if (isViewerScreen(nodes())) closeImageViewer();
      sleep(1200);
    }
  }
  if (!got) {
    device.vibrate(600);
    toast("Image ka Download button khud dabao. 30 second baad next fallback try hoga.");
    phase("Scene " + (index + 1) + ": Download dabao");
    var until = Date.now() + 30000;
    while (!got && Date.now() < until) {
      sleep(800);
      var file = findNewDownloadedImage(baseline, since);
      if (file) {
        got = prefix + file.match(/\.(png|jpe?g|webp)$/i)[0].toLowerCase();
        files.copy(file, got);
      }
    }
  }
  if (!got) fail("Scene " + (index + 1) + " download nahi hui. Resume dabao.");
  if (isFallback) files.write(prefix + ".fallback", "symbolic");
  else files.remove(prefix + ".fallback");
  if (Array.isArray(stable) && stable.length > 0) save(prefix + ".sig", JSON.stringify(stable));
  phase("Scene " + (index + 1) + " FULL-RES downloaded!");
  try { closeImageViewer(); } catch(e) { log("Viewer close skipped after download"); }
  return got;
}

// Convert the scene to a safe, original visual concept without reusing refused names,
// likenesses, protected characters, exact prompts, logos or search queries.
function symbolicSceneConcept(scene,plan,index){
  var text=[scene.line,scene.visual,scene.search_query,scene.caption_en,scene.label,scene.icon,plan&&plan.category].join(" ").toLowerCase();
  var options=[
    [/cricket|cricketer|wicket|bowler|batsman|batting|\bipl\b|क्रिकेट|बल्लेबाज|बल्लेबाज़|विकेट|गेंदबाज|आईपीएल/,["cricket","an empty cricket pitch with an unbranded bat and ball","a plain scoreboard-inspired composition with cricket equipment, without digits","a close-up of a ball on a grassy cricket field under stadium lighting"]],
    [/football|sports|athlete|tennis|basketball|खेल|खिलाड़ी|फुटबॉल|स्पोर्ट/,["sport","an empty sports arena with generic equipment","a track with training cones and anonymous sports gear","a trophy-like generic object beside a sports field"]],
    [/bollywood|celebrity|actor|actress|film|cinema|movie|entertainment|singer|बॉलीवुड|अभिनेता|अभिनेत्री|फिल्म|सिनेमा|सेलिब्रिटी|गायक/,["entertainment","an empty movie studio with a generic clapperboard and soft lighting","a cinema auditorium with empty seats and a projection glow","a generic microphone and studio lights on an empty stage"]],
    [/bank|finance|stock|invest|money|market|price|credit|loan|बैंक|पैसे|रुपये|शेयर|कर्ज|निवेश|महंगाई/,["finance","a generic calculator, plain coins and a neutral desk","abstract unlabeled economic bars and coins","a paper ledger with no visible text beside a calculator"]],
    [/phone|app|digital|computer|tech|software|internet|\bai\b|मोबाइल|फोन|ऐप|टेक|इंटरनेट|कंप्यूटर/,["technology","a generic unbranded phone on a desk with an abstract screen","a circuit-board inspired still life and a plain device","an abstract network visualization behind an everyday device"]],
    [/school|exam|education|study|student|स्कूल|परीक्षा|पढ़ाई|छात्र/,["education","an empty classroom with a desk and blank notebooks","an unmarked pencil and open notebook on a study desk","an empty library with generic shelves"]],
    [/health|doctor|hospital|medical|medicine|स्वास्थ्य|अस्पताल|डॉक्टर|दवा/,["health","a neutral clinic desk with a generic stethoscope","a calm empty hospital waiting room","a medical still life with plain unlabelled supplies"]],
    [/train|car|traffic|bus|road|travel|रेल|ट्रेन|बस|सड़क|गाड़ी/,["transport","an empty road with a generic unbranded vehicle","an empty transit platform with environmental lighting","a generic route illustration with no place names"]],
    [/law|court|legal|policy|police|government|न्याय|अदालत|कानून|पुलिस|सरकार/,["news","a generic stack of plain legal papers on a desk","an anonymous public-building exterior","a neutral editorial desk with unmarked folders"]],
    [/weather|rain|climate|environment|मौसम|बारिश|पर्यावरण|गर्मी/,["weather","a landscape with clouds and changing light","a rain-soaked empty street","a generic natural landscape with atmospheric depth"]]
  ];
  for(var i=0;i<options.length;i++)if(options[i][0].test(text)){
    var a=options[i][1];return {kind:a[0],description:a[1+(index%3)]};
  }
  return {kind:"general",description:["a neutral editorial tabletop with an unmarked notebook and directional light","an abstract photographic still life of simple objects representing a news update","a softly lit empty urban setting with neutral editorial composition"][index%3]};
}
function symbolicImagePrompt(scene,plan,index,panel,receipt){
  var concept=symbolicSceneConcept(scene,plan,index), ar=panel?panel.width/panel.height:9/16;
  var shape=ar>1.55?"16:9":ar>1.15?"4:3":ar<.75?"9:16":"1:1";
  return "Create ONE original, generic editorial illustration, aspect ratio "+shape+". Subject: "+concept.description+
    ". It is only a symbolic illustration, not a documentary depiction. No identifiable people, faces, real brands, characters, copyrighted artwork, logos, flags, violence, or text. No letters or numbers. Keep important content centered and the lower margin clear. Separate factual captions will be placed by the reel editor. After generating, reply separately with "+receipt+".";
}

// Exactly two normal technical attempts at most; an explicit refusal skips the
// second similar request. Third is a distinct safe illustration. A failure here
// is handled by makeImage's local card, not by closing the job.
function picture(scene,index,prefix,tag,isFallback,attemptNum,planObj){
  var refused=false,lastError=null;
  for(var n=1;n<=3;n++){
    checkpoint();
    if(n===2&&refused)continue;
    var symbolic=n===3;
    if(symbolic)phase("Scene "+(index+1)+": attempt 3 — generic editorial illustration");
    try{
      var got=pictureAttempt(scene,index,prefix,tag,symbolic,n,planObj);
      if(!got||!files.isFile(got))fail("No usable image download");
      finalizeGeneratedImage(got,prefix,active.key,symbolic);
      return true;
    }catch(e){
      checkpoint();
      var message=String(e);
      if(/session time limit|screen capture permission required|paused at safe checkpoint|cancelled by user/i.test(message))throw e;
      lastError=e;refused=refused||/refus|guideline|policy/i.test(message);
      phase("Scene "+(index+1)+": image attempt "+n+" failed — "+sanitizeLog(message).slice(0,160));
      clearImage(prefix);
      if(n===3)break;
      try{closeImageViewer();}catch(ignored){}
    }
  }
  return false;
}
