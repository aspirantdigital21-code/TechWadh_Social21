function isViewerScreen(list) {
  list = list || nodes();
  return list.some(function(n) {
    var s = label(n);
    if (active.key === "gemini") return /^(describe an edit|describe|restyle|select|resize|erase)$/i.test(s);
    return active.viewer.test(s);
  });
}
function editor() {
  var list=providerNodes(false);
  for(var i=0;i<list.length;i++){
    var e=list[i];if(!/EditText$/.test(String(e.className()||"")))continue;
    if(active.key==="gemini"&&active.viewerEditHint.test(label(e)))continue;
    return e;
  }
  return null;
}
function closeImageViewer() {
  for (var attempt = 0; attempt < 5; attempt++) {
    var list = nodes();
    if (!isViewerScreen(list) && editor()) return true;
    var closeBtn = match(active.closeViewer);
    if (closeBtn) {
      tap(closeBtn);
      sleep(700);
      if (!isViewerScreen(nodes()) && editor()) return true;
    }
    if(!providerBack())break;
    sleep(900);
    if (!isViewerScreen(nodes()) && editor()) return true;
  }
  return Boolean(editor());
}
// Chupchap nayi chat: button mile to tap, na mile to bina ruke aage badho
function freshChat() {
  ensureProviderWindow();
  sleep(1200);
  if (isViewerScreen(nodes())) closeImageViewer();
  var fresh = match(active.newChat);
  if (!fresh) {
    var menu = match(active.menu);
    if (menu) {
      tap(menu); sleep(900); fresh = match(active.newChat);
      if (!fresh) { providerBack(); sleep(700); }
    }
  }
  if (fresh) { tap(fresh); sleep(900); }
  if (!editor()) {
    var box = match(/^(ask gemini|ask chatgpt|message chatgpt)$/i);
    if (box) tap(box);
  }
  waitFor(editor, 20000, active.name + " input field unavailable");
}
function send(s) {
  resetWindowPolling(); if(!providerAvailable()||!editor())ensureProviderWindow();
  var e = waitFor(editor, 20000, "Message field unavailable");
  if (!e.setText(s)) fail(active.name + " input rejected text.");
  var b = waitFor(function() { return match(active.send); }, 9000, "Send button unavailable in " + active.name);
  if (!tap(b)) fail("Send failed");
}
