const assert=require("assert"),vm=require("vm"),fs=require("fs"),path=require("path");
const read=n=>fs.readFileSync(path.join(__dirname,"../src/",n+".js"),"utf8");
const code=read("commentary").replace(/<frame id="root" bg="#00000000"\/>/g,"null")+"\n"+read("video_app");
const filename="InfoReel_123_abcd-1.mp4",chunk={id:"abcd-1",index:1,file:"/job/video_analysis/chunk_01.mp4"};
function rect(l=0,t=0,r=100,b=40){return {left:l,top:t,right:r,bottom:b,centerX:()=>Math.round((l+r)/2),centerY:()=>Math.round((t+b)/2)}}
function node(text="",desc="",id="",cls="android.widget.TextView",bounds=rect(),enabled=true){return {text:()=>text,desc:()=>desc,id:()=>id,className:()=>cls,bounds:()=>bounds,enabled:()=>enabled,clickable:()=>true,click:()=>true,parent:()=>null,setText:()=>true}}
function h(){
 let now=1;const calls=[],records={};
 const c={calls,records,job:"/job",active:{key:"chatgpt",name:"ChatGPT",pkg:"com.openai.chatgpt",send:/^send$/i,stop:/^stop$/i},PROVIDERS:{chatgpt:{key:"chatgpt",name:"ChatGPT",pkg:"com.openai.chatgpt",send:/^send$/i,stop:/^stop$/i},gemini:{key:"gemini",name:"Gemini",pkg:"com.google.android.apps.bard",send:/^send$/i,stop:/^stop$/i}},
 Date:{now:()=>now},sleep:n=>now+=n,checkpoint:()=>{},fail:s=>{throw Error(s)},phase:s=>calls.push(s),
 waitFor:(f,ms,msg,step)=>{let end=now+ms;while(now<end){const x=f();if(x)return x;now+=Math.max(step||500,1)}throw Error(msg)},
 readJson:(p,d)=>records[p]?JSON.parse(records[p]):d,save:(p,s)=>records[p]=s,files:{remove:p=>delete records[p],isFile:()=>true,getName:p=>p.split("/").pop()},
 resetProviderWindowSession:()=>{},resetWindowPolling:()=>{},providerAvailable:()=>true,providerPollReady:()=>true,providerRect:()=>rect(0,0,500,800),rectHeight:r=>r.bottom-r.top,
 interactiveWindows:()=>[],currentPackage:()=> "com.openai.chatgpt",flattenNative:()=>[],providerNodes:()=>[],editor:()=>node("","","","EditText"),tap:n=>!!n,
 match:()=>null,videoClipboard:()=>"",label:n=>n.desc()||n.text(),freshChat:()=>calls.push("fresh"),ensureProviderWindow:()=>calls.push("restore")};
 vm.createContext(c);vm.runInContext(code,c);return c;
}
function test(n,fn){fn();console.log("PASS",n)}
test("provider composer attachment action recognized, stale generic plus ignored",()=>{
 const c=h(),ed=node("","","","EditText",rect(80,700,420,760));
 assert(c.videoAttachButton([node("","Add attachment")],ed));
 assert(c.videoAttachButton([node("","","com.app:id/composer_plus")],ed));
 assert(!c.videoAttachButton([node("+","","","TextView",rect(0,10,30,40))],ed));
 assert(c.videoAttachButton([node("+","","","TextView",rect(0,710,30,750))],ed));
});
test("Files prioritized over gallery and unrelated provider actions",()=>{
 const c=h(),files=node("Files"),gallery=node("Gallery");
 assert.equal(c.videoFileMenu([files,gallery,node("Create image")]),files);
 assert.equal(c.videoFileMenu([gallery]),gallery);
 assert.equal(c.videoFileMenu([node("Generate image"),node("Delete all")]),null);
});
test("exact staged video filename only, no partial matching or search field",()=>{
 const c=h(),correct=node(filename),wrong=node(filename+".bak"),other=node("random.mp4");
 assert.equal(c.videoExactPickerFile([wrong,other,correct],filename),correct);
 assert.equal(c.videoExactPickerFile([wrong,other,node(filename,"","search_src_text","EditText")],filename),null);
 assert(c.videoFileNameMatches("Video, "+filename+", 2 MB",filename));
 assert(!c.videoFileNameMatches(filename+" copy.mp4",filename));
});
test("ambiguous same-name rows are refused",()=>{
 const c=h();assert.equal(c.videoExactPickerFile([node(filename,"","","TextView",rect(0,20,100,40)),node(filename,"","","TextView",rect(0,100,100,140))],filename),null);
});
test("known focused picker selected; unrelated or background app ignored",()=>{
 const c=h(),a={pkg:"com.google.android.documentsui",type:1,id:2,layer:3,focused:true},b={pkg:"com.bank.app",type:1,id:3,layer:9,focused:true},d={pkg:"com.android.documentsui",type:1,id:4,layer:8,focused:false};
 c.interactiveWindows=()=>[a,b,d];assert.equal(c.videoPickerWindow(),a);c.interactiveWindows=()=>[b,d];assert.equal(c.videoPickerWindow(),null);
});
test("picker search types exact generated name then selects exact row, never wrong item",()=>{
 const c=h();let stage=0,typed=null,selected=null;
 const search=node("Search"),ed=node("Search files","","search_src_text","EditText"),wrong=node("other.mp4"),right=node(filename);
 ed.setText=t=>{typed=t;stage=2;return true};
 c.videoPickerIsActive=()=>true;c.videoPickerNodes=()=>stage===0?[search,wrong]:stage===1?[ed,wrong]:[ed,wrong,right];
 c.videoPickerTap=n=>{if(n===search){stage=1;return true}selected=n;return true};
 assert(c.videoSelectExactFile(filename));assert.equal(typed,filename);assert.equal(selected,right);
});
test("picker with no exact filename times out without selecting other media",()=>{
 const c=h();c.videoPickerIsActive=()=>true;c.videoPickerNodes=()=>[node("unrelated.mp4")];let taps=0;c.videoPickerTap=()=>{taps++;return true};
 assert(!c.videoSelectExactFile(filename));assert.equal(taps,0);
});
test("upload button is not an attachment, generic chip requires verified selection",()=>{
 const c=h();
 assert(!c.videoAttachmentState([node("Upload files")],filename,true).confirmed);
 assert(!c.videoAttachmentState([node("Remove attachment")],filename,false).confirmed);
 assert(c.videoAttachmentState([node("Remove attachment")],filename,true).confirmed);
 assert(c.videoAttachmentState([node(filename)],filename,false).confirmed);
 assert(c.videoAttachmentState([node(filename),node("Uploading video")],filename,true).uploading);
 assert(c.videoAttachmentState([node("Video uploads are not supported")],filename,true).unsupported);
});
test("no send if actual attachment missing",()=>{
 const c=h();let sent=0;c.providerNodes=()=>[node("Upload files")];c.tap=()=>{sent++;return true};
 assert.throws(()=>c.videoSendAttachedPrompt({name:filename},"prompt"),/no longer verified/);assert.equal(sent,0);
});
test("verified attachment is required before and after setting prompt",()=>{
 const c=h();let filled=false,sent=false;const ed=node("","","","EditText");
 ed.setText=p=>{filled=p==="actual prompt";return true};
 c.editor=()=>ed;c.providerNodes=()=>[node(filename)];c.match=()=>node("Send");c.tap=()=>{sent=true;return true};
 c.videoSendAttachedPrompt({name:filename},"actual prompt");assert(filled&&sent);
 const d=h();let state=0;const e=node("","","","EditText");e.setText=()=>{state=1;return true};d.editor=()=>e;d.providerNodes=()=>state?[]:[node(filename)];d.tap=()=>{throw Error("unsafe send")};
 assert.throws(()=>d.videoSendAttachedPrompt({name:filename},"p"),/prompt not sent/);
});
test("response matches actual request, refuses schema echo and missing media",()=>{
 const c=h(),p={analysis_id:chunk.id,request_id:"req",media_received:true,summary:"Observed road",shots:[{start:0,end:2,visual:"Car moves"}]};
 assert(c.videoAppResponse("old {}\n"+JSON.stringify(p)+"\nother {}",chunk.id,"req"));
 assert(!c.videoAppResponse(JSON.stringify(p),chunk.id,"wrong"));
 assert(!c.videoAppResponse(JSON.stringify({...p,summary:"..."}),chunk.id,"req"));
 assert(!c.videoAppResponse(JSON.stringify({...p,media_received:undefined}),chunk.id,"req"));
 assert(c.videoAppResponse(JSON.stringify({...p,media_received:false}),chunk.id,"req").missing);
});
test("automatic app end-to-end controller invokes attachment, send, response and real backend action without API",()=>{
 const c=h();let req=null;
 c.videoStagePath=()=>{c.calls.push("stage");return {name:filename,path:"/sdcard/Download/"+filename}};
 c.videoRestoreAfterPicker=()=>c.calls.push("restore-after-picker");c.videoAttachActual=(s,route)=>{assert.equal(s.name,filename);assert.equal(route,"picker");c.calls.push("attach")};
 c.videoSendAttachedPrompt=(s,p)=>{assert(p.includes("media_received")&&p.includes("actual attached video"));c.calls.push("send")};
 c.videoReadAppResponse=(ch,rec)=>{req=rec.request_id;c.calls.push("response");return {analysis_id:ch.id,request_id:req,media_received:true,summary:"Observed",shots:[{start:0,end:2,visual:"Footage"}]}};
 c.videoHelper=(action,args)=>{c.calls.push(action+":"+args.join(","));return action==="analysis_prompt"?{prompt:"Analyze"}:{status:"accepted"}};
 c.videoRemoveStage=()=>c.calls.push("cleanup");
 assert.equal(c.videoAppAnalyze(chunk,"gemini","picker").status,"accepted");
 assert(c.calls.includes("analyze:1,app"));assert(!c.calls.some(x=>/analyze:1,api/.test(x)));
 assert.equal(JSON.parse(c.records["/job/video_analysis/app_attempt_01.json"]).state,"accepted");
 assert.equal(JSON.parse(c.records["/job/video_analysis/app_01.json"]).request_id,req);
 assert.equal(c.active.key,"chatgpt");
});
test("resume re-reads sent request rather than reuploading",()=>{
 const c=h();c.records["/job/video_analysis/app_attempt_01.json"]=JSON.stringify({analysis_id:chunk.id,request_id:"resume",provider:"gemini",stage:{name:filename},state:"sent"});
 c.videoStagePath=()=>{throw Error("duplicate upload")};c.videoAttachActual=()=>{throw Error("duplicate attach")};c.videoSendAttachedPrompt=()=>{throw Error("duplicate send")};
 c.videoReadAppResponse=(ch,rec)=>({analysis_id:ch.id,request_id:rec.request_id,media_received:true,summary:"Observed",shots:[{start:0,end:1,visual:"Video"}]});
 c.videoHelper=(a,args)=>{assert.equal(a,"analyze");assert.equal(args[1],"app");return {accepted:true}};c.videoRemoveStage=()=>{};
 assert(c.videoAppAnalyze(chunk,"gemini","picker").accepted);
});
test("attachment failure prevents send and backend acceptance",()=>{
 const c=h();c.videoStagePath=()=>({name:filename,path:"/sdcard/Download/"+filename});
 c.videoRestoreAfterPicker=()=>{};c.videoAttachActual=()=>{throw Error("no attach")};c.videoSendAttachedPrompt=()=>{throw Error("unsafe send")};c.videoHelper=()=>{throw Error("unsafe helper")};
 assert.throws(()=>c.videoAppAnalyze(chunk,"gemini","picker"),/no attach/);
 assert.equal(JSON.parse(c.records["/job/video_analysis/app_attempt_01.json"]).state,"prepared");
});
test("share route explicitly targets provider and still requires attachment",()=>{
 const c=h();let share=0,verify=0;c.videoTargetedShare=()=>{share++;return true};c.videoWaitAttachment=()=>{verify++;return true};
 assert(c.videoAttachActual({name:filename,path:"/sdcard/Download/"+filename},"share"));assert.equal(share,1);assert.equal(verify,1);
});
test("picker path opens upload action and selects exact video before verification",()=>{
 const c=h();let stage=0,selected=false,proof=false;
 const plus=node("Add attachment"),files=node("Files");
 c.providerNodes=()=>stage===0?[plus]:stage===1?[files]:[];
 c.videoPickerIsActive=()=>stage===2;
 c.tap=n=>{if(n===plus){stage=1;return true}if(n===files){stage=2;return true}return false};
 c.videoSelectExactFile=name=>{assert.equal(name,filename);selected=true;stage=3;return true};
 c.videoPickerConfirmSelection=()=>{};
 c.videoWaitAttachment=()=>{assert(selected);proof=true;return true};
 assert(c.videoAttachActual({name:filename,path:"/sdcard/Download/"+filename},"picker"));assert(proof);
});
test("script response parses adjacent JSON but requires exact script nonce",()=>{
 const c=h();vm.runInContext(read("commentary").replace(/<frame id="root" bg="#00000000"\/>/g,"null"),c);
 const p={job:"123",source_sha256:"h",script_request_id:"unique",title_en:"Actual",scenes:[{line:"यह दृश्य है",source_start:0,source_end:2,reason:"Observed"}]};
 assert(c.videoScriptAppResponse("old {}\n"+JSON.stringify(p)+"\nother {}","123","h","unique"));
 assert(!c.videoScriptAppResponse(JSON.stringify(p),"123","h","stale"));
});
console.log("VIDEO APP CONTROLLER PASSED");
