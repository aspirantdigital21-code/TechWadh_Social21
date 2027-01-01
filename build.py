# Edit files in src/, then run: python build.py  (creates main.js)
from pathlib import Path
root = Path(__file__).parent
order = "config ui sheet floating utils settings engine_selector mode_controls images source provider reference plan capture voice video_app creator commentary motion creative adaptive ui_studio doc_studio sketch_studio debate_studio versus_studio pipeline menu boot live_toast".split()
code = "".join((root / "src" / f"{n}.js").read_text(encoding="utf-8") for n in order)
(root / "main.js").write_text(code, encoding="utf-8")
print("main.js ready")
