const assert=require("assert"),fs=require("fs"),path=require("path"),vm=require("vm");
const read=n=>fs.readFileSync(path.join(__dirname,"../src",n+".js"),"utf8");
const data={},calls=[],choices=[],ctx={C:{root:"/root"},job:"/job",files:{exists:p=>p in data,read:p=>data[p],remove:p=>delete data[p],ensureDir:()=>{}},
  readJson:(p,d)=>p in data?JSON.parse(data[p]):d,save:(p,s)=>data[p]=s,
  sheet:()=>choices.shift(),toast:s=>calls.push(s),phase:s=>calls.push(s),setBadge:()=>{},checkpoint:()=>{},
  pauseReference:s=>{throw Error(s)},dialogs:{alert:()=>{},confirm:()=>true}};
vm.createContext(ctx);vm.runInContext(read("settings")+read("pipeline")+read("commentary").replace(/<frame id="root" bg="#00000000"\/>/g,"null"),ctx);
const put=(p,x)=>data[p]=JSON.stringify(x),get=p=>JSON.parse(data[p]);
assert.equal(ctx.studioDefaults().intro,"premium");
assert.equal(ctx.studioDefaults().profile,"premium");
put("/root/assets/studio.json",{smart_layout:false,intro:"premium",script_approval:false});
assert.equal(ctx.studioDefaults().profile,"premium");assert(ctx.studioDefaults().smart_layout);
assert(!ctx.studioDefaults().script_approval);
delete data["/root/assets/studio.json"];
ctx.fail=s=>{throw Error(s)};assert.throws(()=>ctx.ensureStudioRuntime(),/Termux helpers required/);
data["/root/.studio_version"]="5.1.8";ctx.ensureStudioRuntime();

assert.equal(ctx.studioJobCfg().intro,"off");assert(ctx.studioJobCfg().script_approval&&!ctx.studioJobCfg().smart_layout);
// Toggle all off, intro quick. Persisted defaults do not mutate legacy job.
choices.push(6,4,1,8);ctx.studioSettingsMenu();
assert.equal(ctx.studioDefaults().intro,"quick");assert(!ctx.studioDefaults().script_approval&&!ctx.studioDefaults().scene_approval&&!ctx.studioDefaults().timeline_approval);
assert(ctx.studioJobCfg().script_approval);
put("/job/job_settings.json",{studio:ctx.studioDefaults(),provider:"gemini"});
const plan={mode:"commentary",scenes:[{line:"मूल परीक्षण"}]};
ctx.sheet=()=>{throw Error("Unexpected approval dialog")};
ctx.reviewScript(plan,"/unused");ctx.previewImages(plan,[],"tag");ctx.videoReviewScript(plan);
ctx.videoVoices=()=>{};ctx.creatorEnsureVisuals=()=>{};ctx.videoHelper=()=>({signature:"xyz",target:15,total:2,final_total:2.8,fps:25,scenes:[{}]});
ctx.videoReviewTimeline(plan);assert.equal(get("/job/video_approval.json").mode,"automatic");assert.equal(get("/job/video_approval.json").signature,"xyz");
ctx.videoHelper=()=>({signature:"unsafe",target:15,total:2,fps:25,creator:true,notes:["shorten"],scenes:[{needs_edit:true,source_start:0,source_end:1,speed:1}]});
ctx.sheet=()=>-1;assert.throws(()=>ctx.videoReviewTimeline({...plan,mode:"creator"}),/Timeline waiting/);assert.equal(get("/job/video_approval.json").signature,"xyz");
ctx.sheet=()=>choices.shift();put("/job/video_preview.json",{signature:"old"});choices.push(7,4,0,8);ctx.studioSettingsMenu("/job");
assert(get("/job/job_settings.json").studio.script_approval);assert.equal(get("/job/job_settings.json").studio.intro,"off");assert.equal(get("/job/job_settings.json").provider,"gemini");assert(!("/job/video_preview.json" in data));
assert.equal(ctx.studioDefaults().intro,"quick");
// Cancel menu leaves default unchanged.
choices.push(0,-1);ctx.studioSettingsMenu();assert(!ctx.studioDefaults().script_approval);
// Explicit classic choice, not a stale 5.1.6 smart flag, is authoritative.
choices.push(3,1,8);ctx.studioSettingsMenu();assert.equal(ctx.studioDefaults().profile,"classic");assert(!ctx.studioDefaults().smart_layout);
put("/job/job_settings.json",{studio:{profile:"premium"}});
assert.throws(()=>ctx.verifyStudioExport("/job"),/profile mismatch/);
put("/job/studio_layout.json",{renderer_version:"5.1.8",profile:"premium"});ctx.verifyStudioExport("/job");
// Saved wrong-profile export is never silently discarded. Cancel leaves everything.
data["/job/final.mp4"]="saved bytes";data["/job/render.status"]="OK";put("/job/studio_layout.json",{renderer_version:"5.1.6",profile:"classic"});
ctx.dialogs.confirm=()=>false;assert.throws(()=>ctx.recoverStudioExport("/job"),/Saved existing export/);assert.equal(data["/job/final.mp4"],"saved bytes");
ctx.dialogs.confirm=()=>true;ctx.java={io:{File:function(p){this.path=p;this.renameTo=function(other){data[other.path]=data[this.path];delete data[this.path];return true;};}}};
ctx.recoverStudioExport("/job");assert(!("/job/final.mp4" in data));assert(!("/job/render.status" in data));assert(Object.keys(data).some(k=>k.startsWith("/job/final.previous.")&&data[k]==="saved bytes"));
console.log("PASS migration, explicit profiles, runtime version, rendered profile guard and confirmed backup/rebuild");

console.log("PASS persistent Studio defaults, per-job override, legacy compatibility, automatic/manual gates, safety checkpoint and invalidation");
