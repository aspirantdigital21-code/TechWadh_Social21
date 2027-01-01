// Universal Manual Controls (Themes, Engines, HUD, Transitions, Captions)
var MODE_CONTROLS_PATH = "/sdcard/Movies/NewsReel/assets/mode_controls.json";

var MODE_CONTROL_DEFS = {
  versus_studio: {
    label: "Versus Studio (Map & Compare)",
    themes: ["auto", "geo_map", "tech_grid", "era_split", "finance_dark"],
    huds: ["auto", "minimal_clean"],
    transitions: ["auto", "map_zoom_pan", "slide_fade", "whip_slide", "hard_cut"],
    captions: ["auto", "yellow_strip", "bold_halo", "kinetic_pop"]
  },
  debate_studio: {
    label: "Dual-Voice Debate / Podcast 1.0",
    themes: ["auto", "midnight_studio", "podcast_noir", "crimson_clash", "emerald_room", "amber_lounge", "indigo_broadcast", "slate_newsroom", "cream_editorial", "violet_mic", "graphite_pro"],
    huds: ["auto", "top_progress", "live_badge", "speaker_pill", "minimal_clean"],
    transitions: ["auto", "slide_fade", "whip_slide", "zoom_punch", "hard_cut"],
    captions: ["auto", "speaker_bar", "highlight_pill", "bold_halo", "kinetic_pop"]
  },
  motion: {
    label: "Motion Graphics Studio 5.2",
    themes: ["auto", "midnight_blue", "charcoal_gold", "clean_ivory", "emerald_dark", "crimson_slate", "violet_neon"],
    huds: ["auto", "top_progress", "minimal_dot", "step_pill", "frame_counter"],
    transitions: ["auto", "slide_fade", "whip_slide", "zoom_punch", "hard_cut"],
    captions: ["auto", "floating_halo", "highlight_pill", "lower_bar", "kinetic_pop"]
  },
  sketch_studio: {
    label: "Minimal Sketch / Chalkboard 1.0",
    themes: ["auto", "obsidian_chalk", "slate_green", "blueprint_navy", "parchment_ink", "charcoal_amber", "warm_cream", "midnight_plum", "forest_board", "sepia_draft", "graphite_mono"],
    huds: ["auto", "chalk_tally", "minimal_dot", "notebook_tab", "frame_counter"],
    transitions: ["auto", "wipe_erase", "fade_chalk", "slide_board", "zoom_sketch", "hard_cut"],
    captions: ["auto", "chalk_halo", "highlight_pill", "minimal_bar", "kinetic_pop"]
  },
  doc_studio: {
    label: "Documentary Evidence Board 2.0",
    themes: ["auto", "cork_noir", "midnight_archive", "sepia_press", "cold_case", "crimson_file", "amber_dossier"],
    huds: ["auto", "file_header", "classified_bar", "newsroom_ticker", "minimal_exhibit"],
    transitions: ["auto", "paper_slide", "fade_cut", "flash_stamp", "zoom_pin", "hard_cut"],
    captions: ["auto", "typewriter_bar", "highlight_pill", "bold_halo", "news_lower"]
  },
  ui_studio: {
    label: "Viral UI Studio 4.0",
    themes: ["auto", "sky_glass", "dark_saas", "mint_clean", "indigo_pro", "amber_warm", "slate_minimal"],
    huds: ["auto", "top_progress", "editorial_masthead", "pill_counter", "minimal_clean"],
    transitions: ["auto", "slide_fade", "whip_slide", "zoom_punch", "card_push", "hard_cut"],
    captions: ["auto", "floating_halo", "highlight_pill", "center_kinetic", "lower_bar"]
  }
};

function _readAllModeControls(){
  try{
    if (files.exists(MODE_CONTROLS_PATH)){
      return JSON.parse(files.read(MODE_CONTROLS_PATH) || "{}");
    }
  }catch(_){}
  return {};
}

function _writeAllModeControls(obj){
  try{
    files.ensureDir(MODE_CONTROLS_PATH);
    files.write(MODE_CONTROLS_PATH, JSON.stringify(obj, null, 2));
  }catch(_){}
}

function getModeControls(modeKey){
  var all = _readAllModeControls();
  var c = all[modeKey] || {};
  return {
    theme: c.theme || "auto",
    hud: c.hud || "auto",
    transition: c.transition || "auto",
    caption: c.caption || "auto"
  };
}

function setModeControl(modeKey, field, value){
  var all = _readAllModeControls();
  if (!all[modeKey]) all[modeKey] = {};
  all[modeKey][field] = value || "auto";
  _writeAllModeControls(all);
}

function resetModeControlsToAuto(modeKey){
  var all = _readAllModeControls();
  all[modeKey] = { theme: "auto", hud: "auto", transition: "auto", caption: "auto" };
  _writeAllModeControls(all);
  if (typeof saveModeEngines === "function") {
    try { saveModeEngines(modeKey, null); } catch(_){}
  }
}

function modeControlsSummary(modeKey){
  var c = getModeControls(modeKey);
  var parts = [];
  if (c.theme !== "auto") parts.push("Theme:" + c.theme);
  if (c.hud !== "auto") parts.push("HUD:" + c.hud);
  if (c.transition !== "auto") parts.push("Trans:" + c.transition);
  if (c.caption !== "auto") parts.push("Cap:" + c.caption);
  return parts.length ? parts.join(" · ") : "Auto (All)";
}

function openModeControlsDialog(modeKey){
  var def = MODE_CONTROL_DEFS[modeKey];
  if (!def){ toast("Controls not configured for " + modeKey); return; }
  var c = getModeControls(modeKey);
  var opts = [
    "⚡ Auto All (1-Click Reset)",
    "🎨 Theme / World: " + c.theme,
    "🧩 Structural Engines (Toggle)",
    "📊 HUD Style: " + c.hud,
    "🎬 Transition: " + c.transition,
    "💬 Caption Style: " + c.caption,
    "🎙 Voice API: " + ((_readAllModeControls()[modeKey]||{}).voice_provider || "auto"),
    "👨 Speaker A Voice",
    "👩 Speaker B Voice"
  ];
  var pick = dialogs.select(def.label + " — Controls", opts);
  if (pick === 0){
    resetModeControlsToAuto(modeKey);
    toast(def.label + ": All set to Auto");
  } else if (pick === 1){
    var i = dialogs.select("Select Theme / World", def.themes);
    if (i >= 0) setModeControl(modeKey, "theme", def.themes[i]);
  } else if (pick === 2){
    if (typeof openEngineSelector === "function") openEngineSelector(modeKey);
    else toast("Engine selector unavailable");
  } else if (pick === 3){
    var i = dialogs.select("Select HUD Style", def.huds);
    if (i >= 0) setModeControl(modeKey, "hud", def.huds[i]);
  } else if (pick === 4){
    var i = dialogs.select("Select Transition", def.transitions);
    if (i >= 0) setModeControl(modeKey, "transition", def.transitions[i]);
  } else if (pick === 5){
    var i = dialogs.select("Select Caption Style", def.captions);
    if (i >= 0) setModeControl(modeKey, "caption", def.captions[i]);
  } else if (pick === 6){
    var i = dialogs.select("Select Voice API Provider", VOICE_PROVIDERS);
    if (i >= 0) setModeControl(modeKey, "voice_provider", VOICE_PROVIDERS[i]);
  } else if (pick === 7){
    _pickVoiceForSpeaker(modeKey, "speaker_a", "Speaker A");
  } else if (pick === 8){
    _pickVoiceForSpeaker(modeKey, "speaker_b", "Speaker B");
  }
}


var VOICE_PROVIDERS = ["auto", "sarvam", "elevenlabs", "edge"];
var VOICE_CATALOG = {
  sarvam: ["shubh", "priya", "arvind", "amol", "anushka", "karun"],
  elevenlabs: ["adam", "rachel", "antoni", "bella", "josh"],
  edge: ["hi-IN-MadhurNeural", "hi-IN-SwaraNeural", "en-IN-PrabhatNeural", "en-IN-NeerjaNeural"]
};

function _pickVoiceForSpeaker(modeKey, slot, label){
  var provIdx = dialogs.select(label + " — API Provider", VOICE_PROVIDERS);
  if (provIdx < 0) return;
  var prov = VOICE_PROVIDERS[provIdx];
  var all = _readAllModeControls();
  if (!all[modeKey]) all[modeKey] = {};
  if (prov === "auto") {
    all[modeKey][slot] = { provider: "auto", voice: "auto" };
    _writeAllModeControls(all);
    toast(label + ": Auto");
    return;
  }
  var voices = VOICE_CATALOG[prov] || ["auto"];
  var vIdx = dialogs.select(label + " (" + prov + ") — Voice", voices);
  if (vIdx < 0) return;
  all[modeKey][slot] = { provider: prov, voice: voices[vIdx] };
  _writeAllModeControls(all);
  toast(label + ": " + prov + " · " + voices[vIdx]);
}
