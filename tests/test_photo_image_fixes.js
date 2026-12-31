// Executes production JS under Node with mock Android/provider primitives.
// No live account or Android device is necessary for these control-flow assertions.
const fs=require("fs"),vm=require("vm"),assert=require("assert"),path=require("path");
const root=path.join(__dirname,"../src");
function harness(){
  const data=new Map(),calls=[],opts=[],inputs=[];
  const h={data,calls,opts,inputs,job:"/job",PANEL:null,C:{root:"/root",home:"/termux"},active:{key:"gemini",name:"Gemini"},busy:true,
    files:{isFile:p=>data.has(p),exists:p=>data.has(p),read:p=>data.get(p),remove:p=>data.delete(p),write:(p,v)=>data.set(p,v),getName:p=>p.split("/").pop(),isDir:()=>true,ensureDir:()=>{}},
    save:(p,v)=>data.set(p,v),readJson:(p,d)=>data.has(p)?JSON.parse(data.get(p)):d,checkpoint:()=>{},phase:()=>{},setBadge:()=>{},toast:()=>{},log:()=>{},sanitizeLog:String,
    fail:s=>{throw Error(s)},sheet:(t,rows)=>{if(!opts.length)throw Error("No mock selection: "+t);return opts.shift();},
    dialogs:{rawInput:()=>inputs.shift(),confirm:()=>true,alert:()=>{}},Date};
  vm.createContext(h);
  for(const f of ["floating","source","capture","images","pipeline"])vm.runInContext(fs.readFileSync(path.join(root,f+".js"),"utf8"),h);
  return h;
}
function check(name,fn){fn();console.log("PASS",name);}
const scene={line:"विराट कोहली ने क्रिकेट मैच में शानदार बल्लेबाजी की",visual:"Virat Kohli wearing IPL brand jersey",search_query:"Virat Kohli RCB portrait",label:"VIRAT KOHLI",caption_en:"CRICKET UPDATE",brand:"RCB",logos:["RCB"],subject:"Virat Kohli"};
const plan={category:"SPORTS",scenes:[scene]};
function mockAttempts(h,errors){
  h.pictureAttempt=(s,i,p,t,symbolic,n)=>{h.calls.push([n,symbolic]);let err=errors.shift();if(err)throw Error(err);h.data.set(p+".png","image");return p+".png";};
  h.finalizeGeneratedImage=()=>{};h.closeImageViewer=()=>{};
}
check("two technical failures then distinct third safe request",()=>{
  const h=harness();mockAttempts(h,["timed out","Send failed",null]);assert.equal(h.picture(scene,0,"/job/s01","job",false,1,plan),true);assert.deepEqual(h.calls,[[1,false],[2,false],[3,true]]);
});
check("refused exact request is not repeated",()=>{
  const h=harness();mockAttempts(h,["Provider refused the image request",null]);assert.equal(h.picture(scene,0,"/job/s01","job",false,1,plan),true);assert.deepEqual(h.calls,[[1,false],[3,true]]);
});
check("third request is cricket-related but excludes named likeness and brand",()=>{
  const h=harness(),p=h.symbolicImagePrompt(scene,plan,0,null,"RECEIPT");
  assert.match(p,/cricket pitch/);assert.doesNotMatch(p,/Virat|Kohli|RCB|IPL/);assert.match(p,/No identifiable people/);assert.match(p,/Separate factual captions/);
});
check("symbolic reference panel preserves aspect and doesn't reuse original subject",()=>{
  const h=harness(),p=h.symbolicImagePrompt(scene,plan,0,{width:1080,height:600},"RECEIPT");assert.match(p,/16:9/);assert.doesNotMatch(p,/Virat|Kohli|RCB|IPL/);
});
check("all failed attempts return false instead of throwing",()=>{
  const h=harness();mockAttempts(h,["timed out","download nahi hui","refused"]);assert.equal(h.picture(scene,0,"/job/s01","job",false,1,plan),false);assert.equal(h.calls.length,3);
});
check("pipeline creates local card and preserves fallback marker",()=>{
  const h=harness();mockAttempts(h,["unavailable","download nahi hui","refused"]);h.loadImgCfg=()=>({mode:"ai"});h.textCard=(s,c,p)=>h.data.set(p+".png","local illustration");h.sceneImagePath=p=>h.files.isFile(p+".png")?p+".png":null;h.makeImage(plan,{i:0,prefix:"/job/s01",panel:null},"job",1);assert.equal(h.data.get("/job/s01.fallback"),"local_card");assert(h.data.has("/job/s01.png"));
});
check("safe pause and session timeout are not swallowed",()=>{
  const h=harness();mockAttempts(h,["Session time limit; use Resume"]);assert.throws(()=>h.picture(scene,0,"/job/s01","job",false,1,plan),/Session time limit/);assert.equal(h.calls.length,1);
});
check("fresh photo capture immediately reads photo and writes article",()=>{
  const h=harness();h.capturePhoto=()=>{h.calls.push("capture");h.data.set("/job/photo.png","photo");};h.readPhoto=()=>{h.calls.push("read");h.data.set("/job/article.txt","Approved photo");};h.ensurePhotoArticle();assert.deepEqual(h.calls,["capture","read"]);assert.equal(h.data.get("/job/article.txt"),"Approved photo");
});
check("resumed photo does not recapture",()=>{
  const h=harness();h.data.set("/job/photo.png","photo");h.capturePhoto=()=>{throw Error("unexpected recapture")};h.readPhoto=()=>h.data.set("/job/article.txt","Approved");h.ensurePhotoArticle();assert.equal(h.data.get("/job/article.txt"),"Approved");
});
check("photo source cannot progress without approval/article",()=>{
  const h=harness();h.data.set("/job/photo.png","photo");h.readPhoto=()=>{};assert.throws(()=>h.ensurePhotoArticle(),/not approved/);
});
check("exact pipeline routes fresh photo to ensurePhotoArticle before reference",()=>{
  const h=harness();h.C.root="/root";h.data.set("/root/.ready","yes");h.data.set("/root/.studio_version","5.1.8");h.studioJobCfg=()=>({});h.studioSummary=()=>"Premium";h.storages={create:()=>({get:()=>"",put:()=>{}})};h.configureNewJob=()=>({provider:"gemini"});h.PROVIDERS={gemini:h.active};h.snapshotJob=()=>{};h.ensurePhotoArticle=()=>{h.calls.push("photo");h.data.set(h.job+"/article.txt","Approved photo");};h.handleReferenceFlow=()=>{h.calls.push("reference");throw Error("stop fixture");};assert.throws(()=>h.pipeline(false,{photo:true}),/stop fixture/);assert.deepEqual(h.calls,["photo","reference"]);
});
check("photo parser accepts valid tagged reply and not old reply",()=>{
  const h=harness(),raw='Here is the result: {"request_id":"new","photo_type":"quote","text":"Hello {world}","seen":"A poster"}';assert.equal(h.photoResponse(raw,"new").text,"Hello {world}");assert.equal(h.photoResponse(raw,"old"),null);
});
check("photo parser handles escaped quotes and nested objects safely",()=>{
  const h=harness(),raw=JSON.stringify({request_id:"id",photo_type:"news",text:'A "quote"',seen:"image",extra:{a:1}});assert.equal(h.photoResponse(raw,"id").text,'A "quote"');
});
check("provider photo failure routes to manual source review",()=>{
  const h=harness();h.opts.push(0,2,0,0);h.inputs.push("User described a news poster");h.analyzePhotoProvider=()=>{throw Error("share unavailable")};h.readPhoto();assert.match(h.data.get("/job/article.txt"),/User described/);assert.equal(JSON.parse(h.data.get("/job/photo.json")).kind,"news");
});
check("private photo analysis is not approved or bypassed",()=>{
  const h=harness();h.data.set("/job/photo_analysis.json",JSON.stringify({photo_type:"private",text:""}));assert.throws(()=>h.readPhoto(),/Private photo/);assert(!h.data.has("/job/article.txt"));
});
check("Gemini framing invoked only for generated image and original retained",()=>{
  const h=harness();h.data.set("/job/s01.jpg","image");h.images={read:()=>({getWidth:()=>640,getHeight:()=>960,recycle:()=>{}})};h.files.copy=(a,b)=>h.data.set(b,h.data.get(a));h.android={system:{Os:{rename:(a,b)=>{h.data.set(b,h.data.get(a));h.data.delete(a);}}}};let frameCalls=[];h.reframeGenerated=(p,m,b,r)=>frameCalls.push([p,b,r]);h.finalizeGeneratedImage("/job/s01.jpg","/job/s01","gemini",true);assert(h.data.has("/job/originals/s01.jpg"));assert.deepEqual(frameCalls,[["/job/s01",8,0]]);assert.equal(h.data.get("/job/s01.fallback"),"symbolic");assert.equal(JSON.parse(h.data.get("/job/s01.generated.json")).provider,"gemini");
});
