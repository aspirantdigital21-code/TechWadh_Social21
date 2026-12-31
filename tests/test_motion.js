const assert=require('assert'),fs=require('fs'),path=require('path'),vm=require('vm');
const read=n=>fs.readFileSync(path.join(__dirname,'../src',n+'.js'),'utf8');
const data={},calls=[];
let context={job:'/job',C:{root:'/root'},LENGTHS:[{}, {sec:30,scenes:6,words:10}],lengthCfg:()=>({sec:30,scenes:6,words:10}),
readJson:(p,d)=>p in data?JSON.parse(data[p]):d,
files:{exists:p=>p in data,read:p=>data[p]},fail:s=>{throw Error(s)},sheet:()=>0,dialogs:{rawInput:()=>"My concept"},runJob:(...a)=>calls.push(a)};
vm.createContext(context);vm.runInContext(read('motion')+read('plan'),context);
assert(!context.isMotionJob('/job'));data['/job/input.json']='{"motion_graphics":true}';
assert(context.isMotionJob('/job'));const prompt=context.planPrompt("Example source","xyz");
assert(prompt.includes('6')&&prompt.includes('Example source')&&prompt.includes('motion: {type')&&prompt.includes('"xyz"'));
assert.throws(()=>context.motionReady(),/Pillow/);
data['/root/.motion_version']='5.2.0';context.motionReady();
context.motionInputMenu();assert(calls[0][1].motion_graphics&&calls[0][1].topic==='My concept');
console.log('PASS independent job type, main menu topic routing, motion prompt and optional dependency guard');
