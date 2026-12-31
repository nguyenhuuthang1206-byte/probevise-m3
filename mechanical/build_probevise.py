"""ProbeVise-M3 rev 1.1: PCB vise with probe holder. Run with freecadcmd (FreeCAD 1.1).

Writes STEP and STL for the seven printed parts, the assembly STEP and fit_report.json.
The report covers interference with the fasteners in place, the jaw at both ends of its
travel, screwdriver access and the path each captive nut takes into its pocket.
"""

import json
import math
import os
import shutil

import FreeCAD
import Part

# ---------------------------------------------------------------------------
# Parametric Dimensions (mm) - Single Source of Truth
# ---------------------------------------------------------------------------
P = {
    # Base Frame
    "base_len": 180.0,
    "base_wid": 132.0,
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
    "slide_x0": 14.2,   # position for an 80 mm board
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
    "wheel_x0": 84.8,
    "wheel_d": 38.0,
    "wheel_t": 22.0,
    "wheel_knurls": 12,

    # Probe Clamp Tower & Holder Jaw
    "tower_w": 22.0,
    "tower_y0": -64.0,
    "tower_d": 16.0,    # Y = -64 .. -48, 2 mm outside the jaw travel
    "tower_h": 72.0,    # Z = 14.1 .. 86.1
    "arm_w": 18.0,
    "arm_y0": -47.5,
    "arm_len": 42.5,    # Y = -47.5 .. -5.0
    "arm_z0": 72.0,    # 1.9 mm above the jaws
    "arm_h": 14.0,
    "probe_d": 10.5,
    "pivot_z": 79.0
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


BLOCK_SCREWS = [(x, y) for x in (-72.0, 73.0) for y in (-36.0, 36.0)]
TOWER_SCREWS = [(-6.0, -56.0), (6.0, -56.0)]


def _block_common(blk: Part.Shape, xc: float) -> Part.Shape:
    """M4 inserts in the underside and M3 rail locks from both sides."""
    z0 = P["base_h"] + 0.1
    for s in (-1.0, 1.0):
        blk = blk.cut(_cyl_z(xc, 36.0 * s, z0 - 0.1, P["m4_insert_d"] / 2.0, P["m4_insert_h"] + 1.1))
        blk = blk.cut(Part.makeCylinder(P["m3_insert_d"] / 2.0, 6.1, FreeCAD.Vector(xc, 46.1 * s, P["rail_z"]), FreeCAD.Vector(0, -s, 0)))
        blk = blk.cut(Part.makeCylinder(1.65, 12.0, FreeCAD.Vector(xc, 46.1 * s, P["rail_z"]), FreeCAD.Vector(0, -s, 0)))
    return blk


def build_base_frame() -> Part.Shape:
    L, W, H = P["base_len"], P["base_wid"], P["base_h"]
    base = Part.makeBox(L, W, H, FreeCAD.Vector(-L / 2.0, -W / 2.0, 0.0))
    base = _fillet_vertical_edges(base, 4.0)
    base = base.cut(Part.makeBox(112.0, 62.0, 5.0, FreeCAD.Vector(-56.0, -31.0, H - 5.0)))
    for sx in (-50.0, 50.0):            # magnets
        for sy in (-54.0, 54.0):
            base = base.cut(_cyl_z(sx, sy, -0.1, P["magnet_d"] / 2.0, P["magnet_h"] + 0.1))
    for sx in (-78.0, 78.0):            # bench screws, outside the end blocks
        for sy in (-56.0, 56.0):
            base = base.cut(_cyl_z(sx, sy, -0.1, P["m4_thru_d"] / 2.0, H + 0.2))
            base = base.cut(_cyl_z(sx, sy, H - P["m4_cbore_h"], P["m4_cbore_d"] / 2.0, P["m4_cbore_h"] + 0.2))
    for x, y in BLOCK_SCREWS:           # M4 x 16 from below into the end blocks
        base = base.cut(_cyl_z(x, y, -0.1, P["m4_thru_d"] / 2.0, H + 0.2))
        base = base.cut(_cyl_z(x, y, -0.1, 4.2, 4.5))
    for x, y in TOWER_SCREWS:           # M3 x 16 from below into the tower
        base = base.cut(_cyl_z(x, y, -0.1, 1.7, H + 0.2))
        base = base.cut(_cyl_z(x, y, -0.1, 3.25, 3.5))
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

    # PCB clamping stepped jaw groove on +X face (X = x0 + t = -60.0)
    # Main PCB slot (Z = 55.9..58.3, Y = -32..+32, depth 3.0mm)
    slot = Part.makeBox(
        P["groove_depth"] + 0.2, w + 2.0, P["groove_h"],
        FreeCAD.Vector(x0 + t - P["groove_depth"], -w / 2.0 - 1.0, P["groove_z0"])
    )
    blk = blk.cut(slot)
    # Bottom component clearance relief below PCB edge
    relief = Part.makeBox(
        4.5, w + 2.0, 6.0,
        FreeCAD.Vector(x0 + t - 4.4, -w / 2.0 - 1.0, P["groove_z0"] - 6.0)
    )
    blk = blk.cut(relief)

    return _block_common(blk, x0 + t / 2.0)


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
    blk = blk.cut(_cyl_x(x0 + t - 1.0, 0.0, P["rail_z"], 8.6, 1.5))
    # Inner recess for the clamping collar: washer and two thin M8 nuts
    blk = blk.cut(_cyl_x(x0 - 0.5, 0.0, P["rail_z"], 9.0, 10.5))

    return _block_common(blk, x0 + t / 2.0)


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
    nx = x0 + (t - P["m8_nut_h"]) / 2.0
    jaw = jaw.cut(_hex_prism_x(nx, 0.0, P["rail_z"], P["m8_nut_af"], P["m8_nut_h"]))
    # Slot from below so the nut can be pushed up onto the leadscrew axis
    jaw = jaw.cut(Part.makeBox(P["m8_nut_h"], P["m8_nut_af"], P["rail_z"] - z0 + 1.0, FreeCAD.Vector(nx, -P["m8_nut_af"] / 2.0, z0 - 1.0)))

    # Symmetrical PCB clamping stepped groove on -X face (X = x0 = +20.4)
    slot = Part.makeBox(
        P["groove_depth"] + 0.2, w + 2.0, P["groove_h"],
        FreeCAD.Vector(x0 - 0.2, -w / 2.0 - 1.0, P["groove_z0"])
    )
    jaw = jaw.cut(slot)
    relief = Part.makeBox(
        4.5, w + 2.0, 6.0,
        FreeCAD.Vector(x0 - 0.1, -w / 2.0 - 1.0, P["groove_z0"] - 6.0)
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

    wheel = wheel.cut(_cyl_x(x0 - 0.5, 0.0, P["rail_z"], P["screw_hole_d"] / 2.0, t + 1.0))
    # Nut pocket open to the outside; a thin nut on the rod end locks it
    wheel = wheel.cut(_hex_prism_x(x0 + t - P["m8_nut_h"], 0.0, P["rail_z"], P["m8_nut_af"], P["m8_nut_h"] + 0.5))
    return wheel


def build_probe_clamp_tower() -> Part.Shape:
    w, y0, d, h = P["tower_w"], P["tower_y0"], P["tower_d"], P["tower_h"]
    z0 = P["base_h"] + 0.1
    tower = Part.makeBox(w, d, h, FreeCAD.Vector(-w / 2.0, y0, z0))
    tower = _fillet_vertical_edges(tower, 2.5)

    for x, y in TOWER_SCREWS:
        tower = tower.cut(_cyl_z(x, y, z0 - 0.1, P["m3_insert_d"] / 2.0, 8.1))

    # Top M4 pivot hole for Probe Holder Jaw 
    tower = tower.cut(_cyl_y(0.0, y0 - 0.5, P["pivot_z"], P["m4_thru_d"] / 2.0, d + 1.0))
    # Weight/cable-tie pass-through window
    win = Part.makeBox(10.0, d + 1.0, 22.0, FreeCAD.Vector(-5.0, y0 - 0.5, 34.0))
    tower = tower.cut(win)
    return tower


def build_probe_holder_jaw() -> Part.Shape:
    w, y0, length, z0, h = P["arm_w"], P["arm_y0"], P["arm_len"], P["arm_z0"], P["arm_h"]
    arm = Part.makeBox(w, length, h, FreeCAD.Vector(-w / 2.0, y0, z0))
    arm = _fillet_vertical_edges(arm, 2.5)

    # Pivot M4 heat-set insert hole at South end 
    arm = arm.cut(_cyl_y(0.0, y0 - 0.2, P["pivot_z"], P["m4_insert_d"] / 2.0, 11.2))

    # Vertical oscilloscope probe clamp bore at North tip (Y = -14.0)
    arm = arm.cut(_cyl_z(0.0, -14.0, z0 - 0.5, P["probe_d"] / 2.0, h + 1.0))
    # Split flexure slot (2.0mm) at front for elastic probe clamping
    slot = Part.makeBox(2.0, 12.0, h + 1.0, FreeCAD.Vector(-1.0, -14.0, z0 - 0.5))
    arm = arm.cut(slot)
    # Cross M3 pinch-bolt bore
    arm = arm.cut(_cyl_x(-w / 2.0 - 0.5, -7.5, P["pivot_z"], 1.7, w + 1.0))
    return arm


def nut_x(x0: float, h: float, af: float = 13.0) -> Part.Shape:
    return _hex_prism_x(x0, 0.0, P["rail_z"], af, h).cut(_cyl_x(x0 - 1.0, 0.0, P["rail_z"], 4.0, h + 2.0))


def washer_x(x0: float) -> Part.Shape:
    return _cyl_x(x0, 0.0, P["rail_z"], 8.0, 1.6).cut(_cyl_x(x0 - 1.0, 0.0, P["rail_z"], 4.2, 4.0))


def build_reference_hardware() -> dict[str, Part.Shape]:
    rz, wx = P["rail_z"], P["wheel_x0"] + P["wheel_t"]
    h = {
        "Rail_South": _cyl_x(-80.0, -P["rail_y"], rz, 4.0, P["rail_len"]),
        "Rail_North": _cyl_x(-80.0, P["rail_y"], rz, 4.0, P["rail_len"]),
        "Leadscrew_M8x190": _cyl_x(-78.0, 0.0, rz, 4.0, 190.0),
        "Collar_Washer": washer_x(70.4), "Collar_Nut_1": nut_x(66.3, 4.0), "Collar_Nut_2": nut_x(62.2, 4.0),
        "Outer_Washer": washer_x(83.0), "Wheel_Nut": nut_x(wx - 6.8, 6.5), "Wheel_Lock_Nut": nut_x(wx + 0.2, 4.0),
        "Pivot_M4x25": _cyl_y(0.0, P["tower_y0"], P["pivot_z"], 2.0, 25.0).fuse(_cyl_y(0.0, P["tower_y0"] - 4.0, P["pivot_z"], 3.5, 4.0)),
    }
    for i, (x, y) in enumerate(BLOCK_SCREWS):
        h[f"Block_M4x16_{i + 1}"] = _cyl_z(x, y, 4.4, 2.0, 16.0).fuse(_cyl_z(x, y, 0.4, 3.5, 4.0))
        s = 1.0 if y > 0 else -1.0
        h[f"Rail_Lock_M3x10_{i + 1}"] = Part.makeCylinder(1.5, 9.8, FreeCAD.Vector(x, 46.0 * s, rz), FreeCAD.Vector(0, -s, 0))
    for i, (x, y) in enumerate(TOWER_SCREWS):
        h[f"Tower_M3x16_{i + 1}"] = _cyl_z(x, y, 3.4, 1.5, 16.0).fuse(_cyl_z(x, y, 0.4, 2.75, 3.0))
    return h


def moving_parts(dx: float) -> dict[str, Part.Shape]:
    """Sliding jaw and its nut, moved by dx from the drawn position."""
    jaw = build_sliding_jaw()
    nut = nut_x(P["slide_x0"] + (P["slide_t"] - 6.5) / 2.0, 6.5)
    for s in (jaw, nut):
        s.translate(FreeCAD.Vector(dx, 0.0, 0.0))
    return {"Jaw": jaw, "Jaw_Nut": nut}


def clashes(a: dict, b: dict) -> list:
    out = []
    for n1, s1 in a.items():
        for n2, s2 in b.items():
            if n1 != n2 and s1.BoundBox.intersect(s2.BoundBox):
                v = s1.common(s2).Volume
                if v > 0.001:
                    out.append({"pair": [n1, n2], "volume_mm3": round(v, 3)})
    return out


def functional_checks(parts: dict, hw: dict) -> dict:
    """Checks that a static interference test cannot make."""
    fixed = {k: v for k, v in parts.items() if k != "04_Sliding_Jaw"}
    world = {**fixed, **hw}
    left_face, right_face = P["left_x0"] + P["left_t"], P["right_x0"]
    x_min, x_max = left_face + 0.3, right_face - P["slide_t"] - 0.3
    res = {}
    n = 9
    travel = []
    for i in range(n):
        x = x_min + (x_max - x_min) * i / (n - 1)
        travel += clashes(moving_parts(x - P["slide_x0"]), world)
    res["jaw_travel_clashes"] = travel
    span = lambda x: round(x - left_face + 2.0 * P["groove_depth"] - 0.4, 1)
    res["board_width_mm"] = [span(x_min), span(x_max)]
    pcb = {"PCB": Part.makeBox(P["pcb_len"], P["pcb_wid"], P["pcb_thk"], FreeCAD.Vector(left_face - P["groove_depth"] + 0.1, -P["pcb_wid"] / 2.0, P["pcb_z0"]))}
    res["board_clashes"] = clashes(pcb, {**parts, **hw})
    b = pcb["PCB"].BoundBox
    res["board_edge_in_groove_mm"] = [round(left_face - b.XMin, 2), round(b.XMax - P["slide_x0"], 2)]
    # Driver access: a straight tool path to every screw head, against the printed parts
    tools = {f"Driver_{i}": _cyl_z(x, y, -60.0, 3.4, 60.4) for i, (x, y) in enumerate(BLOCK_SCREWS)}
    tools.update({f"Driver_T{i}": _cyl_z(x, y, -60.0, 2.7, 60.4) for i, (x, y) in enumerate(TOWER_SCREWS)})
    tools["Driver_Pivot"] = _cyl_y(0.0, P["tower_y0"] - 64.0, P["pivot_z"], 3.4, 60.0)
    for i, (x, y) in enumerate(BLOCK_SCREWS):
        s = 1.0 if y > 0 else -1.0
        tools[f"Driver_Lock_{i}"] = Part.makeCylinder(1.5, 60.0, FreeCAD.Vector(x, 46.0 * s, P["rail_z"]), FreeCAD.Vector(0, s, 0))
    for sx in (-78.0, 78.0):
        for sy in (-56.0, 56.0):
            tools[f"Driver_Bench_{sx:.0f}_{sy:.0f}"] = _cyl_z(sx, sy, P["base_h"] - P["m4_cbore_h"] + 0.1, 3.5, 90.0)
    res["driver_access_clashes"] = clashes(tools, fixed)
    # Path of each captive nut, swept from outside into its pocket
    jaw_nut = nut_x(P["slide_x0"] + (P["slide_t"] - 6.5) / 2.0, 6.5)
    path = {}
    for k in range(12):
        s = jaw_nut.copy(); s.translate(FreeCAD.Vector(0, 0, -3.0 * k)); path[f"Jaw_Nut_step{k}"] = s
    wheel_path = {}
    for k in range(5):
        s = hw["Wheel_Nut"].copy(); s.translate(FreeCAD.Vector(2.0 * k, 0, 0)); wheel_path[f"Wheel_Nut_step{k}"] = s
    res["nut_path_clashes"] = clashes(path, {"04_Sliding_Jaw": parts["04_Sliding_Jaw"]}) + clashes(wheel_path, {"05_Knurled_Handwheel": parts["05_Knurled_Handwheel"]})
    # Load path: gaps along the leadscrew and at the rail locks
    lock_tip = 46.0 - 9.8
    res["rail_lock_gap_mm"] = round(lock_tip - (P["rail_y"] + P["rail_d"] / 2.0), 2)
    res["clamping_collar_gap_mm"] = round((P["right_x0"] + 10.0) - 72.0, 2)
    res["pass"] = not any(res[k] for k in res if k.endswith("clashes")) and 0 <= res["rail_lock_gap_mm"] < 0.5 and res["clamping_collar_gap_mm"] == 0 and min(res["board_edge_in_groove_mm"]) > 2.0
    return res


WEB_NAMES = {
    "01_Base_Frame": "01_base_frame", "02_End_Block_Left": "02_end_left", "03_End_Block_Right": "03_end_right",
    "04_Sliding_Jaw": "04_sliding_jaw", "05_Knurled_Handwheel": "05_handwheel",
    "06_Probe_Clamp_Tower": "06_probe_tower", "07_Probe_Holder_Jaw": "07_probe_jaw",
}


def main() -> None:
    root = os.path.dirname(os.path.abspath(__file__))
    step_dir = os.path.join(root, "step")
    stl_dir = os.path.join(root, "stl")
    os.makedirs(step_dir, exist_ok=True)
    os.makedirs(stl_dir, exist_ok=True)
    web_dir = os.path.join(os.path.dirname(root), "docs", "models")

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
    refs["Jaw_Nut"] = nut_x(P["slide_x0"] + (P["slide_t"] - 6.5) / 2.0, 6.5)

    # Export individual STEP & STL for all 7 custom mechanical parts
    part_metrics = {}
    for name, shp in parts.items():
        step_path = os.path.join(step_dir, f"{name}.step")
        stl_path = os.path.join(stl_dir, f"{name}.stl")
        shp.exportStep(step_path)
        shp.exportStl(stl_path)
        shutil.copyfile(stl_path, os.path.join(web_dir, WEB_NAMES[name] + ".stl"))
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

    names = list(all_shapes)
    collisions = []
    for i, n in enumerate(names):
        collisions += clashes({n: all_shapes[n]}, {m: all_shapes[m] for m in names[i + 1:]})
    max_vol = max([c["volume_mm3"] for c in collisions], default=0.0)
    checks = functional_checks(parts, build_reference_hardware())

    report = {
        "project": "ProbeVise-M3",
        "rev": "1.1",
        "cad_engine": f"FreeCAD {'.'.join(FreeCAD.Version()[:3])}",
        "total_custom_parts": len(parts),
        "total_checked_bodies": len(all_shapes),
        "max_interference_mm3": max_vol,
        "collisions": collisions,
        "fit_pass": len(collisions) == 0 and checks["pass"],
        "functional_checks": checks,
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
        "checks": checks,
        "collisions": collisions,
        "parts": len(parts),
        "vol_cm3": report["total_material_volume_cm3"],
    }))


if __name__ in ("__main__", "build_probevise"):
    main()
