// InfoReel 5.1 Creator Director. Isolated from original news/card/reference modes.
var CREATOR_STYLES=["auto","witty","story","cinematic","serious","explainer","highlights","party"];
var CREATOR_CAMERAS=["static","push","pull","pan","track","parallax"];
var CREATOR_GRADES=["neutral","cinematic","warm","cool","vivid","mono"];
var CREATOR_EFFECTS=["none","motion_blur","glow","glitch","stabilize","interpolate","perspective","speed_ramp"];
var CREATOR_TRANSITIONS=["cut","fade","flash","wipe","whip"];
var CREATOR_VISUALS=["source","ai","split","background","cutout"];
var CREATOR_SFX=["none","whoosh","boom","alert","cash"];
var CREATOR_MOODS=["none","upbeat","cinematic","calm","tense","tech"];
function creatorMode(x){return !!(x&&(x.video_mode==="creator"||x.mode==="creator"));}
function creatorSettings(cfg){
  while(true){
    var c=sheet("Creator · creative direction",[
      "Personality: "+cfg.creator_style,"Narration language: "+cfg.creator_language,
      "Visuals: "+(cfg.creator_visuals==="hybrid"?"Motion Hybrid (AI + source)":"Source-only creator"),
      "Authorized local BGM/SFX: "+(cfg.creator_audio?"On":"Off"),
      "Phone-safe rendering: "+(cfg.creator_heavy?"Advanced interpolation allowed":"On"),
      "Source framing: "+(cfg.allow_crop?"Authorized dynamic crop":"Preserve entire source"),
      "Beat alignment: "+(cfg.creator_beat_sync!==false?"Auto":"Off"),
      "Back"]);
    if(c<0||c===7)return;
    if(c===6)cfg.creator_beat_sync=cfg.creator_beat_sync===false;
    if(c===0){var a=sheet("Creator personality",["Auto — choose from video","Witty / Western Gen-Z","Story / human interest","Cinematic","Serious / neutral","Explainer","Highlights","Dance / Party — Bold Gen-Z Banter"]);if(a>=0)cfg.creator_style=CREATOR_STYLES[a];}
    if(c===1){var l=sheet("Narration language",["Hindi / natural Hinglish (Devanagari)","English / Western slang"]);if(l>=0)cfg.creator_language=["hinglish","english"][l];}
    if(c===2){var v=sheet("Visual strategy",["Source-only: no AI art","Motion Hybrid: relevant AI illustrations + source"]);if(v>=0)cfg.creator_visuals=["source","hybrid"][v];}
    if(c===3){
      if(cfg.creator_audio)cfg.creator_audio=false;
      else if(dialogs.confirm("Local authorized audio only","Use only music and sound effects you own or are licensed to include from NewsReel/assets. No external music download. Local license/credit must be preserved.")){
        var credit=dialogs.rawInput("Audio credit / license (required)","Original / authorized local assets");
        if(credit!==null&&String(credit).trim()){cfg.creator_audio=true;cfg.creator_audio_credit=String(credit).trim().slice(0,300);}
      }
    }
    if(c===4){if(cfg.creator_heavy)cfg.creator_heavy=false;else if(dialogs.confirm("Advanced interpolation","Motion interpolation is expensive on Android. Enable only on a capable device; phone-safe mode remains recommended."))cfg.creator_heavy=true;}
    if(c===5){if(cfg.allow_crop)cfg.allow_crop=false;else if(dialogs.confirm("Authorize creative crop","Only crop authorized footage where it does not obscure required attribution or alter the meaning. The full-frame option remains available."))cfg.allow_crop=true;}
  }
}
function creatorVoiceSnapshot(cfg,v){
  if(!creatorMode(cfg)||cfg.creator_language!=="english")return v;
  var out={};Object.keys(v).forEach(function(k){out[k]=v[k];});
  out.narration_language="english";
  if(!/^en-/i.test(String(out.edge_voice||"")))out.edge_voice="en-US-GuyNeural";
  return out;
}
function creatorPrefix(s,i){return job+"/creator_"+("0"+(s.original_id||i+1)).slice(-2);}
function creatorImageSig(p,s,cfg){return JSON.stringify([p.source_sha256,s.visual_prompt,cfg.provider]);}
function creatorImportImage(p,i,cfg){
  var s=p.scenes[i],prefix=creatorPrefix(s,i);
  if(!dialogs.confirm("Use authorized conceptual visual","Select an original or licensed illustration relevant to this scene. It will be labeled as an illustration, not authentic reference footage."))return false;
  var picked=pickGallery("image",job+"/creator_gallery_"+Date.now()+".img");
  if(!picked)return false;
  try{
    var img=images.read(picked);if(!img){toast("Unreadable image");return false;}
    var temp=prefix+".replacement.png";
    try{if(img.getWidth()<64||img.getHeight()<64){toast("Image too small");return false;}images.save(img,temp,"png",100);}
    finally{img.recycle();}
    if(!files.isFile(temp)||Number(new java.io.File(temp).length())<1000){toast("Image save failed");return false;}
    clearImage(prefix);android.system.Os.rename(temp,prefix+".png");
    save(prefix+".image.sig",creatorImageSig(p,s,cfg));save(prefix+".creator.provenance.json",JSON.stringify({kind:"authorized_illustration"}));
    videoInvalidateApproval();return true;
  }finally{files.remove(picked);}
}
function creatorGenerateImage(p,i,cfg){
  var s=p.scenes[i],prefix=creatorPrefix(s,i),prev=active;
  if(typeof s.visual_prompt!=="string"||s.visual_prompt.trim().length<12)fail("Creator visual prompt is missing");
  // Preserve the downloaded original, including provider attribution. Do not run legacy generated-image cropping.
  clearImage(prefix);active=PROVIDERS[cfg.provider];PANEL=null;
  try{
    checkpoint();setBadge("ART "+(i+1));phase("Generating relevant conceptual Creator image "+(i+1));
    var prompt={line:s.line,visual:s.visual_prompt,creator_image:true,type:"idea",caption_en:"",logos:[]};
    var got=pictureAttempt(prompt,i,prefix,files.getName(job),false,1,p);
    if(!got||!files.isFile(got))fail("No Creator image downloaded");
    var img=images.read(got);if(!img)fail("Downloaded Creator image unreadable");
    try{if(img.getWidth()<64||img.getHeight()<64)fail("Creator image too small");}finally{img.recycle();}
    save(prefix+".image.sig",creatorImageSig(p,s,cfg));
    save(prefix+".creator.provenance.json",JSON.stringify({kind:"generated",provider:cfg.provider}));
    videoInvalidateApproval();return true;
  }finally{PANEL=null;active=prev;}
}
function creatorMatte(p,i,cfg){
  if(!dialogs.confirm("Authorized aligned subject matte","Provide a black-background, white-subject mask aligned with the source. A video matte must cover the complete source timeline. Do not use a mask to remove required source attribution."))return false;
  var path=dialogs.rawInput("Full path to matte PNG/JPG/MP4","/sdcard/Download/");
  if(path===null)return false;path=String(path).trim();
  if(!files.isFile(path)||!(/\.(png|jpg|jpeg|mp4)$/i.test(path))){toast("Invalid matte file");return false;}
  var prefix=creatorPrefix(p.scenes[i],i),ext=path.toLowerCase().match(/\.(png|jpg|jpeg|mp4)$/)[1];if(ext==="jpeg")ext="jpg";
  var target=prefix+".matte."+ext;
  if(path!==target){var tmp=target+".part";files.copy(path,tmp);if(!files.isFile(tmp)){toast("Matte copy failed");return false;}android.system.Os.rename(tmp,target);}
  [".matte.png",".matte.jpg",".matte.mp4"].forEach(function(x){if(prefix+x!==target)files.remove(prefix+x);});
  cfg.allow_creator_matte=true;save(job+"/job_settings.json",JSON.stringify(cfg));videoInvalidateApproval();return true;
}
function creatorEnsureVisuals(p){
  var cfg=readJson(job+"/job_settings.json",{});if(!creatorMode(cfg))return;
  for(var i=0;i<p.scenes.length;i++){
    checkpoint();var s=p.scenes[i],kind=s.visual_kind||"source";if(kind==="source")continue;
    var prefix=creatorPrefix(s,i),generated=sceneImagePath(prefix),sig=creatorImageSig(p,s,cfg);
    if(!generated||readJson(prefix+".creator.provenance.json",null)===null||!files.isFile(prefix+".image.sig")||files.read(prefix+".image.sig")!==sig){
      var failure="",refused=false;
      try{creatorGenerateImage(p,i,cfg);}catch(e){
        checkpoint();failure=sanitizeLog(e).slice(0,170);refused=/refus|policy|guideline/i.test(failure);dialogs.alert("Creator image unavailable",failure);
      }
      while(!sceneImagePath(prefix)||!files.isFile(prefix+".image.sig")||files.read(prefix+".image.sig")!==sig){
        var options=refused?["Use authorized illustration from gallery","Use source footage instead","Pause / resume"]:["Retry selected AI image","Use authorized illustration from gallery","Use source footage instead","Pause / resume"];
        var a=sheet("Creator scene "+(i+1)+" visual pending",options);if(a<0)pauseReference("Creator visual pending");
        if(!refused&&a===0){try{creatorGenerateImage(p,i,cfg);}catch(e){checkpoint();failure=sanitizeLog(e);refused=/refus|policy|guideline/i.test(failure);dialogs.alert("Image unavailable",failure.slice(0,170));}continue;}
        if(refused?a===0:a===1){if(creatorImportImage(p,i,cfg))break;continue;}
        if(refused?a===1:a===2){s.visual_kind="source";videoSavePlan(p);break;}
        pauseReference("Creator illustration pending");
      }
    }
    if(s.visual_kind==="cutout"&&![".matte.png",".matte.jpg",".matte.mp4"].some(function(x){return files.isFile(prefix+x);})){
      if(!creatorMatte(p,i,cfg))pauseReference("Creator cutout matte pending");
    }
  }
}
function creatorSelect(items,title,old){
  var a=sheet(title,items);return a>=0?items[a]:old;
}
function creatorEditScene(p,i,t){
  var s=p.scenes[i],cfg=readJson(job+"/job_settings.json",{}),info=readJson(job+"/video_source.json",{});
  while(true){
    var prefix=creatorPrefix(s,i),items=[
      "Trim source interval "+s.source_start+"–"+s.source_end+"s",
      "Visual source: "+(s.visual_kind||"source"),"Camera: "+(s.camera||"static"),
      "Color grade: "+(s.grade||"neutral"),"Effect: "+(s.effect||"none"),
      "Entry transition: "+(s.transition||"cut"),"Narrative punchline: "+(s.punch||"None"),
      "Sound cue: "+(s.sfx||"none"),"Framing: "+(s.fit||"fit"),
      "Playback speed: "+(s.speed||"auto"),"Edit narration","Play scene narration","Play actual preview",
      "Regenerate selected AI visual","Replace illustration from gallery","Edit visual prompt",
      "Select subject matte (cutout)","Move earlier","Move later","Reset scene from original plan","Back"];
    var a=sheet("Creator scene "+(i+1),items);if(a<0||a===20)return false;
    if(a===0){
      var v=sliderSheet("Source trim",[{label:"Start",min:0,max:info.duration,step:.04,value:s.source_start},{label:"End",min:0,max:info.duration,step:.04,value:s.source_end}]);
      if(!v)continue;if(v[1]-v[0]<.04||v[1]>info.duration+.001){toast("Invalid trim");continue;}s.source_start=v[0];s.source_end=v[1];
    }else if(a===1){
      var choices=cfg.creator_visuals==="hybrid"?CREATOR_VISUALS:["source"],k=creatorSelect(choices,"Visual source",s.visual_kind||"source");
      if(k!=="source"&&(!s.visual_prompt||s.visual_prompt.length<12)){var prompt=dialogs.rawInput("Conceptual visual prompt","");if(prompt===null||String(prompt).trim().length<12)continue;s.visual_prompt=String(prompt).trim().slice(0,1000);}
      if(k==="cutout"&&!creatorMatte(p,i,cfg))continue;s.visual_kind=k;
    }else if(a===2)s.camera=creatorSelect(CREATOR_CAMERAS,"Camera movement",s.camera||"static");
    else if(a===3)s.grade=creatorSelect(CREATOR_GRADES,"Color grade",s.grade||"neutral");
    else if(a===4)s.effect=creatorSelect(CREATOR_EFFECTS,"Editorial effect",s.effect||"none");
    else if(a===5)s.transition=creatorSelect(CREATOR_TRANSITIONS,"Entry transition",s.transition||"cut");
    else if(a===6){var n=dialogs.rawInput("Short narrative punchline (blank = none)",s.punch||"");if(n===null)continue;s.punch=String(n).trim().slice(0,32);}
    else if(a===7){s.sfx=creatorSelect(CREATOR_SFX,"Authorized local sound cue",s.sfx||"none");var q=sliderSheet("Cue position",[{label:"Scene %",min:0,max:100,step:5,value:100*(t&&t.scenes&&t.scenes[i]&&typeof t.scenes[i].sfx_at==="number"?t.scenes[i].sfx_at:.15)}]);if(q){s.sfx_at=q[0]/100;delete s._sfx_at_notice;}}
    else if(a===8){
      var f=sheet("Framing",["Fit entire source","Blurred background with full source","Authorized fill/crop"]);
      if(f<0)continue;if(f===2&&!cfg.allow_crop){if(!dialogs.confirm("Authorize crop","Only crop authorized footage; retain attribution and context."))continue;cfg.allow_crop=true;save(job+"/job_settings.json",JSON.stringify(cfg));}
      if(f===2){var z=sliderSheet("Subject focus",[{label:"X",min:0,max:1,step:.05,value:s.focus_x==null?.5:s.focus_x},{label:"Y",min:0,max:1,step:.05,value:s.focus_y==null?.5:s.focus_y}]);if(!z)continue;s.focus_x=z[0];s.focus_y=z[1];}s.fit=["fit","blur","fill"][f];
    }else if(a===9){var sp=sheet("Playback",["Auto","0.75x","1x","1.25x","1.5x"]);if(sp<0)continue;s.speed=["auto",.75,1,1.25,1.5][sp];}
    else if(a===10){if(videoEditLine(p,i))return true;continue;}
    else if(a===11){var voice=sceneAudioPath(sceneBase(i));if(voice)viewMedia(voice,"Return to Creator scene");continue;}
    else if(a===12){creatorEnsureVisuals(p);var pr=videoHelper("shot_preview",[String(i+1)],300000);viewMedia(pr.path,"Return to Creator scene");continue;}
    else if(a===13){if(s.visual_kind==="source"){toast("Select AI visual first");continue;}try{creatorGenerateImage(p,i,cfg);return true;}catch(e){dialogs.alert("Generation unavailable",sanitizeLog(e));continue;}}
    else if(a===14){if(s.visual_kind==="source"){toast("Select AI visual first");continue;}if(creatorImportImage(p,i,cfg))return true;continue;}
    else if(a===15){var np=dialogs.rawInput("Original conceptual illustration prompt",s.visual_prompt||"");if(np===null||String(np).trim().length<12)continue;s.visual_prompt=String(np).trim().slice(0,1000);}
    else if(a===16){if(cfg.creator_visuals!=="hybrid"){toast("Enable Motion Hybrid in new Creator job");continue;}if(!creatorMatte(p,i,cfg))continue;}
    else if(a===17||a===18){var j=i+(a===17?-1:1);if(j<0||j>=p.scenes.length)continue;var other=p.scenes[j];p.scenes[j]=s;p.scenes[i]=other;clearVoice(sceneBase(i));clearVoice(sceneBase(j));}
    else if(a===19){var origin=readJson(job+"/video_original_plan.json",{}),base=(origin.scenes||[]).filter(function(x){return x.original_id===s.original_id;})[0];if(!base)continue;var line=s.line;p.scenes[i]=JSON.parse(JSON.stringify(base));p.scenes[i].line=line;}
    videoSavePlan(p);return true;
  }
}
