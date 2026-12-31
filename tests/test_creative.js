const assert=require('assert'),fs=require('fs'),path=require('path'),vm=require('vm');
const read=n=>fs.readFileSync(path.join(__dirname,'../src',n+'.js'),'utf8');
const files={'/job/input.json':JSON.stringify({motion_graphics:true,dynamic_creative:true}),'/root/assets/creative_history.json':JSON.stringify([{shots:[{concept:'Old paper conveyor'}]}])};const calls=[];
const ctx={job:'/job',C:{root:'/root'},lengthCfg:()=>({scenes:6,words:12}),LENGTHS:[{},{}],readJson:(p,d)=>files[p]?JSON.parse(files[p]):d,files:{exists:p=>p in files,read:p=>files[p],getName:p=>p.split('/').pop()},fail:s=>{throw Error(s)},sheet:()=>0,dialogs:{rawInput:()=>"My topic"},runJob:(...a)=>calls.push(a),videoJsonRead:(raw,fn)=>{try{return fn(JSON.parse(raw));}catch(e){return null;}}};
vm.createContext(ctx);vm.runInContext(read('creative')+read('motion')+read('plan'),ctx);
assert(ctx.isCreativeJob('/job')&&ctx.isMotionJob('/job'));
assert.throws(()=>ctx.creativeReady(),/SVG renderer/);files['/root/.creative_version']='6.0.0 ctypes-librsvg';ctx.creativeReady();
ctx.creativeInputMenu();assert(calls[0][1].dynamic_creative&&calls[0][1].topic==='My topic');
const sc=ctx.planPrompt('source','job');assert(sc.includes('creative_direction')&&sc.includes('Old paper conveyor')&&sc.includes('source'));
const raw=JSON.stringify({job:'job',request_id:'nonce',scenes:[{index:2,objects:[{},{},{}]}]});assert(ctx.creativeCandidate(raw,'nonce',2,'job'));assert(!ctx.creativeCandidate(raw,'wrong',2,'job'));assert(!ctx.creativeCandidate(raw,'nonce',1,'job'));assert(!ctx.creativeCandidate(raw,'nonce',2,'other'));
const pr=ctx.creativeShotPrompt({title_en:'Title',scenes:[{line:'एक बात',visual:'specific object moves'}]}, {index:1,duration:2,words:['एक','बात'],starts:[0,1],timing:'provider'},'nonce',[{concept:'previous shot'}],'overlap');assert(pr.includes('nonce')&&pr.includes('previous shot')&&pr.includes('overlap')&&pr.includes('एक'));
// Generic parser path accepts matched custom shot without invoking legacy scene-count checks.
assert(ctx.readPlan([raw],'nonce',x=>ctx.creativeCandidate(x,'nonce',2,'job')));
assert(fs.readFileSync(path.join(__dirname,'../src/boot.js'),'utf8').includes('if(c===7)creativeInputMenu()'));
console.log('PASS dynamic menu, opt-in dependency guard, separate plan routing, unique request/scene validation, previous concepts, word-cue prompt and generic read recovery');
