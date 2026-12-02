# SlingArc の立体の絵を Blender で描き出す。共通の部品は同じフォルダの blendkit.py。
# 使い方: blender --background --factory-startup --python tools/art/render.py -- <出力フォルダ> [game|promo|all]
# 出る物(PNG・背景は透明)。このあと python tools/art/pack.py <出力フォルダ> が assets/art/ に置く。
#   planet-0..4.png  惑星の体(ui/field.gd の PALETTES と同じ 5 色。256 px 四方いっぱいに球)。大気の光はシェーダーのまま
#   goal.png         ゴールの輪(管の輪。輪の真ん中の線が GOAL_R に来る。当たりの輪はシェーダーが上に描く)
#   probe.png        探査機(本体の半径 = PROBE_R。両側に小さな太陽電池の板)
#   pad.png          発射台の台座(上から斜めに見た丸い台)
#   deep.png         奥の小さな岩とちり(720×1280。上下の端がつながる)
#   promo-*.png      README とアイコンの題材(blendkit の hero_scene の構図)
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import blendkit as K  # noqa: E402

OUT = K.ARGS[0] if K.ARGS else "."
WHAT = K.ARGS[1] if len(K.ARGS) > 1 else "all"
os.makedirs(OUT, exist_ok=True)


def hexc(r, g, b):
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


# ui/field.gd の PALETTES(体の色・影の色・大気の色)
PALETTES = [
    (hexc(0.95, 0.62, 0.38), hexc(0.42, 0.13, 0.20), hexc(1.0, 0.62, 0.40)),
    (hexc(0.45, 0.70, 1.00), hexc(0.10, 0.16, 0.45), hexc(0.45, 0.75, 1.0)),
    (hexc(0.80, 0.55, 0.95), hexc(0.24, 0.10, 0.40), hexc(0.85, 0.55, 1.0)),
    (hexc(0.55, 0.90, 0.70), hexc(0.08, 0.30, 0.30), hexc(0.50, 1.0, 0.80)),
    (hexc(0.98, 0.85, 0.50), hexc(0.45, 0.25, 0.10), hexc(1.0, 0.85, 0.45)),
]
C_GOAL = hexc(0.45, 1.0, 0.78)
C_ACCENT = hexc(0.42, 0.86, 1.0)
C_GOLD = hexc(1.0, 0.84, 0.45)


def space_light(sc, key=1.0):
    K.world(sc, "#2a3560", "#05060f", 0.5 * key)
    K.studio(1.2, key)


# 縞の惑星: 緯度の縞(波の模様をゆがめる)で体の色と影の色を混ぜ、縁に大気の色を薄く足す
def planet_mat(name, base, shade, glow, seed, craters=False):
    m = K.material(name, base, rough=0.55, coat=0.25)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    wave.inputs["Scale"].default_value = 1.6 + seed * 0.3
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 3.0
    wave.inputs["Detail Scale"].default_value = 1.2
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (seed * 1.7, seed * 0.9, seed * 0.3)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = K.lin(shade)
    ramp.color_ramp.elements[1].color = K.lin(base)
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[1].position = 0.75
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    b.inputs["Emission Color"].default_value = K.lin(glow)
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 2.5
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    nt.links.new(pw.outputs[0], b.inputs["Emission Strength"])
    if craters:
        K.bump(m, scale=7.0, strength=0.12)
    return m


def render_planets():
    for i, (base, shade, glow) in enumerate(PALETTES):
        sc = K.reset(128)
        space_light(sc)
        m = planet_mat(f"p{i}", base, shade, glow, i, craters=i in (0, 4))
        o = K.ball("planet", 1.0, (0, 0, 0), (1, 1, 1), m, seg=96)
        o.rotation_euler = (math.radians(18 + i * 7), math.radians(-14 + i * 9), 0)
        K.ortho_cam(sc, 2.0, (256, 256), (0, 0))
        K.render(sc, f"{OUT}/planet-{i}.png")


# ゴールの輪: 1 単位 = 10 px。GOAL_R = 34 px → 輪の真ん中の線 3.4。絵は half = GOAL_R × 2.2 の四角(画面 150 px)の 2 倍
def goal(s=1.0, at=(0.0, 0.0, 0.0), rot=(90, 0, 0)):
    ring = K.material("ring", C_GOAL, rough=0.3, coat=0.6, emit=0.35)
    dark = K.material("frame", "#1d4a44", rough=0.4, metallic=0.5)
    K.torus("ring", 3.4 * s, 0.42 * s, at, rot, ring)
    for k in range(6):  # 輪の外の小さな灯り
        a = k / 6 * math.tau + 0.26
        p = (at[0] + math.cos(a) * 3.95 * s, at[1] - 0.05 * s, at[2] + math.sin(a) * 3.95 * s)
        K.rbox(f"tab{k}", 0.5 * s, 0.5 * s, 0.4 * s, 0.12 * s, p, dark, seg=3).rotation_euler = (0, -a, 0)


def render_goal():
    sc = K.reset(128)
    space_light(sc, 0.8)
    goal()
    K.ortho_cam(sc, 2 * 34 * 2.2 / 10.0, (300, 300), (0, 0))
    K.render(sc, f"{OUT}/goal.png")


# 探査機: 本体の半径 0.8(PROBE_R = 8 px)。絵は画面 40 px 四方の 2 倍
def probe(s=1.0, at=(0.0, 0.0, 0.0)):
    body = K.material("probe", "#cfeeff", rough=0.3, coat=0.7)
    gold = K.material("foil", C_GOLD, rough=0.35, metallic=0.6)
    panel = K.material("panel", "#2b4f8a", rough=0.25, coat=0.8)
    x, y, z = at
    K.ball("body", 0.8 * s, at, (1, 1, 1), body, seg=40)
    K.rbox("band", 1.7 * s, 0.4 * s, 1.7 * s, 0.18 * s, (x, y, z), gold, seg=4)
    for side in (-1, 1):
        K.cyl(f"arm{side}", 0.08 * s, 0.6 * s, (x + side * 1.05 * s, y, z), (0, 90, 0), body, verts=12)
        K.rbox(f"panel{side}", 0.55 * s, 0.9 * s, 0.08 * s, 0.04 * s, (x + side * 1.6 * s, y, z), panel, seg=2)
    K.cone("dish", 0.35 * s, 0.25 * s, (x, y - 0.2 * s, z + 0.95 * s), (0, 0, 0), gold, verts=24)


def render_probe():
    sc = K.reset(128)
    space_light(sc)
    probe()
    K.ortho_cam(sc, 4.0, (80, 80), (0, 0))
    K.render(sc, f"{OUT}/probe.png")


# 発射台の台座: 上から 55 度で見下ろす丸い台(半径 32 px)。絵は画面 128×64 の 2 倍で、台の真ん中が絵の真ん中
def pad(s=1.0, at=(0.0, 0.0, 0.0)):
    deck = K.material("deck", "#2c3d66", rough=0.5, coat=0.3)
    rim = K.material("rim", C_ACCENT, rough=0.3, coat=0.5, emit=0.6)
    well = K.material("well", "#1a2440", rough=0.6)
    x, y, z = at
    K.cyl("deck", 3.2 * s, 0.6 * s, (x, y, z - 0.3 * s), (0, 0, 0), deck, verts=64, bevel=0.12 * s)
    K.torus("rim", 2.9 * s, 0.12 * s, (x, y, z + 0.02 * s), (0, 0, 0), rim)
    K.cyl("well", 1.2 * s, 0.2 * s, (x, y, z + 0.02 * s), (0, 0, 0), well, verts=48, bevel=0.05 * s)


def render_pad():
    sc = K.reset(128)
    space_light(sc)
    pad()
    K.ortho_cam(sc, 12.8, (256, 128), (0, -0.2), tilt=55)
    K.render(sc, f"{OUT}/pad.png")


# 奥の小さな岩とちり(720×1280 = 7.2×12.8 単位)。縦に 12.8 ずらした写しも置くので、上下の端がつながる
H_DEEP = 12.8


def deep():
    sc = K.reset(64)
    K.world(sc, "#1c2448", "#05060f", 0.3)
    K.sun_light(2.0, (50, 0, -40), "#d6e4ff")
    rnd = random.Random(23)
    rock = K.material("rock", "#4a4f66", rough=0.9)
    K.bump(rock, scale=3.0, strength=0.6, kind="voronoi")
    items = [(rnd.uniform(0, 7.2), rnd.uniform(0, H_DEEP), rnd.uniform(0.05, 0.16)) for _ in range(46)]
    items += [(rnd.uniform(0, 7.2), rnd.uniform(0, H_DEEP), rnd.uniform(0.18, 0.3)) for _ in range(6)]
    for n, (x, z, r) in enumerate(items):
        for shift in (-H_DEEP, 0.0, H_DEEP):
            pz = -z + shift
            if pz < -H_DEEP - 0.5 or pz > 0.5:
                continue
            o = K.ball(f"r{n}_{shift}", r, (x, 0, pz), (rnd.uniform(0.8, 1.4), 1.0, rnd.uniform(0.6, 1.0)), rock, seg=14)
            o.rotation_euler = (rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3))
    K.ortho_cam(sc, 7.2, (720, 1280), (3.6, -H_DEEP / 2))
    K.render(sc, f"{OUT}/deep.png")


# ---- README とアイコンの題材(hero_scene: 原点のまわり、床 z = 0 の上に高さ 2・幅 3 ほど) ----
def trail(pts, name="trail"):
    m = K.material(name, C_ACCENT, emit=1.0)
    K.tube(name, pts, [0.015 + 0.03 * k / (len(pts) - 1) for k in range(len(pts))], m, res=3)


def promo():
    for kind in ("hero", "icon"):
        sc = K.hero_scene(kind, accent=C_ACCENT)
        if kind == "hero":
            K.ball("pA", 0.75, (-0.2, 0.4, 1.05), (1, 1, 1), planet_mat("pA", *PALETTES[0], 0, craters=True), seg=96)
            K.ball("pB", 0.42, (1.45, 0.9, 1.85), (1, 1, 1), planet_mat("pB", *PALETTES[2], 2), seg=96)
            goal(0.1, (1.55, 0.2, 0.75), (75, 0, 10))
            pts = [(-1.25, -0.3, 0.3), (-1.15, -0.4, 1.0), (-0.8, -0.5, 2.0), (0.2, -0.4, 2.15), (0.9, -0.3, 1.5), (1.4, -0.1, 0.95)]
            trail(pts)
            probe(0.14, (1.42, -0.12, 0.98))
        else:
            K.ball("pA", 0.8, (-0.15, 0.4, 1.0), (1, 1, 1), planet_mat("pA", *PALETTES[1], 1), seg=96)
            pts = [(-1.3, -0.2, 0.2), (-1.15, -0.5, 1.3), (-0.4, -0.6, 2.05), (0.55, -0.5, 1.9), (1.05, -0.3, 1.3)]
            trail(pts)
            probe(0.2, (1.05, -0.3, 1.3))
        K.render(sc, f"{OUT}/promo-{kind}.png")


if WHAT in ("game", "all"):
    render_planets()
    render_goal()
    render_probe()
    render_pad()
    deep()
if WHAT in ("promo", "all"):
    promo()
