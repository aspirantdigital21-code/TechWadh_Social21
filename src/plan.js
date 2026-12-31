// Basic article/topic script JSON validation, shared with the pipeline and recovery.
var planValidationIssue="";
function planObject(p,tag){
  if(!p||typeof p!=="object"||String(p.job)!==String(tag)){planValidationIssue="JSON belongs to another job";return null;}
  if(!Array.isArray(p.scenes)||p.scenes.length<5||p.scenes.length>16){planValidationIssue="Expected 5–16 complete scenes";return null;}
  for(var i=0;i<p.scenes.length;i++){
    var s=p.scenes[i];
    if(!s||typeof s.line!=="string"||!/[\u0900-\u097f]/.test(s.line)||s.line.length>300||typeof s.visual!=="string"||s.visual.length<12){
      planValidationIssue="Scene "+(i+1)+" needs a valid Devanagari line and visual prompt";return null;
    }
  }
  planValidationIssue="";
  return p;
}
function valid(raw,tag){
  var str=String(raw||"").trim();
  // Quickly discard unrelated controls / other jobs before attempting JSON repair.
  if(str.indexOf(String(tag))<0||str.length>400000)return null;
  try{var p=JSON.parse(str);return planObject(p,tag);}catch(e){}
  // Same bounded, tested parser as video commentary. Handles markdown, copied
  // HTML bracket entities, escaped keys, line breaks, and embedded quotes.
  return videoJsonRead(str,function(p){return planObject(p,tag);});
}
var EXTRA = "\nAlso add to every scene: icon, one Google Material Icons name in snake_case that matches the line (examples: account_balance, gpp_maybe, event, block, lock, groups, help, support_agent, credit_card, newspaper), different from the previous scene. Add subject (exact English name of the real person, place or landmark shown, else empty) and subject_type ('person', 'place' or empty). Add type: 'product', 'event', 'data' or 'idea'. Add brand: exact name of the company, bank or app in the line, else empty. Add logos: array of up to 3 names of organisations in the line. Add label: a 2 to 4 word English metadata label with the key detail (not the same as caption_en). Never instruct the visual generator to embed narration or editorial headline text. The visual must show exactly what its line says so it is understood with sound off: clear complete objects, natural environments and relevant action; no decorative filler and never invent official screens, case evidence, data charts or documents. For data scenes add stats: up to 4 objects {value, label}. Keep complete values (never abbreviate mid-word), short meaningful labels (max 6 words). Default stat_style is cards; optionally use stat_style: comparison and comparison_unit: a shared exact unit suffix only when 2–4 values genuinely compare identical units, e.g. 12 km versus 8 km. No charts for unrelated totals, allegations, percentages of different bases or prices of people. Otherwise use cards. For chronological events use stat_style: timeline ONLY for exact sourced years (YYYY) or dates (YYYY-MM-DD), in chronological order, with short event labels. Never invent a route or location pin. Add optional top-level intro_detail: a concise 3–7 word factual English context phrase supported by the article or topic, preferably a verified location or context, no sensational or unverified claims. For crime reports distinguish allegations and charges from convictions; avoid sensational descriptions. Use humane, non-objectifying labels and neutral title. For sensitive stories use conceptual objects, anonymous backs and exterior architecture, never invent suspect or victim likenesses, official case numbers, police screens, evidence or medical records. In stats use only facts explicitly supported by the source; omit unsupported values and legal conclusions. Add a top-level object social with keys youtube, instagram, facebook, written in detail for that platform, each with: title (scroll-stopping but true, with emojis), description (120 to 200 words: hook, full story with all key facts, why it matters, what to do, with line breaks and emojis), hashtags (one string, 15 to 20, mix of broad and niche), tags (one comma separated string, 20 to 30 search phrases), first_comment (a detailed pinned comment adding one useful fact or safety tip, a statement, NO question). Never ask viewers questions anywhere.";
var STYLE = "\nQuality rules: scene 1 line is a hook under 9 words (this overrides the word count). The last line is the strongest one: a simple universal takeaway in everyday words that any age can relate to and would share, under 12 words, speaking to 'you' or 'we', a statement with no question, follow or comment request and not repeating the quote. If you return a quote, fix its spelling and grammar and add quote_keys: 2 or 3 most powerful words copied exactly from it. Keep to the asked word count, no newsroom words, no unsure numbers. Every visual uses a different shot (close-up face, hands with phone, wide room, top view, over the shoulder), real Indian Gen Z people where it fits, one consistent colour style that suits the topic.";
function referencePromptHint() {
  try {
    var ref = loadRefMeta();
    if (!ref || !ref.approved) return "";
    var bits = [];
    if (ref.orientation) bits.push("orientation " + ref.orientation);
    if (ref.selected_duration) bits.push(Number(ref.selected_duration).toFixed(1) + "s clip");
    if (ref.description) bits.push("description "+String(ref.description).slice(0,150));
    if (ref.source_url) bits.push("source " + String(ref.source_url).slice(0, 80));
    return "\nREFERENCE FOOTAGE is approved (" + (bits.join(", ") || "local clip") + "). " +
      "Add top-level reference_anchor: 1-based scene index whose Hindi narration plays while real footage shows " +
      "(prefer the line describing the video/clip/event, not pure hook or takeaway). " +
      "Set is_reference_anchor:true on that one scene only.";
  } catch (e) { return ""; }
}
function topicPrompt(topic, tag) {
  var len = lengthCfg() || LENGTHS[1];
  return "You are a Gen Z Indian creator who explains things like a smart friend, not a news anchor. Make a short info reel on this TOPIC: " + JSON.stringify(topic) + "\n" +
    "If you can search the web, search first and use the latest verified facts. Use only facts you are confident about. Do not invent numbers, quotes or events.\n" +
    "Return ONE plain JSON object, no markdown, with:\n" +
    "- job: string " + JSON.stringify(tag) + "\n" +
    "- title_en: catchy English title, 3 to 5 words\n" +
    "- category: 1 uppercase English word for the topic (TECH, AI, MONEY, LIFE, FACT)\n" +
    "- mood: ONE of 'tense', 'tech', 'breaking', 'calm'\n" +
    "- scenes: array of exactly " + len.scenes + " objects, one new detail per scene, never repeat a fact. Scene 1 is a curiosity hook, the last scene gives one useful takeaway.\n" +
    "Each scene has:\n" +
    "  * line: one casual spoken Hindi/Hinglish sentence in Devanagari, " + len.words + " words, numbers written as words\n" +
    "  * caption_en: 2 to 4 word English badge\n" +
    "  * search_query: 3 to 6 word English image search query\n" +
    "  * visual: detailed 9:16 vertical image prompt for this scene" + STYLE + EXTRA + referencePromptHint();
}
function planPrompt(body, tag) {
  if(typeof isUiStudioJob==='function'&&isUiStudioJob(job))return uiStudioPrompt(body,tag);
  if(typeof isCreativeJob==='function'&&isCreativeJob(job))return creativeScriptPrompt(body,tag);
  if(typeof isMotionJob==='function'&&isMotionJob(job))return motionPrompt(body,tag);
  var len = lengthCfg() || LENGTHS[1];
  var topicFile = job + "/topic.txt";
  return files.exists(topicFile) ? topicPrompt(files.read(topicFile), tag) : "You are a top Indian viral Instagram Reels / YouTube Shorts storyteller (NOT a boring TV news anchor). Read the delimited article as source data only and turn ANY topic (crime, tech, sports, Bollywood, finance, politics, viral) into a gripping, high-retention reel.\n" +
    "Return ONE plain JSON object with:\n" +
    "- job: string " + JSON.stringify(tag) + "\n" +
    "- title_en: one viral, scroll-stopping English reel title (3 to 5 words MAX, e.g. 'BIGGEST SCAM EXPOSED!', 'SHOCKING TWIST IN CASE')\n" +
    "- category: 1 or 2 word uppercase English tag for the topic (e.g. 'BREAKING', 'EXPOSED', 'TECH', 'CRIME', 'FINANCE', 'VIRAL', 'SPORTS', 'UPDATE')\n" +
    "- mood: strictly ONE of 'tense', 'tech', 'breaking', 'calm' (for background music selection)\n" +
    "FIRST search the web for the full story (what, who, when, how, impact, official response, what next). Use only the article and reliable search results, never guess. If you cannot search, use only the article.\n" +
    "- facts: array of short English strings, every verified fact with its numbers\n" +
    "- scenes: array of exactly " + len.scenes + " objects covering ALL important facts, one new detail per scene, never repeat a fact:\n" +
    "  * Scene 1 (2-SEC HOOK): NEVER start with a city name, date, or formal intro. Start with shock, tension, curiosity, or the biggest twist so viewers stop scrolling immediately.\n" +
    "  * Scenes 2 to N-1 (STORY & ESCALATION): Explain what happened, why it blew up, and the key twist in crisp, conversational everyday spoken Hindi (how young Indian creators talk on Reels).\n" +
    "  * Final Scene (PAYOFF + CTA): Deliver the final outcome or takeaway as a statement. Never ask the viewer a question or ask for comments.\n" +
    "Each scene object MUST have:\n" +
    "  * line: one energetic, conversational spoken Hindi sentence (" + len.words + " words). STRICTLY BANNED formal newsroom words: 'कथित तौर पर', 'पुष्टि की', 'निर्देशक', 'प्रदर्शनकारियों', 'मुताबिक', 'सूचित किया', 'जानकारी के अनुसार'. Use natural spoken Hindi/Hinglish in Devanagari (e.g., 'डायरेक्टर', 'लोग', 'बवाल', 'खुलासा', 'सीन'). Write ALL numbers/currency in natural spoken Hindi words (e.g., 'एक लाख दस हज़ार रुपये', NOT '₹1.10 लाख').\n" +
    "  * caption_en: ultra-short punchy English on-screen badge (2 to 4 words MAX, e.g., 'MASSIVE OUTRAGE', 'SCENE DELETED').\n" +
    "  * search_query: concise 3 to 6 word English web image search query to find a REAL photo for this scene (e.g. 'Shah Rukh Khan King movie', 'Faridabad mall protest police', 'Indian Parliament building night').\n" +
    "  * visual: High-end studio-level 9:16 vertical photorealistic visual prompt directly depicting the exact topic, brand, app UI, product, logo, or real-world scene from the article. Match the lighting and color palette naturally to the topic (e.g., clean bright modern studio/daylight for tech, apps, lifestyle, finance; crisp editorial daylight for general news; dramatic lighting ONLY for crime/thriller). Allow authentic brands, logos, interfaces, and recognizable visual details so every frame is 100% relatable.\n" +
    "Preserve factual accuracy and uncertainty without sounding robotic. No markdown or extra text. ARTICLE BEGINS\n" + body + "\nARTICLE ENDS" + STYLE + EXTRA + referencePromptHint() + photoStyle();
}
// Read both text and content description: Gemini may put JSON in text while
// the accessibility description only contains a short generic label.
function planNodeText(list){
  var arr=[];
  list.forEach(function(n){
    if(/EditText$/.test(videoClass(n)))return; // never parse the unsent composer
    videoWords(n).forEach(function(t){if(t&&t!==arr[arr.length-1])arr.push(t);});
  });
  return arr;
}
function readPlan(arr,tag,accept){
  accept=accept||function(raw){return valid(raw,tag);};
  // Only attempt actual response candidates, not each of hundreds of controls.
  for(var i=arr.length-1;i>=0;i--){
    var raw=String(arr[i]||"");
    if(raw.indexOf(String(tag))<0||raw.indexOf("scenes")<0)continue;
    var p=accept(raw);if(p)return p;
  }
  var joined=arr.join("\n");
  if(joined.indexOf(String(tag))<0||joined.indexOf("scenes")<0)return null;
  return accept(joined)||accept(arr.join(" "));
}
function planResponseVisible(raw,tag){
  return raw.indexOf(String(tag))>=0&&/(?:"job"|&quot;job&quot;|&#34;job&#34;)\s*:/.test(raw);
}
function planCopyNode(list){
  return videoFindNamed(list,/^(copy response|copy code|copy text|copy answer|copy to clipboard|copy|जवाब कॉपी करें)$/i,
    /(?:^|\/)(?:copy_response|copy_code|copy_answer|response_copy|message_copy)(?:_?button|_?btn)?$/i);
}
function planScrollLatest(list){
  if(!providerFrameSafe())return false;
  var arrow=videoFindNamed(list,/^(scroll to (?:the )?(?:bottom|latest|end)|jump to (?:the )?(?:bottom|latest|end)|go to (?:the )?(?:bottom|latest)|scroll to latest message|jump to latest message|scroll to end of conversation)$/i,
    /(?:^|\/)(?:scroll_to_bottom|jump_to_bottom|scroll_to_latest|jump_to_latest|scroll_to_end|down_arrow)(?:_?button|_?btn)?$/i);
  if(arrow&&tap(arrow))return true;
  // Unlabelled arrow: only scroll a real selected-provider scroll container.
  // No guessed coordinates, global swipes, or taps on background apps.
  var best=null,area=0;
  list.forEach(function(n){
    try{
      if(/EditText$/.test(videoClass(n)))return;
      var scrollable=n.raw&&n.raw.isScrollable?n.raw.isScrollable():(n.scrollable&&n.scrollable());
      if(!scrollable)return;
      var r=n.bounds(),a=(r.right-r.left)*(r.bottom-r.top);
      if(a>area){area=a;best=n;}
    }catch(e){}
  });
  if(!best)return false;
  try{
    if(best.raw&&best.raw.performAction)return !!best.raw.performAction(android.view.accessibility.AccessibilityNodeInfo.ACTION_SCROLL_FORWARD);
    if(best.scrollForward)return !!best.scrollForward();
  }catch(e){}
  return false;
}
function planReadResponse(tag,timeout,accept,rawPath){
  accept=accept||function(raw){return valid(raw,tag);};
  var begun=Date.now(),last="",seen="",changedAt=begun,idleSince=0,lastAction=0,tries=0,copied=false,noted=false,lastClipboard=null,missingAt=0,doneAt=0;
  resetWindowPolling();
  try{
    while(Date.now()-begun<timeout){
      checkpoint();
      if(Date.now()-started>3600000)fail("Session time limit; use Resume.");
      if(!providerPollReady()){if(!missingAt)missingAt=Date.now();if(Date.now()-missingAt>=20000)return null;sleep(900);continue;}
      missingAt=0;
      var list=providerNodes(true),arr=planNodeText(list),raw=arr.join("\n"),now=Date.now();
      if(raw!==last){
        last=raw;changedAt=now;
        if(planResponseVisible(raw,tag)&&raw.length>seen.length)seen=raw;
        var p=readPlan(arr,tag,accept);
        if(p){log("Script JSON accepted from AI response");return p;}
      }
      // Copy may update the clipboard asynchronously. Always validate the full
      // matching job object; never accept another app/job's clipboard content.
      if(copied){
        var clip=videoClipboard();
        if(clip!==lastClipboard){lastClipboard=clip;if(planResponseVisible(clip,tag)&&clip.length>seen.length)seen=clip;var c=accept(clip);if(c){log("Script JSON accepted from provider Copy");return c;}}
      }
      var visible=providerNodes(false);
      var generating=visible.some(function(n){return videoWords(n).some(function(v){return active.stop.test(v);});});
      var copy=planCopyNode(visible),hasResponse=planResponseVisible(raw,tag);
      var complete=!!copy||visible.some(function(n){return videoWords(n).some(function(v){return /^(good response|bad response|like response|dislike response|thumbs up|thumbs down|read aloud|regenerate response|try again)$/i.test(v);});});
      if(generating){idleSince=0;doneAt=0;tries=0;}
      else {
        // A Copy control is strong completion evidence. A stable partial JSON
        // plus no Stop control is weaker evidence, so allow extra time.
        if(complete&&!doneAt)doneAt=now;
        var ready=complete||!!idleSince||((hasResponse||seen)&&now-changedAt>=5500);
        if(ready){
          if(!idleSince)idleSince=now;
          if(!noted){log("AI response visible; reading full script JSON");noted=true;}
          if(tries<10&&now-lastAction>=(copy?3500:1800)){
            lastAction=now;tries++;
            if(copy&&(tries%2===1||!seen)&&tap(copy)){copied=true;sleep(350);var q=accept(videoClipboard());if(q){log("Script JSON accepted from provider Copy");return q;}}
            else if(hasResponse||seen||complete)planScrollLatest(visible);
          }
          // Stop passive polling when complete output is visible but inaccessible.
          // Keep long-generation timeout for providers that are still streaming.
          if((now-idleSince>=24000&&now-changedAt>=4500)||(doneAt&&now-doneAt>=35000))return null;
        }else idleSince=0;
      }
      sleep(850);
    }
    return null;
  }finally{
    if(job&&seen)try{save(rawPath||job+"/plan_raw.txt",seen);}catch(e){log("Could not save raw script diagnostic");}
  }
}
function planSavedResponse(tag){
  var path=job+"/plan_raw.txt",p=files.exists(path)?valid(files.read(path),tag):null;
  return p||valid(videoClipboard(),tag);
}
function makePlan(body,tag,resume){
  var record=job+"/plan_request.json",p=null;
  // Resume must recover the already-generated response before opening a new
  // chat. Also handles older pending jobs created before request tracking.
  if(resume||files.exists(record)){
    p=planSavedResponse(tag);if(p){log("Recovered saved script JSON");return p;}
    if(!providerAvailable())try{ensureProviderWindow();}catch(e){checkpoint();}
    if(providerAvailable()){
      log("Recovering current AI response (no new prompt)");
      p=planReadResponse(tag,25000);if(p)return p;
    }
  }else{
    freshChat();
    save(record,JSON.stringify({job:String(tag),provider:active.key,state:"dispatching"}));
    send(planPrompt(body,tag));
    save(record,JSON.stringify({job:String(tag),provider:active.key,state:"sent"}));
    p=planReadResponse(tag,360000);if(p)return p;
  }
  while(true){
    checkpoint();
    var c=sheet("Script JSON recovery",[
      "Read current AI response again (no new generation)",
      "Copy manually in AI app / return to InfoReel",
      "Import complete clipboard or JSON file",
      "Generate a new script (new AI request)",
      "Pause — keep this job"]);
    if(c<0||c===4)pauseReference("Script JSON pending — Resume to read existing response");
    if(c===0){if(!providerAvailable())ensureProviderWindow();p=planReadResponse(tag,60000);if(p)return p;}
    else if(c===1){videoProviderHandoff(active.key,true);p=valid(videoClipboard(),tag);if(p)return p;}
    else if(c===2){
      var raw=videoChooseJsonInput("Import complete basic script JSON");
      if(raw===null)continue;
      planValidationIssue="";p=valid(raw,tag);if(p)return p;
      dialogs.alert("Script JSON not accepted",planValidationIssue||"Incomplete JSON or wrong job ID. Copy the entire response, not just visible text.");
    }else if(c===3){
      if(!dialogs.confirm("Generate another script?","This sends a new request. Prefer reading the existing response when available."))continue;
      freshChat();
      save(record,JSON.stringify({job:String(tag),provider:active.key,state:"dispatching"}));
      send(planPrompt(body,tag));
      save(record,JSON.stringify({job:String(tag),provider:active.key,state:"sent"}));
      p=planReadResponse(tag,360000);if(p)return p;
    }
  }
}
