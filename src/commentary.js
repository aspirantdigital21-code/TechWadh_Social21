// 5.0: Isolated source-only video workflow. No image generation or reference-panel stages.
var VIDEO_MODES = [
  ["auto","Auto — AI selects style"],["commentary","Commentary"],["explainer","Explainer"],
  ["news","Neutral News Report"],["storytelling","Storytelling"],["reaction","Voice-only Reaction"],
  ["educational","Educational"],["breakdown","Detailed Breakdown"],["documentary","Documentary"],
  ["fact_check","Fact Check / verification limits"],["comedy","Observational Comedy"],["highlights","Highlights"],
  ["creator","Creator Director — Western Gen-Z / Motion Hybrid"]
];
function isVideoJob(dir){return !!(dir&&readJson(dir+"/input.json",{}).video_commentary);}
function videoAiSettings(){
  var path=C.root+"/assets/video_ai.json", cfg=readJson(path,{model:"gemini-2.5-flash",api_key:""});
  while(true){
    var a=sheet("Gemini video analysis API",["API key: "+(cfg.api_key?"SET":"NOT SET"),"Video-capable model: "+cfg.model,"Save / back"]);
    if(a<0)return false;
    if(a===0){
      var k=dialogs.rawInput("Gemini API key (blank removes it). Kept locally; never share backups.", "");
      if(k!==null)cfg.api_key=String(k).trim();
    }
    if(a===1){
      var m=dialogs.rawInput("Video-capable Gemini API model",cfg.model);
      if(m!==null&&/^gemini-[A-Za-z0-9._-]+$/.test(String(m).trim()))cfg.model=String(m).trim();
    }
    if(a===2){files.ensureDir(C.root+"/assets/");save(path,JSON.stringify(cfg));return !!cfg.api_key;}
  }
}
function videoAnalysisLabel(cfg,ai){
  if(cfg.analysis_method==="api")return "Automatic Gemini API"+(ai&&ai.api_key?"":" (key required)");
  if(cfg.analysis_method==="manual")return "Manual "+PROVIDERS[cfg.provider].name+" video attachment + JSON";
  return "Automatic "+PROVIDERS[cfg.provider].name+" app (no API key)";
}
function configureCommentary(){
  var last=readJson(C.root+"/assets/last_video_job.json",{});
  var cfg={length:LENGTHS[last.length_index==null?1:last.length_index]||LENGTHS[1],provider:PROVIDERS[last.provider]?last.provider:"gemini",
    video_mode:VIDEO_MODES.some(function(m){return m[0]===last.video_mode;})?last.video_mode:"commentary",
    provider_window:last.provider_window==="full"?"full":"floating",analysis_method:last.app_mode_version===1&&["app","api","manual"].indexOf(last.analysis_method)>=0?last.analysis_method:"app",video_route:"picker",
    reference_mode:"off",captions:true,allow_crop:false,source_volume:0,
    creator_style:CREATOR_STYLES.indexOf(last.creator_style)>=0?last.creator_style:"auto",
    creator_visuals:last.creator_visuals==="hybrid"?"hybrid":"source",
    creator_language:last.creator_language==="english"?"english":"hinglish",
    creator_audio:false,creator_heavy:false,creator_beat_sync:true,show_technical_labels:false};
  while(true){
    var vc=loadVoiceCfg(), ai=readJson(C.root+"/assets/video_ai.json",{});
    var c=sheet(creatorMode(cfg)?"Creator Director":"Video Commentary · source-only",[
      "Content mode: "+cfg.video_mode,"Target duration: ~"+cfg.length.sec+"s",
      "AI provider: "+PROVIDERS[cfg.provider].name,
      "Video analysis: "+videoAnalysisLabel(cfg,ai),
      "Voice: "+vc.engine+" · "+vc.voice_speed+"×","Provider window: "+cfg.provider_window,
      "Captions: "+(cfg.captions?"On":"Off"),creatorMode(cfg)?"Creator settings: "+cfg.creator_style+" / "+cfg.creator_visuals:"Source framing: Fit by default; no AI / web images",
      "Start / select source","Studio approval / intro: "+studioSummary(studioDefaults())]);
    if(c<0)return null;
    if(c===0){var m=sheet("Commentary modes",VIDEO_MODES.map(function(x){return x[1];}));if(m>=0){cfg.video_mode=VIDEO_MODES[m][0];if(creatorMode(cfg))creatorSettings(cfg);}}
    if(c===1){var n=sheet("Approximate narration duration",LENGTHS.map(function(x){return "~"+x.sec+"s";}));if(n>=0)cfg.length=LENGTHS[n];}
    if(c===2){var p=sheet("Video / script AI provider",["ChatGPT app (video upload if supported)","Gemini app (recommended for actual video)"]);if(p>=0)cfg.provider=p===0?"chatgpt":"gemini";}
    if(c===3){var a=sheet("Analyze actual video",["Automatic selected app — no API key (recommended)","Automatic Gemini API (requires key; quota may apply)","Manual video attachment in selected app","Configure Gemini API key / model"]);if(a>=0&&a<3)cfg.analysis_method=["app","api","manual"][a];if(a===3)videoAiSettings();}
    if(c===4)voiceSettingsMenu();
    if(c===5){var w=sheet("Provider window",["Automatic floating","Full screen"]);if(w>=0)cfg.provider_window=w===0?"floating":"full";}
    if(c===6)cfg.captions=!cfg.captions;
    if(c===7&&creatorMode(cfg))creatorSettings(cfg);
    else if(c===7)dialogs.alert("Source-only visuals","Only footage from the imported video. Original sound is muted by default. Fit preserves the full frame; optional authorized crop and blur may be selected during review. Source attribution remains.");
    if(c===9)studioSettingsMenu();
    if(c===8){
      if(cfg.analysis_method==="api"&&!readJson(C.root+"/assets/video_ai.json",{}).api_key){
        var a2=sheet("Automatic video analysis needs a key",["Set Gemini API key","Use automatic app instead","Use manual attachment instead","Back"]);
        if(a2===0)videoAiSettings();if(a2===1)cfg.analysis_method="app";if(a2===2)cfg.analysis_method="manual";continue;
      }
      save(C.root+"/assets/last_video_job.json",JSON.stringify({length_index:LENGTHS.indexOf(cfg.length),provider:cfg.provider,provider_window:cfg.provider_window,video_mode:cfg.video_mode,analysis_method:cfg.analysis_method,app_mode_version:1,creator_style:cfg.creator_style,creator_visuals:cfg.creator_visuals,creator_language:cfg.creator_language}));
      cfg.studio=studioDefaults();return cfg;
    }
  }
}
function videoHelper(action,args,timeout){
  // Separate result files prevent late helper results from a different stage being consumed.
  var out=job+"/video_result_"+action+".json";
  var result=runHelper("commentary.py",[action,job,out].concat(args||[]),out,timeout||180000);
  if(!result||result.status!=="OK")fail(result&&result.error||"Video workflow helper failed; resume safely");
  return result.data;
}
function chooseVideoInput(){
  while(true){
    checkpoint();
    var c=sheet("Choose authorized video",["Public video URL (X / Instagram / YouTube / Facebook / supported sites)","Android gallery / video picker","Manual local video path"]);
    if(c<0)pauseReference("Video source not selected");
    var inp={kind:["url","gallery","local"][c],rights_confirmed:false,allow_source_audio:false};
    if(c===0){
      var link=dialogs.rawInput("Public video URL","");
      if(link===null)continue;
      link=String(link).trim();
      if(!isHttpUrl(link)){toast("Invalid URL — select again");continue;}
      inp.url=link;
    }else if(c===1){
      var picked=pickGallery("video",job+"/video_gallery.mp4");
      if(!picked)continue;
      inp.path=picked;
    }else{
      var path=dialogs.rawInput("Local video path","/sdcard/Download/");
      if(path===null)continue;
      path=String(path).trim();
      if(!files.isFile(path)){toast("Invalid video path — select again");continue;}
      inp.path=path;
    }
    if(!dialogs.confirm("Confirm video authorization","Use footage you own, have permission/license to edit and upload, or can otherwise lawfully use. Public availability is not permission. Required source credits/marks must remain."))continue;
    inp.rights_confirmed=true;
    var credit=dialogs.rawInput("Required source credit (creator / license / source name)",c===0?inp.url:files.getName(inp.path));
    if(credit===null||!String(credit).trim())continue;
    inp.credit=String(credit).trim();
    if(c===0){
      inp.authorized_url_audio=dialogs.confirm("Include URL speech audio for analysis?","Only enable if the source contains no protected music and you are authorized to download and analyze its audio. Otherwise import visuals only. URL audio is never mixed into output.");
    }else{
      inp.allow_source_audio=dialogs.confirm("Allow original local audio in mix?","Optional. Enable only if you are authorized to include all audio in the final reel. Default narration-only.");
    }
    save(job+"/video_input.json",JSON.stringify(inp,null,2));
    return inp;
  }
}
// INFOREEL_JSON_FIX_V1
// Strict JSON first. Repair only ambiguous quotes/control chars INSIDE a string,
// then require JSON.parse and the original job/chunk/schema checks to pass.
var videoJsonLastError = "";
function videoJsonClosing(s,i,role,container){
  var tail=s.slice(i+1).replace(/^\s+/,""),n=tail.charAt(0);
  if(role==="key")return n===":";
  if(n==="}"||n==="]")return n===(container==="{"?"}":"]");
  if(n!==",")return false;
  var rest=tail.slice(1).replace(/^\s+/,"");
  if(container==="{")return /^"(?:[^"\\]|\\.)*"\s*:/.test(rest);
  return /^(?:"|\{|\[|-?\d|true\b|false\b|null\b)/.test(rest);
}
function videoJsonScan(s,start,repair){
  var stack=[],out="",inside=false,escape=false,role="",prev="";
  var limit=Math.min(s.length,start+300000);
  for(var i=start;i<limit;i++){
    var c=s.charAt(i);
    if(inside){
      if(escape){out+=c;escape=false;continue;}
      if(c==="\\"){out+=c;escape=true;continue;}
      if(c==='"'){
        if(!repair||videoJsonClosing(s,i,role,stack[stack.length-1])){
          inside=false;out+=c;prev='"';
        }else out+='\\"';
      }else if(repair&&c.charCodeAt(0)<32){
        out+="\\u"+("0000"+c.charCodeAt(0).toString(16)).slice(-4);
      }else out+=c;
      continue;
    }
    if(c==='"'){
      role=stack[stack.length-1]==="{"&&(prev==="{"||prev===",")?"key":"value";
      inside=true;out+=c;continue;
    }
    if(c==="{"||c==="[")stack.push(c);
    if(c==="}"||c==="]"){
      if(!stack.length||(stack[stack.length-1]==="{"?c!=="}":c!=="]"))return null;
      stack.pop();out+=c;
      if(!stack.length)return {text:out,end:i};
      prev=c;continue;
    }
    out+=c;if(!/\s/.test(c))prev=c;
  }
  return null;
}
function videoJsonRead(raw,accept){
  var original=String(raw||"").replace(/^\uFEFF/,"").trim(),parsed=false,last="";
  videoJsonLastError="";
  if(!original){videoJsonLastError="Clipboard/file is empty. Copy the full AI response.";return null;}
  if(original.length>400000){videoJsonLastError="Response exceeds 400000 characters. Use a shorter analysis.";return null;}
  // Do not mutate already valid JSON. Only normalize copy formatting if strict input fails.
  function normalize(s){
    return s.replace(/&amp;(?=(?:#(?:91|93|34|123|125)|quot|lbrack|rbrack|lsqb|rsqb);)/gi,"&")
      .replace(/&#(?:91|x5b);|&(?:lbrack|lsqb);/gi,"[")
      .replace(/&#(?:93|x5d);|&(?:rbrack|rsqb);/gi,"]")
      .replace(/&#(?:123|x7b);/gi,"{").replace(/&#(?:125|x7d);/gi,"}")
      .replace(/&quot;|&#(?:34|x22);/gi,'"')
      .replace(/"([A-Za-z0-9]+(?:\\_[A-Za-z0-9]+)+)"(\s*:)/g,function(_,key,colon){return '"'+key.replace(/\\_/g,"_")+'"'+colon;});
  }
  function check(str){
    try{var p=JSON.parse(str);parsed=true;return accept(p)||null;}
    catch(e){last=String(e).slice(0,120);return null;}
  }
  var inputs=[original],normalized=normalize(original);
  if(normalized!==original)inputs.push(normalized);
  for(var v=0;v<inputs.length;v++){
    var s=inputs[v],a=check(s);if(a)return a;
    for(var pass=0;pass<2;pass++){
      var start=s.indexOf("{"),attempt=0;
      while(start>=0&&attempt++<400){
        var o=videoJsonScan(s,start,pass===1);
        if(o){var found=check(o.text);if(found){videoJsonLastError="";return found;}}
        start=s.indexOf("{",start+1);
      }
    }
  }
  videoJsonLastError=(parsed?"No complete matching JSON object. Verify the expected ID and that the full response was copied.":"Invalid or incomplete JSON after safe repair. "+last)+" Received "+original.length+" characters. Use direct clipboard or JSON file import.";
  return null;
}
function videoValidScript(p,tag,hash){
  if(!p||String(p.job)!==String(tag)||p.source_sha256!==hash||!p.title_en||p.title_en==="short accurate title"||!Array.isArray(p.scenes)||p.scenes.length<1||p.scenes.length>16)return null;
  if(!p.scenes.every(function(s){return s&&typeof s.line==="string"&&(p.mode==="creator"?/[A-Za-z\u0900-\u097f]/.test(s.line):/[\u0900-\u097f]/.test(s.line))&&s.line!=="देवनागरी में वॉइस ओवर"&&typeof s.source_start==="number"&&typeof s.source_end==="number"&&s.source_end>s.source_start&&typeof s.reason==="string"&&s.reason!=="why this interval supports the line";}))return null;
  return p;
}
function videoCandidate(raw,tag,hash){
  return videoJsonRead(raw,function(p){return videoValidScript(p,tag,hash);});
}
function parseVideoAnalysis(raw,id){
  return videoJsonRead(raw,function(p){
    return p&&p.analysis_id===id&&Array.isArray(p.shots)&&p.shots.length&&typeof p.summary==="string"&&p.summary.trim()&&p.summary!=="..."?p:null;
  });
}
function videoClipboard(){try{return String(getClip()||"");}catch(e){return "";}}
function openVideoProvider(key){
  var old=active;
  active=PROVIDERS[key];
  resetProviderWindowSession();
  try{freshChat();}catch(e){app.launchPackage(active.pkg);}
  finally{active=old;}
}
// Small, non-blocking return button: the provider stays interactive during attachment/copy.
function videoProviderHandoff(key,reuse){
  var result=threads.disposable(),done=false;
  var w=floaty.rawWindow(<frame id="root" bg="#00000000"/>);
  try{
    ui.run(function(){
      var b=new android.widget.Button(context);b.setText("Return to InfoReel");
      b.setOnClickListener(new android.view.View.OnClickListener({onClick:function(){if(!done){done=true;result.setAndNotify(true);}}}));
      w.root.addView(b);w.setSize(Math.round(190*density),Math.round(56*density));w.setPosition(12,Math.round(device.height*.72));
    });
    if(reuse){app.launchPackage(PROVIDERS[key].pkg);}else openVideoProvider(key);result.blockedGet();
  }finally{w.close();}
}
// INFOREEL_JSON_INPUT_FIX_V2
function videoChooseJsonInput(title){
  var clip=videoClipboard();
  var c=sheet(title,["Read complete clipboard ("+clip.length+" characters)","Import JSON / TXT file (enter path)","Paste short JSON in text box"]);
  if(c<0)return null;
  if(c===0){
    if(!clip||!clip.trim()){dialogs.alert("Clipboard empty","Re-copy the complete response or save it as a JSON/TXT file and import it.");return null;}
    return clip;
  }
  if(c===1){
    var p=dialogs.rawInput("Path of saved JSON or TXT file","/sdcard/Download/");
    if(p===null)return null;
    p=String(p).trim();
    if(!files.isFile(p)){dialogs.alert("File not found","Enter the full path of a JSON or TXT file.");return null;}
    try{
      if(Number(new java.io.File(p).length())>1600000){dialogs.alert("File too large","Choose a smaller JSON or TXT response.");return null;}
      var out=String(files.read(p));
      if(!out.trim()){dialogs.alert("Empty file","Save the full AI response first.");return null;}
      return out;
    }catch(e){dialogs.alert("Cannot read JSON file",sanitizeLog(e));return null;}
  }
  return dialogs.rawInput("Paste short JSON", "");
}

function manualVideoAnalysis(chunk){
  var cfg=readJson(job+"/job_settings.json",{}),key=PROVIDERS[cfg.provider]?cfg.provider:"gemini";
  var prompt=videoHelper("analysis_prompt",[String(chunk.index)]).prompt;
  save(job+"/video_analysis/prompt_"+("0"+chunk.index).slice(-2)+".txt",prompt);
  while(true){
    checkpoint();
    var c=sheet("Analyze actual clip "+chunk.index+" · "+chunk.start+"–"+chunk.end+"s",[
      "Open "+PROVIDERS[key].name+" + copy prompt (attach the saved video chunk)","View clip / verify attachment","Copy clip file path","Import analysis JSON — clipboard / file / paste","Switch to automatic API","Switch to automatic app"]);
    if(c<0)pauseReference("Video analysis pending");
    if(c===0){
      dialogs.alert("Attach actual video", "In "+PROVIDERS[key].name+", attach this MP4 using its file picker, then paste the copied prompt and send. Copy the returned complete JSON, then tap the small Return to InfoReel button.\n\n"+chunk.file);
      setClip(prompt);videoProviderHandoff(key);
    }
    if(c===1)viewMedia(chunk.file,"Return to video analysis");
    if(c===2){setClip(chunk.file);toast("Path copied; use Files / file picker");}
    if(c===3){
      var raw=videoChooseJsonInput("Import analysis JSON");
      if(raw===null)continue;
      var p=parseVideoAnalysis(raw,chunk.id);
      if(!p){dialogs.alert("Analysis JSON not accepted",(videoJsonLastError||"Wrong analysis ID or incomplete JSON.")+"\nExpected analysis ID: "+chunk.id);continue;}
      save(job+"/video_analysis/manual_"+("0"+chunk.index).slice(-2)+".json",JSON.stringify(p));
      try{return videoHelper("analyze",[String(chunk.index),"manual"]);}catch(e){dialogs.alert("Analysis not accepted",sanitizeLog(e));}
    }
    if(c===4&&videoAiSettings()){
      var cfg=readJson(job+"/job_settings.json",{});cfg.analysis_method="api";save(job+"/job_settings.json",JSON.stringify(cfg));
      return videoHelper("analyze",[String(chunk.index),"api"],240000);
    }
    if(c===5){cfg.analysis_method="app";cfg.video_route="picker";save(job+"/job_settings.json",JSON.stringify(cfg));resetVideoAppAttempt(chunk);return videoAppAnalyze(chunk,key);}
  }
}
function videoAnalysisFlow(){
  var info=readJson(job+"/video_source.json",null),ins=readJson(job+"/video_inspection.json",null);
  if(!ins||ins.source_sha256!==info.sha256){
    setBadge("SCAN");phase("Video scene detection + audio/OCR proxy preparation");
    ins=videoHelper("inspect",[],900000);
  }
  for(var i=0;i<ins.chunks.length;i++){
    checkpoint();var chunk=ins.chunks[i],cached=readJson(job+"/video_analysis/analysis_"+("0"+chunk.index).slice(-2)+".json",null);
    if(cached&&cached.analysis_id===chunk.id)continue;
    setBadge("ANALYZE "+(i+1));phase("AI analyzing video "+(i+1)+"/"+ins.chunks.length+" · visual actions, speech and text");
    // Existing 4.9 API/manual snapshots remain valid; new 5.0 jobs default to app.
    while(true){
      checkpoint();
      var cfg=readJson(job+"/job_settings.json",{}),key=PROVIDERS[cfg.provider]?cfg.provider:"gemini";
      try{
        if(cfg.analysis_method==="api")videoHelper("analyze",[String(chunk.index),"api"],240000);
        else if(cfg.analysis_method==="manual")manualVideoAnalysis(chunk);
        else videoAppAnalyze(chunk,key,cfg.video_route||"picker");
        break;
      }catch(e){
        checkpoint();
        if(/^Error: Paused:|^Paused:/.test(String(e)))throw e;
        var a=sheet("Video analysis paused — "+sanitizeLog(e).slice(0,160),[
          "Retry automatic "+PROVIDERS[key].name+" app / Files picker",
          "Retry automatic "+PROVIDERS[key].name+" app / Android Share",
          "Switch AI app (remaining chunks)","Use Gemini API instead (key required)",
          "Attach manually in selected app","Pause / resume later"]);
        if(a<0||a===5)pauseReference("Analysis pending");
        // Changing method/provider is explicit. Already validated chunks are retained.
        if(a===0||a===1){resetVideoAppAttempt(chunk);cfg.analysis_method="app";cfg.video_route=a===1?"share":"picker";}
        if(a===2){
          var other=sheet("Select an app that supports actual video uploads",["Gemini app","ChatGPT app"]);
          if(other<0)continue;
          resetVideoAppAttempt(chunk);cfg.provider=other===0?"gemini":"chatgpt";cfg.analysis_method="app";cfg.video_route="picker";save(job+"/provider.txt",cfg.provider);
        }
        if(a===3){
          if(!readJson(C.root+"/assets/video_ai.json",{}).api_key&&!videoAiSettings())continue;
          resetVideoAppAttempt(chunk);cfg.analysis_method="api";
        }
        if(a===4){resetVideoAppAttempt(chunk);cfg.analysis_method="manual";}
        save(job+"/job_settings.json",JSON.stringify(cfg));
      }
    }
  }
  return videoHelper("combine");
}
function makeVideoPlan(){
  var cfg=readJson(job+"/job_settings.json",{}),info=readJson(job+"/video_source.json",{}),tag=files.getName(job);
  setBadge("PLAN");phase("Editorial script + source clip decisions");
  // A paused Creator job may already hold a valid JSON response with only an
  // invalid optional cue position. Reuse it after explicit confirmation rather
  // than forcing another upload/analysis/generation. The backend still checks all IDs.
  if(creatorMode(cfg)){
    var prior=videoValidScript(readJson(job+"/video_plan_candidate.json",null),tag,info.sha256);
    if(prior&&prior.mode==="creator"&&dialogs.confirm("Resume saved Creator script?","Reuse the previous response for this exact job and source. Optional sound cue timing will be repaired automatically. No new AI generation is needed if validation passes.")){
      try{return videoHelper("plan",["manual"]);}
      catch(e){checkpoint();dialogs.alert("Saved script needs attention",sanitizeLog(e));}
    }
  }
  if(cfg.provider==="gemini"&&cfg.analysis_method==="api"){
    try{return videoHelper("plan",["api"],240000);}
    catch(e){if(!dialogs.confirm("Gemini script API unavailable",sanitizeLog(e)+"\nUse Gemini app for script?"))pauseReference("Video script pending");}
  }
  var request=tag+"-script-"+Date.now()+"-"+Math.floor(Math.random()*1000000);
  var prompt=videoHelper("plan_prompt").prompt+"\nAdd top-level script_request_id exactly "+JSON.stringify(request)+" to the returned JSON.";
  save(job+"/video_plan_prompt.txt",prompt);
  var candidate=null;
  try{
    active=PROVIDERS[cfg.provider];freshChat();send(prompt);
    candidate=videoReadScriptApp(tag,info.sha256,request,180000);
  }catch(e){
    checkpoint();
    if(!dialogs.confirm("Script response unavailable",sanitizeLog(e)+"\nCopy the complete response from provider, then paste it manually."))pauseReference("Video script pending");
    videoProviderHandoff(cfg.provider,true);
  }
  while(true){
    if(!candidate){
      var r=sheet("Video script JSON",["Copy script prompt / open selected AI","Import complete AI response — clipboard / file"]);
      if(r<0)pauseReference("Video script pending");
      if(r===0){setClip(prompt);videoProviderHandoff(cfg.provider);continue;}
      var raw=videoChooseJsonInput("Import script JSON");
      if(raw===null)continue;
      candidate=videoCandidate(raw,tag,info.sha256);
    }
    if(!candidate){dialogs.alert("Script JSON not accepted",videoJsonLastError||"Check job ID and source hash.");continue;}
    save(job+"/video_plan_candidate.json",JSON.stringify(candidate));
    try{return videoHelper("plan",["manual"]);}catch(e){dialogs.alert("Review script JSON",sanitizeLog(e));candidate=null;}
  }
}
function videoInvalidateApproval(){
  ["video_approval.json","video_preview.json","video_timeline.json"].forEach(function(n){files.remove(job+"/"+n);});
}
function videoSavePlan(p){save(job+"/video_plan.json",JSON.stringify(p,null,2));videoInvalidateApproval();}
function videoEditLine(p,i){
  var old=p.scenes[i].line,n=dialogs.rawInput("Hindi / Hinglish narration",old);
  if(n!==null&&String(n).trim()!==old&&(p.mode==="creator"&&readJson(job+"/job_settings.json",{}).creator_language==="english"?/[A-Za-z]/.test(String(n)):/[\u0900-\u097f]/.test(String(n)))&&String(n).length<=300){
    p.scenes[i].line=String(n).trim();clearVoice(sceneBase(i));videoSavePlan(p);return true;
  }
  return false;
}
function videoReviewScript(p){
  if(!studioJobCfg().script_approval){phase("Validated video script — auto continue");return;}
  var sig=JSON.stringify(p.scenes.map(function(s){return s.line;}));
  if(readJson(job+"/video_script_approved.json",{}).signature===sig)return;
  while(true){
    var c=sheet("Review original "+p.mode+" script",["Approve narration","Read AI video analysis"].concat(p.scenes.map(function(s,i){return "Scene "+(i+1)+" · "+s.line+"\n"+s.source_start+"–"+s.source_end+"s source";})));
    if(c<0)pauseReference("Video script awaiting approval");
    if(c===0){save(job+"/video_script_approved.json",JSON.stringify({signature:JSON.stringify(p.scenes.map(function(s){return s.line;}))}));return;}
    if(c===1){videoViewAnalysis();continue;}
    videoEditLine(p,c-2);
  }
}
function videoViewAnalysis(){
  var a=readJson(job+"/video_analysis.json",null);if(!a){toast("Analysis not ready");return;}
  var uiRows=["Read summaries and claims"].concat(a.shots.map(function(s){return s.start+"–"+s.end+"s · "+s.visual;}));
  while(true){var i=sheet("AI analysis · "+a.shots.length+" shots",uiRows);if(i<0)return;
    if(i===0)dialogs.alert("Analysis / uncertainty",JSON.stringify({summaries:a.summaries,claims:a.claims},null,2).slice(0,14000));
    else dialogs.alert("Shot details",JSON.stringify(a.shots[i-1],null,2));
  }
}
function videoVoices(p){
  for(var i=0;i<p.scenes.length;i++){
    checkpoint();
    var prefix=sceneBase(i),sig=JSON.stringify([p.scenes[i].line,voiceIdentity(loadVoiceCfg())]);
    if(sceneAudioPath(prefix)&&(!files.exists(prefix+".voice.sig")||files.read(prefix+".voice.sig")!==sig))clearVoice(prefix);
    if(!sceneAudioPath(prefix)){
      setBadge("VOX "+(i+1));phase("Video narration "+(i+1)+"/"+p.scenes.length);
      narrateSmart(p.scenes[i].line,prefix,files.getName(job)+"-video-"+i);
      save(prefix+".voice.sig",sig);videoInvalidateApproval();
    }
  }
}
function videoEditScene(p,i,t){
  if(p.mode==="creator")return creatorEditScene(p,i,t);
  var s=p.scenes[i],info=readJson(job+"/video_source.json",{}),cfg=readJson(job+"/job_settings.json",{});
  while(true){
    var c=sheet("Scene "+(i+1)+" · "+s.line,[
      "Trim / select source interval ("+s.source_start+"–"+s.source_end+"s)","Framing: "+(s.fit||"fit"),
      "Playback speed: "+(s.speed||"auto"),"Play actual scene preview","Play individual voice","Edit narration",
      "Move scene earlier","Move scene later","Reset trim/framing from original AI plan","Privacy / owned overlay blur","Back"]);
    if(c<0||c===10)return false;
    if(c===0){
      var v=sliderSheet("Source trim • seconds",[{label:"Start",min:0,max:info.duration,step:.04,value:s.source_start},{label:"End",min:0,max:info.duration,step:.04,value:s.source_end}]);
      if(v){if(v[1]-v[0]<.04||v[1]>info.duration+.001){toast("Invalid trim; end must follow start");continue;}s.source_start=v[0];s.source_end=v[1];videoSavePlan(p);return true;}
    }
    if(c===1){
      var f=sheet("Source framing",["Fit entire frame (black bars)","Fit + blurred source background","Fill / crop (authorized only)"]);
      if(f<0)continue;
      if(f===2){
        if(!cfg.allow_crop&&!dialogs.confirm("Approve cropping","Only crop if authorized and it does not conceal required source attribution or misrepresent the scene. Preserve source marks."))continue;
        var crop=sliderSheet("Crop position / subject framing",[{label:"Horizontal position",min:0,max:1,step:.05,value:s.focus_x==null ? .5 : s.focus_x},{label:"Vertical position",min:0,max:1,step:.05,value:s.focus_y==null ? .5 : s.focus_y}]);
        if(!crop)continue;
        cfg.allow_crop=true;save(job+"/job_settings.json",JSON.stringify(cfg));s.focus_x=crop[0];s.focus_y=crop[1];
      }
      s.fit=["fit","blur","fill"][f];videoSavePlan(p);return true;
    }
    if(c===2){
      var sp=sheet("Playback speed",["Automatic fit to narration","0.5× Slow motion","0.75×","1× Original","1.25×","1.5×","2×"]);
      if(sp>=0){s.speed=["auto",.5,.75,1,1.25,1.5,2][sp];videoSavePlan(p);return true;}
    }
    if(c===3){phase("Rendering short scene preview");var preview=videoHelper("shot_preview",[String(i+1)],240000);viewMedia(preview.path,"Return to timeline review");}
    if(c===4){var a=sceneAudioPath(sceneBase(i));if(a)viewMedia(a,"Return to scene editor");}
    if(c===5&&videoEditLine(p,i))return true;
    if(c===6||c===7){
      var j=i+(c===6?-1:1);if(j<0||j>=p.scenes.length){toast("Already at edge");continue;}
      var swap=p.scenes[j];p.scenes[j]=s;p.scenes[i]=swap;clearVoice(sceneBase(i));clearVoice(sceneBase(j));videoSavePlan(p);return true;
    }
    if(c===8){
      var original=readJson(job+"/video_original_plan.json",{}),base=(original.scenes||[]).filter(function(x){return x.original_id===s.original_id;})[0];
      if(!base){toast("Original plan not available");continue;}
      ["source_start","source_end","focus_x","focus_y","fit","speed","privacy_blur"].forEach(function(k){if(base[k]===undefined)delete s[k];else s[k]=base[k];});
      videoSavePlan(p);return true;
    }
    if(c===9){
      var mask=sheet("Privacy / authorized owned-overlay blur",["Select rectangle","Remove blur"]);
      if(mask===1){delete s.privacy_blur;videoSavePlan(p);return true;}
      if(mask!==0)continue;
      if(!dialogs.confirm("Confirm permission","Use only for private information or your own overlay that you are permitted to obscure. Do not remove creator logos, watermarks, copyright or attribution."))continue;
      var old=s.privacy_blur||[.05,.05,.25,.15];
      var b=sliderSheet("Blur rectangle (% of source frame)",[{label:"Left %",min:0,max:98,step:1,value:old[0]*100},{label:"Top %",min:0,max:98,step:1,value:old[1]*100},{label:"Width %",min:2,max:100,step:1,value:old[2]*100},{label:"Height %",min:2,max:100,step:1,value:old[3]*100}]);
      if(!b)continue;
      if(b[0]+b[2]>100||b[1]+b[3]>100){toast("Blur rectangle must fit within source");continue;}
      cfg.allow_privacy_blur=true;save(job+"/job_settings.json",JSON.stringify(cfg));
      s.privacy_blur=b.map(function(x){return x/100;});videoSavePlan(p);return true;
    }
  }
}
function videoReviewTimeline(p){
  while(true){
    checkpoint();videoReviewScript(p);if(p.mode==="creator")creatorEnsureVisuals(p);videoVoices(p);
    setBadge("TIMELINE");phase("Planning at renderer 25 FPS from actual narration duration");
    var t=videoHelper("timeline",[],300000),cfg=readJson(job+"/job_settings.json",{}),
      preview=readJson(job+"/video_preview.json",{}),hasPreview=preview.signature===t.signature&&files.isFile(job+"/video_preview.mp4");
    var scfg=studioJobCfg(), finalTotal=Number(t.final_total||t.total);
    var summary="Target ~"+t.target+"s · Actual "+finalTotal.toFixed(2)+"s · "+t.fps+" FPS"+(t.creator?" · Creator":"");
    var needsEdit=!!(t.creator&&t.scenes.some(function(x){return x.needs_edit;}));
    if(!scfg.timeline_approval&&!scfg.scene_approval&&!needsEdit){
      save(job+"/video_approval.json",JSON.stringify({signature:t.signature,mode:"automatic"}));
      phase("Validated timeline — auto render");return;
    }
    // Both disabled yet a required moving-footage fix is still a safety checkpoint.
    var requirePreview=scfg.timeline_approval;

    var items=[requirePreview?"Approve timeline + render final MP4":"Approve scenes + render final MP4",(hasPreview?"Play existing full preview":"Generate full low-resolution preview"),"Original source preview",t.creator?"Creator music / diagnostics / timeline notes":"Source audio: "+Math.round((cfg.source_volume||0)*100)+"% (narration primary)","Captions: "+(cfg.captions?"On":"Off"),"Read AI analysis"];
    t.scenes.forEach(function(x,i){items.push({text:"Scene "+(i+1)+" · "+p.scenes[i].line+"\nSource "+x.source_start.toFixed(2)+"–"+x.source_end.toFixed(2)+"s · "+x.speed.toFixed(2)+"× · "+(t.creator?(x.visual_kind+" / "+x.camera+" / "+x.effect+(x.needs_edit?" · NEEDS EDIT":"")):x.fit)+(x.freeze>.04?" · Freeze "+x.freeze.toFixed(2)+"s":"")+(x.reordered?" · REPLAY / EARLIER":""),thumbnail:x.thumbnail});});
    var c=sheet(summary,items);
    if(c<0)pauseReference("Timeline waiting for approval");
    if(c===0){
      if(t.creator&&t.scenes.some(function(x){return x.needs_edit;})){dialogs.alert("Shorten / fix timeline",t.notes.join("\n"));continue;}
      if(requirePreview&&!hasPreview){toast("Review the actual preview before final approval");continue;}
      var warned=t.scenes.some(function(x){return x.freeze>.04||x.reordered;});
      if(!dialogs.confirm("Approve actual timeline?",summary+(warned?"\nConfirm earlier footage and any still holds do not mislead.":"")+(t.creator?"\nApprove selected source and labeled illustrations?":"\nUse only the approved source visuals?")))continue;
      save(job+"/video_approval.json",JSON.stringify({signature:t.signature,mode:"manual"}));return;
    }
    if(c===1){
      if(!hasPreview){setBadge("PREVIEW");phase(t.creator?"Rendering full Creator preview":"Rendering full source-only preview");videoHelper("preview",[],1200000);}
      viewMedia(job+"/video_preview.mp4","Return to timeline approval");
    }
    if(c===2)viewMedia(job+"/video_source.mp4","Return to timeline");
    if(c===3){
      if(t.creator){
        var opt=sheet("Creator review",["Music mood: "+(p.music_mood||"none"),"Timeline notes / capability checks","Creative angle"]);
        if(opt===0){p.music_mood=creatorSelect(CREATOR_MOODS,"Authorized local music",p.music_mood||"none");videoSavePlan(p);}
        if(opt===1){var h=videoHelper("creator_health",[],30000);dialogs.alert("Capabilities / timeline",JSON.stringify(h,null,2)+"\nMusic onset alignment: "+(t.beat_offset||0)+"s offset\n"+(t.notes||[]).join("\n"));}
        if(opt===2)dialogs.alert("Creative direction",String(p.creative_angle||""));
        continue;
      }
      var info=readJson(job+"/video_source.json",{});
      if(!info.audio_allowed||!info.has_audio){toast("Source audio unavailable or not authorized — narration only");continue;}
      var volume=sliderSheet("Authorized local source audio",[{label:"Volume %",min:0,max:20,step:1,value:(cfg.source_volume||0)*100}]);
      if(volume){cfg.source_volume=volume[0]/100;save(job+"/job_settings.json",JSON.stringify(cfg));videoInvalidateApproval();}
    }
    if(c===4){cfg.captions=!cfg.captions;save(job+"/job_settings.json",JSON.stringify(cfg));videoInvalidateApproval();}
    if(c===5)videoViewAnalysis();
    if(c>=6)videoEditScene(p,c-6,t);
  }
}
function videoFinish(prefs){
  var out=job+"/final.mp4";if(!files.isFile(out))fail("Final MP4 missing");
  verifyStudioExport(job);
  save(job+"/render.status","OK");job=titleFolder(job);prefs.remove("pending");
  media.scanFile(job+"/final.mp4");setBadge("DONE");phase("Video reel MP4 ready");completedActions(job);
}
function commentaryPipeline(resume){
  started=Date.now();job="";
  if(!files.exists(C.root+"/.ready"))fail("Run the InfoReel Termux installer first");
  var prefs=storages.create("newsreel-v1");
  if(resume){
    job=prefs.get("pending","");
    if(!isVideoJob(job)||files.exists(job+"/discarded"))fail("No pending commentary job");
  }else{
    var cfg=configureCommentary();if(!cfg)fail("Cancelled — no commentary job created");
    job=C.root+"/"+Date.now();files.ensureDir(job+"/");
    save(job+"/input.json",JSON.stringify({video_commentary:true}));
    snapshotJob(cfg);if(creatorMode(cfg)&&cfg.creator_language==="english")save(job+"/voice.snapshot.json",JSON.stringify(creatorVoiceSnapshot(cfg,readJson(job+"/voice.snapshot.json",{}))));save(job+"/image.snapshot.json",JSON.stringify({mode:creatorMode(cfg)?cfg.creator_visuals:"source_only"}));
    prefs.put("pending",job);
  }
  ensureStudioRuntime();phase("Visual profile · "+studioSummary(studioJobCfg()));
  var settings=readJson(job+"/job_settings.json",{});active=PROVIDERS[settings.provider]||PROVIDERS.gemini;resetProviderWindowSession();
  recoverStudioExport(job);
  if(files.isFile(job+"/final.mp4")){videoFinish(prefs);return;}
  // A killed app may leave a rendering helper running. Re-invoke same lock-protected
  // render action and wait for its atomic result, rather than editing an in-flight job.
  if(files.exists(job+"/render.status")&&files.read(job+"/render.status")==="RUNNING"){
    if(readJson(job+"/video_result_render.json",{}).status==="ERROR"){save(job+"/render.status","ERROR");}
    else {
      setBadge("MP4");phase("Resuming final export");
      try{videoHelper("render",[],1200000);videoFinish(prefs);return;}
      catch(e){if(readJson(job+"/video_result_render.json",{}).status==="ERROR")save(job+"/render.status","ERROR");throw e;}
    }
  }
  var cfgInput=readJson(job+"/video_input.json",null);
  if(!files.isFile(job+"/video_source.mp4")||!files.isFile(job+"/video_source.json")){
    while(true){
      checkpoint();if(!cfgInput)cfgInput=chooseVideoInput();
      try{phase("Importing source video");videoHelper("import",[],1200000);break;}
      catch(e){
        var c=sheet("Video import failed — "+sanitizeLog(e).slice(0,150),["Choose another URL or local video","Retry same source","Pause"]);
        if(c===0){cfgInput=null;files.remove(job+"/video_input.json");continue;}
        if(c===1)continue;
        pauseReference("Video import pending");
      }
    }
  }
  videoHelper("verify",[],120000);
  if(!files.isFile(job+"/video_analysis.json"))videoAnalysisFlow();
  checkpoint();
  var p=readJson(job+"/video_plan.json",null);
  if(!p){
    p=makeVideoPlan();
    p.scenes.forEach(function(s,i){s.original_id=i+1;s.fit=creatorMode(settings)&&settings.allow_crop?"fill":"fit";s.speed="auto";});
    videoSavePlan(p);save(job+"/video_original_plan.json",JSON.stringify(p,null,2));
  }
  videoReviewTimeline(p);
  checkpoint();setBadge("MP4");phase(p.mode==="creator"?"Final full-resolution Creator render":"Final full-resolution source-only render");
  save(job+"/render.status","RUNNING");
  try{videoHelper("render",[],1200000);}
  catch(e){
    // A timeout could still be rendering; do not pretend it failed or let edits race it.
    if(files.exists(job+"/video_result_render.json")&&readJson(job+"/video_result_render.json",{}).status==="ERROR")save(job+"/render.status","ERROR");
    throw e;
  }
  videoFinish(prefs);
}
function manageVideoPending(dir){
  var c=sheet("Pending Video Commentary",["Resume / review script and timeline","Read saved settings","View video analysis","Open source folder","Discard (keep files)","Change video analysis mode / provider for remaining chunks","Studio approvals / intro for this job"]);
  if(c===0)runJob(true);
  if(c===1){
    var cfg=readJson(dir+"/job_settings.json",{}),v=readJson(dir+"/voice.snapshot.json",{});
    dialogs.alert("Saved commentary settings",JSON.stringify({mode:cfg.video_mode,duration:cfg.length,provider:cfg.provider,analysis:cfg.analysis_method,voice:v.engine,visuals:creatorMode(cfg)?cfg.creator_visuals:"Source footage only",captions:cfg.captions,source_volume:cfg.source_volume},null,2));
  }
  if(c===2){var prev=job;job=dir;try{videoViewAnalysis();}finally{job=prev;}}
  if(c===3)openReelFolder(dir);
  if(c===4&&dialogs.confirm("Discard commentary job?","Hide job, preserve all source and project files.")){
    if(files.exists(dir+"/render.status")&&files.read(dir+"/render.status")==="RUNNING"){toast("Export running — resume first");return;}
    save(dir+"/discarded","1");storages.create("newsreel-v1").remove("pending");
  }
  if(c===6)studioSettingsMenu(dir);
  if(c===5){
    if(files.exists(dir+"/render.status")&&files.read(dir+"/render.status")==="RUNNING"){toast("Export running — resume first");return;}
    var cfg=readJson(dir+"/job_settings.json",{}),m=sheet("Video analysis mode",["Automatic app (no API key)","Automatic Gemini API","Manual app attachment"]);
    if(m<0)return;
    var p=sheet("Analysis / script app",["Gemini app","ChatGPT app"]);if(p<0)return;
    if(m===1&&!readJson(C.root+"/assets/video_ai.json",{}).api_key&&!videoAiSettings())return;
    cfg.analysis_method=["app","api","manual"][m];cfg.provider=p===0?"gemini":"chatgpt";cfg.video_route="picker";
    save(dir+"/job_settings.json",JSON.stringify(cfg));save(dir+"/provider.txt",cfg.provider);
    toast("Saved for remaining analysis chunks and new script generation; approved work retained");
  }
}
