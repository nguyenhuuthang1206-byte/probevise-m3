# ProbeVise-M3 — Parametric Dual-Rail PCB Soldering Vise & Oscilloscope Probe Holder

![ProbeVise-M3 Cover](docs/img/probevise_cover_7x5.png)

**ProbeVise-M3** is a 100% open-source, parametric mechanical fixture engineered in **FreeCAD 1.1** for electronics engineers, makers, and repair benches. It combines an anti-racking **dual Ø8 mm steel rail + central M8 leadscrew** PCB soldering vise (15–115 mm clamping range) with an integrated **articulated oscilloscope / pogo-pin probe holder** mounted on a weighted magnetic base.

Every part is designed from a single parametric Python CAD script (`mechanical/build_probevise.py`) with **0.0 mm³ boolean interference** across all 11 bodies (7 custom parts + 4 off-the-shelf hardware components) and obeys **dual DFM guidelines** for both **3D Printing (FDM / SLA / SLS)** and **3-Axis CNC Machining (Aluminum 6061 / Delrin)**.

- **Interactive Showcase & Mass/Clamping Calculator:** https://nguyenhuuthang1206-byte.github.io/probevise-m3/
- **License:** CERN-OHL-S v2 (Open Hardware)

---

## Mechanical Architecture

![Exploded View](docs/img/probevise_exploded.png)

### 7 Custom Parametric Parts (`mechanical/step/` & `mechanical/stl/`)
| # | Part | Bounding Box (mm) | Volume (cm³) | Key Mechanical Features |
|---|------|-------------------|--------------|-------------------------|
| 01 | `01_Base_Frame` | `180.0 × 110.0 × 14.0` | `238.85` | Central debris pocket, 4× `Ø10.3×3.2 mm` magnet pockets, 4× `M4` bench counterbores, 4× `M4` + 2× `M3` heat-set insert bosses |
| 02 | `02_End_Block_Left` | `24.0 × 92.0 × 56.0` | `117.06` | Fixed jaw with stepped `2.4 mm` PCB groove (`3.0 mm` depth) + `6.0 mm` underside component relief, dual `Ø8.25 mm` rail bores + `M3` set-screw locks |
| 03 | `03_End_Block_Right` | `22.0 × 92.0 × 42.0` | `80.25` | Drive-side rail block with `M8` thru-bore and `Ø17 × 3.0 mm` thrust-washer counterbore |
| 04 | `04_Sliding_Jaw` | `24.0 × 92.0 × 55.5` | `112.48` | Parallel anti-racking carriage (`0.6 mm` floor clearance), dual `Ø8.35 mm` smooth bores, captive `M8` hex nut pocket (`13.2 mm` AF), symmetrical stepped PCB jaw |
| 05 | `05_Knurled_Handwheel` | `22.0 × 38.0 × 38.0` | `20.82` | 12 ergonomic grip flutes, captive `M8` hex nut pocket, radial `M3` locking screw |
| 06 | `06_Probe_Clamp_Tower` | `22.0 × 16.0 × 68.0` | `19.52` | South-rail mount (2× `M3`), cable-tie pass-through window, top `M4` tilt pivot (`Z = 75 mm`) |
| 07 | `07_Probe_Holder_Jaw` | `18.0 × 32.5 × 14.0` | `6.46` | `Ø10.5 mm` split-flexure clamp for standard `Ø9–12 mm` oscilloscope probes / pogo holders with `M3` pinch screw |

### Off-the-Shelf Hardware BOM
| Qty | Specification | Purpose |
|-----|---------------|---------|
| 2 | `Ø8 × 160 mm` hardened linear steel shaft | Parallel anti-racking guide rails (`Y = ±32 mm`, `Z = 34 mm`) |
| 1 | `M8 × 178 mm` threaded rod / `Tr8×2` leadscrew | Central clamping drive (`15–115 mm` PCB travel) |
| 2 | `M8` hex nut (`13 mm` AF) + 1× `M8` thrust washer | Captive nut in Sliding Jaw + drive nut in Handwheel |
| 4 | `M4 × 8 mm` brass heat-set inserts (`Ø5.6 mm`) | Mounting Left & Right End Blocks to Base Frame |
| 6 | `M3 × 5.5 mm` brass heat-set inserts (`Ø4.0 mm`) | Rail lock screws, Probe Tower mount, Handwheel lock |
| 4 | `M4 × 16 mm` SHCS + 6× `M3 × 10 mm` SHCS | Structural assembly fasteners |
| 1 | `M4 × 20 mm` thumbscrew / SHCS | Probe Holder tilt pivot lock |
| 4 | `Ø10 × 3 mm` N52 Neodymium magnets | Optional steel-bench hold-down |

---

## Orthographic Views & Verification

![Orthographic Views](docs/img/probevise_ortho.png)

### CAD & DFM Verification (`mechanical/fit_report.json`)
- **CAD Engine:** FreeCAD `1.1.4`
- **Pairwise Boolean Collision Check (all 11 bodies):** **`0.0 mm³` interference** (`fit_pass: true`)
- **Wall & Feature DFM:** Min wall `≥ 2.5 mm` around inserts, uniform fillets (`R2.5 / R3.0 / R4.0 mm`), printable in PETG/ABS/Nylon (45% gyroid infill ≈ **340 g**) or CNC-machinable in Al 6061 (≈ **1,608 g**).
- **Current Validation Status:** Parametric CAD geometry, STEP/STL exports, and 11-body boolean assembly fit are fully verified in FreeCAD 1.1. Physical fabrication (3D printing / CNC) and bench load testing are the next milestone.

## Regenerating CAD & Renders Locally
```bash
# 1. Regenerate all 7 STEP/STL files, full assembly STEP, and fit_report.json
freecadcmd mechanical/build_probevise.py

# 2. Regenerate studio PNG renders from the STL meshes
python mechanical/render_studio.py
```
