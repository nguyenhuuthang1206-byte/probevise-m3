"""Sync exact FreeCAD fit_report.json metrics into README.md & docs/index.html and build pcbway_upload/."""
import json
import os
import re
import shutil
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rep = json.load(open(os.path.join(ROOT, "mechanical", "fit_report.json"), encoding="utf-8"))

for k, v in rep["parts"].items():
    print(f"{k:24s} bbox={v['bbox_mm']} vol={v['volume_cm3']} cm3 valid={v['valid']}")
tot = rep["total_material_volume_cm3"]
petg = rep["estimated_petg_mass_g"]
al = rep["estimated_al6061_mass_g"]
print(f"TOTAL: {tot} cm3 | PETG(45%): {petg} g | Al6061: {al} g | fit_pass={rep['fit_pass']}")

# Sync exact per-part volumes in README.md
readme_p = os.path.join(ROOT, "README.md")
rm = open(readme_p, encoding="utf-8").read()
for k, v in rep["parts"].items():
    pat = rf"(\|\s*\d+\s*\|\s*`{re.escape(k)}`\s*\|\s*`[^`]+`\s*\|\s*`)[^`]+(`)"
    rm = re.sub(pat, rf"\g<1>{v['volume_cm3']:.2f}\g<2>", rm)
rm = rm.replace("≈ **340 g**", f"≈ **{petg:.0f} g**").replace("≈ **1,608 g**", f"≈ **{al:,.0f} g**")
open(readme_p, "w", encoding="utf-8").write(rm)

# Sync docs/index.html exact total volume
idx_p = os.path.join(ROOT, "docs", "index.html")
idx = open(idx_p, encoding="utf-8").read().replace("576.61", f"{tot:.2f}")
open(idx_p, "w", encoding="utf-8").write(idx)

# Build pcbway_upload pack
up = os.path.join(ROOT, "pcbway_upload")
os.makedirs(up, exist_ok=True)
shutil.copy2(os.path.join(ROOT, "docs", "img", "probevise_cover_7x5.png"), os.path.join(up, "01_probevise_cover_7x5.png"))
shutil.copy2(os.path.join(ROOT, "docs", "img", "probevise_exploded.png"), os.path.join(up, "02_probevise_exploded.png"))
shutil.copy2(os.path.join(ROOT, "docs", "img", "probevise_ortho.png"), os.path.join(up, "03_probevise_ortho.png"))
shutil.copy2(os.path.join(ROOT, "mechanical", "step", "ProbeVise-M3_Assembly.step"), os.path.join(up, "04_ProbeVise-M3_Assembly.step"))

zip_path = os.path.join(up, "05_ProbeVise-M3_All_7_Parts_STEP_STL.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for sub in ("step", "stl"):
        d = os.path.join(ROOT, "mechanical", sub)
        for fn in sorted(os.listdir(d)):
            zf.write(os.path.join(d, fn), f"{sub}/{fn}")
    zf.write(os.path.join(ROOT, "mechanical", "build_probevise.py"), "build_probevise.py")
    zf.write(os.path.join(ROOT, "mechanical", "fit_report.json"), "fit_report.json")

for f in sorted(os.listdir(up)):
    print(f"PACK: {f:45s} {os.path.getsize(os.path.join(up, f)):>10,d} bytes")
