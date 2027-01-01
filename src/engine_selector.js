// --- Universal Mode Engine Selector (Reusable across ALL current & future modes) ---
// Lets users view currently selected engines for any mode, toggle individual engines,
// pick curated preset packs, or reset to Auto (All). Persists in assets/mode_engines.json.

var MODE_ENGINES_CFG = C.root + "/assets/mode_engines.json";

var MODE_ENGINES = {
  versus_studio: {
    name: "Versus Studio (Map & Compare)",
    presets: [
      { label: "Geo Map Clash (Map Zoom, Cutout Pop, Versus Banner)", ids: ["map_flag_zoom","cutout_pop","yellow_strip","stat_badge"] },
      { label: "Minimal Compare (Map Zoom, Cutout Pop)", ids: ["map_flag_zoom","cutout_pop"] }
    ],
    items: [
      { id: "map_flag_zoom", label: "Flag Map Zoom — Dark satellite GeoJSON map + flag mask + zoom/pan" },
      { id: "cutout_pop", label: "Cutout Pop — Direct PNG cutout with drop shadow & spring pop-in" },
      { id: "yellow_strip", label: "Yellow Highlight Strip — Brush-style yellow title bar" },
      { id: "stat_badge", label: "Stat Sub-Text — Bold white shadowed sub-metric / spec" }
    ]
  },
  sketch_studio: {
    name: "Minimal Sketch / Chalkboard 1.0",
    presets: [
      { label: "Dan Koe Frameworks (Hook, Stickman, Flywheel, Iceberg, Curve, CTA)", ids: ["sketch_hook","stickman_journey","flywheel_loop","iceberg_depth","growth_curve","sketch_cta"] },
      { label: "Mental Models & Matrix (Hook, Quadrant, Pyramid, Mindmap, Equation, CTA)", ids: ["sketch_hook","quadrant_matrix","pyramid_hierarchy","mindmap_hub","equation_formula","sketch_cta"] },
      { label: "Action & Comparison (Hook, Versus, Funnel, Ladder, Checklist, CTA)", ids: ["sketch_hook","versus_chalk","funnel_filter","step_ladder","notebook_list","sketch_cta"] }
    ],
    items: [
      { id: "sketch_hook", label: "Sketch Hook — Giant thesis + hand-circled focal word + sparks" },
      { id: "stickman_journey", label: "Stickman Journey — Stuck -> Bridge -> Freedom stick-figure" },
      { id: "flywheel_loop", label: "Flywheel Loop — 3-node compounding circular flywheel" },
      { id: "iceberg_depth", label: "Iceberg Depth — Waterline + visible tip vs 3 hidden layers" },
      { id: "pyramid_hierarchy", label: "Pyramid Hierarchy — 3-tier stacked chalk mastery pyramid" },
      { id: "quadrant_matrix", label: "Quadrant Matrix — 2x2 X/Y matrix with circled winning zone" },
      { id: "versus_chalk", label: "Versus Chalk — Split board: crossed-out Old Way vs New Way" },
      { id: "mindmap_hub", label: "Mindmap Hub — Central hub circle + 4 radiating branches" },
      { id: "equation_formula", label: "Equation Formula — Visual chalk formula A + B = PAYOFF" },
      { id: "growth_curve", label: "Growth Curve — X/Y axes + exponential hockey-stick curve" },
      { id: "funnel_filter", label: "Funnel Filter — 3-stage funnel narrowing noise -> signal" },
      { id: "step_ladder", label: "Step Ladder — Ascending 4-step staircase + climbing stickman" },
      { id: "notebook_list", label: "Notebook List — Minimalist hand-checked action checklist" },
      { id: "sketch_cta", label: "Sketch CTA — Double-framed manifesto + circled keyword" }
    ]
  },
  doc_studio: {
    name: "Documentary Evidence Board",
    presets: [
      { label: "Investigative Classic (Cutout, Redaction, Web, Money, Verdict)", ids: ["evidence_cutout","redaction_reveal","connection_web","money_trail","verdict_split","case_verdict_cta"] },
      { label: "Modern Asymmetric (Split, Bar, Profile, Leaked Chat, Grid, Stack)", ids: ["split_dossier","bar_evidence","suspect_profile","leaked_chat","evidence_grid","headline_stack","case_verdict_cta"] },
      { label: "Data & Timeline Focus (Bar, Money, Grid, Timeline, Quote)", ids: ["bar_evidence","money_trail","evidence_grid","chronicle_timeline","quote_dossier","case_verdict_cta"] }
    ],
    items: [
      { id: "evidence_cutout", label: "Evidence Cutout — Newspaper clipping + highlighter + stamp" },
      { id: "redaction_reveal", label: "Redaction Reveal — Black censorship bars peeling away" },
      { id: "connection_web", label: "Connection Web — Corkboard pinned cards + red string" },
      { id: "money_trail", label: "Money Trail — Financial forensics flow ledger" },
      { id: "chronicle_timeline", label: "Chronicle Timeline — Dated case-file red ink spine" },
      { id: "quote_dossier", label: "Quote Dossier — Verbatim pull-quote + marker" },
      { id: "verdict_split", label: "Verdict Split — Claim (crossed out) vs Proof" },
      { id: "case_verdict_cta", label: "Case Verdict CTA — Stamped CASE CLOSED sign-off" },
      { id: "split_dossier", label: "Split Dossier — Full-bleed 50/50 split + findings" },
      { id: "bar_evidence", label: "Bar Evidence — Rising forensic comparison bars" },
      { id: "suspect_profile", label: "Suspect Profile — 2-column entity/subject dossier" },
      { id: "leaked_chat", label: "Leaked Chat — Intercepted message transcript" },
      { id: "evidence_grid", label: "Evidence Grid — Asymmetric 1+2+1 corkboard bento" },
      { id: "headline_stack", label: "Headline Stack — 3 cascading tilted press clippings" }
    ]
  },
  ui_studio: {
    name: "Viral UI Studio 4.0",
    presets: [
      { label: "Non-Card Structural (Split, Bento, Bar, Gauge, Node, DM, Stack)", ids: ["split_headline","bento_grid","bar_chart","radial_gauge","node_flow","dm_thread","swipe_stack","viral_cta"] },
      { label: "Dev & Editorial (Kinetic, Alerts, Terminal, Quote, Timeline)", ids: ["kinetic_hook","lockscreen_alerts","code_terminal","editorial_quote","step_timeline","viral_cta"] },
      { label: "Interactive SaaS Apps (Metrics, Search, Form, Connect, Chat, Cards)", ids: ["hero_metrics","comparison_split","app_search","form_create","connect_modal","prompt_copy","chat_demo","feature_cards","viral_cta"] }
    ],
    items: [
      { id: "split_headline", label: "Split Headline — Full-bleed 50/50 split screen" },
      { id: "bento_grid", label: "Bento Grid — Apple keynote 4-tile asymmetric grid" },
      { id: "bar_chart", label: "Bar Chart — Open-canvas rising comparison bars" },
      { id: "radial_gauge", label: "Radial Gauge — Animated circular progress ring" },
      { id: "node_flow", label: "Node Flow — Connected zig-zag diagram + live pulses" },
      { id: "dm_thread", label: "DM Thread — Authentic mobile chat bubbles" },
      { id: "swipe_stack", label: "Swipe Stack — 3-card deck physically swiping away" },
      { id: "kinetic_hook", label: "Kinetic Hook — Giant bold typography + sweep" },
      { id: "lockscreen_alerts", label: "Lockscreen Alerts — Phone clock + push alerts" },
      { id: "code_terminal", label: "Code Terminal — Dark CLI typing + build output" },
      { id: "editorial_quote", label: "Editorial Quote — Magazine giant stat + marker" },
      { id: "step_timeline", label: "Step Timeline — Vertical glowing roadmap" },
      { id: "hero_metrics", label: "Hero Metrics — Live counters + growth graph" },
      { id: "comparison_split", label: "Comparison Split — Before vs After cards" },
      { id: "app_search", label: "App Search — Browser search + click + toast" },
      { id: "form_create", label: "Form Create — Typing inputs + submit button" },
      { id: "connect_modal", label: "Connect Modal — Checklist permissions modal" },
      { id: "prompt_copy", label: "Prompt Copy — Copy prompt + paste into AI" },
      { id: "chat_demo", label: "Chat Demo — AI assistant prompt & plan cards" },
      { id: "feature_cards", label: "Feature Cards — 4 status workflow cards" },
      { id: "viral_cta", label: "Viral CTA — Follow + keyword comment card" }
    ]
  },
  motion: {
    name: "Motion Graphics Studio 5.2",
    presets: [
      { label: "Data Focus (Hero, Metrics, Comparison, Timeline)", ids: ["hero","metrics","comparison","timeline"] },
      { label: "Process Focus (Hero, Flow, Checklist, Timeline)", ids: ["hero","flow","checklist","timeline"] }
    ],
    items: [
      { id: "hero", label: "Hero — Big title & focal graphic" },
      { id: "flow", label: "Flow — Connected step-by-step flow" },
      { id: "metrics", label: "Metrics — Highlighted key numbers" },
      { id: "comparison", label: "Comparison — Side-by-side compare" },
      { id: "timeline", label: "Timeline — Chronological milestones" },
      { id: "checklist", label: "Checklist — Verified bullet checklist" }
    ]
  }
};

function loadAllModeEngines(){
  return readJson(MODE_ENGINES_CFG, {}) || {};
}
function saveAllModeEngines(obj){
  files.ensureDir(C.root + "/assets/");
  save(MODE_ENGINES_CFG, JSON.stringify(obj, null, 2));
}
function getSelectedEngines(modeKey){
  var reg = MODE_ENGINES[modeKey];
  if(!reg)return [];
  var validIds = reg.items.map(function(it){return it.id;});
  // If a job is running and has its own snapshot, prefer snapshot
  if(busy && job){
    var jcfg = readJson(job + "/job_settings.json", null);
    if(jcfg && Array.isArray(jcfg.selected_engines)){
      return jcfg.selected_engines.filter(function(id){return validIds.indexOf(id)>=0;});
    }
  }
  var all = loadAllModeEngines();
  var saved = Array.isArray(all[modeKey]) ? all[modeKey] : [];
  return saved.filter(function(id){return validIds.indexOf(id)>=0;});
}
function setSelectedEngines(modeKey, ids){
  var reg = MODE_ENGINES[modeKey];
  if(!reg)return;
  var validIds = reg.items.map(function(it){return it.id;});
  var clean = [];
  (ids || []).forEach(function(id){
    if(validIds.indexOf(id)>=0 && clean.indexOf(id)<0)clean.push(id);
  });
  var all = loadAllModeEngines();
  // Empty array or all selected = Auto (All)
  all[modeKey] = (clean.length === 0 || clean.length >= validIds.length) ? [] : clean;
  saveAllModeEngines(all);
}
function modeEnginesSummary(modeKey){
  var reg = MODE_ENGINES[modeKey];
  if(!reg)return "Auto";
  var sel = getSelectedEngines(modeKey);
  if(!sel.length)return "Auto (All " + reg.items.length + ")";
  var preview = sel.slice(0, 2).join(", ") + (sel.length > 2 ? " +" + (sel.length - 2) : "");
  return sel.length + "/" + reg.items.length + " (" + preview + ")";
}
function modeEnginePromptRule(modeKey){
  var sel = getSelectedEngines(modeKey);
  if(!sel.length)return "";
  return "\nUSER SELECTED ENGINES ONLY: You MUST choose scene types STRICTLY from this exact list selected by the user: [" + sel.join(", ") + "]. " +
    (sel.length < 4 ? "You may repeat engines from this selected list across scenes as needed. " : "Vary cleanly across this selected list. ");
}
function modeEnginesMenu(modeKey){
  var reg = MODE_ENGINES[modeKey];
  if(!reg){toast("No engine list for this mode");return;}
  var sel = getSelectedEngines(modeKey).slice();
  while(true){
    var status = sel.length ? (sel.length + " selected") : ("Auto · All " + reg.items.length);
    var rows = [
      { act: "save", label: "✅  Save & Back (" + status + ")" },
      { act: "auto", label: "🔄  Auto — Use All " + reg.items.length + " Engines" },
      { act: "preset", label: "📦  Pick Curated Preset Pack" },
      { act: "clear", label: "🧹  Clear Selection (pick manually)" }
    ];
    reg.items.forEach(function(it){
      var on = sel.indexOf(it.id) >= 0;
      rows.push({ act: "toggle", id: it.id, label: (on ? "☑  " : "☐  ") + it.label });
    });
    var c = sheet(reg.name + " · Engines (" + status + ")", rows.map(function(r){return r.label;}));
    if(c < 0 || rows[c].act === "save"){
      setSelectedEngines(modeKey, sel);
      toast("Engines: " + modeEnginesSummary(modeKey));
      return;
    }
    var a = rows[c].act;
    if(a === "auto"){
      sel = [];
      setSelectedEngines(modeKey, sel);
      toast("Engines reset to Auto (All " + reg.items.length + ")");
      return;
    }
    if(a === "clear"){
      sel = [];
    }else if(a === "preset"){
      var p = sheet("Choose Engine Preset", reg.presets.map(function(pr){return pr.label;}));
      if(p >= 0)sel = reg.presets[p].ids.slice();
    }else if(a === "toggle"){
      var id = rows[c].id;
      var idx = sel.indexOf(id);
      if(idx >= 0)sel.splice(idx, 1); else sel.push(id);
    }
  }
}
