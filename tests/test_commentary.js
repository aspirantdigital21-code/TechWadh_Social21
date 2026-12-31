const vm=require("vm"),assert=require("assert"),fs=require("fs"),path=require("path");
const read=n=>fs.readFileSync(path.join(__dirname,"../src/",n+".js"),"utf8");
const code=read("settings")+"\n"+read("creator")+"\n"+read("commentary").replace(/<frame id="root" bg="#00000000"\/>/g,"null");
function harness(){
 const records={},calls=[],choices=[],inputs=[],confirms=[];
 const ctx={records,calls,choices,inputs,confirms,job:"/job",C:{root:"/root"},
   files:{read:p=>records[p],isFile:p=>!!records[p],exists:p=>!!records[p],remove:p=>{delete records[p];calls.push("remove:"+p)},getName:p=>p.split("/").pop(),ensureDir:()=>{}},
   readJson:(p,d)=>records[p]?JSON.parse(records[p]):d,
   save:(p,s)=>records[p]=s, sheet:()=>choices.shift(),dialogs:{rawInput:()=>inputs.shift(),confirm:()=>confirms.shift(),alert:()=>{}},
   checkpoint:()=>{},pauseReference:s=>{throw Error(s)},fail:s=>{throw Error(s)},toast:s=>calls.push(s),
   isHttpUrl:s=>/^https?:\/\/[^ ]+$/.test(s),pickGallery:()=>null,PROVIDERS:{chatgpt:{name:"ChatGPT"},gemini:{name:"Gemini"}},
   LENGTHS:[{sec:15,scenes:5},{sec:30,scenes:6},{sec:45,scenes:8}],loadVoiceCfg:()=>({engine:"native",voice_speed:1}),voiceSettingsMenu:()=>{}};
 vm.createContext(ctx);vm.runInContext(code,ctx);ctx.loadVoiceCfg=()=>({engine:"native",voice_speed:1});ctx.voiceSettingsMenu=()=>{};return ctx;
}
function test(n,f){f();console.log("PASS",n)}
test("all legacy modes plus Creator exposed and source-only default config",()=>{
 const c=harness();c.records["/root/assets/video_ai.json"]=JSON.stringify({api_key:"fake"});
 c.choices.push(0,4,8);const cfg=c.configureCommentary();
 assert.equal(c.VIDEO_MODES.length,13);assert(c.VIDEO_MODES.some(x=>x[0]==="creator"));assert.equal(cfg.video_mode,"storytelling");assert.equal(cfg.reference_mode,"off");assert.equal(cfg.source_volume,0);assert.equal(cfg.provider_window,"floating");assert.equal(cfg.analysis_method,"app");
});
test("5.0 migrates old last-used API preference to app default, no key required",()=>{
 const c=harness();c.records["/root/assets/last_video_job.json"]=JSON.stringify({analysis_method:"api"});
 c.choices.push(8);assert.equal(c.configureCommentary().analysis_method,"app");
});
test("API is optional and remains independently selectable",()=>{
 const c=harness();c.records["/root/assets/video_ai.json"]=JSON.stringify({api_key:"fake"});
 c.choices.push(3,1,8);assert.equal(c.configureCommentary().analysis_method,"api");
});
test("cancel config creates no job",()=>{const c=harness();c.choices.push(-1);assert.equal(c.configureCommentary(),null);assert(!c.records["/job/input.json"]);});
test("invalid URL and invalid path return to selection, cancel is not skip",()=>{
 const c=harness();c.choices.push(0,2,-1);c.inputs.push("not-url","/missing");assert.throws(()=>c.chooseVideoInput(),/not selected/);
 assert(c.calls.some(x=>/Invalid URL/.test(x)));assert(c.calls.some(x=>/Invalid video path/.test(x)));assert(!c.records["/job/video_input.json"]);
});
test("valid local import persists permission and attribution",()=>{
 const c=harness();c.records["/local.mp4"]="file";c.choices.push(2);c.inputs.push("/local.mp4","Creator license");c.confirms.push(true,false);
 const v=c.chooseVideoInput();assert(v.rights_confirmed);assert.equal(v.credit,"Creator license");assert(!v.allow_source_audio);
});
test("wrong job/hash or echoed schema rejected",()=>{
 const c=harness(),p={job:"123",source_sha256:"sha",title_en:"Real title",scenes:[{line:"यह दृश्य है",source_start:0,source_end:2,reason:"Observed action"}]};
 assert(c.videoCandidate(JSON.stringify(p),"123","sha"));assert.equal(c.videoCandidate(JSON.stringify(p),"wrong","sha"),null);
 assert.equal(c.videoCandidate(JSON.stringify(p),"123","wrong"),null);p.title_en="short accurate title";assert.equal(c.videoCandidate(JSON.stringify(p),"123","sha"),null);
});
test("manual JSON must match actual attached chunk",()=>{
 const c=harness(),p={analysis_id:"a-1",summary:"Observed",shots:[{visual:"object"}]};
 assert(c.parseVideoAnalysis(JSON.stringify(p),"a-1"));assert.equal(c.parseVideoAnalysis(JSON.stringify(p),"a-2"),null);
});
test("edited source-only plan invalidates review / preview state",()=>{
 const c=harness();["video_approval.json","video_preview.json","video_timeline.json"].forEach(x=>c.records["/job/"+x]="{}");
 c.videoSavePlan({scenes:[{line:"यह दृश्य है"}]});assert(c.records["/job/video_plan.json"]);
 assert(!c.records["/job/video_approval.json"]);assert(!c.records["/job/video_preview.json"]);assert(!c.records["/job/video_timeline.json"]);
});
test("pipeline routes new and resumed commentary before old image pipeline",()=>{
 const c=harness();c.commentaryPipeline=r=>c.calls.push(r);c.storages={create:()=>({get:()=>"/job"})};
 vm.runInContext(read("pipeline"),c);c.pipeline(false,{video_commentary:true});c.records["/job/input.json"]='{"video_commentary":true}';c.pipeline(true);
 assert.deepEqual(c.calls,[false,true]);
});
test("ordinary job continues into original pipeline",()=>{
 const c=harness();c.commentaryPipeline=()=>{throw Error("wrong dispatch")};c.storages={create:()=>({get:()=>""})};c.files.exists=p=>p==="/root/.ready";c.configureNewJob=()=>null;
 vm.runInContext(read("pipeline"),c);assert.throws(()=>c.pipeline(false,{url:"https://example.org"}),/Cancelled — no job created/);
});
test("analysis flow dispatches default automatic selected app and combines validated results",()=>{
 const c=harness();c.records["/job/video_source.json"]=JSON.stringify({sha256:"source"});
 c.records["/job/video_inspection.json"]=JSON.stringify({source_sha256:"source",chunks:[{id:"chunk",index:1}]});
 c.records["/job/job_settings.json"]=JSON.stringify({analysis_method:"app",provider:"chatgpt",video_route:"picker"});
 c.setBadge=()=>{};c.phase=()=>{};
 c.videoAppAnalyze=(chunk,key,route)=>{assert.equal(key,"chatgpt");assert.equal(route,"picker");assert.equal(chunk.id,"chunk");c.calls.push("app");return {}};
 c.videoHelper=(action,args)=>{assert.equal(action,"combine");c.calls.push("combine");return {ok:true}};
 assert(c.videoAnalysisFlow().ok);assert.deepEqual(c.calls,["app","combine"]);
});
test("Creator settings select actual hybrid, English, style and beat alignment",()=>{
 const c=harness();const mode=c.VIDEO_MODES.findIndex(x=>x[0]==="creator");
 c.choices.push(0,mode,0,1,1,1,2,1,6,7,8);
 const cfg=c.configureCommentary();assert.equal(cfg.video_mode,"creator");assert.equal(cfg.creator_style,"witty");assert.equal(cfg.creator_language,"english");assert.equal(cfg.creator_visuals,"hybrid");assert.equal(cfg.creator_beat_sync,false);
 const saved=JSON.parse(c.records["/root/assets/last_video_job.json"]);assert.equal(saved.creator_visuals,"hybrid");assert.equal(saved.creator_language,"english");
 const original={engine:"edge",edge_voice:"hi-IN-MadhurNeural"};const voice=c.creatorVoiceSnapshot(cfg,original);assert.equal(voice.edge_voice,"en-US-GuyNeural");assert.equal(voice.narration_language,"english");assert.equal(original.edge_voice,"hi-IN-MadhurNeural");assert.strictEqual(c.creatorVoiceSnapshot({video_mode:"commentary"},original),original);
 const plan={job:"job",source_sha256:"hash",mode:"creator",title_en:"A real hook",scenes:[{line:"No way that just happened.",source_start:0,source_end:2,reason:"Observed"}]};
 assert(c.videoCandidate(JSON.stringify(plan),"job","hash"));plan.mode="commentary";assert.equal(c.videoCandidate(JSON.stringify(plan),"job","hash"),null);
});
test("Party style menu selects and persists actual party setting",()=>{
 const c=harness(),mode=c.VIDEO_MODES.findIndex(x=>x[0]==="creator");
 c.choices.push(0,mode,0,7,7,8);
 const cfg=c.configureCommentary();
 assert.equal(cfg.creator_style,"party");
 assert.equal(JSON.parse(c.records["/root/assets/last_video_job.json"]).creator_style,"party");
});
test("Creator Resume recovers exact saved candidate without another AI request",()=>{
 const c=harness();c.records["/job/job_settings.json"]=JSON.stringify({video_mode:"creator",provider:"gemini",analysis_method:"app"});
 c.records["/job/video_source.json"]=JSON.stringify({sha256:"source"});
 c.records["/job/video_plan_candidate.json"]=JSON.stringify({job:"job",source_sha256:"source",mode:"creator",title_en:"A moment",scenes:[{line:"Wow, what a moment.",source_start:0,source_end:1,reason:"Observed",sfx_at:15}]});
 c.confirms.push(true);c.setBadge=()=>{};c.phase=()=>{};
 const repaired={scenes:[{sfx_at:.15}]};
 c.videoHelper=(action,args)=>{assert.equal(action,"plan");assert.equal(args[0],"manual");return repaired;};
 c.freshChat=()=>{throw Error("Unexpected AI generation");};
 assert.strictEqual(c.makeVideoPlan(),repaired);
});
test("Creator Resume never submits cached candidate for wrong job or source",()=>{
 for(const field of ["job","source_sha256"]){
  const c=harness();c.records["/job/job_settings.json"]=JSON.stringify({video_mode:"creator",provider:"gemini",analysis_method:"app"});
  c.records["/job/video_source.json"]=JSON.stringify({sha256:"source"});
  const p={job:"job",source_sha256:"source",mode:"creator",title_en:"A moment",scenes:[{line:"Wow, what a moment.",source_start:0,source_end:1,reason:"Observed",sfx_at:15}]};
  p[field]="incorrect";c.records["/job/video_plan_candidate.json"]=JSON.stringify(p);
  c.setBadge=()=>{};c.phase=()=>{};c.confirms.push(true);
  c.videoHelper=action=>{assert.equal(action,"plan_prompt");throw Error("Fresh request");};
  assert.throws(()=>c.makeVideoPlan(),/Fresh request/);
 }
});
console.log("COMMENTARY JS PASSED");
