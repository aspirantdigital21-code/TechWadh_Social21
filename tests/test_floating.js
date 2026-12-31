const vm=require('vm'), fs=require('fs'), assert=require('assert'), path=require('path');
const src=fs.readFileSync(path.join(__dirname,'../src/floating.js'),'utf8');
function h(){
 let time=100, calls=[], json={}, current='com.other', wins=[];
 const c={calls,json,job:'/job',C:{root:'/root'},active:{key:'chatgpt',pkg:'com.openai.chatgpt',pkgs:['com.openai.chatgpt'],name:'ChatGPT'},device:{width:1080,height:2400},
 Date:{now:()=>time},sleep:n=>time+=n,checkpoint:()=>{},readJson:(p,d)=>json[p]||d,save:(p,s)=>json[p]=JSON.parse(s),phase:s=>calls.push(s),log:()=>{},sanitizeLog:String,fail:s=>{throw Error(s)},currentPackage:()=>current,
 isProviderPkg:p=>p==='com.openai.chatgpt',app:{launchPackage:p=>{calls.push('launch');current=p;return true}},click:(x,y)=>{calls.push([x,y]);return true},back:()=>calls.push('back'), recents:()=>calls.push('recents')};
 vm.createContext(c);vm.runInContext(src,c);
 c.interactiveWindows=()=>wins;c.enableInteractiveWindows=()=>true;
 c.waitFor=f=>{if(!f())throw Error('timeout');return true};
 c.nativeFreeformLaunch=()=>{calls.push('native');return false};
 c.tryRecentsFloating=()=>{calls.push('recents-attempt');return false};
 c.setWindows=v=>wins=v;c.setCurrent=v=>current=v;
 return c;
}
const rect=(left,top,right,bottom)=>({left,top,right,bottom});
const win=(pkg,bounds,id=1,layer=1,focused=false,type=1)=>({pkg,bounds,id,layer,focused,active:focused,type,root:{}});
const floating=()=>win('com.openai.chatgpt',rect(500,400,1030,1600),1,3,true);
function test(n,f){f();console.log('PASS',n)}
test('classifies full, floating, mini, invalid',()=>{const c=h();assert.equal(c.classifyProviderRect(rect(0,0,1080,1300),1080,2400),'full');assert.equal(c.classifyProviderRect(floating().bounds,1080,2400),'floating');assert.equal(c.classifyProviderRect(rect(800,0,1030,350),1080,2400),'compact');assert.equal(c.classifyProviderRect(rect(0,0,0,0),1080,2400),'absent')});
test('existing native floating reused while another app is current',()=>{const c=h();c.setWindows([floating(),win('com.other',rect(0,0,1080,2400),2,1)]);assert(c.ensureProviderWindow());assert.deepEqual(c.calls,[]);assert.equal(c.json['/job/provider_window.json'].actual,'floating');});
test('native launch verified and reused',()=>{const c=h();c.nativeFreeformLaunch=()=>{c.calls.push('native');c.setWindows([floating()]);return true};c.ensureProviderWindow();c.ensureProviderWindow();assert.deepEqual(c.calls,['native']);});
test('Recents fallback verified',()=>{const c=h();c.tryRecentsFloating=()=>{c.calls.push('recents-attempt');c.setWindows([floating()]);return true};assert(c.ensureProviderWindow());assert.equal(c.json['/job/provider_window.json'].actual,'floating');assert.deepEqual(c.calls,['native','launch','recents-attempt']);});
test('normal fallback on unsupported OEM does not retry every scene',()=>{const c=h();c.ensureProviderWindow();c.ensureProviderWindow();assert.equal(c.calls.filter(x=>x==='native').length,1);assert.equal(c.json['/job/provider_window.json'].actual,'normal');});
test('explicit normal mode skips floating launch',()=>{const c=h();c.json['/job/job_settings.json']={provider_window:'full'};c.ensureProviderWindow();assert.deepEqual(c.calls,['launch']);});
test('coordinate mapping and unrelated app/IME occlusion',()=>{const c=h();c.setWindows([floating()]);assert(c.providerRelativeClick(.5,.5));assert.deepEqual(c.calls,[[765,1000]]);assert(!c.providerClick(10,10));c.setWindows([floating(),win('keyboard',rect(0,850,1080,2400),2,4,false,2)]);assert(!c.providerRelativeClick(.5,.5));assert(!c.providerFrameSafe());});
test('mini window is not usable',()=>{const c=h();c.setWindows([win('com.openai.chatgpt',rect(980,30,1040,200))]);assert(!c.providerAvailable());assert.equal(c.providerRect(),null);});
test('background app back is not sent',()=>{const c=h();assert(!c.providerBack());assert.deepEqual(c.calls,[]);});
test('provider recovery capped at two attempts',()=>{const c=h();let count=0;c.ensureProviderWindow=()=>{count++};c.providerPollReady();for(let i=0;i<5;i++){c.sleep(5000);c.providerPollReady()}assert.equal(count,2);});
test('native tree package filtering',()=>{const c=h(),node=(pkg,kids=[])=>({getPackageName:()=>pkg,isVisibleToUser:()=>true,getChildCount:()=>kids.length,getChild:i=>kids[i]});let w=floating();let arr=c.flattenNative(node(w.pkg,[node('other'),node(w.pkg)]),w,false);assert.equal(arr.length,2);});

test('screenshot-sized compact window reused without expansion',()=>{const c=h();c.setWindows([win('com.openai.chatgpt',rect(760,100,1040,690),1,5,false)]);assert(c.providerAvailable());assert(c.ensureProviderWindow());assert.deepEqual(c.calls,[]);assert.equal(c.json['/job/provider_window.json'].actual,'compact');assert(c.providerFrameSafe());});
test('same-provider popup included and accepts its own tap',()=>{const c=h();const a=floating(),p=win('com.openai.chatgpt',rect(750,520,1010,820),2,5,true);c.setWindows([a,p]);assert.equal(c.providerWindowsForActions([a,p],a).length,2);assert(c.providerClick(850,600));});
const capture=fs.readFileSync(path.join(__dirname,'../src/capture.js'),'utf8');
function downloadHarness(){
  const c=h();vm.runInContext(capture,c);
  c.active.key='gemini';c.active.save=/^(download|save|download image)$/i;
  const makeRect=(l,t,r,b)=>({left:l,top:t,right:r,bottom:b,width:()=>r-l,height:()=>b-t,centerX:()=>Math.round((l+r)/2),centerY:()=>Math.round((t+b)/2)});
  c.button=(text,desc,id,l,t,r,b)=>({text:()=>text,desc:()=>desc,id:()=>id,bounds:()=>makeRect(l,t,r,b),clickable:()=>true});
  c.setWindows([win('com.openai.chatgpt',rect(760,100,1040,690),1,5,true)]);
  c.editor=()=>true;c.isViewerScreen=()=>false;c.downloadMenuOCR=()=>false;
  c.findImageNode=()=>null;c.frameCandidate=()=>null;
  return c;
}
test('compact exact download and resource ID action are recognized',()=>{const c=downloadHarness(),d=c.button('','Download full-size image','',900,350,940,380),id=c.button('','','com.foo:id/download_image_button',900,350,940,380);assert.equal(c.findDownloadAction([d]),d);assert.equal(c.findDownloadAction([id]),id);assert.equal(c.findDownloadAction([c.button('','Scroll to bottom','',900,350,940,380)]),null);});
test('direct accessible download without opening viewer',()=>{const c=downloadHarness(),d=c.button('','Download image','',900,350,940,380);c.nodes=()=>[d];c.tap=n=>{c.calls.push(n===d?'download':'other');return true};assert(c.triggerImageDownload({x:778,y:290,w:245,h:330},true));assert.deepEqual(c.calls,['download']);});
test('image-specific overflow preferred over top app menu',()=>{const c=downloadHarness(),top=c.button('','More options','',1000,105,1030,135),more=c.button('','More options','',990,298,1023,328),d=c.button('Download full-size image','','',800,330,950,360);let shown=false;c.nodes=()=>shown?[d]:[top,more];c.tap=n=>{c.calls.push(n===more?'image-menu':n===d?'download':'wrong');if(n===more)shown=true;return true};assert(c.triggerImageDownload({x:778,y:290,w:245,h:330},true));assert.deepEqual(c.calls,['image-menu','download']);});
test('unlabelled compact overflow uses image-relative coordinates then verified action',()=>{const c=downloadHarness(),d=c.button('Download image','','',800,330,950,360);let shown=false;c.nodes=()=>shown?[d]:[];c.providerClick=(x,y)=>{c.calls.push([Math.round(x),Math.round(y)]);shown=true;return true};c.tap=n=>n===d;assert(c.triggerImageDownload({x:778,y:290,w:245,h:330},true));assert.deepEqual(c.calls,[[1008,308]]);});
test('OCR menu text with confidence, rejects lone artwork word',()=>{const c=downloadHarness(),header='level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext';const a='5\t1\t1\t1\t1\t1\t10\t50\t100\t20\t94\tDownload',b='5\t1\t1\t1\t1\t2\t115\t50\t80\t20\t90\timage',share='5\t1\t1\t1\t2\t1\t10\t80\t70\t20\t95\tShare';assert.equal(c.parseDownloadMenuTsv([header,a].join('\n')),null);const hit=c.parseDownloadMenuTsv([header,a,b,share].join('\n'));assert.equal(hit.x,60);assert.equal(hit.y,60);});
