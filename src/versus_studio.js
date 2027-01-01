// Versus Studio UI / Config Module for TechWadh_Social21
// Generic side-by-side comparison mode supporting any script (geo_map, tech_grid, era_split, finance_dark)

const VersusStudio = {
  id: "versus_studio",
  name: "Versus Studio",
  themes: ["geo_map", "tech_grid", "era_split", "finance_dark"],
  defaults: {
    theme: "tech_grid",
    left_label: "SIDE A",
    right_label: "SIDE B",
    left_bg: "",
    right_bg: "",
    beats: []
  },
  buildConfig: function (options) {
    return Object.assign({}, this.defaults, options || {});
  },
  getCommand: function (jsonPath, outputPath) {
    return "python termux/versus_studio.py " + JSON.stringify(jsonPath) + " " + JSON.stringify(outputPath || "versus_output.mp4");
  }
};

if (typeof module !== "undefined" && module.exports) {
  module.exports = VersusStudio;
}

function isVersusStudioJob(dir){ return !!(dir && readJson(dir+"/input.json",{}).versus_studio); }

function versusStudioInputMenu(){
  while(true){
    var sum = typeof modeControlsSummary==="function" ? modeControlsSummary("versus_studio") : "Auto (All)";
    var c = sheet("Versus Studio (Map & Compare) · " + sum, [
      "⚔️  Topic / comparison likho",
      "🔗  Article / link se banao",
      "🎛  Controls (Theme / Engines / Caption)",
      "↩  Back"
    ]);
    if(c < 0 || c === 3) return;
    if(c === 2){
      if(typeof openModeControlsDialog==="function") openModeControlsDialog("versus_studio");
      continue;
    }
    var t = dialogs.rawInput(c === 0 ? "Comparison topic likho (e.g. India vs Pakistan — bikes, cars, food)" : "Article URL paste karo", "");
    if(!t || !String(t).trim()) return;
    var payload = {
      versus_studio: true,
      motion_graphics: true,
      topic: c === 0 ? String(t).trim() : "",
      url: c === 1 ? String(t).trim() : ""
    };
    runJob(false, payload);
    return;
  }
}
