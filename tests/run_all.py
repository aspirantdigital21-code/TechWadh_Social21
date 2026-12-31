#!/usr/bin/env python3
import subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent
for name in ["test_metadata_contract.py","test_auto_timing.py","test_ref_layout.py","test_ffmpeg_ref.py","test_integration_render.py","test_reference.js","test_studio.py","test_photo_image_fixes.js","test_floating.js","test_image_frame.py","test_full_render.py","test_commentary.js","test_video_app.js","test_commentary.py","test_app_analysis_contract.py","test_json_input.js","test_basic_plan.js","test_creator_voice.py","test_party_banter.py","test_sfx_timing.py","test_creator.py","test_studio_settings.js","test_studio_motion.py","test_studio_motion_render.py","test_premium.py","test_premium_creator.py","test_premium_branding.py","test_motion.js","test_motion.py","test_creative.js","test_creative.py"]:
    print("\n===",name,"===",flush=True)
    subprocess.run(["node" if name.endswith(".js") else sys.executable,str(root/name)],check=True)
print("\n=== test_full_render.py --premium ===",flush=True)
subprocess.run([sys.executable,str(root/"test_full_render.py"),"--premium"],check=True)
print("ALL SUITES PASSED")
