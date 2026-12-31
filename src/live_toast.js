// --- Live Continuous Status Toast HUD (Sleek Non-Blocking Floating Banner) ---
// Wraps phase() and setBadge() to show a modern frosted status pill at top of screen
// with live stage badge, exact progress text, and ticking elapsed timer.
(function(){
  var hudWin=null, hudTimer=null, hudHideTimer=null, hudStage="READY", hudMsg="", hudStart=0;

  function stageColor(st){
    var s=String(st||"").toUpperCase();
    if(s.indexOf("DONE")>=0)return "#10B981";
    if(s.indexOf("PAUSE")>=0||s.indexOf("ERR")>=0)return "#EF4444";
    if(s.indexOf("VOX")>=0)return "#06B6D4";
    if(s.indexOf("PLAN")>=0||s.indexOf("READ")>=0)return "#8B5CF6";
    if(s.indexOf("IMG")>=0||s.indexOf("WEB")>=0)return "#F59E0B";
    return "#3B82F6";
  }

  function makeRoundedBg(hex, radiusDp, strokeHex){
    var d=new android.graphics.drawable.GradientDrawable();
    d.setColor(android.graphics.Color.parseColor(hex));
    d.setCornerRadius(radiusDp*density);
    if(strokeHex)d.setStroke(Math.max(1,Math.round(1.2*density)),android.graphics.Color.parseColor(strokeHex));
    return d;
  }

  function fmtElapsed(){
    if(!hudStart)return "";
    var sec=Math.max(0,Math.floor((Date.now()-hudStart)/1000));
    var m=Math.floor(sec/60), s=sec%60;
    return (m<10?"0":"")+m+":"+(s<10?"0":"")+s;
  }

  function ensureHud(){
    if(hudWin)return true;
    try{
      if(!floaty.checkPermission())return false;
      hudWin=floaty.rawWindow(
        <frame w="*" paddingLeft="14" paddingRight="14" paddingTop="6" paddingBottom="6">
          <horizontal id="box" gravity="center_vertical" paddingLeft="12" paddingRight="14" paddingTop="8" paddingBottom="8">
            <frame id="dot" w="8" h="8" marginRight="8"/>
            <text id="badge" text="READY" textSize="10sp" textStyle="bold" textColor="#FFFFFF" paddingLeft="8" paddingRight="8" paddingTop="3" paddingBottom="3" marginRight="9"/>
            <text id="msg" text="" textSize="12sp" textStyle="bold" textColor="#F8FAFC" maxLines="1" ellipsize="end" layout_weight="1" w="0"/>
            <text id="clock" text="" textSize="11sp" textColor="#94A3B8" marginLeft="8"/>
          </horizontal>
        </frame>
      );
      hudWin.setTouchable(false);
      hudWin.setSize(device.width, -2);
      hudWin.setPosition(0, Math.round(34*density));
      ui.run(function(){
        try{
          hudWin.box.setBackground(makeRoundedBg("#EB0F172A", 20, "#44334155"));
          hudWin.box.setElevation(10*density);
          hudWin.dot.setBackground(makeRoundedBg("#3B82F6", 99));
          hudWin.badge.setBackground(makeRoundedBg("#3B82F6", 10));
          hudWin.box.setVisibility(android.view.View.GONE);
        }catch(e){}
      });
      return true;
    }catch(e){hudWin=null;return false;}
  }

  function refreshHud(showNow){
    if(!ensureHud())return;
    var col=stageColor(hudStage);
    var elapsed=busy?fmtElapsed():"";
    var cleanMsg=String(hudMsg||"").replace(/\s+/g," ").trim().slice(0,58);
    ui.run(function(){
      try{
        if(showNow)hudWin.box.setVisibility(android.view.View.VISIBLE);
        hudWin.dot.setBackground(makeRoundedBg(col, 99));
        hudWin.badge.setBackground(makeRoundedBg(col, 10));
        hudWin.badge.setText(String(hudStage||"WORK").slice(0,10));
        hudWin.msg.setText(cleanMsg||"Working...");
        hudWin.clock.setText(elapsed);
      }catch(e){}
    });
  }

  function scheduleAutoHide(ms){
    if(hudHideTimer){try{clearTimeout(hudHideTimer);}catch(e){}hudHideTimer=null;}
    hudHideTimer=setTimeout(function(){
      if(busy)return;
      ui.run(function(){try{if(hudWin)hudWin.box.setVisibility(android.view.View.GONE);}catch(e){}});
    }, ms);
  }

  function startClock(){
    if(hudTimer)return;
    hudTimer=setInterval(function(){
      if(!hudWin)return;
      if(busy){
        if(!hudStart)hudStart=Date.now();
        ui.run(function(){
          try{
            hudWin.clock.setText(fmtElapsed());
            var pulse=(Math.floor(Date.now()/700)%2===0)?1.0:0.45;
            hudWin.dot.setAlpha(pulse);
          }catch(e){}
        });
      }else{
        hudStart=0;
      }
    }, 1000);
  }

  if(typeof phase==="function"){
    var _origPhase=phase;
    phase=function(msg){
      hudMsg=String(msg||"");
      if(busy&&!hudStart)hudStart=Date.now();
      startClock();
      refreshHud(true);
      if(!busy)scheduleAutoHide(5500);
      return _origPhase.apply(this, arguments);
    };
  }

  if(typeof setBadge==="function"){
    var _origSetBadge=setBadge;
    setBadge=function(b){
      hudStage=String(b||"WORK").toUpperCase();
      if(busy&&!hudStart)hudStart=Date.now();
      if(hudStage==="DONE"||hudStage==="PAUSED"){
        hudStart=0;
        refreshHud(true);
        scheduleAutoHide(6500);
      }else{
        startClock();
        refreshHud(true);
      }
      return _origSetBadge.apply(this, arguments);
    };
  }

  events.on("exit", function(){
    if(hudTimer){try{clearInterval(hudTimer);}catch(e){}}
    if(hudHideTimer){try{clearTimeout(hudHideTimer);}catch(e){}}
    if(hudWin){try{hudWin.close();}catch(e){}}
  });
})();
