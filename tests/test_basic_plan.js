/* Offline tests of production basic script detection + recovery controller. */
const assert=require("assert"),vm=require("vm"),fs=require("fs"),path=require("path");
const read=n=>fs.readFileSync(path.join(__dirname,"../src",n+".js"),"utf8");
const code=read("plan")+"\n"+read("commentary").replace(/<frame id="root" bg="#00000000"\/>/g,"null")+"\n"+read("video_app");
const tag="1798638545719";
const plan={job:tag,title_en:"Original test title",category:"TECH",scenes:Array.from({length:6},(_,i)=>({line:"यह एक असली परीक्षण है "+i,visual:"Original detailed test picture "+i,caption_en:"TEST"})),social:{youtube:{description:"Original description ".repeat(130)}}};
const json=JSON.stringify(plan),partial=json.slice(0,95);
const node=(text,desc="",extra={})=>Object.assign({text:()=>text,desc:()=>desc,className:()=>"android.widget.TextView",id:()=>"",enabled:()=>true},extra);
function harness(){
 let now=100000,clip="";
 const calls=[],records={},choices=[];
 const c={calls,records,choices,job:"/job",started:now,Date:{now:()=>now},sleep:ms=>now+=ms,elapsed:()=>now-100000,
   active:{name:"Gemini",key:"gemini",stop:/^stop generating$/i},
   files:{exists:p=>Object.hasOwn(records,p),read:p=>records[p]},save:(p,s)=>records[p]=s,
   log:s=>calls.push(s),checkpoint:()=>{},fail:s=>{throw Error(s)},pauseReference:s=>{throw Error(s)},
   providerAvailable:()=>true,providerPollReady:()=>true,resetWindowPolling:()=>{},providerFrameSafe:()=>true,
   providerNodes:()=>[],tap:n=>{calls.push("tap:"+n.desc());return true;},getClip:()=>clip,setTestClip:s=>clip=s,
   ensureProviderWindow:()=>calls.push("open"),freshChat:()=>calls.push("fresh"),send:s=>calls.push("send"),
   lengthCfg:()=>({scenes:6,words:12}),loadRefMeta:()=>null,photoStyle:()=>"",
   sheet:()=>choices.shift(),dialogs:{confirm:()=>true,alert:()=>{}}
 };
 vm.createContext(c);vm.runInContext(code,c);return c;
}
function test(name,f){f();console.log("PASS "+name);}
test("strict job and mandatory scene validation; valid plan preserves all social data",()=>{
 const c=harness();assert.deepEqual(JSON.parse(JSON.stringify(c.valid(json,tag))),plan);
 assert.equal(c.valid(json,"wrong"),null);assert.equal(c.valid(json.slice(0,-10),tag),null);
 let bad=JSON.parse(json);bad.scenes[0]=null;assert.equal(c.valid(JSON.stringify(bad),tag),null);
 bad=JSON.parse(json);bad.scenes[1].line="English only";assert.equal(c.valid(JSON.stringify(bad),tag),null);
});
test("markup, unescaped quote repair, HTML entities, split accessibility lines",()=>{
 const c=harness(),raw=json.replace("Original detailed test picture 0",'Original "detailed" test picture 0');
 assert(c.valid("Here is JSON:\n"+String.fromCharCode(96).repeat(3)+"json\n"+raw+"\n"+String.fromCharCode(96).repeat(3),tag));
 assert(c.valid(json.replace(/\[/g,"&#91;").replace(/\]/g,"&#93;"),tag));
 assert(c.readPlan(JSON.stringify(plan,null,2).split("\n"),tag));
});
test("full raw text read immediately despite generic content description",()=>{
 const c=harness();c.providerNodes=()=>[node(json,"AI response")];
 const p=c.planReadResponse(tag,360000);assert(p);assert(c.elapsed()<1000);assert.equal(c.calls.filter(x=>x.startsWith("tap:")).length,0);
});
test("Copy response reads complete offscreen JSON with no long hold",()=>{
 const c=harness(),copy=node("","Copy response");c.providerNodes=()=>[node(partial),copy];
 c.tap=n=>{assert.strictEqual(n,copy);c.setTestClip(json);return true;};
 assert(c.planReadResponse(tag,360000));assert(c.elapsed()<1500);
});
test("stable partial response scrolls to latest and copies full JSON",()=>{
 const c=harness(),arrow=node("","Scroll to bottom"),copy=node("","Copy response");let bottom=false;
 c.providerNodes=()=>bottom?[node("last lines"),copy]:[node(partial),arrow];
 c.tap=n=>{if(n===arrow)bottom=true;else if(n===copy)c.setTestClip(json);else throw Error("unexpected tap");return true;};
 assert(c.planReadResponse(tag,360000));assert(c.elapsed()<15000);
});
test("unlabelled offscreen response uses scoped accessibility scroll, not blind tap",()=>{
 const c=harness(),copy=node("","Copy response");let bottom=false;
 const sc=node("", "",{scrollable:()=>true,scrollForward:()=>{bottom=true;return true;},bounds:()=>({left:0,right:100,top:0,bottom:200})});
 c.providerNodes=()=>bottom?[copy]:[node(partial),sc];
 c.tap=n=>{assert.strictEqual(n,copy);c.setTestClip(json);return true;};
 assert(c.planReadResponse(tag,360000));assert(c.elapsed()<15000);
});
test("wrong clipboard rejected; completed unreadable reply exits to recovery in under 35 seconds",()=>{
 const c=harness(),copy=node("","Copy response");
 c.providerNodes=()=>[node(partial),copy];c.setTestClip(JSON.stringify({...plan,job:"wrong"}));
 assert.equal(c.planReadResponse(tag,360000),null);assert(c.elapsed()<35000);
});
test("long active generation is not stopped by the early completed-response timeout",()=>{
 const c=harness(),stop=node("","Stop generating");
 c.providerNodes=()=>c.elapsed()<95000?[node(partial),stop]:[node(json,"AI response")];
 assert(c.planReadResponse(tag,360000));assert(c.elapsed()>=95000&&c.elapsed()<97000);
});
test("Resume existing 5.1.4 job accepts current response without opening fresh chat or sending",()=>{
 const c=harness();c.providerNodes=()=>[node(json)];
 assert(c.makePlan("article",tag,true));assert(!c.calls.includes("fresh")&&!c.calls.includes("send"));
});
test("Resume with saved full clipboard accepts it before even accessing provider",()=>{
 const c=harness();c.setTestClip(json);c.providerNodes=()=>{throw Error("should not access provider")};
 assert(c.makePlan("article",tag,true));assert(!c.calls.includes("fresh")&&!c.calls.includes("send"));
});
test("new job sends once; first response is captured immediately",()=>{
 const c=harness();c.providerNodes=()=>[node(json)];
 assert(c.makePlan("article",tag,false));assert.equal(c.calls.filter(x=>x==="send").length,1);
 assert.equal(JSON.parse(c.records["/job/plan_request.json"]).state,"sent");
});
test("unreadable resumed response supports manual clipboard/file import without a new request",()=>{
 const c=harness();c.providerNodes=()=>[node(partial)];c.choices.push(2);
 c.videoChooseJsonInput=()=>json;
 assert(c.makePlan("article",tag,true));assert(!c.calls.includes("fresh")&&!c.calls.includes("send"));
});
test("pause while reading propagates safely without new generation",()=>{
 const c=harness();c.providerNodes=()=>[node(partial)];c.checkpoint=()=>{if(c.elapsed()>2000)throw Error("Paused");};
 assert.throws(()=>c.planReadResponse(tag,360000),/Paused/);assert(!c.calls.includes("send"));
});
test("stale copy control is followed by scroll recovery; multiple scrolls keep prior matching evidence",()=>{
 const c=harness(),stale=node("","Copy response"),copy=node("","Copy response");
 let step=0;const sc=node("", "",{scrollable:()=>true,scrollForward:()=>{step++;return true;},bounds:()=>({left:0,right:100,top:0,bottom:200})});
 c.providerNodes=()=>step>=3?[copy]:step===0?[node(partial),stale,sc]:[node("offscreen middle of current response"),sc];
 c.tap=n=>{if(n===stale)c.setTestClip(JSON.stringify({...plan,job:"wrong"}));else if(n===copy)c.setTestClip(json);else throw Error("unexpected tap");return true;};
 assert(c.planReadResponse(tag,360000));assert(step>=3&&c.elapsed()<24000);
});
test("provider window unavailable does not consume the whole generation timeout",()=>{
 const c=harness();c.providerPollReady=()=>false;
 assert.equal(c.planReadResponse(tag,360000),null);assert(c.elapsed()<23000);
});
test("completion control with inaccessible JSON offers bounded recovery",()=>{
 const c=harness();c.providerNodes=()=>[node("","Good response")];
 assert.equal(c.planReadResponse(tag,360000),null);assert(c.elapsed()<35000);
});
console.log("BASIC PLAN REGRESSION PASSED");
