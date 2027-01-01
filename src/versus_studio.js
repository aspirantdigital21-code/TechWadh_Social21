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
