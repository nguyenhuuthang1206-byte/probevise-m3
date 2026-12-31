"""
ProbeVise-M3: Parametric Dual-Rail PCB Soldering Vise & Probe Holder
Generated with FreeCAD 1.1 (100% original parametric mechanical design).
Optimized for both 3D Printing (FDM/SLA/SLS) and 3-Axis CNC Machining (Al 6061).

Outputs:
  - mechanical/step/01_Base_Frame.step ... 07_Probe_Holder_Jaw.step
  - mechanical/stl/01_Base_Frame.stl   ... 07_Probe_Holder_Jaw.stl
  - mechanical/step/ProbeVise-M3_Assembly.step (all 7 printed/CNC parts + ref hardware)
  - mechanical/fit_report.json (pairwise boolean interference check = 0.0 mm^3)
"""

import json
import math
import os

import FreeCAD
import Mesh
import Part

# ---------------------------------------------------------------------------
# Parametric Dimensions (mm) - Single Source of Truth
# ---------------------------------------------------------------------------
P = {
    # Base Frame
    "base_len": 180.0,
    "base_wid": 110.0,
    "base_h": 14.0,
    "magnet_d": 10.3,
    "magnet_h": 3.2,
    "m4_thru_d": 4.4,
    "m4_cbore_d": 8.0,
    "m4_cbore_h": 4.2,
    "m3_insert_d": 4.0,
    "m3_insert_h": 5.5,
    "m4_insert_d": 5.6,
    "m4_insert_h": 8.0,

    # Dual Guide Rails & Central Leadscrew
    "rail_d": 8.0,
    "rail_y": 32.0,
    "rail_z": 34.0,
    "rail_len": 160.0,
    "rail_hole_fixed_d": 8.25,
    "rail_hole_slide_d": 8.35,
    "screw_d": 8.0,
    "screw_hole_d": 8.4,
    "m8_nut_af": 13.2,
    "m8_nut_h": 7.0,

    # End Blocks & Sliding Jaw
    "jaw_wid": 92.0,
    "left_x0": -84.0,
    "left_t": 24.0,
    "left_h": 56.0,     # Z = 14.1 .. 70.1
    "right_x0": 62.0,
    "right_t": 22.0,
    "right_h": 42.0,    # Z = 14.1 .. 56.1
    "slide_x0": 20.4,   # Clamping an 80mm PCB from X=-59.8 to X=+20.2
    "slide_t": 24.0,
    "slide_h": 55.5,    # Z = 14.6 .. 70.1 (0.6mm floor clearance)

    # PCB Stepped V-Groove
    "pcb_len": 80.0,
    "pcb_wid": 50.0,
    "pcb_thk": 1.6,
    "pcb_z0": 56.2,
    "groove_z0": 55.9,
    "groove_h": 2.4,
    "groove_depth": 3.0,

    # Knurled Handwheel
    "wheel_x0": 84.5,
    "wheel_d": 38.0,
    "wheel_t": 22.0,
    "wheel_knurls": 12,

    # Probe Clamp Tower & Holder Jaw
    "tower_w": 22.0,
    "tower_y0": -54.0,
    "tower_d": 16.0,    # Y = -54 .. -38 (2mm clear of rail at Y=-36)
    "tower_h": 68.0,    # Z = 14.1 .. 82.1
    "arm_w": 18.0,
    "arm_y0": -37.5,
    "arm_len": 32.5,    # Y = -37.5 .. -5.0
    "arm_z0": 68.0,
    "arm_h": 14.0,
    "probe_d": 10.5,    # Fits standard 9-12mm oscilloscope probes
}


def _cyl_x(x0: float, y: float, z: float, r: float, length: float) -> Part.Shape:
    return Part.makeCylinder(r, length, FreeCAD.Vector(x0, y, z), FreeCAD.Vector(1, 0, 0))


def _cyl_y(x: float, y0: float, z: float, r: float, length: float) -> Part.Shape:
    return Part.makeCylinder(r, length, FreeCAD.Vector(x, y0, z), FreeCAD.Vector(0, 1, 0))


def _cyl_z(x: float, y: float, z0: float, r: float, length: float) -> Part.Shape:
    return Part.makeCylinder(r, length, FreeCAD.Vector(x, y, z0), FreeCAD.Vector(0, 0, 1))


def _hex_prism_x(x0: float, y: float, z: float, af: float, length: float) -> Part.Shape:
    r_circum = af / math.sqrt(3.0)
    pts = [
        FreeCAD.Vector(x0, y + r_circum * math.cos(math.radians(60 * i + 30)),
                       z + r_circum * math.sin(math.radians(60 * i + 30)))
        for i in range(6)
    ]
    pts.append(pts[0])
    wire = Part.makePolygon(pts)
    face = Part.Face(wire)
    return face.extrude(FreeCAD.Vector(length, 0, 0))


def _fillet_vertical_edges(shape: Part.Shape, r: float) -> Part.Shape:
    v_edges = []
    for e in shape.Edges:
        if len(e.Vertexes) == 2:
            p1, p2 = e.Vertexes[0].Point, e.Vertexes[1].Point
            if abs(p1.x - p2.x) < 1e-3 and abs(p1.y - p2.y) < 1e-3 and abs(p1.z - p2.z) > 2.0 * r:
                v_edges.append(e)
    try:
        return shape.makeFillet(r, v_edges) if v_edges else shape
    except Exception:
        return shape


def build_base_frame() -> Part.Shape:
    L, W, H = P["base_len"], P["base_wid"], P["base_h"]
    base = Part.makeBox(L, W, H, FreeCAD.Vector(-L / 2.0, -W / 2.0, 0.0))
    base = _fillet_vertical_edges(base, 4.0)

    # Central solder-debris relief pocket (keeps >4mm floor)
    pocket = Part.makeBox(112.0, 62.0, 5.0, FreeCAD.Vector(-56.0, -31.0, H - 5.0))
    base = base.cut(pocket)

    # 4x Neodymium magnet pockets underneath (Ø10.3 x 3.2mm)
    for sx in (-74.0, 74.0):
        for sy in (-40.0, 40.0):
            base = base.cut(_cyl_z(sx, sy, -0.1, P["magnet_d"] / 2.0, P["magnet_h"] + 0.1))

    # 4x Bench-mount M4 counterbored holes at outer corners
    for sx in (-78.0, 78.0):
        for sy in (-20.0, 20.0):
            base = base.cut(_cyl_z(sx, sy, -0.1, P["m4_thru_d"] / 2.0, H + 0.2))
            base = base.cut(_cyl_z(sx, sy, H - P["m4_cbore_h"], P["m4_cbore_d"] / 2.0, P["m4_cbore_h"] + 0.2))

    # 4x M4 heat-set insert bosses for End Block Left & Right
    for bx in (P["left_x0"] + P["left_t"] / 2.0, P["right_x0"] + P["right_t"] / 2.0):
        for by in (-36.0, 36.0):
            base = base.cut(_cyl_z(bx, by, H - P["m4_insert_h"], P["m4_insert_d"] / 2.0, P["m4_insert_h"] + 0.2))

    # 2x M3 heat-set inserts on South rail for Probe Clamp Tower
    for tx in (-6.0, 6.0):
        base = base.cut(_cyl_z(tx, -46.0, H - P["m3_insert_h"], P["m3_insert_d"] / 2.0, P["m3_insert_h"] + 0.2))

    return base


def build_end_block_left() -> Part.Shape:
    x0, t, w, h = P["left_x0"], P["left_t"], P["jaw_wid"], P["left_h"]
    z0 = P["base_h"] + 0.1
    blk = Part.makeBox(t, w, h, FreeCAD.Vector(x0, -w / 2.0, z0))
    blk = _fillet_vertical_edges(blk, 3.0)

    # Dual Ø8 guide rail bores + central M8 leadscrew bore
    for ry in (-P["rail_y"], P["rail_y"]):
        blk = blk.cut(_cyl_x(x0 + 4.0, ry, P["rail_z"], P["rail_hole_fixed_d"] / 2.0, t + 1.0))
    blk = blk.cut(_cyl_x(x0 + 5.0, 0.0, P["rail_z"], P["screw_hole_d"] / 2.0, t + 1.0))

    # Top M3 set-screw heat-set holes above rails to lock guide rods
    for ry in (-P["rail_y"], P["rail_y"]):
        blk = blk.cut(_cyl_z(x0 + t / 2.0, ry, z0 + h - 22.0, P["m3_insert_d"] / 2.0, 22.5))

    # PCB clamping stepped jaw groove on +X face (X = x0 + t = -60.0)
    # Main PCB slot (Z = 55.9..58.3, Y = -32..+32, depth 3.0mm)
    slot = Part.makeBox(
        P["groove_depth"] + 0.2, 64.0, P["groove_h"],
        FreeCAD.Vector(x0 + t - P["groove_depth"], -32.0, P["groove_z0"])
    )
    blk = blk.cut(slot)
    # Bottom component clearance relief below PCB edge
    relief = Part.makeBox(
        4.5, 58.0, 6.0,
        FreeCAD.Vector(x0 + t - 4.4, -29.0, P["groove_z0"] - 6.0)
    )
    blk = blk.cut(relief)

    # Mounting flanges M4 thru-holes from base
    for by in (-36.0, 36.0):
        blk = blk.cut(_cyl_z(x0 + t / 2.0, by, z0 - 0.1, P["m4_thru_d"] / 2.0, 14.0))

    return blk


def build_end_block_right() -> Part.Shape:
    x0, t, w, h = P["right_x0"], P["right_t"], P["jaw_wid"], P["right_h"]
    z0 = P["base_h"] + 0.1
    blk = Part.makeBox(t, w, h, FreeCAD.Vector(x0, -w / 2.0, z0))
    blk = _fillet_vertical_edges(blk, 3.0)

    # Dual Ø8 guide rail bores (blind 18mm from -X side)
    for ry in (-P["rail_y"], P["rail_y"]):
        blk = blk.cut(_cyl_x(x0 - 0.5, ry, P["rail_z"], P["rail_hole_fixed_d"] / 2.0, t - 3.5))

    # Central thru-bore for M8 leadscrew + thrust washer counterbore on +X side
    blk = blk.cut(_cyl_x(x0 - 0.5, 0.0, P["rail_z"], P["screw_hole_d"] / 2.0, t + 1.0))
    blk = blk.cut(_cyl_x(x0 + t - 3.0, 0.0, P["rail_z"], 8.5, 3.5))

    # Top M3 lock holes for rails
    for ry in (-P["rail_y"], P["rail_y"]):
        blk = blk.cut(_cyl_z(x0 + t / 2.0, ry, z0 + h - 14.0, P["m3_insert_d"] / 2.0, 14.5))

    # Mounting holes
    for by in (-36.0, 36.0):
        blk = blk.cut(_cyl_z(x0 + t / 2.0, by, z0 - 0.1, P["m4_thru_d"] / 2.0, 14.0))

    return blk


def build_sliding_jaw() -> Part.Shape:
    x0, t, w, h = P["slide_x0"], P["slide_t"], P["jaw_wid"], P["slide_h"]
    z0 = P["base_h"] + 0.6  # 0.6mm clearance above base for smooth travel
    jaw = Part.makeBox(t, w, h, FreeCAD.Vector(x0, -w / 2.0, z0))
    jaw = _fillet_vertical_edges(jaw, 3.0)

    # Dual Ø8 smooth-travel bores
    for ry in (-P["rail_y"], P["rail_y"]):
        jaw = jaw.cut(_cyl_x(x0 - 0.5, ry, P["rail_z"], P["rail_hole_slide_d"] / 2.0, t + 1.0))

    # Central leadscrew thru-bore + captive M8 hex nut pocket
    jaw = jaw.cut(_cyl_x(x0 - 0.5, 0.0, P["rail_z"], P["screw_hole_d"] / 2.0, t + 1.0))
    jaw = jaw.cut(_hex_prism_x(x0 + (t - P["m8_nut_h"]) / 2.0, 0.0, P["rail_z"], P["m8_nut_af"], P["m8_nut_h"]))

    # Symmetrical PCB clamping stepped groove on -X face (X = x0 = +20.4)
    slot = Part.makeBox(
        P["groove_depth"] + 0.2, 64.0, P["groove_h"],
        FreeCAD.Vector(x0 - 0.2, -32.0, P["groove_z0"])
    )
    jaw = jaw.cut(slot)
    relief = Part.makeBox(
        4.5, 58.0, 6.0,
        FreeCAD.Vector(x0 - 0.1, -29.0, P["groove_z0"] - 6.0)
    )
    jaw = jaw.cut(relief)

    # Weight-reduction & cooling cutouts between rails and jaw top
    for cy in (-16.0, 16.0):
        jaw = jaw.cut(_cyl_x(x0 - 0.5, cy, 46.5, 4.5, t + 1.0))

    return jaw


def build_handwheel() -> Part.Shape:
    x0, d, t = P["wheel_x0"], P["wheel_d"], P["wheel_t"]
    wheel = _cyl_x(x0, 0.0, P["rail_z"], d / 2.0, t)

    # 12 ergonomic grip flutes around perimeter
    n = P["wheel_knurls"]
    for i in range(n):
        ang = 2.0 * math.pi * i / n
        fy = (d / 2.0 + 0.8) * math.cos(ang)
        fz = P["rail_z"] + (d / 2.0 + 0.8) * math.sin(ang)
        wheel = wheel.cut(_cyl_x(x0 - 0.5, fy, fz, 3.0, t + 1.0))

    # Central M8 bore + captive M8 hex nut pocket + radial M3 lock screw hole
    wheel = wheel.cut(_cyl_x(x0 - 0.5, 0.0, P["rail_z"], P["screw_hole_d"] / 2.0, t - 4.0))
    wheel = wheel.cut(_hex_prism_x(x0 + 5.0, 0.0, P["rail_z"], P["m8_nut_af"], P["m8_nut_h"]))
    wheel = wheel.cut(_cyl_z(x0 + 10.0, 0.0, P["rail_z"], P["m3_insert_d"] / 2.0, d / 2.0 + 1.0))
    return wheel


def build_probe_clamp_tower() -> Part.Shape:
    w, y0, d, h = P["tower_w"], P["tower_y0"], P["tower_d"], P["tower_h"]
    z0 = P["base_h"] + 0.1
    tower = Part.makeBox(w, d, h, FreeCAD.Vector(-w / 2.0, y0, z0))
    tower = _fillet_vertical_edges(tower, 2.5)

    # 2x M3 base mounting thru-holes
    for tx in (-6.0, 6.0):
        tower = tower.cut(_cyl_z(tx, y0 + d / 2.0, z0 - 0.1, 1.7, 16.0))

    # Top M4 pivot hole for Probe Holder Jaw (Z = 75.0)
    tower = tower.cut(_cyl_y(0.0, y0 - 0.5, 75.0, P["m4_thru_d"] / 2.0, d + 1.0))
    # Weight/cable-tie pass-through window
    win = Part.makeBox(10.0, d + 1.0, 22.0, FreeCAD.Vector(-5.0, y0 - 0.5, 34.0))
    tower = tower.cut(win)
    return tower


def build_probe_holder_jaw() -> Part.Shape:
    w, y0, length, z0, h = P["arm_w"], P["arm_y0"], P["arm_len"], P["arm_z0"], P["arm_h"]
    arm = Part.makeBox(w, length, h, FreeCAD.Vector(-w / 2.0, y0, z0))
    arm = _fillet_vertical_edges(arm, 2.5)

    # Pivot M4 heat-set insert hole at South end (mating with tower at Y = -37.5)
    arm = arm.cut(_cyl_y(0.0, y0 - 0.2, 75.0, P["m4_insert_d"] / 2.0, P["m4_insert_h"] + 0.2))

    # Vertical oscilloscope probe clamp bore at North tip (Y = -14.0)
    arm = arm.cut(_cyl_z(0.0, -14.0, z0 - 0.5, P["probe_d"] / 2.0, h + 1.0))
    # Split flexure slot (2.0mm) at front for elastic probe clamping
    slot = Part.makeBox(2.0, 12.0, h + 1.0, FreeCAD.Vector(-1.0, -14.0, z0 - 0.5))
    arm = arm.cut(slot)
    # Cross M3 pinch-bolt bore
    arm = arm.cut(_cyl_x(-w / 2.0 - 0.5, -7.5, 75.0, 1.7, w + 1.0))
    return arm


def build_reference_hardware() -> dict[str, Part.Shape]:
    # 2x Ø8x160mm steel guide rods
    rail_l = _cyl_x(-80.0, -P["rail_y"], P["rail_z"], P["rail_d"] / 2.0, P["rail_len"])
    rail_r = _cyl_x(-80.0, P["rail_y"], P["rail_z"], P["rail_d"] / 2.0, P["rail_len"])
    # 1x M8 leadscrew
    lead = _cyl_x(-78.0, 0.0, P["rail_z"], P["screw_d"] / 2.0, 178.0)
    # Reference 80x50x1.6mm test PCB clamped in the stepped jaws
    pcb = Part.makeBox(
        P["pcb_len"], P["pcb_wid"], P["pcb_thk"],
        FreeCAD.Vector(-59.8, -P["pcb_wid"] / 2.0, P["pcb_z0"])
    )
    return {
        "Ref_Rail_South": rail_l,
        "Ref_Rail_North": rail_r,
        "Ref_Leadscrew_M8": lead,
        "Ref_Test_PCB_80x50": pcb,
    }


def main() -> None:
    root = os.path.dirname(os.path.abspath(__file__))
    step_dir = os.path.join(root, "step")
    stl_dir = os.path.join(root, "stl")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)

    parts = {
        "01_Base_Frame": build_base_frame(),
        "02_End_Block_Left": build_end_block_left(),
        "03_End_Block_Right": build_end_block_right(),
        "04_Sliding_Jaw": build_sliding_jaw(),
        "05_Knurled_Handwheel": build_handwheel(),
        "06_Probe_Clamp_Tower": build_probe_clamp_tower(),
        "07_Probe_Holder_Jaw": build_probe_holder_jaw(),
    }
    refs = build_reference_hardware()

    # Export individual STEP & STL for all 7 custom mechanical parts
    part_metrics = {}
    for name, shp in parts.items():
        step_path = os.path.join(step_dir, f"{name}.step")
        stl_path = os.path.join(stl_dir, f"{name}.stl")
        shp.exportStep(step_path)
        Mesh.export([FreeCAD.ActiveDocument.addObject("Part::Feature", name) if False else None][0:0], stl_path) if False else None
        shp.exportStl(stl_path)
        bb = shp.BoundBox
        part_metrics[name] = {
            "volume_cm3": round(shp.Volume / 1000.0, 2),
            "bbox_mm": [round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZLength, 2)],
            "valid": bool(shp.isValid()),
        }

    # Export full assembly STEP (all 7 parts + reference hardware)
    all_shapes = {**parts, **refs}
    comp = Part.makeCompound(list(all_shapes.values()))
    comp.exportStep(os.path.join(step_dir, "ProbeVise-M3_Assembly.step"))

    # Pairwise boolean collision check across ALL 11 bodies (7 custom + 4 reference hardware)
    names = list(all_shapes.keys())
    collisions = []
    max_vol = 0.0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            s1, s2 = all_shapes[names[i]], all_shapes[names[j]]
            if not s1.BoundBox.intersect(s2.BoundBox):
                continue
            inter = s1.common(s2)
            vol = round(inter.Volume, 4)
            if vol > max_vol:
                max_vol = vol
            if vol > 0.001:
                collisions.append({"pair": [names[i], names[j]], "volume_mm3": vol})

    report = {
        "project": "ProbeVise-M3",
        "cad_engine": f"FreeCAD {'.'.join(FreeCAD.Version()[:3])}",
        "total_custom_parts": len(parts),
        "total_checked_bodies": len(all_shapes),
        "max_interference_mm3": max_vol,
        "collisions": collisions,
        "fit_pass": len(collisions) == 0,
        "total_material_volume_cm3": round(sum(m["volume_cm3"] for m in part_metrics.values()), 2),
        "estimated_petg_mass_g": round(sum(m["volume_cm3"] for m in part_metrics.values()) * 1.27 * 0.45, 1),
        "estimated_al6061_mass_g": round(sum(m["volume_cm3"] for m in part_metrics.values()) * 2.70, 1),
        "parts": part_metrics,
    }
    report_path = os.path.join(root, "fit_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("BUILD_PROBEVISE_OK", json.dumps({
        "fit_pass": report["fit_pass"],
        "max_interference_mm3": report["max_interference_mm3"],
        "parts": len(parts),
        "vol_cm3": report["total_material_volume_cm3"],
    }))


if __name__ in ("__main__", "build_probevise"):
    main()
