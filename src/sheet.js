// --- Premium bottom sheet (same contract as dialogs.select) ---
var LENGTHS = [
  { sec: 15, scenes: 5, words: "8 to 9" }, { sec: 30, scenes: 6, words: "14 to 15" },
  { sec: 45, scenes: 8, words: "16 to 18" }, { sec: 60, scenes: 11, words: "16 to 18" }
];
function buzz(ms) { try { device.vibrate(ms || 18); } catch (e) {} }
function lengthCfg() {
  var f = job + "/length.json";
  try { if (job && files.exists(f)) return JSON.parse(files.read(f)); } catch (e) {}
  return null;
}
function box(colors, radius, stroke) {
  var g = new android.graphics.drawable.GradientDrawable();
  g.setColors([android.graphics.Color.parseColor(colors[0]), android.graphics.Color.parseColor(colors[1])]);
  g.setCornerRadius(radius * density);
  if (stroke) g.setStroke(Math.round(density), android.graphics.Color.parseColor(stroke));
  return g;
}
function sheet(title, items) {
  var result = threads.disposable(), done = false;
  var w = floaty.rawWindow(<frame id="root" bg="#B3000000"/>);
  w.setSize(-1, -1);
  function dp(n) { return Math.round(n * density); }
  function pick(i) {
    if (done) return;
    done = true; buzz(14); result.setAndNotify(i);
  }
  function text(s, size, color, bold) {
    var t = new android.widget.TextView(context);
    t.setText(String(s)); t.setTextSize(size);
    t.setTextColor(android.graphics.Color.parseColor(color));
    if (bold) t.setTypeface(android.graphics.Typeface.DEFAULT_BOLD);
    return t;
  }
  function click(v, i) { v.setOnClickListener(new android.view.View.OnClickListener({ onClick: function() { pick(i); } })); }
  ui.run(function() {
    var list = new android.widget.LinearLayout(context);
    list.setOrientation(1); list.setPadding(dp(18), dp(14), dp(18), dp(36));
    list.setClickable(true);
    var head = text("INFOREEL STUDIO", 10, "#FFD726", true); head.setLetterSpacing(0.2); list.addView(head);
    var h = text(title, 19, "#FFFFFF", true); h.setPadding(0, dp(4), 0, dp(8)); list.addView(h);
    items.concat(["Cancel"]).forEach(function(item, i) {
      var cancel = i === items.length;
      var data = typeof item === "object" ? item : {text:item};
      var row = new android.widget.LinearLayout(context); row.setGravity(16);
      var thumb = null;
      try {
        if (data.thumbnail && files.isFile(data.thumbnail)) {
          var opt=new android.graphics.BitmapFactory.Options();opt.inJustDecodeBounds=true;
          android.graphics.BitmapFactory.decodeFile(data.thumbnail,opt);opt.inSampleSize=Math.max(1,Math.floor(Math.max(opt.outWidth,opt.outHeight)/240));opt.inJustDecodeBounds=false;
          thumb=android.graphics.BitmapFactory.decodeFile(data.thumbnail,opt);
        } else if(data.uri && android.os.Build.VERSION.SDK_INT>=29) thumb=context.getContentResolver().loadThumbnail(data.uri,new android.util.Size(160,100),null);
      } catch(e) {}
      if(thumb){var iv=new android.widget.ImageView(context);iv.setImageBitmap(thumb);iv.setScaleType(android.widget.ImageView.ScaleType.CENTER_CROP);row.addView(iv,new android.widget.LinearLayout.LayoutParams(dp(64),dp(54))); }
      var label=text(cancel ? data.text : data.text + "   ›",14.5,cancel?"#94A3B8":"#F1F5F9",!cancel);
      label.setPadding(dp(8),0,0,0);row.addView(label,new android.widget.LinearLayout.LayoutParams(0,-2,1));
      row.setPadding(dp(16), dp(13), dp(16), dp(13));
      if (cancel) label.setGravity(17);
      else row.setBackground(box(["#232B3B", "#1A2130"], 16, "#33415C"));
      var lp = new android.widget.LinearLayout.LayoutParams(-1, -2); lp.topMargin = dp(8);
      click(row, cancel ? -1 : i); list.addView(row, lp);
    });
    var scroll = new android.widget.ScrollView(context);
    scroll.setBackground(box(["#FA151B28", "#FA0B0E16"], 26, "#55FFD726"));
    scroll.addView(list);
    var p = new android.widget.FrameLayout.LayoutParams(-1, Math.min(dp(650), Math.floor(device.height*0.83)), 80); p.topMargin = dp(60);
    w.root.addView(scroll, p);
    click(w.root, -1);
    scroll.setTranslationY(dp(240)); scroll.animate().translationY(0).setDuration(220).start();
  });
  var value = result.blockedGet();
  w.close(); sleep(350);
  return value;
}

// Native Android sliders in the overlay, with a scrollable layout.
function sliderSheet(title,specs){
  var result=threads.disposable(), values=[], done=false;
  var w=floaty.rawWindow(<frame id="root" bg="#B3000000"/>);w.setSize(-1,-1);
  function finish(v){if(!done){done=true;result.setAndNotify(v);}}
  ui.run(function(){
    var scroll=new android.widget.ScrollView(context), list=new android.widget.LinearLayout(context);
    list.setOrientation(1);list.setPadding(24,24,24,24);list.setBackgroundColor(android.graphics.Color.parseColor("#151B28"));
    function titleText(t){var v=new android.widget.TextView(context);v.setText(t);v.setTextColor(-1);v.setTextSize(16);list.addView(v);return v;}
    titleText(title);
    specs.forEach(function(s,i){
      var label=titleText(""), seek=new android.widget.SeekBar(context), steps=Math.max(1,Math.ceil((s.max-s.min)/s.step));
      seek.setMax(steps);function update(n){values[i]=Math.min(s.max,Math.round((s.min+s.step*n)*1000)/1000);label.setText(s.label+": "+values[i]);}
      seek.setProgress(Math.max(0,Math.min(steps,Math.round((s.value-s.min)/s.step))));update(seek.getProgress());
      seek.setOnSeekBarChangeListener(new android.widget.SeekBar.OnSeekBarChangeListener({onProgressChanged:function(b,n,user){update(n);},onStartTrackingTouch:function(){},onStopTrackingTouch:function(){}}));
      list.addView(seek,new android.widget.LinearLayout.LayoutParams(-1,-2));
    });
    ["Apply","Cancel"].forEach(function(name,i){var b=new android.widget.Button(context);b.setText(name);b.setOnClickListener(new android.view.View.OnClickListener({onClick:function(){finish(i===0?values:null);}}));list.addView(b);});
    scroll.addView(list);w.root.addView(scroll,new android.widget.FrameLayout.LayoutParams(-1,Math.floor(device.height*.8),80));
    w.root.setOnClickListener(new android.view.View.OnClickListener({onClick:function(){finish(null);}}));
  });
  try{return result.blockedGet();}finally{w.close();}
}

// MediaStore gallery — content URIs are copied into the job, rather than relying on deprecated real paths.
function pickGallery(kind,dest){
  var resolver=context.getContentResolver(), media=android.provider.MediaStore, uri=kind==="video"?media.Video.Media.EXTERNAL_CONTENT_URI:media.Images.Media.EXTERNAL_CONTENT_URI;
  var fields=kind==="video"?["_id","_display_name","duration"]:["_id","_display_name"];
  var cols=java.lang.reflect.Array.newInstance(java.lang.Class.forName("java.lang.String"),fields.length);
  fields.forEach(function(v,i){cols[i]=v;});
  var list=[], cursor=null;
  try{
    cursor=resolver.query(uri,cols,null,null,"date_added DESC");
    while(cursor&&cursor.moveToNext()){
      var id=cursor.getLong(0), name=String(cursor.getString(1)||"Media");
      var item={text:name+(kind==="video"?" · "+Math.round(cursor.getLong(2)/1000)+"s":""),uri:android.content.ContentUris.withAppendedId(uri,id)};
      list.push(item);
    }
  }catch(e){dialogs.alert("Gallery unavailable","Grant Photos and Videos / storage permission, or use manual path.");return null;}
  finally{if(cursor)cursor.close();}
  if(!list.length){toast("No accessible media — check permissions");return null;}
  var page=0;
  while(true){
    var rows=list.slice(page*20,page*20+20), n=rows.length;
    if(page>0)rows.push({text:"Previous page",nav:-1});
    if((page+1)*20<list.length)rows.push({text:"Next page",nav:1});
    var pick=sheet("Gallery · "+kind,rows);
    if(pick<0)return null;
    if(rows[pick].nav){page+=rows[pick].nav;continue;}
    var input=null, out=null;
    try{
      input=resolver.openInputStream(rows[pick].uri);out=new java.io.FileOutputStream(dest+".tmp");
      var buf=java.lang.reflect.Array.newInstance(java.lang.Byte.TYPE,65536), k;
      while((k=input.read(buf))!==-1)out.write(buf,0,k);
      out.close();out=null;android.system.Os.rename(dest+".tmp",dest);return dest;
    }catch(e){toast("Cannot copy selected media");files.remove(dest+".tmp");return null;}
    finally{if(input)input.close();if(out)out.close();}
  }
}

// A small return control keeps the external player unobstructed by the next full-screen sheet.
function viewMedia(path,label){
  if(!path||!files.isFile(path)){toast("Media unavailable");return;}
  var result=threads.disposable(),done=false;
  var w=floaty.rawWindow(<frame id="root" bg="#00000000"/>);
  try{
    ui.run(function(){
      var button=new android.widget.Button(context);button.setText(label||"Return to InfoReel");
      button.setOnClickListener(new android.view.View.OnClickListener({onClick:function(){if(!done){done=true;result.setAndNotify(true);}}}));
      w.root.addView(button);w.setSize(Math.round(200*density),Math.round(58*density));w.setPosition(Math.round(12*density),Math.round(70*density));
    });
    if(app.viewFile(path)===false){toast("No compatible external player");return;}
    result.blockedGet();
  }catch(e){dialogs.alert("Open media manually",path);}
  finally{w.close();}
}
