"""
Render crisp studio PNGs directly from the generated FreeCAD STL meshes
using a unified Z-sorted Poly3DCollection (zero missing faces, zero z-fighting):
  1. docs/img/probevise_cover_7x5.png  (1400x1000 exact 7:5 PCBWay cover)
  2. docs/img/probevise_exploded.png   (1400x900 labeled exploded assembly)
  3. docs/img/probevise_ortho.png      (1400x750 3-view orthographic blueprint)
"""

import os
import struct
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STL_DIR = os.path.join(ROOT, "mechanical", "stl")
IMG_DIR = os.path.join(ROOT, "docs", "img")
os.makedirs(IMG_DIR, exist_ok=True)


def load_stl(path: str) -> np.ndarray:
    with open(path, "rb") as f:
        f.read(80)
        n_tris = struct.unpack("<I", f.read(4))[0]
        expected_size = 84 + n_tris * 50
        f.seek(0, os.SEEK_END)
        if f.tell() == expected_size:
            f.seek(84)
            dt = np.dtype([("n", "<f4", (3,)), ("v", "<f4", (3, 3)), ("a", "<u2")])
            data = np.frombuffer(f.read(n_tris * 50), dtype=dt)
            return data["v"].astype(np.float64)
    tris, cur = [], []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if s.startswith("vertex"):
                _, x, y, z = s.split()
                cur.append([float(x), float(y), float(z)])
                if len(cur) == 3:
                    tris.append(cur)
                    cur = []
    return np.asarray(tris, dtype=np.float64)


def make_cylinder_tris(x0, y0, z0, r, length, segs=24):
    ang = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    tris = []
    for i in range(segs):
        a1, a2 = ang[i], ang[(i + 1) % segs]
        c1, s1 = r * np.cos(a1), r * np.sin(a1)
        c2, s2 = r * np.cos(a2), r * np.sin(a2)
        p00, p01 = [x0, y0 + c1, z0 + s1], [x0, y0 + c2, z0 + s2]
        p10, p11 = [x0 + length, y0 + c1, z0 + s1], [x0 + length, y0 + c2, z0 + s2]
        tris.append([p00, p01, p11])
        tris.append([p00, p11, p10])
        # End caps
        tris.append([[x0, y0, z0], p01, p00])
        tris.append([[x0 + length, y0, z0], p10, p11])
    return np.asarray(tris, dtype=np.float64)


def make_box_tris(x0, y0, z0, dx, dy, dz):
    x1, y1, z1 = x0 + dx, y0 + dy, z0 + dz
    v = np.array([
        [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
        [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
    ], dtype=np.float64)
    faces = [
        [0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6],
        [0, 4, 5], [0, 5, 1], [2, 6, 7], [2, 7, 3],
        [0, 3, 7], [0, 7, 4], [1, 5, 6], [1, 6, 2],
    ]
    return v[faces]


def shade_tris(tris: np.ndarray, base_rgb: tuple[float, float, float], light=(0.45, -0.55, 0.72)):
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    n = np.cross(v1 - v0, v2 - v0)
    norm = np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    n = n / norm
    lvec = np.asarray(light, dtype=np.float64)
    lvec = lvec / np.linalg.norm(lvec)
    diff = np.clip(np.abs(n @ lvec), 0.0, 1.0)
    intensity = 0.42 + 0.58 * diff
    return np.clip(intensity[:, None] * np.asarray(base_rgb)[None, :], 0.0, 1.0)


COLORS = {
    "01_Base_Frame":        (0.28, 0.33, 0.40),
    "02_End_Block_Left":    (0.45, 0.51, 0.59),
    "03_End_Block_Right":   (0.45, 0.51, 0.59),
    "04_Sliding_Jaw":       (0.95, 0.50, 0.14),
    "05_Knurled_Handwheel": (0.95, 0.50, 0.14),
    "06_Probe_Clamp_Tower": (0.36, 0.42, 0.50),
    "07_Probe_Holder_Jaw":  (0.16, 0.68, 0.60),
    "rail_s":               (0.84, 0.87, 0.91),
    "rail_n":               (0.84, 0.87, 0.91),
    "leadscrew":            (0.74, 0.78, 0.82),
    "pcb":                  (0.13, 0.56, 0.30),
}


def load_all():
    meshes = {}
    for k in [
        "01_Base_Frame", "02_End_Block_Left", "03_End_Block_Right",
        "04_Sliding_Jaw", "05_Knurled_Handwheel",
        "06_Probe_Clamp_Tower", "07_Probe_Holder_Jaw",
    ]:
        meshes[k] = load_stl(os.path.join(STL_DIR, f"{k}.stl"))
    meshes["rail_s"] = make_cylinder_tris(-80.0, -32.0, 34.0, 4.0, 160.0)
    meshes["rail_n"] = make_cylinder_tris(-80.0, 32.0, 34.0, 4.0, 160.0)
    meshes["leadscrew"] = make_cylinder_tris(-78.0, 0.0, 34.0, 4.0, 178.0)
    meshes["pcb"] = make_box_tris(-59.8, -25.0, 56.2, 80.0, 50.0, 1.6)
    return meshes


def add_unified_scene(ax, meshes, shifts=None, edge_alpha=0.05):
    shifts = shifts or {}
    all_t, all_c = [], []
    for k, tris in meshes.items():
        sh = np.asarray(shifts.get(k, (0.0, 0.0, 0.0)), dtype=np.float64)
        t = tris + sh
        all_t.append(t)
        all_c.append(shade_tris(t, COLORS[k]))
    T = np.concatenate(all_t, axis=0)
    C = np.concatenate(all_c, axis=0)
    poly = Poly3DCollection(T, facecolors=C, edgecolors=(0.04, 0.06, 0.09, edge_alpha), linewidths=0.12)
    poly.set_sort_zpos(0)
    ax.add_collection3d(poly)


def set_equal_axes(ax, xlim, ylim, zlim):
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_zlim(*zlim)
    ax.set_box_aspect([xlim[1] - xlim[0], ylim[1] - ylim[0], zlim[1] - zlim[0]])
    ax.axis("off")


def render_cover(meshes):
    fig = plt.figure(figsize=(14, 10), dpi=100, facecolor="#0e141d")
    ax = fig.add_axes([-0.03, 0.07, 1.06, 0.80], projection="3d", facecolor="#0e141d")
    add_unified_scene(ax, meshes, edge_alpha=0.04)
    ax.view_init(elev=27, azim=-50)
    set_equal_axes(ax, (-96, 114), (-64, 62), (-4, 88))

    fig.text(0.04, 0.925, "ProbeVise-M3", color="#f8fafc", fontsize=34, fontweight="bold")
    fig.text(0.04, 0.882, "Parametric Dual-Rail PCB Soldering Vise & Oscilloscope Probe Holder", color="#94a3b8", fontsize=15)
    badges = [
        ("180 x 110 mm Base", "#1b2636", "#e2e8f0"),
        ("Dual Ø8 Rails + M8 Leadscrew", "#1b2636", "#e2e8f0"),
        ("0.0 mm³ Collision (FreeCAD 1.1)", "#123528", "#4ade80"),
        ("3D Print & 3-Axis CNC Ready", "#3b2312", "#fb923c"),
    ]
    bx = 0.04
    for txt, bg, fg in badges:
        fig.text(bx, 0.036, f"  {txt}  ", color=fg, fontsize=11.5, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.45", facecolor=bg, edgecolor=fg, linewidth=0.9))
        bx += 0.235
    out = os.path.join(IMG_DIR, "probevise_cover_7x5.png")
    fig.savefig(out, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    print("Saved", out)


def render_exploded(meshes):
    fig = plt.figure(figsize=(14, 9), dpi=100, facecolor="#0f151f")
    ax = fig.add_axes([0.0, 0.04, 0.72, 0.84], projection="3d", facecolor="#0f151f")
    shifts = {
        "01_Base_Frame":        (0.0, 0.0, -28.0),
        "02_End_Block_Left":    (-26.0, 0.0, 0.0),
        "03_End_Block_Right":   (24.0, 0.0, 0.0),
        "04_Sliding_Jaw":       (0.0, 0.0, 16.0),
        "05_Knurled_Handwheel": (52.0, 0.0, 0.0),
        "06_Probe_Clamp_Tower": (0.0, -28.0, 12.0),
        "07_Probe_Holder_Jaw":  (0.0, -22.0, 38.0),
        "rail_s":               (0.0, 0.0, 0.0),
        "rail_n":               (0.0, 0.0, 0.0),
        "leadscrew":            (12.0, 0.0, 0.0),
        "pcb":                  (-10.0, 0.0, 44.0),
    }
    add_unified_scene(ax, meshes, shifts=shifts, edge_alpha=0.05)
    ax.view_init(elev=24, azim=-48)
    set_equal_axes(ax, (-120, 168), (-95, 72), (-36, 130))

    fig.text(0.035, 0.93, "ProbeVise-M3 — Exploded Mechanical Assembly", color="#f8fafc", fontsize=22, fontweight="bold")
    fig.text(0.035, 0.892, "7 Custom Parametric Parts (STEP/STL) + Off-the-Shelf Hardware  |  0.0 mm³ Boolean Interference", color="#94a3b8", fontsize=12)

    # Clean right-hand legend panel (no overlapping text on 3D geometry!)
    legend_items = [
        ("01  Base Frame", "180x110x14 mm | 4x Ø10x3 magnet + M4 inserts", "#94a3b8"),
        ("02  End Block Left", "Fixed stepped PCB jaw + Ø8 rail & M8 bore", "#cbd5e1"),
        ("03  End Block Right", "Drive support + M8 thrust washer pocket", "#cbd5e1"),
        ("04  Sliding Jaw", "Parallel carriage + captive M8 hex nut", "#fb923c"),
        ("05  Knurled Handwheel", "Ø38x22 mm 12-flute grip + M3 lock screw", "#fb923c"),
        ("06  Probe Clamp Tower", "South rail mount (2x M3) + M4 pivot", "#94a3b8"),
        ("07  Probe Holder Jaw", "Ø10.5 mm split flexure oscilloscope clamp", "#2dd4bf"),
        ("HW  Dual Ø8x160 Rails", "Hardened steel linear rods (anti-racking)", "#e2e8f0"),
        ("HW  M8x178 Leadscrew", "Central drive screw (15–115 mm travel)", "#cbd5e1"),
        ("REF Test PCB 80x50", "1.6 mm clamped in stepped V-groove", "#4ade80"),
    ]
    fig.text(0.73, 0.83, "BILL OF PARTS", color="#f8fafc", fontsize=13, fontweight="bold")
    y = 0.775
    for title, desc, col in legend_items:
        fig.text(0.73, y, f"■  {title}", color=col, fontsize=11, fontweight="bold")
        fig.text(0.748, y - 0.025, desc, color="#94a3b8", fontsize=9.2)
        y -= 0.072

    out = os.path.join(IMG_DIR, "probevise_exploded.png")
    fig.savefig(out, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    print("Saved", out)


def render_ortho(meshes):
    fig = plt.figure(figsize=(14, 7.2), dpi=100, facecolor="#f8fafc")
    views = [
        ("Front Elevation\n196.5 x 82.1 mm", 0, -90),
        ("Top Plan View\n180 x 110 mm | 15–115 mm Clamp", 90, -90),
        ("Right Profile\nDual Ø8 Rails @ Y=±32, Z=34", 0, 0),
    ]
    for i, (title, elev, azim) in enumerate(views):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d", facecolor="#f8fafc")
        ax.set_proj_type("ortho")
        add_unified_scene(ax, meshes, edge_alpha=0.10)
        ax.view_init(elev=elev, azim=azim)
        set_equal_axes(ax, (-98, 114), (-64, 64), (-4, 90))
        ax.set_title(title, fontsize=11.5, fontweight="bold", color="#0f172a", pad=8)

    fig.suptitle("ProbeVise-M3 — Orthographic Engineering Reference Views (FreeCAD 1.1)",
                 fontsize=16, fontweight="bold", color="#0f172a", y=0.96)
    plt.subplots_adjust(left=0.02, right=0.98, top=0.84, bottom=0.04, wspace=0.08)
    out = os.path.join(IMG_DIR, "probevise_ortho.png")
    fig.savefig(out, dpi=100, facecolor=fig.get_facecolor())
    plt.close(fig)
    print("Saved", out)


if __name__ == "__main__":
    m = load_all()
    render_cover(m)
    render_exploded(m)
    render_ortho(m)
    print("ALL_RENDERS_V2_OK")
