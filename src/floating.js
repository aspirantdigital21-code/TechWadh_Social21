// InfoReel native provider window controller. No root or Shizuku required for the
// accessibility path. All launches are verified from Android's window bounds.
var FLOAT_CONTROLLER_VERSION="4.7-floating-patch-2";
var windowSession={owner:"",fallback:false,missingAt:0,recoveries:0,openedByUs:false};

function getProviderWindowMode(){
  var cfg=job?readJson(job+"/job_settings.json",{}):{};
  var last=readJson(C.root+"/assets/last_job.json",{});
  return (cfg.provider_window||last.provider_window)==="full"?"full":"floating";
}
function resetProviderWindowSession(){
  windowSession={owner:active.key,fallback:false,missingAt:0,recoveries:0,openedByUs:false};
}
function rectFromNative(r){return {left:Number(r.left),top:Number(r.top),right:Number(r.right),bottom:Number(r.bottom)};}
function rectWidth(r){return r.right-r.left;}
function rectHeight(r){return r.bottom-r.top;}
function areaOf(r){return Math.max(0,rectWidth(r))*Math.max(0,rectHeight(r));}
function pointInside(r,x,y){return r&&x>=r.left&&x<r.right&&y>=r.top&&y<r.bottom;}
function intersectRect(a,b){return {left:Math.max(a.left,b.left),top:Math.max(a.top,b.top),right:Math.min(a.right,b.right),bottom:Math.min(a.bottom,b.bottom)};}
function screenRect(){return {left:0,top:0,right:device.width,bottom:device.height};}
function classifyProviderRect(r,w,h){
  var rw=rectWidth(r),rh=rectHeight(r);
  if(rw<=0||rh<=0)return "absent";
  // Full width with IME/keyboard showing is not a floating window.
  if(rw>=w*.92||rh>=h*.96)return "full";
  if(rw<Math.max(90,w*.12)||rh<Math.max(140,h*.12))return "mini";
  if(rw<w*.30||rh<h*.24)return "compact";
  return "floating";
}
function enableInteractiveWindows(){
  try{
    var service=auto.service,info=service.getServiceInfo();
    var flag=android.accessibilityservice.AccessibilityServiceInfo.FLAG_RETRIEVE_INTERACTIVE_WINDOWS;
    if((Number(info.flags)&flag)===0){info.flags=Number(info.flags)|flag;service.setServiceInfo(info);}
    return true;
  }catch(e){return false;}
}
function interactiveWindows(){
  try{
    enableInteractiveWindows();
    var arr=auto.service.getWindows(),out=[];
    if(!arr)return out;
    for(var i=0;i<arr.size();i++){
      var w=arr.get(i),root=w.getRoot();if(!root)continue;
      var p=String(root.getPackageName()||""),r=new android.graphics.Rect();w.getBoundsInScreen(r);
      var bounds=intersectRect(rectFromNative(r),screenRect());
      if(areaOf(bounds)>0)out.push({pkg:p,root:root,bounds:bounds,id:Number(w.getId()),type:Number(w.getType()),layer:Number(w.getLayer()),focused:!!w.isFocused(),active:!!w.isActive()});
    }
    return out;
  }catch(e){return [];}
}
function selectProviderWindow(list,pkgs,w,h){
  var selected=null,best=-1;
  list.forEach(function(x){
    if(x.type!==1||pkgs.indexOf(x.pkg)<0)return;
    var score=areaOf(x.bounds)+(x.pkg===pkgs[0]?w*h*2:0);
    if(score>best){best=score;selected=x;}
  });
  if(!selected)return null;
  selected.state=classifyProviderRect(selected.bounds,w,h);
  return selected;
}
function isFloatingState(state){return state==="floating"||state==="compact";}
function providerWindow(){return selectProviderWindow(interactiveWindows(),active.pkgs,device.width,device.height);}
function providerAvailable(){
  var w=providerWindow();
  if(w&&isFloatingState(w.state))return true;
  if(w&&w.state==="full")return w.focused||w.active||isProviderPkg(currentPackage());
  if(w&&w.state==="mini")return false;
  return isProviderPkg(currentPackage());
}
function providerRect(){
  var w=providerWindow();
  if(w&&w.state!=="mini"&&providerAvailable())return w.bounds;
  if(!w&&isProviderPkg(currentPackage()))return screenRect();
  return null;
}
// Native AccessibilityNodeInfo adapter, with the same small interface used by
// the existing selectors. It scopes actions to the selected application's window.
function NativeNode(raw,win){this.raw=raw;this.win=win;}
NativeNode.prototype.text=function(){return String(this.raw.getText()||"");};
NativeNode.prototype.desc=function(){return String(this.raw.getContentDescription()||"");};
NativeNode.prototype.className=function(){return String(this.raw.getClassName()||"");};
NativeNode.prototype.id=function(){return String(this.raw.getViewIdResourceName()||"");};
NativeNode.prototype.bounds=function(){var r=new android.graphics.Rect();this.raw.getBoundsInScreen(r);return r;};
NativeNode.prototype.parent=function(){var p=this.raw.getParent();return p?new NativeNode(p,this.win):null;};
NativeNode.prototype.clickable=function(){return !!this.raw.isClickable();};
NativeNode.prototype.click=function(){return !!this.raw.performAction(android.view.accessibility.AccessibilityNodeInfo.ACTION_CLICK);};
NativeNode.prototype.longClick=function(){return !!this.raw.performAction(android.view.accessibility.AccessibilityNodeInfo.ACTION_LONG_CLICK);};
NativeNode.prototype.setText=function(s){
  var b=new android.os.Bundle();b.putCharSequence(android.view.accessibility.AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,String(s));
  return !!this.raw.performAction(android.view.accessibility.AccessibilityNodeInfo.ACTION_SET_TEXT,b);
};
function flattenNative(root,win,includeHidden){
  var stack=[root],out=[],count=0;
  while(stack.length&&count++<3000){
    var n=stack.pop();if(!n)continue;
    try{
      if((includeHidden||n.isVisibleToUser())&&String(n.getPackageName()||"")===win.pkg)out.push(new NativeNode(n,win));
      for(var i=n.getChildCount()-1;i>=0;i--){var c=n.getChild(i);if(c)stack.push(c);}
    }catch(e){}
  }
  return out;
}
function providerWindowsForActions(all,w){
  if(!w)return [];
  // Android's image overflow can be a separate, smaller accessibility window.
  return all.filter(function(a){return a.type===1&&a.pkg===w.pkg&&(a.id===w.id||(a.layer>=w.layer&&areaOf(intersectRect(a.bounds,w.bounds))>0));}).sort(function(a,b){return a.layer-b.layer;});
}
function providerNodes(includeHidden){
  var all=interactiveWindows(),w=selectProviderWindow(all,active.pkgs,device.width,device.height);
  if(w){
    if(w.state==="mini"||!providerAvailable())return [];
    var list=[];
    providerWindowsForActions(all,w).forEach(function(a){list=list.concat(flattenNative(a.root,a,!!includeHidden));});
    if(list.length||isFloatingState(w.state))return list;
  }
  // Never read other apps or the wallpaper as provider output.
  var pkg=currentPackage();if(!isProviderPkg(pkg))return [];
  var q=packageName(pkg);if(!includeHidden)q=q.visibleToUser(true);
  return collection(q);
}
function providerPointAllowed(x,y,allowMini){
  var all=interactiveWindows(),w=selectProviderWindow(all,active.pkgs,device.width,device.height);
  if(!w)return isProviderPkg(currentPackage())&&pointInside(screenRect(),x,y);
  if(w.state==="mini"&&!allowMini)return false;
  var own=providerWindowsForActions(all,w),top=null;
  own.forEach(function(a){if(pointInside(a.bounds,x,y)&&(!top||a.layer>top.layer))top=a;});
  if(!top)return false;
  // Only tap verified provider surfaces; respect other apps and the keyboard.
  return !all.some(function(a){return a.id!==top.id&&a.layer>top.layer&&(a.type===1||a.type===2)&&pointInside(a.bounds,x,y);});
}
function providerClick(x,y){
  if(!providerPointAllowed(x,y))return false;
  if(typeof avoidProviderBadge==="function")avoidProviderBadge();
  // The badge can still overlap in full-screen mode; hide it for the actual tap.
  if(typeof hideOverlay==="function"){
    hideOverlay();
    try{return providerPointAllowed(x,y)&&click(Math.round(x),Math.round(y));}
    finally{showOverlay();}
  }
  return click(Math.round(x),Math.round(y));
}
function providerFrameSafe(){
  var all=interactiveWindows(),w=selectProviderWindow(all,active.pkgs,device.width,device.height);
  if(!w)return isProviderPkg(currentPackage());
  if(w.state==="mini")return false;
  if(w.state==="full"&&!w.focused&&!w.active&&!isProviderPkg(currentPackage()))return false;
  return !all.some(function(a){return a.id!==w.id&&a.layer>w.layer&&(a.type===1||a.type===2)&&areaOf(intersectRect(a.bounds,w.bounds))>0;});
}
function providerRelativeClick(rx,ry){var r=providerRect();return r?providerClick(r.left+rectWidth(r)*rx,r.top+rectHeight(r)*ry):false;}
function providerBack(){
  var w=providerWindow();
  if(isProviderPkg(currentPackage())||w&&w.focused){back();return true;}
  return false; // Never send global Back to the user's other app.
}
function providerBoundsMatch(r,a,minWidth,minHeight){
  var visible=intersectRect(r,a);
  return rectWidth(visible)>=rectWidth(a)*minWidth&&rectHeight(visible)>=rectHeight(a)*minHeight&&areaOf(visible)>=areaOf(r)*.84;
}
function systemWindowPackages(){
  var out=["com.miui.home","com.mi.android.globallauncher","com.android.systemui","com.android.launcher3"];
  try{
    var intent=new android.content.Intent(android.content.Intent.ACTION_MAIN);intent.addCategory(android.content.Intent.CATEGORY_HOME);
    var resolved=context.getPackageManager().resolveActivity(intent,android.content.pm.PackageManager.MATCH_DEFAULT_ONLY);
    var p=resolved?String(resolved.activityInfo.packageName):"";
    if(p&&out.indexOf(p)<0)out.push(p);
  }catch(e){}
  return out;
}
function systemWindowNodes(){
  var allowed=systemWindowPackages(),out=[];
  interactiveWindows().forEach(function(w){if(allowed.indexOf(w.pkg)>=0)out=out.concat(flattenNative(w.root,w,false));});
  if(out.length)return out;
  var p=currentPackage();return allowed.indexOf(p)>=0?collection(packageName(p).visibleToUser(true)):[];
}
function nodeId(n){try{return String(n.id()||"");}catch(e){return "";}}
function nodeWords(n){try{return [String(n.text()||""),String(n.desc()||"")];}catch(e){return [];}}
function providerAppLabels(){
  var arr=active.key==="gemini"?["gemini","google gemini"]:["chatgpt","chat gpt"];
  try{
    var pm=context.getPackageManager(),info=pm.getApplicationInfo(active.pkg,0);
    var name=String(pm.getApplicationLabel(info)).trim().toLowerCase();
    if(name&&name!=="google"&&arr.indexOf(name)<0)arr.push(name);
  }catch(e){}
  return arr;
}
function findProviderRecentsNode(list){
  var names=providerAppLabels(),best=null,score=-1;
  list.forEach(function(n){
    var vals=nodeWords(n).map(function(v){return v.trim().toLowerCase();});
    var named=vals.some(function(v){return names.indexOf(v)>=0||names.some(function(a){return v===a+" app"||v===a+", app";});});
    if(!named)return;
    var id=nodeId(n),s=/icon|thumbnail|task|title/i.test(id)?3:1;
    if(n.clickable())s+=2;
    if(s>score){best=n;score=s;}
  });
  return best;
}
function findSystemFloatAction(list,globalOnly){
  for(var i=list.length-1;i>=0;i--){
    var n=list[i],words=nodeWords(n).join(" "),id=nodeId(n);
    if(globalOnly){if(/^(floating windows|फ्लोटिंग विंडोज|浮窗应用|应用浮窗)\s*$/i.test(words.trim())||/floating_window_apps|floating_apps/i.test(id))return n;}
    else if(/\b(open (?:in|as) (?:a )?floating window|floating window|freeform|small window|mini window|pop[- ]up view)\b|फ्लोटिंग विंडो|浮窗|小窗/i.test(words)||
            /(?:^|\/)(?:floating_window|small_window|mini_window|freeform)(?:_?button|_?btn|_?icon|_?action)?$/i.test(id))return n;
  }
  return null;
}
function clickSystemNode(n,longPress){
  if(!n)return false;
  var a=n;
  for(var i=0;a&&i<4;i++,a=a.parent()){
    try{if(longPress&&a.longClick&&a.longClick())return true;if(!longPress&&a.clickable()&&a.click())return true;}catch(e){}
  }
  // Coordinates only from a named system node, and only while launcher/system UI is active.
  if(systemWindowPackages().indexOf(currentPackage())<0)return false;
  var r=n.bounds();return longPress?longClick(r.centerX(),r.centerY()):click(r.centerX(),r.centerY());
}
function waitForWindowState(state,ms){
  var until=Date.now()+ms;
  do{var w=providerWindow();if(w&&(w.state===state||(state==="floating"&&isFloatingState(w.state))))return w;sleep(350);}while(Date.now()<until);
  return null;
}
function nativeFreeformLaunch(){
  // No root request. This standard Android command may be denied/ignored by OEM.
  try{
    var result=shell("/system/bin/am start --windowingMode 5 -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p "+active.pkg,false);
    return !!waitForWindowState("floating",2600);
  }catch(e){return false;}
}
function tryRecentsFloating(){
  // Prefer the named native system control. No hard-coded icon position.
  try{
    recents();sleep(650);
    var list=systemWindowNodes(),global=findSystemFloatAction(list,true);
    if(global&&clickSystemNode(global,false)){
      sleep(600);var appNode=findProviderRecentsNode(systemWindowNodes());
      if(appNode&&clickSystemNode(appNode,false)&&waitForWindowState("floating",2200))return true;
      // Reopen the selected app before retrying its individual recent card.
      app.launchPackage(active.pkg);sleep(600);recents();sleep(600);
    }
    for(var mode=0;mode<2;mode++){
      var target=findProviderRecentsNode(systemWindowNodes());
      if(!target)break;
      if(clickSystemNode(target,mode===1)){
        sleep(650);
        var action=findSystemFloatAction(systemWindowNodes(),false);
        if(action&&clickSystemNode(action,false)&&waitForWindowState("floating",2600))return true;
      }
      if(mode===0){app.launchPackage(active.pkg);sleep(500);recents();sleep(550);}
    }
  }catch(e){log("Native floating action unavailable: "+sanitizeLog(e));}
  return false;
}
function recordProviderWindow(state){
  if(job)try{save(job+"/provider_window.json",JSON.stringify({requested:getProviderWindowMode(),actual:state,provider:active.key}));}catch(e){}
}
function ensureProviderWindow(){
  if(windowSession.owner!==active.key)resetProviderWindowSession();
  checkpoint();enableInteractiveWindows();
  var want=getProviderWindowMode(),w=providerWindow();
  if(want==="full"&&w&&isFloatingState(w.state)&&!windowSession.fallback){
    windowSession.fallback=true;
    try{shell("/system/bin/am start --windowingMode 1 -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p "+active.pkg,false);}catch(e){}
    waitForWindowState("full",1800);
  }
  if(want==="floating"&&!windowSession.fallback){
    if(w&&w.state==="mini"){
      // A genuinely collapsed preview has no usable content. Only restore a
      // verified provider window, never send a tap to an unknown launcher icon.
      var x=w.bounds.left+rectWidth(w.bounds)/2,y=w.bounds.top+rectHeight(w.bounds)/2;
      if(providerPointAllowed(x,y,true)){
        hideOverlay();try{if(providerPointAllowed(x,y,true))click(Math.round(x),Math.round(y));}finally{showOverlay();}
        sleep(650);w=providerWindow();
      }
    }
    if(w&&isFloatingState(w.state)){recordProviderWindow(w.state);if(typeof avoidProviderBadge==="function")avoidProviderBadge();return true;}
    var hadVisible=!!w||isProviderPkg(currentPackage());
    if(nativeFreeformLaunch()){
      windowSession.openedByUs=!hadVisible;recordProviderWindow("floating");return true;
    }
    // Launch/reuse the task, then invoke its native Recents floating control.
    try{app.launchPackage(active.pkg);}catch(e){}
    sleep(700);
    w=providerWindow();
    if(w&&isFloatingState(w.state)){recordProviderWindow(w.state);if(typeof avoidProviderBadge==="function")avoidProviderBadge();return true;}
    if(tryRecentsFloating()){windowSession.openedByUs=!hadVisible;recordProviderWindow("floating");return true;}
    windowSession.fallback=true;
    phase(active.name+": native floating launch unavailable — continuing in normal window");
  }
  if(!providerAvailable()){
    if(!app.launchPackage(active.pkg))fail(active.name+" app unavailable");
    sleep(750);
  }
  waitFor(function(){return providerAvailable();},15000,active.name+" window unavailable");
  w=providerWindow();recordProviderWindow(w&&isFloatingState(w.state)?w.state:"normal");if(typeof avoidProviderBadge==="function")avoidProviderBadge();
  return true;
}
function providerPollReady(){
  checkpoint();
  if(providerAvailable()){windowSession.missingAt=0;if(typeof avoidProviderBadge==="function")avoidProviderBadge();return true;}
  if(!windowSession.missingAt)windowSession.missingAt=Date.now();
  if(Date.now()-windowSession.missingAt>4500&&windowSession.recoveries<2){
    windowSession.recoveries++;windowSession.missingAt=Date.now();
    try{ensureProviderWindow();}catch(e){checkpoint();}
  }
  return providerAvailable();
}
function resetWindowPolling(){windowSession.missingAt=0;windowSession.recoveries=0;}
