# ProbeVise-M3: Parametric Dual-Rail PCB Soldering Vise & Oscilloscope Probe Holder

## Overview
**ProbeVise-M3** is a compact, rigid **180 × 110 mm** mechanical bench fixture engineered in **FreeCAD 1.1** for SMD soldering, firmware flashing, and hands-free oscilloscope probing.

Unlike single-screw plastic vises that rack and bind under clamping load, ProbeVise-M3 runs its sliding jaw on **dual Ø8 × 160 mm linear steel rails** driven by a **central M8 leadscrew** (15–115 mm clamping span). Both jaws feature a **stepped 2.4 mm PCB clamping groove** with a **6.0 mm underside component relief**, holding 0.8–2.0 mm boards firmly without crushing edge-mounted SMD parts.

An integrated **South-rail Probe Clamp Tower** and **Ø10.5 mm split-flexure Probe Holder Jaw** hold standard 9–12 mm oscilloscope probes or pogo-pin holders directly over the clamped PCB.

## Key Mechanical Highlights
- **Anti-Racking Dual-Rail Carriage:** Two `Ø8 × 160 mm` steel rods (`Y = ±32 mm, Z = 34 mm`) keep the sliding jaw strictly parallel across the full `15–115 mm` travel, with `0.6 mm` floor clearance above the base frame so the jaw glides smoothly without rubbing.
- **Stepped PCB Jaw + Underside Relief:** `3.0 mm` deep × `2.4 mm` tall clamping slot plus a `4.5 × 6.0 mm` undercut beneath the PCB edge for tall bottom-side capacitors or headers.
- **Heat-Set Brass Insert Architecture:** Designed around standard `M4 (Ø5.6 × 8.0 mm)` and `M3 (Ø4.0 × 5.5 mm)` heat-set inserts and captive `M8` hex nut pockets (`13.2 mm` AF) so threads never strip in PETG, Nylon, or Resin prints.
- **Dual-Process DFM (3D Printing + 3-Axis CNC):** All 7 custom parts maintain `≥ 2.5 mm` minimum wall thickness, uniform vertical fillets (`R2.5 / R3.0 / R4.0 mm`), and zero trapped internal overhangs—ready for FDM/SLA/SLS 3D printing (~340 g in PETG at 45% infill) or 3-axis CNC machining in Aluminum 6061.
- **Verified 0.0 mm³ Boolean Interference:** FreeCAD 1.1 pairwise boolean fit check across all 11 bodies (7 custom parts + 2 guide rails + M8 leadscrew + 80×50×1.6 mm test PCB) reports **`0.0 mm³` collision** (`fit_report.json`).

## Assembly Steps
1. Press **4× M4** and **2× M3** brass heat-set inserts into `01_Base_Frame` (and 4× `M3` rail-lock inserts into `02_End_Block_Left` / `03_End_Block_Right`). Optionally press 4× `Ø10 × 3 mm` Neodymium magnets into the bottom pockets.
2. Bolt `02_End_Block_Left` to the base with 2× `M4 × 16 mm` SHCS. Insert the two `Ø8 × 160 mm` guide rods.
3. Drop an `M8` hex nut into the captive pocket of `04_Sliding_Jaw`, slide the jaw onto the dual rails, and thread the `M8 × 178 mm` leadscrew through the jaw into the left block bore.
4. Slide `03_End_Block_Right` onto the rails and leadscrew, bolt it to the base (2× `M4 × 16 mm`), add an `M8` thrust washer, and lock `05_Knurled_Handwheel` onto the right shaft end (captive `M8` nut + radial `M3` lock screw).
5. Mount `06_Probe_Clamp_Tower` to the South rail (2× `M3 × 10 mm`) and attach `07_Probe_Holder_Jaw` at the top `M4` pivot with an `M3` pinch screw.

## Open-Source Repository & Interactive Spec Sheet
- **GitHub Repository (FreeCAD 1.1 Script + 7 STEP + 7 STL + Assembly STEP):** https://github.com/nguyenhuuthang1206-byte/probevise-m3
- **Interactive Web Showcase & Material Calculator:** https://nguyenhuuthang1206-byte.github.io/probevise-m3/

## Validation Status
- **Verified:** Parametric FreeCAD 1.1 solid modeling (`isValid = true` on all 7 parts), 11-body pairwise boolean interference check (`0.0 mm³` collision), and STL mesh orthographic/exploded visual inspection.
- **Next Milestone:** Physical 3D printing (PETG-CF / Resin) and CNC Al 6061 prototype machining for bench clamping stiffness testing.

## License
- **CERN-OHL-S v2** (Open-Source Hardware)
