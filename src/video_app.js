// INFOREEL_JSON_APP_FIX_V1
// 5.0: UI-only automatic video upload/analysis. Isolated from legacy image automation.
// Never send a prompt or select a different media item when attachment cannot be verified.
var VIDEO_PICKER_PACKAGES=[
  "com.android.documentsui","com.google.android.documentsui",
  "com.android.providers.media.module","com.google.android.providers.media.module",
  "com.android.providers.media","com.mi.android.globalFileexplorer",
  "com.mi.android.fileexplorer","com.android.fileexplorer","com.google.android.apps.nbu.files"
];
function videoWords(n){try{return [String(n.text()||"").trim(),String(n.desc()||"").trim()];}catch(e){return [];}}
function videoId(n){try{return String(n.id()||"");}catch(e){return "";}}
function videoClass(n){try{return String(n.className()||"");}catch(e){return "";}}
function videoEnabled(n){try{if(n.raw&&n.raw.isEnabled)return !!n.raw.isEnabled();if(n.enabled)return !!n.enabled();}catch(e){}return true;}
function videoFindNamed(list,rx,idrx){
  for(var i=list.length-1;i>=0;i--){var n=list[i];if(!videoEnabled(n)||/EditText$/.test(videoClass(n)))continue;
    if(videoWords(n).some(function(v){return rx.test(v);})||(idrx&&idrx.test(videoId(n))))return n;}
  return null;
}
function videoAttachButton(list,ed){
  var named=/^(add (?:an? )?(?:attachment|attachments|file|files|photos or files|photos and files|content)|attach(?: (?:a )?(?:file|files|media))?|add files or photos|add photos and files|add files and photos|add photo|add image|attach image|open attachment menu|upload (?:a )?file|upload files|attachment menu|add media|add image or file|फाइल जोड़ें|फ़ाइल जोड़ें|अटैच करें)$/i;
  var idrx=/(?:^|\/)(?:composer_plus|add_attachment|attachment_button|attach_button|upload_button|add_files|attachment_menu|composer_add_button|composer_add_attachment|addAttachment|attachmentMenu|composerPlus|addFile)(?:_?btn|_?button)?$/i;
  var hit=videoFindNamed(list,named,idrx);
  if(hit)return hit;
  // '+' alone is only safe on the same composer row, never a chat history/button guess.
  if(!ed)return null;
  try{
    var er=ed.bounds(),pr=providerRect(),tol=pr?Math.max(32,rectHeight(pr)*.12):80;
    for(var i=list.length-1;i>=0;i--){var n=list[i];if(!videoEnabled(n)||!videoWords(n).some(function(v){return /^(\+|plus|add)$/i.test(v);}))continue;
      var r=n.bounds();if(Math.abs(r.centerY()-er.centerY())<=tol&&r.centerX()<=er.centerX())return n;}
  }catch(e){}
  return null;
}
function videoFileMenu(list){
  return videoFindNamed(list,/^(files|file|upload (?:a )?files?|upload from (?:files|device)|add files?|attach files?|browse(?: files)?|choose files?|select files?|files from device|device files|video files?|फ़ाइलें|फाइलें)$/i,
    /(?:^|\/)(?:upload_files|attach_files|pick_file|file_picker|menu_files|browse_files)$/i) ||
    videoFindNamed(list,/^(gallery|photos|photo library|photos and videos|choose from gallery|videos)$/i,null);
}
function videoPickerWindow(){
  var all=interactiveWindows(),pkg=currentPackage(),best=null;
  all.forEach(function(w){if(w.type===1&&VIDEO_PICKER_PACKAGES.indexOf(w.pkg)>=0&&(w.active||w.focused||w.pkg===pkg)&&(!best||w.layer>best.layer))best=w;});
  return best;
}
function videoPickerNodes(){
  var w=videoPickerWindow();if(w)return flattenNative(w.root,w,false);
  // Older AutoJs6 fallback is only permitted if a known picker is foreground.
  var p=currentPackage();return VIDEO_PICKER_PACKAGES.indexOf(p)>=0?collection(packageName(p).visibleToUser(true)):[];
}
function videoPickerIsActive(){return !!videoPickerWindow()||VIDEO_PICKER_PACKAGES.indexOf(currentPackage())>=0;}
function videoPickerTap(n){
  if(!n||!videoPickerIsActive()||!videoEnabled(n))return false;
  var w=videoPickerWindow();
  if(n.win&&(!w||n.win.id!==w.id||n.win.pkg!==w.pkg))return false;
  var a=n;
  for(var i=0;i<4&&a;i++,a=a.parent()){
    try{if(a.win&&w&&(a.win.id!==w.id||a.win.pkg!==w.pkg))return false;if(a.clickable()&&videoEnabled(a)&&a.click())return true;}catch(e){}
  }
  // Some DocumentsUI text nodes lack clickable ancestors. Use the exact
  // named node's live bounds only in the still-focused allowlisted picker.
  try{
    if(!w||!n.win||n.win.id!==w.id)return false;
    var r=n.bounds(),x=r.centerX(),y=r.centerY();
    function allowed(){
      var now=videoPickerWindow();if(!now||now.id!==w.id||now.pkg!==w.pkg||!pointInside(now.bounds,x,y))return false;
      return !interactiveWindows().some(function(a){return a.id!==now.id&&a.layer>now.layer&&(a.type===1||a.type===2)&&pointInside(a.bounds,x,y);});
    }
    if(!allowed())return false;
    hideOverlay();try{return allowed()&&click(Math.round(x),Math.round(y));}finally{showOverlay();}
  }catch(e){return false;}
}
function videoFileNameMatches(v,name){
  v=String(v||"").trim().toLowerCase();name=String(name).trim().toLowerCase();
  // DocumentsUI may append size/date, or prefix a type description.
  if(v===name)return true;
  if(v.indexOf(name)===0&&/^(?:,|\n)/.test(v.slice(name.length)))return true;
  return ["file, ","video, ","file: ","video: "].some(function(p){
    if(v.indexOf(p+name)!==0)return false;var rest=v.slice(p.length+name.length);return !rest||/^(?:,|\n)/.test(rest);
  });
}
function videoExactPickerFile(list,name){
  var results=[];
  for(var i=0;i<list.length;i++){
    var n=list[i];if(!videoEnabled(n)||/EditText$/.test(videoClass(n))||/search(?:_src_text|_query|_field|_text|_input)?$/i.test(videoId(n)))continue;
    if(videoWords(n).some(function(v){return videoFileNameMatches(v,name);}))results.push(n);
  }
  if(!results.length)return null;
  // A row and its text child can both expose the same filename. If separate rows
  // expose identical names, refuse to choose a potentially different file.
  if(results.length>1){
    try{
      var r=results[0].bounds();
      for(var j=1;j<results.length;j++){var q=results[j].bounds();
        if(q.bottom<=r.top||q.top>=r.bottom||q.right<=r.left||q.left>=r.right)return null;}
    }catch(e){return null;}
  }
  return results[results.length-1];
}
function videoSearchEditor(list){
  for(var i=0;i<list.length;i++){
    var n=list[i];if(/EditText$/.test(videoClass(n))&&(/search/i.test(videoId(n))||videoWords(n).some(function(v){return /search|खोज/i.test(v);})))return n;
  }
  // Native DocumentsUI search field is not always labelled; only accept a
  // unique EditText after explicitly tapping Search (caller controls this).
  var es=list.filter(function(n){return /EditText$/.test(videoClass(n));});
  return es.length===1?es[0]:null;
}
function videoSelectExactFile(name){
  var searchOpened=false,typed=false,drawer=false,downloads=false,browse=false;
  var deadline=Date.now()+25000;
  while(Date.now()<deadline){
    checkpoint();if(!videoPickerIsActive())return false;
    var list=videoPickerNodes(),exact=videoExactPickerFile(list,name);
    if(exact){if(videoPickerTap(exact))return true;}
    if(searchOpened&&!typed){
      var ed=videoSearchEditor(list);
      if(ed&&videoEnabled(ed)&&ed.setText(name)){typed=true;sleep(800);continue;}
    }
    if(!searchOpened){
      var search=videoFindNamed(list,/^(search|search files|खोजें|खोज)$/i,/(?:^|\/)(?:action_search|menu_search|search_button|search_icon)$/i);
      if(search&&videoPickerTap(search)){searchOpened=true;sleep(450);continue;}
    }
    if(!downloads&&!typed){
      var dl=videoFindNamed(list,/^(downloads|download|डाउनलोड)$/i,null);
      if(dl&&videoPickerTap(dl)){downloads=true;searchOpened=false;sleep(500);continue;}
    }
    if(!drawer&&!typed){
      var nav=videoFindNamed(list,/^(show roots|open navigation drawer|show locations|open drawer|browse files)$/i,/(?:^|\/)(?:drawer_toggle|roots_button|show_roots)$/i);
      if(nav&&videoPickerTap(nav)){drawer=true;sleep(450);continue;}
    }
    if(!browse&&!typed){
      var br=videoFindNamed(list,/^(browse|browse files|browse in files|browse other files)$/i,/(?:^|\/)(?:browse|browse_button)$/i);
      if(br&&videoPickerTap(br)){browse=true;sleep(500);continue;}
    }
    sleep(450);
  }
  return false;
}
function videoPickerConfirmSelection(){
  if(!videoPickerIsActive())return;
  // Some pickers use a Pick/Open/Done button after an exact item tap.
  var n=videoFindNamed(videoPickerNodes(),/^(open|pick|select|done|add|choose|confirm)$/i,/(?:^|\/)(?:action_open|action_pick|button_select|button_done)$/i);
  if(n)videoPickerTap(n);
}
function videoAttachmentState(list,name,selected){
  // Require filename evidence, or a fresh removal/attachment control after an
  // exact picker selection/targeted share. Generic 'upload files' is NOT evidence.
  var exact=false,chip=false,uploading=false,unsupported=false;
  list.forEach(function(n){
    if(/EditText$/.test(videoClass(n)))return;
    var id=videoId(n),words=videoWords(n);
    words.forEach(function(v){
      if(name&&videoFileNameMatches(v,name))exact=true;
      if(name&&/^(remove|delete|attached|attachment|video attachment|file attachment)\b/i.test(v)&&v.toLowerCase().indexOf(name.toLowerCase())>=0)exact=true;
      if(/^(remove (?:attachment|file|video|video file)|delete attachment|remove attached (?:file|video)|attached (?:file|video)|video attached|attachment preview|video attachment|attached video preview)(?:$|[,: ]+)/i.test(v))chip=true;
      if(/^(uploading|uploading (?:file|video)|processing (?:file|video)|upload in progress)(?:[ .…]|$)/i.test(v))uploading=true;
      if(/unsupported file type|video (?:uploads?|attachments?) (?:are )?not supported|can't upload (?:this )?video|cannot upload (?:this )?video|file upload failed|video upload failed|file too large|upload limit reached/i.test(v))unsupported=true;
    });
    if(/(?:^|\/)(?:remove_attachment|attachment_remove|attachment_preview|attached_file|video_attachment)$/i.test(id))chip=true;
    if(/(?:^|\/)(?:upload_progress|attachment_progress|file_upload_progress)$/i.test(id))uploading=true;
  });
  return {confirmed:exact||!!(selected&&chip),chip:chip||exact,uploading:uploading,unsupported:unsupported};
}
function videoStagePath(chunk){
  var id=String(chunk.id||"").replace(/[^A-Za-z0-9-]/g,"").slice(0,45);
  var j=String(files.getName(job)).replace(/[^A-Za-z0-9-]/g,"").slice(0,30);
  if(!id||!j||!files.isFile(chunk.file))fail("Video chunk unavailable");
  // Unique name makes exact DocumentsUI selection safe, even after recovery.
  var name="InfoReel_"+j+"_"+id+".mp4",out="/sdcard/Download/"+name;
  if(files.isFile(out))files.remove(out);
  files.ensureDir("/sdcard/Download/");files.copy(chunk.file,out);if(!files.isFile(out)||Number(new java.io.File(out).length())!==Number(new java.io.File(chunk.file).length()))fail("Could not stage video in Download; check storage access");
  try{media.scanFile(out);}catch(e){}
  return {path:out,name:name};
}
function videoRemoveStage(staged){
  if(staged&&/^\/sdcard\/Download\/InfoReel_[A-Za-z0-9_-]+\.mp4$/.test(staged.path))try{files.remove(staged.path);media.scanFile(staged.path);}catch(e){}
}
function videoTargetedShare(staged){
  // Direct Android intent is a fallback if provider's attachment menu cannot
  // be reached. Only the user-selected app/package receives the authorized clip.
  try{
    var I=android.content.Intent,intent=new I(I.ACTION_SEND),uri=app.getUriForFile(staged.path);
    intent.setType("video/mp4");intent.putExtra(I.EXTRA_STREAM,uri);
    intent.setClipData(android.content.ClipData.newRawUri(staged.name,uri));
    intent.setPackage(active.pkg);intent.addFlags(I.FLAG_GRANT_READ_URI_PERMISSION|I.FLAG_ACTIVITY_NEW_TASK);
    context.startActivity(intent);return true;
  }catch(e){return false;}
}
function videoWaitAttachment(staged,selected){
  return waitFor(function(){
    checkpoint();
    if(videoPickerIsActive()||!providerAvailable()||!editor())return false;
    var evidence=videoAttachmentState(providerNodes(false),staged.name,selected);
    if(evidence.unsupported)fail(active.name+" rejected this video attachment");
    return evidence.confirmed&&!evidence.uploading;
  },45000,"Video attachment not verified in "+active.name,600);
}
function videoAttachActual(staged,route){
  freshChat();checkpoint();
  if(videoPickerIsActive())fail("A file picker is already open; close it and retry safely");
  var baseline=videoAttachmentState(providerNodes(false),staged.name,true);
  if(baseline.chip)fail("Composer already contains an attachment; open an empty chat and retry");
  if(route==="share"){
    if(!videoTargetedShare(staged))fail(active.name+" does not accept a video share intent");
    return videoWaitAttachment(staged,true);
  }
  var btn=videoAttachButton(providerNodes(false),editor());
  // If no accessible composer control, try targeted Android sharing. Never guess coordinates.
  if(!btn||!tap(btn)){
    if(!videoTargetedShare(staged))fail(active.name+" video attachment control unavailable in this window");
    return videoWaitAttachment(staged,true);
  }
  var fileAction=null;
  try{
    fileAction=waitFor(function(){checkpoint();if(videoPickerIsActive())return "picker";return videoFileMenu(providerNodes(false))||false;},7000,"No provider file-upload action",400);
  }catch(e){checkpoint();fail("Provider attachment menu has no accessible Files/Upload action; try another provider or API");}
  if(fileAction!=="picker"&&!tap(fileAction))fail("Could not open selected provider file picker");
  waitFor(function(){checkpoint();return videoPickerIsActive();},12000,"Android file picker unavailable",400);
  if(!videoSelectExactFile(staged.name))fail("Exact staged video not found in Android picker; no other file selected");
  sleep(500);videoPickerConfirmSelection();
  return videoWaitAttachment(staged,true);
}
function videoRestoreAfterPicker(staged){
  var w=providerWindow();
  if(getProviderWindowMode()==="floating"&&w&&w.state==="full"&&!windowSession.fallback){
    // Existing floating controller does the launch/restore and safe normal fallback.
    // Re-verify the attachment afterwards; a relaunch must never send text alone.
    ensureProviderWindow();
    videoWaitAttachment(staged,true);
  }
}
function videoSendAttachedPrompt(staged,prompt){
  if(videoPickerIsActive()||!providerAvailable()||!editor())fail("Provider composer not ready");
  var state=videoAttachmentState(providerNodes(false),staged.name,true);
  if(!state.confirmed||state.uploading||state.unsupported)fail("Video attachment no longer verified; prompt not sent");
  var ed=editor();if(!ed||!ed.setText(prompt))fail("Video analysis prompt rejected");
  var button=waitFor(function(){
    checkpoint();if(videoPickerIsActive()||!providerAvailable())return false;
    var proof=videoAttachmentState(providerNodes(false),staged.name,true);
    if(proof.unsupported)fail("Provider rejected video; prompt not sent");
    if(!proof.confirmed||proof.uploading)return false;
    var b=match(active.send);return b&&videoEnabled(b)?b:false;
  },25000,"Video attachment/send not ready; prompt not sent",500);
  if(!tap(button))fail("Video prompt send failed");
}
function videoAppResponse(raw,id,request){
  return videoJsonRead(raw,function(p){
    if(!p||p.analysis_id!==id||p.request_id!==request)return null;
    if(p.media_received===false)return {missing:true};
    if(p.media_received!==true||typeof p.summary!=="string"||!p.summary.trim()||p.summary==="..."||!Array.isArray(p.shots)||!p.shots.length)return null;
    if(!p.shots.every(function(x){return x&&typeof x.visual==="string"&&x.visual.trim()&&x.visual!=="specific visible action"&&typeof x.start==="number"&&typeof x.end==="number"&&x.end>x.start;}))return null;
    return p;
  });
}
function videoReadAppResponse(chunk,record,timeout){
  var copiedAt=0;
  resetWindowPolling();
  return waitFor(function(){
    checkpoint();if(videoPickerIsActive()||!providerPollReady())return false;
    var list=providerNodes(true),arr=list.map(label),r=null;
    for(var i=arr.length-1;i>=0;i--){r=videoAppResponse(arr[i],chunk.id,record.request_id);if(r)break;}
    if(!r)r=videoAppResponse(arr.join("\n"),chunk.id,record.request_id)||videoAppResponse(arr.join(" "),chunk.id,record.request_id);
    if(r&&r.missing)fail(active.name+" reports that the uploaded video cannot be analyzed");
    if(r)return r;
    // If response text is not accessible, use provider's actual Copy action after
    // streaming stops; stale/unrelated clipboard content is rejected by nonce.
    var stop=match(active.stop);
    if(!stop&&Date.now()-copiedAt>12000){
      var copy=videoFindNamed(providerNodes(false),/^(copy response|copy code|copy text|copy|जवाब कॉपी करें)$/i,null);
      if(copy){copiedAt=Date.now();if(tap(copy)){sleep(350);r=videoAppResponse(videoClipboard(),chunk.id,record.request_id);
        if(r&&r.missing)fail("Provider could not analyze the actual video");if(r)return r;}}
    }
    return false;
  },timeout||240000,"Video analysis response not accessible or incomplete; retry or use another mode",1100);
}
function videoAppAnalyze(chunk,key,route){
  var previous=active,path=job+"/video_analysis/app_attempt_"+("0"+chunk.index).slice(-2)+".json",rec=readJson(path,null),stage=null;
  active=PROVIDERS[key];resetProviderWindowSession();
  try{
    // Recovery re-reads an already sent request before allowing a new upload.
    if(rec&&rec.analysis_id===chunk.id&&rec.provider===key&&(rec.state==="sent"||rec.state==="dispatching")){
      phase("AI analyzing video — recovering previously sent request");
      if(!providerAvailable())ensureProviderWindow();
      var recovered=videoReadAppResponse(chunk,rec,45000);
      save(job+"/video_analysis/app_"+("0"+chunk.index).slice(-2)+".json",JSON.stringify(recovered));
      var result=videoHelper("analyze",[String(chunk.index),"app"]);
      rec.state="accepted";save(path,JSON.stringify(rec));videoRemoveStage(rec.stage);return result;
    }
    phase("Uploading actual video to "+active.name);
    stage=videoStagePath(chunk);
    var req=chunk.id+"-"+Date.now()+"-"+Math.floor(Math.random()*1000000);
    rec={analysis_id:chunk.id,request_id:req,provider:key,stage:stage,state:"prepared"};
    save(path,JSON.stringify(rec));
    videoAttachActual(stage,route);
    videoRestoreAfterPicker(stage);
    rec.state="attached";save(path,JSON.stringify(rec));
    var p=videoHelper("analysis_prompt",[String(chunk.index)]).prompt+
      "\nAPP UPLOAD CHECK: You must be able to inspect the actual attached video AND its available audio, not only the filename, prompt or OCR. "+
      "Add top-level request_id exactly "+JSON.stringify(req)+" and media_received boolean to the required JSON. "+
      "If the video is absent, unsupported, inaccessible, or only a static preview is available, return analysis_id and request_id with media_received:false. "+
      "Otherwise set media_received:true and return the complete requested timestamped scene analysis; never invent unseen footage.";
    // Mark dispatch before tap so a crash cannot silently duplicate a sent upload.
    rec.state="dispatching";save(path,JSON.stringify(rec));
    videoSendAttachedPrompt(stage,p);
    rec.state="sent";save(path,JSON.stringify(rec));
    phase("AI analyzing video in "+active.name+" · waiting for actual response");
    var candidate=videoReadAppResponse(chunk,rec,240000);
    save(job+"/video_analysis/app_"+("0"+chunk.index).slice(-2)+".json",JSON.stringify(candidate));
    var accepted=videoHelper("analyze",[String(chunk.index),"app"]);
    rec.state="accepted";save(path,JSON.stringify(rec));videoRemoveStage(stage);return accepted;
  }finally{active=previous;resetProviderWindowSession();}
}
function resetVideoAppAttempt(chunk){
  var p=job+"/video_analysis/app_attempt_"+("0"+chunk.index).slice(-2)+".json";
  var rec=readJson(p,null);if(rec)videoRemoveStage(rec.stage);files.remove(p);
}

function videoScriptAppResponse(raw,tag,hash,request){
  return videoJsonRead(raw,function(p){
    return p&&p.script_request_id===request?videoValidScript(p,tag,hash):null;
  });
}
function videoReadScriptApp(tag,hash,request,timeout){
  var copiedAt=0;
  return waitFor(function(){
    checkpoint();if(videoPickerIsActive()||!providerPollReady())return false;
    var arr=providerNodes(true).map(label),p=null;
    for(var i=arr.length-1;i>=0;i--){p=videoScriptAppResponse(arr[i],tag,hash,request);if(p)return p;}
    p=videoScriptAppResponse(arr.join("\n"),tag,hash,request)||videoScriptAppResponse(arr.join(" "),tag,hash,request);
    if(p)return p;
    if(!match(active.stop)&&Date.now()-copiedAt>12000){
      var n=videoFindNamed(providerNodes(false),/^(copy response|copy code|copy text|copy|जवाब कॉपी करें)$/i,null);
      if(n){copiedAt=Date.now();if(tap(n)){sleep(300);p=videoScriptAppResponse(videoClipboard(),tag,hash,request);if(p)return p;}}
    }
    return false;
  },timeout||180000,"Script JSON not accessible through provider window",1000);
}
