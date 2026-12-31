// Execute production JS (not replicated logic) with mocked Android/filesystem.
const fs=require("fs"),vm=require("vm"),assert=require("assert"),path=require("path");
const root=path.join(__dirname,"../src");
function harness(){
  const data=new Map(),picks=[],inputs=[],titles=[];
  const h={data,picks,inputs,titles,job:"/job",C:{root:"/root",home:"/termux"},files:{exists:p=>data.has(p),isFile:p=>data.has(p),read:p=>data.get(p),remove:p=>data.delete(p),write:(p,v)=>data.set(p,v),listDir:()=>[]},
    save:(p,v)=>data.set(p,v),readJson:(p,d)=>data.has(p)?JSON.parse(data.get(p)):d,checkpoint:()=>{},phase:()=>{},toast:()=>{},log:()=>{},
    fail:s=>{throw Error(s)},sheet:(t,items)=>{titles.push([t,items]);if(!picks.length)throw Error("No mock selection");return picks.shift();},
    dialogs:{rawInput:()=>inputs.shift(),confirm:()=>true,alert:()=>{}},currentPackage:()=>{throw Error("no Android")},
    invalidateReferenceImages:()=>{},pickGallery:()=>null,app:{viewFile:()=>{}},sleep:()=>{},isFinite,Date};
  vm.createContext(h);vm.runInContext(fs.readFileSync(path.join(root,"reference.js"),"utf8"),h);
  return h;
}
function set(h,p,v){h.data.set("/job/"+p,JSON.stringify(v))}
function ref(h){return JSON.parse(h.data.get("/job/reference.json")||"null")}
function check(name,fn){fn();console.log("PASS",name);}
const plan={scenes:[{line:"नमस्ते दुनिया"},{line:"सीसीटीवी फुटेज में साफ दिख रहा है",type:"event"},{line:"अंतिम बात"}]};
check("actual Hindi anchor",()=>assert.equal(harness().pickNarrationAnchor(plan,{}),1));
if(process.argv.includes("--anchor"))process.exit(0);
check("OFF skips without discovery or selection",()=>{const h=harness();set(h,"job_settings.json",{reference_mode:"off"});h.detectReferenceCandidates=()=>{throw Error("unexpected discovery")};h.handleReferenceFlow();assert.equal(ref(h).reason,"mode_off");assert.equal(h.titles.length,0);});
check("job settings override global",()=>{const h=harness();h.data.set("/root/assets/reference_mode.json",'{"mode":"off"}');set(h,"job_settings.json",{reference_mode:"manual"});assert.equal(h.getReferenceMode(),"manual");});
check("manual mode and cancel pause, not skip",()=>{const h=harness();set(h,"job_settings.json",{reference_mode:"manual"});h.detectReferenceCandidates=()=>{throw Error("unexpected discovery")};h.picks.push(-1);assert.throws(()=>h.handleReferenceFlow(),/Paused/);assert.equal(ref(h),null);});
check("invalid manual URL returns selection",()=>{const h=harness();set(h,"job_settings.json",{reference_mode:"manual"});h.picks.push(0,-1);h.inputs.push("not-a-url");assert.throws(()=>h.handleReferenceFlow(),/Paused/);assert.equal(ref(h),null);assert.equal(h.titles.length,2);});
check("invalid local path returns selection",()=>{const h=harness();set(h,"job_settings.json",{reference_mode:"manual"});h.picks.push(2,-1);h.inputs.push("/missing.mp4");assert.throws(()=>h.handleReferenceFlow(),/Paused/);assert.equal(ref(h),null);assert.equal(h.titles.length,2);});
check("explicit Skip is persisted",()=>{const h=harness();set(h,"job_settings.json",{reference_mode:"manual"});h.picks.push(3);h.handleReferenceFlow();assert.equal(ref(h).reason,"explicit_skip");});
check("auto candidates contain merged metadata",()=>{const h=harness();h.data.set("/job/article.txt","https://example.test/clip.mp4");set(h,"article.meta.json",{videos:[{url:"https://example.test/clip.mp4",title:"Test",thumbnail:"https://example.test/p.jpg",duration:5,source:"Example"}]});const c=h.detectReferenceCandidates();assert.equal(c[0].title,"Test");assert.equal(c[0].duration,5);});
function timing(){const h=harness();set(h,"reference.json",{approved:true,selected_duration:5,reel_start:null,timing_mode:"narration"});h.runHelper=()=>({fps:25,total:10,scenes:[{start:0},{start:8},{start:9}]});return h;}
check("anchor overflow cannot silently move",()=>{const h=timing();h.picks.push(-1);assert.throws(()=>h.applyNarrationReferenceTiming(plan),/Paused/);assert.equal(ref(h).reel_start,null);assert.match(h.titles[0][1][0],/Overflow/);});
check("adjusted placement needs explicit approval",()=>{const h=timing();h.picks.push(3,-1);assert.throws(()=>h.applyNarrationReferenceTiming(plan),/Paused/);assert.equal(ref(h).reel_start,null);h.picks.push(3,0);h.applyNarrationReferenceTiming(plan);assert.equal(ref(h).reel_start,5);});
check("alternate anchor persisted only when approved",()=>{const h=timing();h.picks.push(1,0,0);h.applyNarrationReferenceTiming(plan);assert.equal(ref(h).reel_start,0);});
check("timeline failure no 30 second guess",()=>{const h=timing();h.runHelper=()=>({error:"missing audio"});assert.throws(()=>h.applyNarrationReferenceTiming(plan),/Paused/);assert.equal(ref(h).reel_start,null);});
check("approved config complete",()=>{const h=harness();const cfg=h.refDefaults("/input.mp4");Object.assign(cfg,{fit_mode:"fit",panel_scale:1.2,blur_strength:38,source_url:"https://example.test/v",crop:[5,5,90,90]});h.approveReference({start_time:1,end_time:5},cfg);assert.equal(ref(h).approved_config.fit_mode,"fit");assert.equal(ref(h).approved_config.blur_strength,38);});
check("publisher body retained",()=>{const h=harness();vm.runInContext(fs.readFileSync(path.join(root,"source.js"),"utf8"),h);h.currentPackage=()=>"com.inshorts";h.context={getPackageName:()=>"autojs"};h.device={height:1000};h.C.articleTop=.45;h.C.articleBottom=.706;h.UI_JUNK_RX=/never-match/;h.packageName=()=>({visibleToUser:()=>({})});h.collection=()=>[{text:()=>"Original article has enough information to avoid OCR for this fixture.",desc:()=>"",bounds:()=>({centerY:()=>550})},{text:()=>"https://publisher.example.test/story",desc:()=>"",bounds:()=>({centerY:()=>550})}];h.linkText=()=>"Publisher full body "+("verified text ".repeat(20));h.ocrCurrentScreen=()=>"";assert.match(h.source(),/Publisher full body/);});
check("actual settings load from job snapshot rather than global",()=>{
  const h=harness();h.busy=true;h.VOICE_CFG="/root/assets/voice.json";h.IMG_CFG="/root/assets/image_mode.json";h.BRAND_CFG="/root/assets/brand.json";
  vm.runInContext(fs.readFileSync(path.join(root,"settings.js"),"utf8"),h);
  h.data.set(h.VOICE_CFG,'{"engine":"native"}');set(h,"voice.snapshot.json",{engine:"edge",edge_voice:"hi-IN-SwaraNeural"});
  assert.equal(h.loadVoiceCfg().engine,"edge");h.busy=false;assert.equal(h.loadVoiceCfg().engine,"native");
});
check("recovery changed source revokes approval and invalidates panel cache",()=>{
  const h=harness();let invalidated=0,previewed=0;h.invalidateReferenceImages=()=>invalidated++;
  const cfg=h.refDefaults("/local.mp4");cfg.end_time=5;h.data.set("/local.mp4","file");
  set(h,"reference.json",{approved:true,approved_config:cfg,input_path:cfg.input,source_hash:"old",layout:{ai_panel:{height:600}},selected_duration:5});
  h.processReference=()=>({status:"OK",source_hash:"changed",layout:{ai_panel:{height:700}},selected_duration:5});
  h.previewReference=()=>{assert.equal(ref(h).approved,false);previewed++;return "approved"};
  h.recoverReference();assert.equal(invalidated,1);assert.equal(previewed,1);
});
check("same source verified recovery keeps exact approved settings",()=>{
  const h=harness();const cfg=h.refDefaults("/local.mp4");Object.assign(cfg,{end_time:5,fit_mode:"fit",blur_strength:42,panel_scale:1.1});
  h.data.set("/local.mp4","file");
  const old={...cfg,approved:true,approved_config:cfg,input_path:cfg.input,source_hash:"same",layout:{ai_panel:{height:600}},selected_duration:5,timing_mode:"manual",reel_start:1};
  set(h,"reference.json",old);
  h.processReference=()=>({...old,status:"OK"});h.invalidateReferenceImages=()=>{throw Error("unexpected invalidation")};h.previewReference=()=>{throw Error("unexpected preview")};
  h.recoverReference();assert.equal(ref(h).approved_config.blur_strength,42);assert.equal(ref(h).approved_config.fit_mode,"fit");assert.equal(ref(h).reel_start,1);
});
