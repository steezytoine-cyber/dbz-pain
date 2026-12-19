#!/usr/bin/env python3
"""Compile DBZ Pain PNG32 assets into native IKEMEN GO v0.99.0 SFF v2.010, AIR, DEF, CNS, and Screenpack files."""
import json
import os
import re
import shutil
import struct

ROOT = "/Users/shaquilledavis/Desktop/steezocodez/DBZ Pain"
IKEMEN = os.path.join(ROOT, "ikemen")
SLICES = "/tmp/ikemen_slices"


def png_size(path):
    with open(path, "rb") as f:
        hdr = f.read(24)
    return struct.unpack(">II", hdr[16:24])


def write_sff_v2(out_path, sprites):
    """
    sprites: list of dicts {grp, idx, path, ax, ay}
    Writes SFF v2.010 with raw PNG32 (fmt=12, cd=32) stored in ldata.
    """
    num_pal = 1
    num_spr = len(sprites)
    pal_off = 512
    spr_off = pal_off + num_pal * 16
    ldata_off = spr_off + num_spr * 28

    # Dummy 256-color RGBA palette in ldata (1024 bytes)
    ldata = bytearray(1024)
    pal_node = struct.pack("<HHHHII", 1, 1, 256, 0, 0, 1024)

    spr_nodes = bytearray()
    for s in sprites:
        raw_png = open(s["path"], "rb").read()
        w, h = png_size(s["path"])
        doff = len(ldata)
        chunk = struct.pack("<I", w * h * 4) + raw_png
        ldata.extend(chunk)
        # Align to 4 bytes
        while len(ldata) % 4:
            ldata.append(0)
        dlen = len(chunk)
        spr_nodes.extend(
            struct.pack(
                "<HHHHhhHBBIIHH",
                s["grp"],
                s["idx"],
                w,
                h,
                int(s["ax"]),
                int(s["ay"]),
                0,   # link
                12,  # fmt = PNG32
                32,  # color depth
                doff,
                dlen,
                0,   # pal index
                0,   # flags = 0 (ldata)
            )
        )

    tdata_off = ldata_off + len(ldata)
    tdata_len = 0

    header = bytearray(512)
    header[0:12] = b"ElecbyteSpr\x00"
    header[12:16] = struct.pack("<4B", 0, 1, 0, 2)  # v2.010
    header[24:28] = struct.pack("<4B", 0, 0, 0, 2)
    header[36:68] = struct.pack(
        "<8I",
        spr_off,
        num_spr,
        pal_off,
        num_pal,
        ldata_off,
        len(ldata),
        tdata_off,
        tdata_len,
    )

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(header)
        f.write(pal_node)
        f.write(spr_nodes)
        f.write(ldata)
    print(f"Wrote SFF v2 {out_path} ({num_spr} sprites, {os.path.getsize(out_path)//1024} KB)")


def patch_system_sff(src_sff, dst_sff, extra_sprites):
    """Clone stock mugen1/system.sff and append DBZ Pain PNG32 sprites (e.g. 999,0 logo & 999,1 title bg)."""
    raw = open(src_sff, "rb").read()
    spr_off, num_spr, pal_off, num_pal, ldata_off, ldata_len, tdata_off, tdata_len = struct.unpack("<8I", raw[36:68])
    pal_bytes = raw[pal_off : pal_off + num_pal * 16]
    spr_bytes = bytearray(raw[spr_off : spr_off + num_spr * 28])
    ldata = bytearray(raw[ldata_off : ldata_off + ldata_len])
    tdata = raw[tdata_off : tdata_off + tdata_len]

    while len(ldata) % 4:
        ldata.append(0)

    for s in extra_sprites:
        raw_png = open(s["path"], "rb").read()
        w, h = png_size(s["path"])
        doff = len(ldata)
        chunk = struct.pack("<I", w * h * 4) + raw_png
        ldata.extend(chunk)
        while len(ldata) % 4:
            ldata.append(0)
        spr_bytes.extend(
            struct.pack(
                "<HHHHhhHBBIIHH",
                s["grp"],
                s["idx"],
                w,
                h,
                int(s["ax"]),
                int(s["ay"]),
                0,
                12,
                32,
                doff,
                len(chunk),
                0,
                0,
            )
        )

    new_num_spr = num_spr + len(extra_sprites)
    new_pal_off = 512
    new_spr_off = new_pal_off + len(pal_bytes)
    new_ldata_off = new_spr_off + len(spr_bytes)
    new_tdata_off = new_ldata_off + len(ldata)

    header = bytearray(raw[:512])
    header[36:68] = struct.pack(
        "<8I",
        new_spr_off,
        new_num_spr,
        new_pal_off,
        num_pal,
        new_ldata_off,
        len(ldata),
        new_tdata_off,
        len(tdata),
    )
    os.makedirs(os.path.dirname(dst_sff), exist_ok=True)
    with open(dst_sff, "wb") as f:
        f.write(header)
        f.write(pal_bytes)
        f.write(spr_bytes)
        f.write(ldata)
        f.write(tdata)
    print(f"Patched system SFF -> {dst_sff} ({new_num_spr} sprites)")


def build_stages():
    stages = [
        ("rocky_wasteland", "Rocky Wasteland", os.path.join(SLICES, "wasteland_stage.png")),
        ("sunset_overpass", "Sunset Overpass", os.path.join(SLICES, "harbor_stage.png")),
    ]
    for slug, display, img_path in stages:
        w, h = png_size(img_path)
        sff_path = os.path.join(IKEMEN, "stages", f"{slug}.sff")
        # Axis: centered horizontally, anchored near bottom horizon so zoffset=620 lands cleanly on the flat plateau
        write_sff_v2(
            sff_path,
            [
                {"grp": 0, "idx": 0, "path": img_path, "ax": w // 2, "ay": int(h * 0.78)},
            ],
        )
        def_content = f"""; DBZ Pain Stage - {display}
[Info]
name = "{display}"
displayname = "{display}"
versiondate = 12,19,2026
mugenversion = 1.1
author = "DBZ Pain"

[Camera]
startx = 0
starty = 0
boundleft = -400
boundright = 400
boundhigh = -360
boundlow = 0
verticalfollow = .85
floortension = 180
tension = 180
overdrawhigh = 120
overdrawlow = 120
cuthigh = 0
cutlow = 0
zoomin = 1.0
zoomout = 0.78

[PlayerInfo]
p1startx = -260
p1starty = 0
p1facing = 1
p2startx = 260
p2starty = 0
p2facing = -1
p3startx = -380
p3starty = 0
p3facing = 1
p4startx = 380
p4starty = 0
p4facing = -1
leftbound  = -4000
rightbound =  4000

[Bound]
screenleft = 60
screenright = 60

[StageInfo]
zoffset = 620
autoturn = 1
resetBG = 1
localcoord = 1280, 720
xscale = 1
yscale = 1

[Shadow]
intensity = 110
color = 12, 8, 14
yscale = .32
fade.range = 0,0

[Reflection]
intensity = 0

[Music]
bgmusic =
bgvolume = 100

[BGdef]
spr = {slug}.sff
debugbg = 0

[BG Canyon Backdrop]
type  = normal
spriteno = 0, 0
start = 0, 620
delta = 0.85, 0.85
mask  = 0
"""
        def_path = os.path.join(IKEMEN, "stages", f"{slug}.def")
        with open(def_path, "w") as f:
            f.write(def_content)
        print(f"Wrote Stage DEF {def_path}")


def build_air(is_ssj=False):
    """Build complete MUGEN/IKEMEN GO .air mapping all standard + attack + hit states to our 16 poses."""
    g = 100 if is_ssj else 0

    def hurt_std():
        return "Clsn2Default: 1\n Clsn2[0] = -60, -340, 60, 0"

    def hurt_crouch():
        return "Clsn2Default: 1\n Clsn2[0] = -64, -245, 64, 0"

    def hurt_air():
        return "Clsn2Default: 1\n Clsn2[0] = -60, -300, 60, -20"

    lines = ["; DBZ Pain Animation Table (1280x720 localcoord)"]

    def act(num, frames, clsn2=None, loop=False, clsn1_on=None):
        lines.append(f"\n[Begin Action {num}]")
        if clsn2:
            lines.append(clsn2)
        if loop:
            lines.append("Loopstart")
        for i, (idx, ticks, *extra) in enumerate(frames):
            if clsn1_on and i in clsn1_on:
                box = clsn1_on[i]
                lines.append("Clsn1: 1")
                lines.append(f" Clsn1[0] = {box}")
            ox, oy = (extra[0], extra[1]) if len(extra) >= 2 else (0, 0)
            lines.append(f"{g},{idx}, {ox},{oy}, {ticks}")

    # Core movement & idle
    act(0, [(0, 14), (1, 14)], hurt_std(), loop=True)             # Stand
    act(5, [(1, 4), (0, 4)], hurt_std())                          # Stand Turn
    act(6, [(3, 6)], hurt_crouch())                               # Crouch Turn
    act(10, [(3, 4)], hurt_crouch())                              # Stand -> Crouch
    act(11, [(3, 10)], hurt_crouch(), loop=True)                  # Crouching
    act(12, [(1, 4)], hurt_std())                                 # Crouch -> Stand
    act(20, [(2, 7), (1, 6), (0, 7), (1, 6)], hurt_std(), loop=True)  # Walk fwd
    act(21, [(1, 7), (2, 7), (0, 7)], hurt_std(), loop=True)          # Walk back
    act(40, [(3, 4)], hurt_crouch())                              # Jump start
    act(41, [(10, -1)], hurt_air())                               # Jump up
    act(42, [(10, -1)], hurt_air())                               # Jump fwd
    act(43, [(10, -1)], hurt_air())                               # Jump back
    act(44, [(10, -1)], hurt_air())                               # Air fall
    act(45, [(10, -1)], hurt_air())                               # Air fall fwd
    act(46, [(10, -1)], hurt_air())                               # Air fall back
    act(47, [(3, 5)], hurt_crouch())                              # Jump land
    act(100, [(11, 6), (11, 6)], hurt_std(), loop=True)           # Run / Dash fwd
    act(105, [(8, 8), (10, 8)], hurt_air())                       # Hop back
    act(106, [(3, 5)], hurt_crouch())                             # Hop land

    # Guarding
    for a, pose_i, h in [
        (120, 8, hurt_std()), (121, 3, hurt_crouch()), (122, 8, hurt_air()),
        (130, 8, hurt_std()), (131, 3, hurt_crouch()), (132, 8, hurt_air()),
        (140, 8, hurt_std()), (141, 3, hurt_crouch()), (142, 8, hurt_air()),
        (150, 8, hurt_std()), (151, 3, hurt_crouch()), (152, 8, hurt_air()),
    ]:
        act(a, [(pose_i, 6)], h)

    # Lose / Win / Intro / Taunt
    act(170, [(9, 12), (3, -1)])
    act(180, [(14, 16), (1, -1)])
    act(181, [(14, 18), (0, -1)])
    act(190, [(14, 24), (0, 12)])
    act(191, [(14, 24), (0, 12)])
    act(192, [(14, 24), (0, 12)])
    act(195, [(14, 26), (0, 8)], hurt_std())

    # Standing Normals (200 LP, 210 MP/HP, 230 LK, 240 HK)
    act(200, [(4, 3), (5, 5), (4, 4), (0, 4)], hurt_std(), clsn1_on={1: "20, -290, 210, -170"})
    act(210, [(4, 5), (6, 7), (5, 5), (0, 6)], hurt_std(), clsn1_on={1: "25, -295, 245, -155"})
    act(230, [(4, 4), (7, 6), (1, 5)], hurt_std(), clsn1_on={1: "20, -260, 225, -120"})
    act(240, [(10, 6), (7, 8), (1, 8)], hurt_std(), clsn1_on={1: "20, -290, 250, -135"})

    # Crouching Normals (400 cLP, 410 cHP Launcher!, 430 cLK, 440 cHK)
    act(400, [(3, 3), (5, 5), (3, 4)], hurt_crouch(), clsn1_on={1: "20, -210, 200, -100"})
    act(410, [(3, 5), (12, 8), (1, 8)], hurt_std(), clsn1_on={1: "15, -340, 205, -130"})
    act(430, [(3, 4), (7, 6), (3, 5)], hurt_crouch(), clsn1_on={1: "20, -160, 215, -10"})
    act(440, [(3, 6), (7, 8), (3, 8)], hurt_crouch(), clsn1_on={1: "20, -160, 240, -10"})

    # Air Normals (600 jLP, 610 jHP Air Spike, 630 jLK, 640 jHK)
    act(600, [(4, 3), (5, 6), (10, 6)], hurt_air(), clsn1_on={1: "20, -250, 210, -110"})
    act(610, [(15, 5), (15, 8), (10, 8)], hurt_air(), clsn1_on={1: "10, -240, 220, -50"})
    act(630, [(10, 4), (7, 7), (10, 6)], hurt_air(), clsn1_on={1: "20, -240, 225, -80"})
    act(640, [(10, 5), (7, 9), (10, 8)], hurt_air(), clsn1_on={1: "20, -250, 240, -70"})

    # Throw (800-820)
    act(800, [(4, 5), (6, 6), (0, 6)], hurt_std())
    act(810, [(4, 6), (6, 8), (15, 10), (0, 8)])
    act(820, [(9, 14), (9, 14)])

    # Specials (1000-1210: Rush Palm/Kick, Ki Blast, Rising Uppercut, Overhead Smash)
    for a in [1000, 1010, 1020, 1025, 1027]:
        act(a, [(4, 4), (11, 5), (6, 8), (5, 6), (0, 5)], hurt_std(), clsn1_on={2: "20, -295, 255, -140"})
    for a in [1050, 1051, 1052, 1055, 1056, 1060, 1061, 1070, 1071]:
        act(a, [(3, 4), (12, 8), (10, 7), (7, 7), (1, 6)], hurt_std(), clsn1_on={1: "15, -340, 210, -120", 3: "20, -280, 245, -120"})
    for a in [1100, 1110, 1120]:
        act(a, [(4, 5), (13, 10), (13, 8), (0, 6)], hurt_std(), clsn1_on={1: "30, -270, 260, -140"})
    for a in [1200, 1210]:
        act(a, [(15, 7), (15, 9), (6, 6), (0, 6)], hurt_std(), clsn1_on={1: "20, -300, 245, -90"})

    # Supers (3000 Triple Rush / Super Finisher, 3050 Super Beam, 3500 Power Up / Transform)
    act(3000, [(14, 10), (11, 4), (5, 4), (6, 5), (7, 6), (12, 7), (15, 10), (0, 8)], hurt_std(),
        clsn1_on={2: "20,-290,230,-140", 3: "20,-295,250,-140", 4: "20,-285,255,-120", 5: "15,-340,220,-120", 6: "20,-300,255,-90"})
    act(3050, [(14, 12), (4, 6), (13, 18), (13, 12), (0, 8)], hurt_std())
    act(3500, [(3, 8), (14, 24), (14, 16), (0, 6)])

    # Budokai Ki Charge Pose (Action 730), Instant Transmission (740), Counter Breaker Stance (745) & Burst (746)
    act(730, [(14, 6), (14, 6)], hurt_std(), loop=True)
    act(740, [(11, 3), (8, 3), (11, 3), (0, 3)])
    # Action 745 MUST have a wide Clsn1 parry zone (wider than Clsn2) so ReversalDef catches incoming strikes 100% reliably!
    lines.append("\n[Begin Action 745]")
    lines.append("Clsn1Default: 1\n Clsn1[0] = -105, -360, 155, 10")
    lines.append("Clsn2Default: 1\n Clsn2[0] = -60, -340, 60, 0")
    lines.append("Loopstart")
    lines.append(f"{g},8, 0,0, 5")
    lines.append(f"{g},14, 0,0, 5")
    act(746, [(14, 4), (6, 6)])

    # Energy Projectile & Charge Aura FX Animations (group 2000 / 2010 / 2030)
    lines.append("\n[Begin Action 2000]")
    lines.append("Clsn1Default: 1\n Clsn1[0] = -45, -32, 48, 32")
    lines.append("Loopstart\n2000,0, 0,0, 4")

    lines.append("\n[Begin Action 2010]")
    lines.append("Clsn1Default: 1\n Clsn1[0] = -88, -56, 92, 56")
    lines.append("Loopstart\n2010,0, 0,0, 4")

    lines.append("\n[Begin Action 2030]")
    lines.append("Loopstart\n2030,0, 0,0, 3\n2030,1, 0,0, 3\n2030,2, 0,0, 3")

    # Hold-R1 Flush Gradient Special Palette HUD Animations (2100 base + 2101..2104 aura-lit slots)
    for aid, grp in [(2100, 2100), (2101, 2101), (2102, 2102), (2103, 2103), (2104, 2104)]:
        lines.append(f"\n[Begin Action {aid}]\n{grp},0, 0,0, -1")

    # Standard Hit Reactions & Knockdowns (5000..5300) matching exact finite vs hold timings from common1.cns
    finite_hits = {
        5000: [(9, 4), (9, 4)], 5001: [(9, 5), (9, 5)], 5002: [(9, 5), (9, 5)],
        5010: [(9, 5), (9, 5)], 5011: [(9, 5), (9, 5), (9, 5)], 5012: [(9, 1), (9, 5), (9, 5)],
        5020: [(3, 5), (3, 5)], 5021: [(3, 5), (3, 5)], 5022: [(3, 5), (3, 5)],
        5030: [(9, 5)], 5035: [(9, 4), (9, 7)], 5040: [(10, 4), (1, 4), (0, 4)],
        5050: [(9, 5), (9, 5)], 5051: [(9, 3), (9, 3)], 5090: [(9, 7)],
        5100: [(9, 3)], 5101: [(9, 4), (3, 2)], 5110: [(3, 1)],
        5120: [(3, 5), (1, 4), (0, 4)], 5150: [(3, 1)], 5170: [(9, 3)],
        5210: [(10, 4), (1, 4), (0, 4)], 5300: [(9, 8), (3, 8), (9, 8), (3, 8)],
    }
    hold_hits = {
        5005: [(9, 4), (9, -1)], 5006: [(9, 4), (9, -1)], 5007: [(9, 5), (9, -1)],
        5015: [(9, 2), (9, -1)], 5016: [(9, 4), (9, -1)], 5017: [(9, 2), (9, -1)],
        5025: [(3, 2), (3, -1)], 5026: [(3, 4), (3, -1)], 5027: [(3, 4), (3, -1)],
        5061: [(9, 5), (9, -1)], 5070: [(9, 5), (9, -1)], 5080: [(9, 4), (9, -1)],
        5160: [(9, -1)], 5200: [(3, 4), (1, 4), (0, -1)],
    }
    for a, fr in sorted(finite_hits.items()):
        act(a, fr, loop=(a == 5300))
    for a, fr in sorted(hold_hits.items()):
        act(a, fr)

    return "\n".join(lines) + "\n"


def fx_sprites_for(slug):
    pre = slug_prefix(slug)
    return [
        {"grp": 2000, "idx": 0, "path": os.path.join(SLICES, f"{pre}_ki_small.png"), "ax": 90, "ay": 38},
        {"grp": 2010, "idx": 0, "path": os.path.join(SLICES, f"{pre}_ki_big.png"), "ax": 180, "ay": 70},
        {"grp": 2030, "idx": 0, "path": os.path.join(SLICES, f"{pre}_aura_0.png"), "ax": 140, "ay": 380},
        {"grp": 2030, "idx": 1, "path": os.path.join(SLICES, f"{pre}_aura_1.png"), "ax": 140, "ay": 380},
        {"grp": 2030, "idx": 2, "path": os.path.join(SLICES, f"{pre}_aura_2.png"), "ax": 140, "ay": 380},
        {"grp": 2100, "idx": 0, "path": os.path.join(SLICES, f"{pre}_pal_base.png"), "ax": 0, "ay": 0},
        {"grp": 2101, "idx": 0, "path": os.path.join(SLICES, f"{pre}_pal_0.png"), "ax": 0, "ay": 0},
        {"grp": 2102, "idx": 0, "path": os.path.join(SLICES, f"{pre}_pal_1.png"), "ax": 0, "ay": 0},
        {"grp": 2103, "idx": 0, "path": os.path.join(SLICES, f"{pre}_pal_2.png"), "ax": 0, "ay": 0},
        {"grp": 2104, "idx": 0, "path": os.path.join(SLICES, f"{pre}_pal_3.png"), "ax": 0, "ay": 0},
    ]


DBZ_CMD_HEADER = """
; --- DBZ Pain Budokai / Xenoverse / Hyper DBZ Zero-Duplicate DualSense Commands ---
[Command]
name = "hold_c"
command = /c
time = 1

[Command]
name = "hold_w"
command = /w
time = 1

[Command]
name = "hold_z"
command = /z
time = 1

[Command]
name = "hold_d"
command = /d
time = 1

[Command]
name = "dbz_chord_ax"
command = a+x
time = 3

[Command]
name = "dbz_chord_by"
command = b+y
time = 3
"""

DBZ_CMD_STATES = """
; --- DBZ Pain Zero-Duplicate Priority Actions ---
; HOLD L1 (d) upon incoming attack (or hold >= 8 ticks): Counter Breaker Stance -> Stuns attacker wide open!
[State -1, DBZ Hold-L1 Counter Breaker]
type = ChangeState
value = 745
triggerall = command = "hold_d"
triggerall = !var(21)
triggerall = (p2movetype = A && var(20) >= 3) || var(20) >= 8
trigger1 = statetype != A && ctrl
trigger2 = stateno = 720
trigger3 = (stateno = [120, 155])

; TAP L1 (d, quick release <= 10 ticks): Instant Transmission / Z-Vanish Counter (burns 1 full bar = 1000 Power!)
[State -1, DBZ Tap-L1 Instant Transmission Counter]
type = ChangeState
value = 740
triggerall = var(24) = [1, 10]
triggerall = power >= 1000
trigger1 = statetype != A && ctrl
trigger2 = stateno = 720
trigger3 = (stateno = [120, 155])
trigger4 = (stateno = [200, 240]) && movecontact

; L2 (w): Dedicated Normal Blocking (Stand & Crouch)
[State -1, DBZ L2 Active Block on Incoming Attack]
type = ChangeState
value = 120
triggerall = command = "hold_w"
triggerall = inguarddist
trigger1 = ctrl
trigger2 = stateno = 720

[State -1, DBZ L2 Dedicated Guard Stance]
type = ChangeState
value = 720
triggerall = command = "hold_w"
triggerall = !inguarddist
trigger1 = statetype != A && ctrl

; === HOLD R1 (hold_z) SPECIAL & FINISHER PALETTE ARTS ===
; R1 + Cross (a) at 2000+ Power: ULTIMATE ATTACK (Father-Son Kamehameha / Final Flash)
[State -1, DBZ R1+Cross ULTIMATE]
type = ChangeState
value = 3060
triggerall = command = "hold_z" && command = "a"
triggerall = power >= 2000
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact

; R1 + Triangle (y) at 1000+ Power: Special 2 Signature Beam (Masenko / Galick Gun)
[State -1, DBZ R1+Triangle Signature Beam]
type = ChangeState
value = 3055
triggerall = command = "hold_z" && command = "y"
triggerall = power >= 1000
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact

; R1 + Square (x) at 500+ Power: Special 1 Rush Strike (Z-Rush / Saiyan Rush)
[State -1, DBZ R1+Square Rush Special]
type = ChangeState
value = 1015
triggerall = command = "hold_z" && command = "x"
triggerall = power >= 500
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact

; R1 + Circle (b) at 500+ Power: Special 3 Heavy Energy Surge (Dragon Surge / Big Bang Surge)
[State -1, DBZ R1+Circle Energy Surge]
type = ChangeState
value = 1116
triggerall = command = "hold_z" && command = "b"
triggerall = power >= 500
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact

; TAP R1 (z, quick release <= 11 ticks without using palette): Hard Ki Blast (250+ Power)
[State -1, DBZ Tap-R1 Hard Ki Blast]
type = ChangeState
value = 1115
triggerall = var(25) = [1, 11]
triggerall = power >= 250
triggerall = numprojid(2010) < 1
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact

; Cross + Square (a+x, not holding R1): Rush Strike
[State -1, DBZ Chord Cross+Square Rush Strike]
type = ChangeState
value = 1000
triggerall = command != "hold_z" && command = "dbz_chord_ax"
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact

; Circle + Triangle (b+y, not holding R1): Overhead Breaker
[State -1, DBZ Chord Circle+Triangle Breaker]
type = ChangeState
value = 1200
triggerall = command != "hold_z" && command = "dbz_chord_by"
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact

; Circle (b, not holding R1): Single Dedicated Soft Ki Blast
[State -1, DBZ Soft Ki Blast (Circle)]
type = ChangeState
value = 1105
triggerall = command != "hold_z" && command = "b"
triggerall = numprojid(2000) < 2
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact

; Hold R2 (c): Budokai Ki Charge
[State -1, DBZ Hold-R2 Ki Charge]
type = ChangeState
value = 730
triggerall = command = "hold_c"
triggerall = statetype = S && ctrl
trigger1 = power < powermax

; Capcom Chains: Square -> Triangle / Down+Triangle Launcher (when not holding R1)
[State -1, DBZ Capcom Chain Square->Triangle]
type = ChangeState
value = 210
triggerall = command != "hold_z" && command = "y" && command != "holddown"
trigger1 = stateno = 200 && movecontact

[State -1, DBZ Capcom Chain Square->Launcher]
type = ChangeState
value = 410
triggerall = command != "hold_z" && command = "y" && command = "holddown"
trigger1 = (stateno = 200 || stateno = 210) && movecontact
"""

DBZ_CNS_STATES = """
;===========================================================================
; DBZ PAIN CUSTOM STATES: L2 Guard (130/131/720), Ki Charge (730), L1 Instant Transmission (740),
;                         Soft Ki Blast (1105), Heavy Ki Blast (1115), Super Beam (3055)
;===========================================================================

;--- Override Stand & Crouch Guard (130 / 131) so Hold-L2 (w) OR Hold-Back keeps guarding ---
[Statedef 130]
type = S
physics = S

[State 130, Anim]
type = ChangeAnim
trigger1 = anim != 130
value = 130

[State 130, HiToLo]
type = ChangeState
trigger1 = command = "holddown"
value = 131

[State 130, StopGuard]
type = ChangeState
trigger1 = (command != "holdback" && command != "hold_w") || !inguarddist
value = 140

[Statedef 131]
type = C
physics = C

[State 131, Anim]
type = ChangeAnim
trigger1 = anim != 131
value = 131

[State 131, LoToHi]
type = ChangeState
trigger1 = command != "holddown"
value = 130

[State 131, StopGuard]
type = ChangeState
trigger1 = (command != "holdback" && command != "hold_w") || !inguarddist
value = 140

;--- Hold L2 Dedicated Guard Stance (blocks instantly via State 120 when attack approaches) ---
[Statedef 720]
type = S
movetype = I
physics = S
velset = 0,0
ctrl = 0

[State 720, CrouchType]
type = StateTypeSet
trigger1 = command = "holddown"
statetype = C
physics = C

[State 720, StandType]
type = StateTypeSet
trigger1 = command != "holddown"
statetype = S
physics = S

[State 720, AnimStand]
type = ChangeAnim
trigger1 = command != "holddown" && anim != 130
value = 130

[State 720, AnimCrouch]
type = ChangeAnim
trigger1 = command = "holddown" && anim != 131
value = 131

[State 720, BlockIncoming]
type = ChangeState
trigger1 = inguarddist
value = 120

[State 720, Release]
type = ChangeState
trigger1 = command != "hold_w"
value = ifelse(command = "holddown", 11, 0)
ctrl = 1

;--- L1 Instant Transmission / Z-Vanish Counter (State 740, burns 1 full meter = 1000 Power) ---
[Statedef 740]
type = S
movetype = I
physics = N
anim = 740
velset = 0,0
ctrl = 0
poweradd = -1000

[State 740, Invincible]
type = NotHitBy
trigger1 = time < 12
value = SCA

[State 740, VanishFreeze]
type = Pause
trigger1 = time = 1
time = 5
movetime = 2

[State 740, Flash]
type = Explod
trigger1 = time = 1 || time = 5
anim = 2030
pos = 0, 0
postype = p1
removetime = 8
scale = 1.0, 1.0
sprpriority = 4
ownpal = 1

[State 740, Snd]
type = PlaySnd
trigger1 = time = 1
value = 0, 1

[State 740, AfterImage]
type = AfterImage
trigger1 = time = 1
time = 14
length = 6
palbright = 40,40,80
palcontrast = 180,180,255
trans = add

[State 740, TeleportBehind]
type = PosAdd
trigger1 = time = 4
x = p2dist x + 135

[State 740, FaceOpponent]
type = Turn
trigger1 = time = 5 && p2dist x < 0

[State 740, End]
type = ChangeState
trigger1 = time >= 10
value = 0
ctrl = 1

;--- HOLD L1: Counter Breaker Stance (State 745 -> catches melee/throw via ReversalDef + deflects blasts!) ---
[Statedef 745]
type = S
movetype = A
physics = S
anim = 745
velset = 0,0
ctrl = 0

[State 745, MarkBreakerUsed]
type = VarSet
trigger1 = time = 0
v = 21
value = 1
ignorehitpause = 1

[State 745, ParryChime]
type = PlaySnd
trigger1 = time = 0
value = 0, 1

[State 745, ParryGlow]
type = PalFX
trigger1 = time = 0 || time = 12 || time = 24
time = 12
add = 75, 55, 130
sinadd = 55, 55, 90, 12

[State 745, AuraRing]
type = Explod
trigger1 = time = 0 || time = 14
anim = 2030
pos = 0, 0
postype = p1
bindtime = -1
removetime = 14
scale = 0.95, 0.95
sprpriority = 3
ownpal = 1
removeongethit = 1

[State 745, CounterBreakerReversal]
type = ReversalDef
trigger1 = time = [0, 36]
reversal.attr = SCA, AA, AT
pausetime = 16, 22
sparkno = 3
sparkxy = 25, -210
hitsound = 5, 4
p1stateno = 746
p2stateno = 747

[State 745, BlastDeflectOverride]
type = HitOverride
trigger1 = time = [0, 36]
attr = SCA, AP
stateno = 746
time = 1

[State 745, ReleaseOrTimeout]
type = ChangeState
trigger1 = time >= 42
trigger2 = time >= 14 && command != "hold_d"
value = 0
ctrl = 1

;--- Counter Breaker Success Burst (Player 1 recovers fast in 10 frames!) ---
[Statedef 746]
type = S
movetype = I
physics = S
anim = 746
velset = 0,0
ctrl = 0
poweradd = 120

[State 746, Invuln]
type = NotHitBy
trigger1 = time < 10
value = SCA

[State 746, SuperFlash]
type = Pause
trigger1 = time = 0
time = 10
movetime = 4

[State 746, BurstSnd]
type = PlaySnd
trigger1 = time = 0
value = 0, 4

[State 746, Shake]
type = EnvShake
trigger1 = time = 0
time = 16
ampl = -9
freq = 90

[State 746, BurstGlow]
type = PalFX
trigger1 = time = 0
time = 10
add = 140, 120, 60

[State 746, Shockwave]
type = Explod
trigger1 = time = 0
anim = 2030
pos = 0, 0
postype = p1
removetime = 12
scale = 1.45, 1.45
sprpriority = 4
ownpal = 1

[State 746, ReadyToCombo]
type = ChangeState
trigger1 = time >= 10
value = 0
ctrl = 1

;--- Counter Breaker Victim State (Opponent stunned wide open for 70 frames -> multi-combo window!) ---
[Statedef 747]
type = S
movetype = H
physics = N
velset = -3.5, 0
ctrl = 0

[State 747, DizzyAnim]
type = ChangeAnim
trigger1 = time = 0
value = ifelse(SelfAnimExist(5300), 5300, 5000)

[State 747, AirDrop]
type = VelAdd
trigger1 = pos y < 0
y = 0.85

[State 747, LandFloor]
type = PosSet
trigger1 = pos y >= 0
y = 0

[State 747, StopY]
type = VelSet
trigger1 = pos y >= 0
y = 0

[State 747, Friction]
type = VelMul
trigger1 = time >= 6
x = 0.84

[State 747, StunPulse]
type = PalFX
trigger1 = time % 14 = 0
time = 7
add = 110, 90, 20

[State 747, Recover]
type = SelfState
trigger1 = time >= 70
value = 0
ctrl = 1

;--- Hold R2 to Charge Ki (Budokai / Hyper DBZ style) ---
[Statedef 730]
type = S
movetype = I
physics = S
anim = 730
velset = 0,0
ctrl = 0

[State 730, PlaySnd]
type = PlaySnd
trigger1 = time = 1
value = 0, 3

[State 730, Aura Explod]
type = Explod
trigger1 = time = 1 || (time > 1 && time % 9 = 0)
anim = 2030
ID = 7300
pos = 0, 0
postype = p1
bindtime = -1
removetime = 10
scale = 1.15, 1.15
sprpriority = 3
ownpal = 1
removeongethit = 1

[State 730, PowerAdd]
type = PowerAdd
trigger1 = time >= 2
value = 16

[State 730, Shake]
type = EnvShake
trigger1 = time % 12 = 1
time = 10
ampl = -3
freq = 75

[State 730, End]
type = ChangeState
trigger1 = command != "hold_c"
trigger2 = power >= powermax
value = 0
ctrl = 1

;--- Ki Blast (Circle / b) ---
[Statedef 1105]
type = S
movetype = A
physics = S
anim = 1100
velset = 0,0
ctrl = 0
poweradd = 25

[State 1105, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 2

[State 1105, Projectile]
type = Projectile
trigger1 = animelem = 2
ProjID = 2000
projanim = 2000
projhitanim = -1
projremanim = -1
projscale = 1.0, 1.0
projremove = 1
projremovetime = 55
velocity = 24, 0
offset = 145, -205
attr = S, SP
damage = 48, 8
animtype = Medium
guardflag = MA
hitflag = MAF
pausetime = 0, 10
sparkno = 2
sparkxy = 0, 0
hitsound = 5, 2
guardsound = 6, 0
ground.type = High
ground.slidetime = 14
ground.hittime = 16
ground.velocity = -10
air.velocity = -8, -6

[State 1105, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- TAP R1: Hard Ki Blast (250+ Power — fast 2-hit knockback energy blast) ---
[Statedef 1115]
type = S
movetype = A
physics = S
anim = 1110
velset = 0,0
ctrl = 0
poweradd = -250

[State 1115, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 3

[State 1115, Shake]
type = EnvShake
trigger1 = animelem = 2
time = 10
ampl = -5

[State 1115, Projectile]
type = Projectile
trigger1 = animelem = 2
ProjID = 2010
projanim = 2010
projhitanim = -1
projremanim = -1
projscale = 1.05, 1.05
projremove = 1
projremovetime = 65
projhits = 2
projmisstime = 4
velocity = 28, 0
offset = 155, -205
attr = S, SP
damage = 64, 12
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 12
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 20
ground.hittime = 22
ground.velocity = -18, -7
air.velocity = -16, -8
fall = 1
fall.recover = 0

[State 1115, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- R1 + Circle: Special 3 Heavy Energy Surge (500 Power — 3-hit Dragon Surge / Big Bang Surge) ---
[Statedef 1116]
type = S
movetype = A
physics = S
anim = 1110
velset = 0,0
ctrl = 0
poweradd = -500

[State 1116, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 1116, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 3

[State 1116, Shake]
type = EnvShake
trigger1 = animelem = 2
time = 14
ampl = -7

[State 1116, Projectile]
type = Projectile
trigger1 = animelem = 2
ProjID = 2011
projanim = 2010
projhitanim = -1
projremanim = -1
projscale = 1.30, 1.25
projremove = 1
projremovetime = 70
projhits = 3
projmisstime = 4
velocity = 30, 0
offset = 165, -205
attr = S, SP
damage = 54, 10
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 12
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 22
ground.hittime = 24
ground.velocity = -20, -9
air.velocity = -18, -9
fall = 1
fall.recover = 0

[State 1116, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- R1 + Triangle: Super Beam Finisher (1000+ Power: Masenko / Galick Gun) ---
[Statedef 3055]
type = S
movetype = A
physics = S
anim = 3050
velset = 0,0
ctrl = 0
poweradd = -1000

[State 3055, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 3055, SuperPause]
type = SuperPause
trigger1 = time = 2
time = 24
movetime = 10
darken = 1
p2defmul = 1
anim = 100
pos = 0, -210

[State 3055, Aura]
type = Explod
trigger1 = time = 2
anim = 2030
pos = 0, 0
postype = p1
bindtime = -1
removetime = 26
scale = 1.35, 1.35
sprpriority = 3
ownpal = 1

[State 3055, Snd]
type = PlaySnd
trigger1 = animelem = 3
value = 0, 4

[State 3055, Shake]
type = EnvShake
trigger1 = animelem = 3
time = 22
ampl = -9
freq = 90

[State 3055, Super Projectile]
type = Projectile
trigger1 = animelem = 3
ProjID = 3055
projanim = 2010
projhitanim = -1
projremanim = -1
projscale = 1.55, 1.35
projremove = 1
projremovetime = 70
projhits = 5
projmisstime = 3
velocity = 34, 0
offset = 170, -205
attr = S, HP
damage = 52, 10
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 10
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 22
ground.hittime = 24
ground.velocity = -22, -10
air.velocity = -20, -10
fall = 1
fall.recover = 0

[State 3055, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- R1 + Square: Special 1 Z-Rush / Saiyan Rush Strike (500 Power) ---
[Statedef 1015]
type = S
movetype = A
physics = S
anim = 1000
velset = 18, 0
ctrl = 0
poweradd = -500

[State 1015, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 1015, AfterImage]
type = AfterImage
trigger1 = time = 1
time = 16
length = 6
trans = add

[State 1015, Snd]
type = PlaySnd
trigger1 = animelem = 2
value = 0, 3

[State 1015, HitDef]
type = HitDef
trigger1 = animelem = 3
attr = S, SA
damage = 96, 14
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 12, 14
sparkno = 3
sparkxy = -10, -210
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 20
ground.hittime = 22
ground.velocity = -18, -8
air.velocity = -16, -8
fall = 1

[State 1015, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;--- R1 + Cross: ULTIMATE ATTACK (2000 Power — Father-Son Kamehameha / Final Flash) ---
[Statedef 3060]
type = S
movetype = A
physics = S
anim = 3050
velset = 0,0
ctrl = 0
poweradd = -2000

[State 3060, MarkR1Used]
type = VarSet
trigger1 = time = 0
v = 23
value = 1
ignorehitpause = 1

[State 3060, SuperPause]
type = SuperPause
trigger1 = time = 2
time = 36
movetime = 14
darken = 1
p2defmul = 1
anim = 100
pos = 0, -210

[State 3060, AuraBurst]
type = Explod
trigger1 = time = 2 || time = 12 || time = 22
anim = 2030
pos = 0, 0
postype = p1
bindtime = -1
removetime = 16
scale = 1.65, 1.65
sprpriority = 4
ownpal = 1

[State 3060, Snd]
type = PlaySnd
trigger1 = animelem = 3
value = 0, 4

[State 3060, Shake]
type = EnvShake
trigger1 = animelem = 3
time = 32
ampl = -13
freq = 95

[State 3060, UltimateProjectile]
type = Projectile
trigger1 = animelem = 3
ProjID = 3060
projanim = 2010
projhitanim = -1
projremanim = -1
projscale = 2.05, 1.85
projremove = 1
projremovetime = 80
projhits = 8
projmisstime = 3
velocity = 38, 0
offset = 185, -205
attr = S, HP
damage = 46, 8
animtype = Heavy
guardflag = MA
hitflag = MAF
pausetime = 0, 10
sparkno = 3
sparkxy = 0, 0
hitsound = 5, 4
guardsound = 6, 0
ground.type = High
ground.slidetime = 24
ground.hittime = 26
ground.velocity = -26, -12
air.velocity = -24, -12
fall = 1
fall.recover = 0

[State 3060, End]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

;===========================================================================
; ALWAYS-ACTIVE [Statedef -2]: Dual-Function L1/R1 Tap-vs-Hold Timers + Flush Special Palette HUD
;   var(20)=L1 hold ticks, var(21)=L1 Counter Breaker used, var(24)=L1 release-tap ticks
;   var(22)=R1 hold ticks, var(23)=R1 Palette Art used,     var(25)=R1 release-tap ticks
;===========================================================================
[Statedef -2]

; --- L1 (d) Tap-vs-Hold Tracker ---
[State -2, Clear L1 Release]
type = VarSet
trigger1 = 1
v = 24
value = 0

[State -2, Capture L1 Release Tap]
type = VarSet
trigger1 = command != "hold_d" && var(20) > 0
v = 24
value = ifelse(var(21) = 0, var(20), 0)

[State -2, Reset L1 Hold]
type = VarSet
trigger1 = command != "hold_d"
v = 20
value = 0

[State -2, Reset L1 Used]
type = VarSet
trigger1 = command != "hold_d"
v = 21
value = 0

[State -2, Inc L1 Hold]
type = VarAdd
trigger1 = command = "hold_d"
v = 20
value = 1

; --- R1 (z) Tap-vs-Hold Tracker ---
[State -2, Clear R1 Release]
type = VarSet
trigger1 = 1
v = 25
value = 0

[State -2, Capture R1 Release Tap]
type = VarSet
trigger1 = command != "hold_z" && var(22) > 0
v = 25
value = ifelse(var(23) = 0, var(22), 0)

[State -2, Reset R1 Hold]
type = VarSet
trigger1 = command != "hold_z"
v = 22
value = 0

[State -2, Reset R1 Used]
type = VarSet
trigger1 = command != "hold_z"
v = 23
value = 0

[State -2, Inc R1 Hold]
type = VarAdd
trigger1 = command = "hold_z"
v = 22
value = 1

; --- Hold R1 (>= 9 ticks) Sleek Flush Special/Finisher Palette Overlay (never flickers on quick Tap-R1!) ---
[State -2, Show R1 Palette Base]
type = Explod
trigger1 = !AILevel && command = "hold_z" && var(22) >= 9 && roundstate = 2 && !NumExplod(2100)
anim = 2100
ID = 2100
postype = left
pos = ifelse(teamside = 1, 24, 836), 515
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, Glow Slot 0 Square (500+ Power)]
type = Explod
trigger1 = !AILevel && command = "hold_z" && var(22) >= 9 && roundstate = 2 && power >= 500 && !NumExplod(2101)
anim = 2101
ID = 2101
postype = left
pos = ifelse(teamside = 1, 24, 836), 515
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, Glow Slot 1 Triangle (1000+ Power)]
type = Explod
trigger1 = !AILevel && command = "hold_z" && var(22) >= 9 && roundstate = 2 && power >= 1000 && !NumExplod(2102)
anim = 2102
ID = 2102
postype = left
pos = ifelse(teamside = 1, 24, 836), 515
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, Glow Slot 2 Circle (500+ Power)]
type = Explod
trigger1 = !AILevel && command = "hold_z" && var(22) >= 9 && roundstate = 2 && power >= 500 && !NumExplod(2103)
anim = 2103
ID = 2103
postype = left
pos = ifelse(teamside = 1, 24, 836), 515
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, Glow Slot 3 Cross ULTIMATE (2000+ Power)]
type = Explod
trigger1 = !AILevel && command = "hold_z" && var(22) >= 9 && roundstate = 2 && power >= 2000 && !NumExplod(2104)
anim = 2104
ID = 2104
postype = left
pos = ifelse(teamside = 1, 24, 836), 515
bindtime = -1
removetime = -1
ontop = 1
ownpal = 1
ignorehitpause = 1
supermovetime = 999
pausemovetime = 999

[State -2, Hide Base]
type = RemoveExplod
trigger1 = (command != "hold_z" || roundstate != 2) && NumExplod(2100)
ID = 2100
ignorehitpause = 1

[State -2, Hide Slot 0]
type = RemoveExplod
trigger1 = (command != "hold_z" || roundstate != 2 || power < 500) && NumExplod(2101)
ID = 2101
ignorehitpause = 1

[State -2, Hide Slot 1]
type = RemoveExplod
trigger1 = (command != "hold_z" || roundstate != 2 || power < 1000) && NumExplod(2102)
ID = 2102
ignorehitpause = 1

[State -2, Hide Slot 2]
type = RemoveExplod
trigger1 = (command != "hold_z" || roundstate != 2 || power < 500) && NumExplod(2103)
ID = 2103
ignorehitpause = 1

[State -2, Hide Slot 3]
type = RemoveExplod
trigger1 = (command != "hold_z" || roundstate != 2 || power < 2000) && NumExplod(2104)
ID = 2104
ignorehitpause = 1
"""


def build_fighter(slug, display_name, manifest_base, manifest_ss, xscale, yscale, attack_power, speed_mult):
    char_dir = os.path.join(IKEMEN, "chars", slug)
    os.makedirs(char_dir, exist_ok=True)

    # Build SFF v2 containing Base (grp 0), Super Saiyan (grp 100), Portraits (9000), and Ki/Aura FX (2000/2010/2030)
    sprites = [
        {"grp": 9000, "idx": 0, "path": os.path.join(SLICES, f"{slug_prefix(slug)}_port0.png"), "ax": 0, "ay": 0},
        {"grp": 9000, "idx": 1, "path": os.path.join(SLICES, f"{slug_prefix(slug)}_port1.png"), "ax": 0, "ay": 0},
    ]
    for item in manifest_base:
        sprites.append({"grp": 0, "idx": item["idx"], "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
    for item in manifest_ss:
        sprites.append({"grp": 100, "idx": item["idx"], "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
    sprites.extend(fx_sprites_for(slug))

    write_sff_v2(os.path.join(char_dir, f"{slug}.sff"), sprites)

    # Copy battle-tested kfm720 audio & command/state skeleton, customized for DBZ Pain
    kfm_dir = os.path.join(IKEMEN, "chars", "kfm720")
    shutil.copy2(os.path.join(kfm_dir, "kfm.snd"), os.path.join(char_dir, f"{slug}.snd"))

    # Write clean AIR (Base actions + FX)
    with open(os.path.join(char_dir, f"{slug}.air"), "w") as f:
        f.write(build_air(is_ssj=False))

    # Customize CMD: inject DBZ Pain Ki Blast, Ki Charge, Super Beam, and Chain Cancel commands
    cmd = open(os.path.join(kfm_dir, "kfm720.cmd"), "r").read()
    cmd = cmd.replace("[Statedef -1]", DBZ_CMD_HEADER + "\n[Statedef -1]\n" + DBZ_CMD_STATES, 1)
    with open(os.path.join(char_dir, f"{slug}.cmd"), "w") as f:
        f.write(cmd)

    # Customize CNS (scale, attack, speed, plus DBZ Pain Ki Charge, Ki Blast, Heavy Blast, Super Beam states)
    cns = open(os.path.join(kfm_dir, "kfm720.cns"), "r").read()
    cns = re.sub(r"(?m)^attack\s*=\s*\d+", f"attack = {attack_power}", cns, count=1)
    cns = re.sub(r"(?m)^xscale\s*=\s*[0-9.]+", f"xscale = {xscale}", cns, count=1)
    cns = re.sub(r"(?m)^yscale\s*=\s*[0-9.]+", f"yscale = {yscale}", cns, count=1)
    cns = re.sub(r"(?m)^walk\.fwd\s*=\s*[0-9.]+", f"walk.fwd = {round(9.6 * speed_mult, 1)}", cns, count=1)
    cns = re.sub(r"(?m)^walk\.back\s*=\s*-[0-9.]+", f"walk.back = -{round(8.4 * speed_mult, 1)}", cns, count=1)
    cns = re.sub(r"(?m)^run\.fwd\s*=\s*[0-9.]+,\s*0", f"run.fwd = {round(19.0 * speed_mult, 1)}, 0", cns, count=1)
    cns = cns + "\n" + DBZ_CNS_STATES
    with open(os.path.join(char_dir, f"{slug}.cns"), "w") as f:
        f.write(cns)

    # Write Fighter DEF
    def_txt = f"""; DBZ Pain Fighter - {display_name}
[Info]
name = "{display_name}"
displayname = "{display_name}"
versiondate = 12,19,2026
mugenversion = 1.1
author = "DBZ Pain"
pal.defaults = 1
localcoord = 1280,720

[Files]
cmd     = {slug}.cmd
cns     = {slug}.cns
st      = {slug}.cns
stcommon = common1.cns
sprite  = {slug}.sff
anim    = {slug}.air
sound   = {slug}.snd

[Palette Keymap]
x = 1
y = 1
z = 1
a = 1
b = 1
c = 1
"""
    with open(os.path.join(char_dir, f"{slug}.def"), "w") as f:
        f.write(def_txt)

    # Also create Super Saiyan playable alternate slot (uses grp 100 SSJ sprites + FX!)
    ss_slug = f"{slug}_ssj"
    ss_dir = os.path.join(IKEMEN, "chars", ss_slug)
    os.makedirs(ss_dir, exist_ok=True)
    shutil.copy2(os.path.join(char_dir, f"{slug}.snd"), os.path.join(ss_dir, f"{ss_slug}.snd"))
    shutil.copy2(os.path.join(char_dir, f"{slug}.cmd"), os.path.join(ss_dir, f"{ss_slug}.cmd"))
    ss_sprites = [
        {"grp": 9000, "idx": 0, "path": os.path.join(SLICES, f"{slug_prefix(slug)}_ss_port0.png"), "ax": 0, "ay": 0},
        {"grp": 9000, "idx": 1, "path": os.path.join(SLICES, f"{slug_prefix(slug)}_ss_port1.png"), "ax": 0, "ay": 0},
    ]
    for item in manifest_ss:
        ss_sprites.append({"grp": 100, "idx": item["idx"], "path": item["path"], "ax": item["ax"], "ay": item["ay"]})
    ss_sprites.extend(fx_sprites_for(slug))
    write_sff_v2(os.path.join(ss_dir, f"{ss_slug}.sff"), ss_sprites)
    with open(os.path.join(ss_dir, f"{ss_slug}.air"), "w") as f:
        f.write(build_air(is_ssj=True))
    ss_cns = re.sub(r"(?m)^attack\s*=\s*\d+", f"attack = {int(attack_power * 1.12)}", cns, count=1)
    with open(os.path.join(ss_dir, f"{ss_slug}.cns"), "w") as f:
        f.write(ss_cns)
    ss_def = def_txt.replace(f'name = "{display_name}"', f'name = "SSJ {display_name}"') \
                    .replace(f'displayname = "{display_name}"', f'displayname = "SSJ {display_name}"') \
                    .replace(f"{slug}.", f"{ss_slug}.")
    with open(os.path.join(ss_dir, f"{ss_slug}.def"), "w") as f:
        f.write(ss_def)
    print(f"Built IKEMEN GO fighter {slug} + {ss_slug} (with Ki Blasts, Ki Charge, Super Beam)")


def slug_prefix(slug):
    return "gohan" if "gohan" in slug else "vegeta"


def build_screenpack():
    src_dir = os.path.join(IKEMEN, "data", "mugen1")
    dst_dir = os.path.join(IKEMEN, "data", "dbzpain")
    os.makedirs(dst_dir, exist_ok=True)
    shutil.copy2(os.path.join(src_dir, "fight.def"), os.path.join(dst_dir, "fight.def"))
    shutil.copy2(os.path.join(src_dir, "fight.sff"), os.path.join(dst_dir, "fight.sff"))

    patch_system_sff(
        os.path.join(src_dir, "system.sff"),
        os.path.join(dst_dir, "system.sff"),
        [
            {"grp": 999, "idx": 0, "path": os.path.join(SLICES, "title_logo.png"), "ax": 340, "ay": 176},
            {"grp": 999, "idx": 1, "path": os.path.join(SLICES, "title_bg.png"), "ax": 0, "ay": 0},
        ],
    )

    sys_def = open(os.path.join(src_dir, "system.def"), "r", encoding="utf-8-sig").read()
    sys_def = sys_def.replace('name = "MUGEN1"', 'name = "DBZ PAIN"')
    sys_def = sys_def.replace("author = \"Elecbyte\"", 'author = "DBZ Pain"')
    # Replace TitleBGdef section with our gritty Rocky Wasteland + forged Chrome DBZ PAIN MSL logo!
    # Note: In MUGEN/IKEMEN GO TitleBG, X=0 is horizontal center of the 1280px screen!
    title_block = """[TitleBGdef]
bgclearcolor = 8,7,10

[TitleBG Wasteland Backdrop]
type  = normal
spriteno = 999, 1
layerno = 0
start = -640, 0
mask = 0

[TitleBG Dark Dim]
type  = normal
spriteno = 100, 0
layerno = 0
start = -640, 0
tile = 1, 1
trans = sub
alpha = 180, 256

[TitleBG Chrome DBZ PAIN Logo]
type  = normal
spriteno = 999, 0
layerno = 0
start = 0, 215
mask = 1
"""
    sys_def = re.sub(
        r"\[TitleBGdef\].*?(?=\n;[-]+\n\[Infobox\]|\n\[Infobox\])",
        title_block + "\n",
        sys_def,
        flags=re.S,
    )
    # Disable auto-launching AI Demo Mode on Title Screen so the game never moves on its own!
    sys_def = re.sub(
        r"(\[Demo Mode\]\s*\n)enabled\s*=\s*\d+",
        r"\1enabled = 0",
        sys_def,
        count=1,
    )
    # Move title menu cleanly centered under our forged chrome logo
    sys_def = re.sub(r"(?m)^menu\.pos\s*=\s*\d+,\s*\d+", "menu.pos = 640, 448", sys_def, count=1)
    # Tighten Character Select grid to clean 1x4 DBZ Pain roster row (zero empty boxes, wrapping enabled!)
    sys_def = re.sub(r"(?m)^rows\s*=\s*\d+", "rows = 1", sys_def, count=1)
    sys_def = re.sub(r"(?m)^columns\s*=\s*\d+", "columns = 4", sys_def, count=1)
    sys_def = re.sub(r"(?m)^wrapping\s*=\s*\d+", "wrapping = 1", sys_def, count=1)
    sys_def = re.sub(r"(?m)^pos\s*=\s*479,\s*128", "pos = 420, 175", sys_def, count=1)
    sys_def = re.sub(r"(?m)^showemptyboxes\s*=\s*\d+", "showemptyboxes = 0", sys_def, count=1)
    sys_def = re.sub(r"(?m)^moveoveremptyboxes\s*=\s*\d+", "moveoveremptyboxes = 0", sys_def, count=1)
    with open(os.path.join(dst_dir, "system.def"), "w", encoding="utf-8") as f:
        f.write(sys_def)
    print(f"Wrote DBZ Pain Screenpack -> {dst_dir}/system.def")


def update_select_and_config():
    # Update select.def with our DBZ Pain roster and stages!
    sel_path = os.path.join(IKEMEN, "data", "select.def")
    sel = open(sel_path, "r", encoding="utf-8-sig").read()
    sel = sel.replace(
        "kfmZ, stages/kfm.def\nkfm720, stages/kfm.def, order=0",
        "teen_gohan, stages/rocky_wasteland.def\nvegeta, stages/rocky_wasteland.def\nteen_gohan_ssj, stages/rocky_wasteland.def\nvegeta_ssj, stages/sunset_overpass.def",
    )
    sel = sel.replace(
        "stages/stage1.def\nstages/kfm.def\nstages/stage0.def\nstages/stage0-720.def",
        "stages/rocky_wasteland.def\nstages/sunset_overpass.def",
    )
    with open(sel_path, "w", encoding="utf-8") as f:
        f.write(sel)
    print("Updated ikemen/data/select.def with DBZ Pain roster & stages")

    # Preserve existing complete 96-key save/config.json (updating only DBZ Pain settings)
    save_dir = os.path.join(IKEMEN, "save")
    os.makedirs(save_dir, exist_ok=True)
    cfg_path = os.path.join(save_dir, "config.json")
    cfg = json.load(open(cfg_path, "r", encoding="utf-8")) if os.path.exists(cfg_path) else {}
    cfg.update({
        "Motif": "data/dbzpain/system.def",
        "GameWidth": 1280,
        "GameHeight": 720,
        "WindowTitle": "DBZ PAIN",
        "Fullscreen": False,
        "MSAA": False,
        "ZoomActive": True,
        "ExternalShaders": [],
        "ControllerStickSensitivity": 0.35,
    })
    # PS5 DualSense macOS GLFW Budokai / Hyper DBZ / Xenoverse mapping:
    # Left Analog Stick axes (leftx=a0, lefty=a1): UP=-3 (a1 < -0.35), DOWN=-4 (a1 > +0.35), LEFT=-1 (a0 < -0.35), RIGHT=-2 (a0 > +0.35)
    # (Note: D-Pad hat buttons are 15=Up, 17=Down, 18=Left, 16=Right; IKEMEN GO v0.99.0 binds 1 directional source per slot.)
    # A=Cross(1) Kick, B=Circle(2) Soft Ki Blast, C=R2(7) Hold to Charge Ki,
    # X=Square(0) Light Chain, Y=Triangle(3) Heavy/Launch, Z=R1(5) Tap=Hard Ki Blast / Hold=Special Palette,
    # START=Create(8), D=L1(4) Tap=1-Bar Instant Transmission / Hold=Counter Breaker, W=L2(6) Block, MENU=Options(9) Pause!
    if "JoystickConfig" in cfg and len(cfg["JoystickConfig"]) > 0:
        cfg["JoystickConfig"][0]["Buttons"] = [
            "-3", "-4", "-1", "-2",
            "1", "2", "7",
            "0", "3", "5",
            "8", "4", "6", "9"
        ]
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    print(f"Updated {cfg_path} ({len(cfg)} keys preserved, DualSense Budokai mapping applied)")


def main():
    manifest = json.load(open(os.path.join(SLICES, "manifest.json")))
    build_stages()
    # Sleek, tall Capcom CPS-3 proportions on 1280x720 localcoord (taller yscale vs xscale kills Funko-Pop proportions!)
    build_fighter("teen_gohan", "Teen Gohan", manifest["gohan"], manifest["gohan_ss"], xscale=1.42, yscale=1.60, attack_power=100, speed_mult=1.08)
    build_fighter("vegeta", "Vegeta", manifest["vegeta"], manifest["vegeta_ss"], xscale=1.46, yscale=1.66, attack_power=106, speed_mult=1.02)
    build_screenpack()
    update_select_and_config()
    print("DBZ PAIN IKEMEN GO BUILD COMPLETE!")


if __name__ == "__main__":
    main()
