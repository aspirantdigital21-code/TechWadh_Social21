function setupVoice() {
  var T = android.speech.tts.TextToSpeech;
  var ready = new java.util.concurrent.atomic.AtomicInteger(-99);
  speech = new T(context, new T.OnInitListener({ onInit: function(status) { ready.set(status); } }));
  waitFor(function() { return ready.get() !== -99; }, 12000, "TTS initialization timed out");
  var english=loadVoiceCfg().narration_language==="english";
  if (ready.get() !== T.SUCCESS || speech.setLanguage(english?new java.util.Locale("en", "US"):new java.util.Locale("hi", "IN")) < 0)
    fail("Install "+(english?"English (US)":"Hindi (India)")+" voice data in Android TTS settings.");
  speech.setSpeechRate(Number(loadVoiceCfg().voice_speed || C.ttsRate));
}
function narrateNative(line, path, id) {
  var state = new java.util.concurrent.atomic.AtomicInteger(0);
  var listener = new JavaAdapter(android.speech.tts.UtteranceProgressListener, {
    onStart: function() {},
    onDone: function(key) { if (String(key) === id) state.set(1); },
    onError: function(key) { if (String(key) === id) state.set(-1); }
  });
  speech.setOnUtteranceProgressListener(listener);
  var tmp = path + ".part";
  if (speech.synthesizeToFile(line, new android.os.Bundle(), new java.io.File(tmp), id) !== 0)
    fail("TTS engine rejected scene");
  waitFor(function() { return state.get() !== 0; }, 45000, "TTS timed out");
  if (state.get() < 0 || new java.io.File(tmp).length() <= 44) fail("No valid narration audio");
  android.system.Os.rename(tmp, path);
}
function narrateSmart(line, prefix, id) {
  var cfg = loadVoiceCfg();
  if (cfg.engine !== "native") {
    var txtFile = prefix + ".tts.txt";
    var outMp3 = prefix + ".mp3";
    var statusFile = prefix + ".tts.status";
    if (files.exists(statusFile)) files.remove(statusFile);
    save(txtFile, line);
    invoke("python", [C.home + "/.newsreel/tts.py", txtFile, outMp3, statusFile]);
    try {
      var st = waitFor(function() {
        return files.exists(statusFile) ? files.read(statusFile).trim() : false;
      }, 130000, "Termux TTS timed out", 600);
      if (st.indexOf("OK:") === 0 && files.exists(outMp3)) {
        if (st === "OK:edge_fallback_sarvam") {
          toast("Sarvam AI error/timeout! Edge TTS auto-fallback use hua.");
          if (files.exists(prefix + ".tts.err")) log(sanitizeLog("Sarvam: " + files.read(prefix + ".tts.err")));
        } else if (st === "OK:edge_fallback_elevenlabs") {
          toast("ElevenLabs error/timeout! Edge TTS auto-fallback use hua.");
        }
        return;
      }
      log(sanitizeLog("Termux TTS failed (" + st + "), falling back to Native TTS"));
    } catch (e) {
      log(sanitizeLog(String(e) + " — falling back to Native TTS"));
    }
  }
  if (!speech) setupVoice();
  narrateNative(line, prefix + ".wav", id);
}
