// NewsReel 4.0 Studio Pro Edition · AutoJs6 6.8.0 · POCO M6 5G / Android 15
// Tap Pill = ALWAYS start a NEW cinematic reel from current article/post.
// Hold & release Pill = Studio Menu (Resume, Image Source, Voice Settings, Studio Branding, Edit line, Switch AI, Retry scene, Cleanup, Close).
// New in 3.8:
// - Polling Throttle (1100ms in AI image wait loop) for lower RAM/battery & zero thermal lag.
// - Broadened TTS auto-fallback (any network/4xx/5xx error falls back to Edge TTS).
// - Mood-based BGM + Category Badge fields in LLM plan JSON.
// - Studio Branding menu (@handle watermark & default category tag).
var C = {
  root: "/sdcard/Movies/NewsReel",
  term: "com.termux",
  bin: "/data/data/com.termux/files/usr/bin/",
  home: "/data/data/com.termux/files/home",
  imageWait: 110000,
  renderWait: 1200000,
  articleTop: 0.45,
  articleBottom: 0.706,
  ttsRate: 1.12
};

var VOICE_CFG = C.root + "/assets/voice.json";
var IMG_CFG = C.root + "/assets/image_mode.json";
var BRAND_CFG = C.root + "/assets/brand.json";

var PROVIDERS = {
  chatgpt: {
    key: "chatgpt",
    name: "ChatGPT",
    pkg: "com.openai.chatgpt",
    pkgs: ["com.openai.chatgpt"],
    newChat: /^(new chat|start new chat|नई चैट)$/i,
    menu: /^(open sidebar|open navigation menu|open menu|navigation menu|साइडबार खोलें)$/i,
    idle: /^(what can i help with\??|how can i help you today\??|मैं क्या मदद कर सकता हूँ\??)$/i,
    send: /^(send|send message|send prompt|भेजें|संदेश भेजें)$/i,
    image: /^(generated image|image generated|created image|जेनरेट की गई इमेज|बनाई गई इमेज)(\b|\s|:|$)/i,
    save: /^(save|save image|download|download image|इमेज सेव करें|डाउनलोड करें|सेव करें)$/i,
    working: /generating image|creating image|creating your image|बना रहा|इमेज बनाई जा रही/i,
    stop: /^(stop generating|stop response|stop streaming)$/i,
    done: /^(copy response|copy text|copy|good response|bad response|like response|dislike response|read aloud|thumbs up|thumbs down|जवाब कॉपी करें|अच्छा जवाब|खराब जवाब)$/i,
    viewer: /^(save image|download image|save|edit image|close image|close viewer|close|इमेज सेव करें|बंद करें)$/i,
    viewerMore: /^(more options|more|options|\.\.\.)$/i,
    closeViewer: /^(close image|close viewer|close|बंद करें)$/i,
    viewerEditHint: /^$/
  },
  gemini: {
    key: "gemini",
    name: "Google Gemini",
    pkg: "com.google.android.apps.bard",
    pkgs: ["com.google.android.apps.bard", "com.google.android.googlequicksearchbox"],
    newChat: /^(new chat|start a new chat|start new chat|नई चैट)$/i,
    menu: /^(open navigation drawer|open menu|menu|show menu|navigation menu|साइडबार खोलें|मेनू)$/i,
    idle: /^(hello|hi|ask gemini|where should we start|how can i help|मैं आपकी क्या मदद कर सकता हूँ)/i,
    send: /^(send|send message|submit|भेजें|संदेश भेजें)$/i,
    image: /^(generated image|image generated|created image|image created|gemini image|जेनरेट की गई इमेज|बनाई गई इमेज)(\b|\s|:|$)/i,
    save: /^((download|save)( full[- ]size)?( image)?|डाउनलोड करें|इमेज सेव करें|सेव करें)$/i,
    working: /generating image|creating image|creating your image|loading your image|बना रहा|इमेज बनाई जा रही/i,
    stop: /^(stop|stop generating|stop response|stop streaming)$/i,
    done: /^(copy|copy response|good response|bad response|share|export|listen|read aloud|modify response|drafts|show drafts|regenerate|try again|more options|जवाब कॉपी करें|अच्छा जवाब|खराब जवाब)$/i,
    viewer: /^(save|save image|download|download full size|download image|share|close|back|navigate up|describe|restyle|select|resize|erase|undo|redo|describe an edit|इमेज सेव करें|डाउनलोड करें|बंद करें)$/i,
    viewerMore: /^(more options|more|options|menu|\.\.\.)$/i,
    closeViewer: /^(close|back|navigate up|close viewer|बंद करें)$/i,
    viewerEditHint: /describe an edit/i
  }
};

var REFUSAL_RX = /(?:I (?:cannot|can.t|am unable to) (?:help|generate|create|produce|make)|I.m not able to (?:generate|create|make)|can.t generate images?|can.t (?:create|generate) (?:images|pictures) of|not (?:able|allowed) to generate|can.t depict|image generation (?:is unavailable|failed)|इस तरह की इमेज नहीं|मैं ऐसा नहीं कर सकता)|इमेज (जनरेट|बना|तैयार) नहीं कर सकत|guidelines का उल्लंघन|दिशा-?निर्देशों का उल्लंघन|i can'?t (generate|create|make) (that|this) (image|picture)|can'?t depict some public figures|can'?t generate images of|unable to generate (an |that )?image|against my (safety )?guidelines|do you have anyone else in mind|i can'?t create (images|pictures) of (real|public|famous)|सार्वजनिक हस्तियों|इमेज नहीं बना सकता|तस्वीर नहीं बना सकता|दिशानिर्देशों के खिलाफ|माफ़ करें.*इमेज/i;
var UI_JUNK_RX = /swipe up or down with two fingers|scroll between feeds|tap to read more|short by |recap\s*'?\d* tab|daily ritual|more options button|^shortest/i;
var DOWNLOAD_DIRS = [
  "/sdcard/Download",
  "/sdcard/Downloads",
  "/sdcard/Pictures/Gemini",
  "/sdcard/Pictures",
  "/sdcard/DCIM/Camera",
  "/sdcard/DCIM/ChatGPT"
];

var active = PROVIDERS.chatgpt;
var busy = false, bar = null, speech = null, job = "", started = 0;

function fail(s) { throw Error(s); }

