#!/usr/bin/env python3
"""
DBZ Pain — Phase 0 + Phase 1 Automated Regression & Protected-Asset Verification Suite
Checks AT-01 through AT-10, VR-01, and VR-02 across all 4 active fighters and protected HUD/config files.
Note: Static, structural, Ki-economy, state-integrity, and SHA-256 visual-baseline checks ONLY.
Manual DualSense gameplay tests (TEST 01-28) and live 60 FPS profiling must still be verified in-game.
"""
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IKEMEN = os.path.join(ROOT, "ikemen")
FIGHTERS = ["teen_gohan", "teen_gohan_ssj", "vegeta", "vegeta_ssj"]

# Phase 0 Locked SHA-256 Baselines for Protected Visual & Controller Files
PROTECTED_HUD_SHA256 = {
    "ikemen/data/dbzpain/fight.def": "980187160853e333f897e50fd02931e52da90c1f1bd6420efb51071d636898d1",
    "ikemen/data/dbzpain/fight.sff": "6525138da5a092ed162fe3f4b651a1cb0102b498a93bffbdc4dd9d92da33de6e",
}

PROTECTED_SCREENPACK_CONFIG_SHA256 = {
    "ikemen/data/dbzpain/system.def": "4387d7697ec14570387f1962dc2a42e9ecb19b06f7c88434ceb14901c1fb4b1b",
    "ikemen/data/dbzpain/system.sff": "93890eec799b8d563ea0315e2e5a8774bb67c5e47aee201d450e2faef3e301f8",
    "ikemen/save/config.json": "12b8fe016aa4284a492cfda44cc0f2c4b819b32c63f71525e958aff5c60be06e",
}

LEGACY_KFM_COMMANDS = [
    "TripleKFPalm",
    "SmashKFUpper",
    "QCF_x",
    "QCF_y",
    "QCF_xy",
    "QCB_x",
    "QCB_y",
    "QCB_xy",
    "FF_ab",
    "FF_a",
    "FF_b",
    "upper_x",
    "upper_y",
    "upper_xy",
    "blocking",
    "superjump",
]

LEGACY_KFM_STATES = ["3050", "3000", "1020", "1070", "1120", "1220", "1420"]


def sha256_file(rel_path):
    h = hashlib.sha256()
    with open(os.path.join(ROOT, rel_path), "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_cmd_blocks(cmd_text):
    """Split [Statedef -1] into individual [State -1, ...] blocks."""
    idx = cmd_text.find("[Statedef -1]")
    if idx == -1:
        return []
    body = cmd_text[idx:]
    parts = re.split(r"(?m)^(?=\[State\s+-1\b)", body)
    return [p for p in parts if p.startswith("[State -1")]


def parse_cns_statedefs(cns_text):
    """Return list of (statedef_id_str, block_text) pairs."""
    matches = list(re.finditer(r"(?m)^\[Statedef\s+(-?\d+)\s*\]", cns_text))
    result = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(cns_text)
        result.append((m.group(1), cns_text[start:end]))
    return result


def get_block_value(block):
    m = re.search(r"(?mi)^\s*value\s*=\s*(\d+)", block)
    return m.group(1) if m else None


def get_cns_poweradd(block):
    m = re.search(r"(?mi)^\s*poweradd\s*=\s*(-?\d+)", block)
    return int(m.group(1)) if m else 0


def run_all_checks():
    results = []

    def record(test_id, title, errors):
        ok = len(errors) == 0
        results.append((test_id, title, ok, errors))
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {test_id}: {title}")
        for e in errors:
            print(f"       -> {e}")

    # Load all fighter texts once
    cmds = {}
    cnss = {}
    for slug in FIGHTERS:
        cdir = os.path.join(IKEMEN, "chars", slug)
        cmds[slug] = open(os.path.join(cdir, f"{slug}.cmd"), "r").read()
        cnss[slug] = open(os.path.join(cdir, f"{slug}.cns"), "r").read()

    # AT-01: File presence & zero duplicate [Statedef]s
    errs = []
    for slug in FIGHTERS:
        cdir = os.path.join(IKEMEN, "chars", slug)
        for ext in [".def", ".cmd", ".cns", ".air", ".sff", ".snd"]:
            p = os.path.join(cdir, f"{slug}{ext}")
            if not os.path.isfile(p) or os.path.getsize(p) == 0:
                errs.append(f"{slug}{ext} missing or empty")
        sdefs = [sid for sid, _ in parse_cns_statedefs(cnss[slug])]
        seen = set()
        for sid in sdefs:
            if sid in seen:
                errs.append(f"{slug}.cns duplicate [Statedef {sid}]")
            seen.add(sid)
    record("AT-01", "All 4 fighters exist with zero duplicate [Statedef] blocks", errs)

    # AT-02: Zero stock KFM motion-input ghost commands or legacy special triggers
    errs = []
    for slug in FIGHTERS:
        cmd = cmds[slug]
        for ghost in LEGACY_KFM_COMMANDS:
            if re.search(rf'name\s*=\s*"{re.escape(ghost)}"', cmd) or re.search(rf'command\s*=\s*"{re.escape(ghost)}"', cmd):
                errs.append(f"{slug}.cmd contains legacy KFM ghost command '{ghost}'")
        for blk in parse_cmd_blocks(cmd):
            val = get_block_value(blk)
            if val in LEGACY_KFM_STATES:
                errs.append(f"{slug}.cmd routes to legacy KFM state {val}")
            if val in ("240", "440", "640", "195"):
                errs.append(f"{slug}.cmd still contains legacy fallback/taunt state {val}")
    record("AT-02", "Zero stock KFM ghost commands, fallback kicks, or taunt clashes", errs)

    # AT-03: Locked Ki economy across ground & air specials/ultimates
    expected_costs = {
        "1015": -500,   # Ground R1+Square (Masenko / Spirit Breaking Cannon)
        "1018": -500,   # Air R1+Square
        "3055": -1000,  # Ground R1+Triangle (Super Kamehameha / Big Bang Attack)
        "3056": -1000,  # Air R1+Triangle
        "1116": -500,   # Ground R1+Circle (Super Dragon Flight / Galick Gun)
        "1118": -500,   # Air R1+Circle
        "3060": -2000,  # Ultimate Beam R1+Cross (Father-Son Kamehameha / Final Flash)
        "3500": -1000,  # Transformation
    }
    errs = []
    for slug in FIGHTERS:
        smap = dict(parse_cns_statedefs(cnss[slug]))
        slug_costs = dict(expected_costs)
        slug_costs["3065"] = -2000
        if "gohan" in slug:
            slug_costs["1030"] = -500
        for sid, expected_cost in slug_costs.items():
            if sid not in smap:
                errs.append(f"{slug}.cns missing [Statedef {sid}]")
                continue
            actual = get_cns_poweradd(smap[sid])
            if actual != expected_cost:
                errs.append(f"{slug}.cns [Statedef {sid}] poweradd={actual}, expected {expected_cost}")
        # Verify CMD triggers enforce matching power minimums and 3056 does NOT accept command="a"
        for blk in parse_cmd_blocks(cmds[slug]):
            val = get_block_value(blk)
            if val == "3056" and re.search(r'command\s*=\s*"a"', blk):
                errs.append(f"{slug}.cmd state 3056 still triggers on Cross ('a') instead of Triangle ('y') only")
            if val in ("1015", "1018", "1030", "1116", "1118") and "power >= 500" not in blk:
                errs.append(f"{slug}.cmd state {val} missing 'power >= 500' gate")
            if val in ("3055", "3056") and "power >= 1000" not in blk:
                errs.append(f"{slug}.cmd state {val} missing 'power >= 1000' gate")
            if val in ("3060", "3065") and "power >= 2000" not in blk:
                errs.append(f"{slug}.cmd state {val} missing 'power >= 2000' gate")
            if val in ("1115", "1117") and "power >= 250" not in blk:
                errs.append(f"{slug}.cmd state {val} missing 'power >= 250' gate")
    record("AT-03", "Locked R1 special/ultimate Ki economy verified (ground & air)", errs)

    # AT-04: Strict Circle vs R1+Circle isolation
    errs = []
    for slug in FIGHTERS:
        blocks = parse_cmd_blocks(cmds[slug])
        seen_1116 = seen_1118 = seen_1105 = seen_1106 = False
        for blk in blocks:
            val = get_block_value(blk)
            if val in ("1105", "1106"):
                if val == "1105":
                    seen_1105 = True
                else:
                    seen_1106 = True
                if 'command != "hold_z"' not in blk:
                    errs.append(f"{slug}.cmd standalone Circle state {val} missing command != \"hold_z\"")
            if val in ("1116", "1118"):
                if val == "1116":
                    seen_1116 = True
                else:
                    seen_1118 = True
                if 'command = "hold_z"' not in blk or 'command = "b"' not in blk:
                    errs.append(f"{slug}.cmd R1+Circle state {val} missing hold_z + b requirement")
        for flag, name in [(seen_1105, "1105"), (seen_1106, "1106"), (seen_1116, "1116"), (seen_1118, "1118")]:
            if not flag:
                errs.append(f"{slug}.cmd missing state trigger for {name}")
    record("AT-04", "Standalone Circle strictly isolated from R1+Circle (ground & air)", errs)

    # AT-05: All unmodified face-button normals guard command != "hold_z"
    normal_states = {"200", "210", "230", "400", "410", "430", "600", "610", "630", "800"}
    errs = []
    for slug in FIGHTERS:
        found = set()
        for blk in parse_cmd_blocks(cmds[slug]):
            val = get_block_value(blk)
            if val in normal_states:
                found.add(val)
                if 'command != "hold_z"' not in blk:
                    errs.append(f"{slug}.cmd normal state {val} lacks command != \"hold_z\" guard")
        missing = normal_states - found
        if missing:
            errs.append(f"{slug}.cmd missing normal states: {sorted(missing)}")
    record("AT-05", "All face-button normals & throw block R1 fall-through (command != hold_z)", errs)

    # AT-06: LatchR1OnAnyFacePress prevents Tap-R1 leak on insufficient-Ki R1+Face
    errs = []
    for slug in FIGHTERS:
        smap = dict(parse_cns_statedefs(cnss[slug]))
        st_m2 = smap.get("-2", "")
        if "LatchR1OnAnyFacePress" not in st_m2:
            errs.append(f"{slug}.cns [Statedef -2] missing LatchR1OnAnyFacePress")
        if not re.search(r'command\s*=\s*"hold_z"', st_m2) or not re.search(r'v\s*=\s*23', st_m2):
            errs.append(f"{slug}.cns [Statedef -2] missing var(23) hold_z latch logic")
    record("AT-06", "R1+Face release latch (var(23)=1) prevents Tap-R1 leak on low Ki", errs)

    # AT-07: 5-frame input buffer + zero whiff-cancels
    errs = []
    for slug in FIGHTERS:
        cmd = cmds[slug]
        if not re.search(r"(?m)^command\.buffer\.time\s*=\s*5\b", cmd):
            errs.append(f"{slug}.cmd command.buffer.time is not 5")
        if re.search(r"stateno\s*=\s*200\s*&&\s*time\s*>", cmd):
            errs.append(f"{slug}.cmd still contains stock KFM whiff-cancel (stateno = 200 && time >)")
        if re.search(r"stateno\s*=\s*400\s*&&\s*time\s*>", cmd):
            errs.append(f"{slug}.cmd still contains stock KFM crouch whiff-cancel")
    record("AT-07", "5-frame command buffer active and zero stock whiff-cancels present", errs)

    # AT-08: Transform release latch (var(34)), var(35) vs var(30) separation, RemapPresets complete
    errs = []
    for slug in FIGHTERS:
        cns = cnss[slug]
        cmd = cmds[slug]
        smap = dict(parse_cns_statedefs(cns))
        st_m2 = smap.get("-2", "")
        st_3500 = smap.get("3500", "")
        if "var(34) = 0" not in cmd:
            errs.append(f"{slug}.cmd transform trigger missing var(34) = 0 latch guard")
        if "LatchTransformHold" not in st_3500:
            errs.append(f"{slug}.cns [Statedef 3500] missing LatchTransformHold (var(34)=1)")
        if "ClearTransformLatchOnRelease" not in st_m2:
            errs.append(f"{slug}.cns [Statedef -2] missing ClearTransformLatchOnRelease")
        if "var(35) < 6" not in cmd or "ResetChainSwitch" not in st_m2:
            errs.append(f"{slug} missing var(35) chain counter separation from var(30) CacheScouterPL")
        if "var(30) < 6" in cmd:
            errs.append(f"{slug}.cmd still uses colliding var(30) < 6 chain counter")
        # Check every RemapSprite preset referenced in -2 exists as [RemapPreset <name>]
        defined_presets = set(re.findall(r"(?m)^\[RemapPreset\s+([^\]]+)\]", cns))
        used_presets = {p.strip('"') for p in re.findall(r"(?m)^\s*preset\s*=\s*(\S+)", st_m2)}
        missing_presets = used_presets - defined_presets
        if missing_presets:
            errs.append(f"{slug}.cns missing [RemapPreset] definitions: {sorted(missing_presets)}")
        if len(defined_presets) != 14:
            errs.append(f"{slug}.cns expected 14 RemapPresets, found {len(defined_presets)}")
    record("AT-08", "Transform release latch, var(30)/var(35) separation, and 14 RemapPresets valid", errs)

    # AT-09: Tracked cinematic Explod IDs (3510/3511/3512), [Statedef -2] cleanup, & combo damage scaling
    errs = []
    for slug in FIGHTERS:
        smap = dict(parse_cns_statedefs(cnss[slug]))
        st_m2 = smap.get("-2", "")
        for cname in ("CleanCinematicEye", "CleanCinematicSpeedlines", "CleanCinematicBanner"):
            if cname not in st_m2:
                errs.append(f"{slug}.cns [Statedef -2] missing {cname}")
        if "FormAttackScale" not in st_m2 or "gethitvar(hitcount)" not in st_m2:
            errs.append(f"{slug}.cns [Statedef -2] missing progressive combo damage scaling")
        # Startup tracks the eye strip. The shared shot clears it for dialogue.
        clash = smap.get("3100", "")
        if not re.search(r"type = RemoveExplod\s+trigger1 = time = 0\s+ID = 3510",clash):
            errs.append(f"{slug}.cns struggle did not clear the incoming eye strip")
        if "ID = 3102" not in clash or "ID = 3105" not in clash:
            errs.append(f"{slug}.cns struggle is missing captions or collision")

        for sid in ("730", "3055", "3056", "3060", "3100", "3500"):
            if "ID = 3510" not in smap.get(sid, ""):
                errs.append(f"{slug}.cns [Statedef {sid}] missing tracked eye cut-in ID = 3510")
    record("AT-09", "Tracked cinematic overlays (3510/3511/3512), interrupt cleanup, and combo scaling verified", errs)

    # AT-10: Floor recovery & M4.3b knockdown safety preserved
    errs = []
    for slug in FIGHTERS:
        cns = cnss[slug]
        for key in ("air.gethit.groundlevel", "air.gethit.groundrecover.groundlevel", "air.gethit.trip.groundlevel", "down.bounce.groundlevel"):
            if not re.search(rf"(?m)^{re.escape(key)}\s*=\s*0\b", cns):
                errs.append(f"{slug}.cns {key} is not 0")
        if "stateno != [5000, 5210]" not in cns:
            errs.append(f"{slug}.cns GlobalFloorSafetyClamp missing stateno != [5000, 5210] guard")
    record("AT-10", "Floor recovery safety (groundlevel=0 & knockdown state exclusion) preserved", errs)

    # AT-11: Every command="..." reference in CMD and CNS exists in that fighter's [Command] table
    errs = []
    for slug in FIGHTERS:
        defined_cmds = set(re.findall(r'(?mi)^\s*name\s*=\s*"([^"]+)"', cmds[slug]))
        for label, txt in (("cmd", cmds[slug]), ("cns", cnss[slug])):
            for lineno, line in enumerate(txt.splitlines(), 1):
                code = line.split(";", 1)[0]
                for m in re.finditer(r'command\s*!?=\s*"([^"]+)"', code, re.I):
                    cname = m.group(1)
                    if cname not in defined_cmds:
                        errs.append(f"{slug}.{label}:{lineno} references undefined command '{cname}'")
    record("AT-11", "Zero undefined command references across all fighter CMD and CNS files", errs)

    # AT-12: Phase 2 Fighter Identity Split (Teen Gohan vs. Vegeta distinct kits, cancels, & Ult DNA)
    errs = []
    if cmds["teen_gohan"] == cmds["vegeta"]:
        errs.append("teen_gohan.cmd and vegeta.cmd are still identical")
    for slug in ("teen_gohan", "teen_gohan_ssj"):
        smap = dict(parse_cns_statedefs(cnss[slug]))
        st1015 = smap.get("1015", "")
        st1116 = smap.get("1116", "")
        st3055 = smap.get("3055", "")
        if "type = Projectile" not in st1015 or "ProjID = 1015" not in st1015 or "projanim = 2061" not in st1015 or "ForeheadChargeOrb" not in st1015:
            errs.append(f"{slug} state 1015 is not authentic forehead-pose golden Masenko (2060/2061)")
        if "type = Projectile" in st1116 or "NotHitBy" not in st1116 or "type = HitDef" not in st1116:
            errs.append(f"{slug} state 1116 is not melee invulnerable-startup Super Dragon Flight")
        if "SuperKamehamehaProj" not in st3055 or "projanim = 2063" not in st3055:
            errs.append(f"{slug} state 3055 is not cyan-blue Super Kamehameha (2063)")
        routes = parse_cmd_blocks(cmds[slug])
        for state, button in (("3065", "a"), ("1030", "x")):
            alternate = [b for b in routes if get_block_value(b) == state]
            gates = ('var(40) = 2', 'command = "holdfwd"', 'command = "hold_z"', f'command = "{button}"')
            if len(alternate) != 1 or not all(g in alternate[0] for g in gates):
                errs.append(f"{slug} {state} must be exclusive to SSJ2 forward + R1 + {button}")
        beams = [b for b in routes if get_block_value(b) == "3060"]
        if len(beams) != 1 or 'command = "a"' not in beams[0] or any(k in beams[0] for k in ("holdfwd","p2bodydist","var(40)")):
            errs.append(f"{slug} must keep neutral R1+Cross at any range and form")
        if not any("enemynear, stateno = 3060" in b for b in routes if get_block_value(b) == "3065"):
            errs.append(f"{slug} melee route must yield to a beam response")
    for slug in ("vegeta", "vegeta_ssj"):
        smap = dict(parse_cns_statedefs(cnss[slug]))
        st1015 = smap.get("1015", "")
        st1116 = smap.get("1116", "")
        st3055 = smap.get("3055", "")
        if "type = Projectile" in st1015 or "p1stateno = 1016" not in st1015 or "PointBlankGutCannonExplosion" not in smap.get("1016", ""):
            errs.append(f"{slug} states 1015/1016 are not Spirit Breaking Cannon rushdown combo")
        if "GalickGunProj" not in st1116 or "anim = 1119" not in st1116 or "projanim = 2072" not in st1116:
            errs.append(f"{slug} state 1116 (R1+Circle) is not authentic side-coil Galick Gun (anim 1119 / proj 2072)")
        if "BigBangSphereProj" not in st3055 or "anim = 3051" not in st3055 or "projanim = 2070" not in st3055 or "projhitanim = 2071" not in st3055:
            errs.append(f"{slug} state 3055 (R1+Triangle) is not authentic Super-tier Big Bang Attack (anim 3051 / sphere 2070 / dome 2071)")
        if "p2bodydist x <= 320" not in cmds[slug] or "p2bodydist x > 320" not in cmds[slug]:
            errs.append(f"{slug}.cmd missing distance-triggered dual-DNA Ultimate split (<=320 Pain Rush / >320 Final Flash)")
    record("AT-12", "Phase 2.5 Gohan vs. Vegeta authentic poses, VFX & swapped Big Bang/Galick Gun verified", errs)

    # AT-13: Character-aware Beam Struggle rules, Phase 2.5 AIR actions, Mid-Air Ki Charge (731), & Mid-Air Transform (3500)
    errs = []
    for slug in FIGHTERS:
        cdir = os.path.join(IKEMEN, "chars", slug)
        air_txt = open(os.path.join(cdir, f"{slug}.air"), "r").read()
        for aid in ("1015", "1019", "1116", "1119", "3051", "3061", "2060", "2061", "2063", "2070", "2071", "2072"):
            if f"[Begin Action {aid}]" not in air_txt:
                errs.append(f"{slug}.air missing [Begin Action {aid}]")
        for label, txt in (("cmd", cmds[slug]), ("cns", cnss[slug])):
            if "__CHAR_" in txt or "__MAX_FORM__" in txt or "__BEAM_CLASH" in txt:
                errs.append(f"{slug}.{label} has unresolved template placeholder")
        smap = dict(parse_cns_statedefs(cnss[slug]))
        if "731" not in smap or "value = 731" not in cmds[slug]:
            errs.append(f"{slug} missing Mid-Air / Flight Ki Charge (State 731)")
        if "stateno = 731" not in cmds[slug] or "physics = N" not in smap.get("3500", ""):
            errs.append(f"{slug} missing Mid-Air Transformation support (State 3500 hover + 731 trigger)")
        st_m2 = smap.get("-2", "")
        if "gohan" in slug:
            if "stateno = 1015" not in st_m2 or "stateno = 1116" in st_m2:
                errs.append(f"{slug} [Statedef -2] Beam Struggle must include Masenko (1015) and exclude melee Super Dragon Flight (1116)")
        else:
            if "stateno = 1116" not in st_m2 or "stateno = 1015" in st_m2:
                errs.append(f"{slug} [Statedef -2] Beam Struggle must include Galick Gun (1116) and exclude melee Spirit Breaking Cannon (1015)")
    record("AT-13", "Character-aware Beam Struggle, Phase 2.5 AIR actions, and Mid-Air Ki Charge (731)/Transform verified", errs)

    # AT-14: Phase 2.6 Tap-R1 Disabled, Exact L1 Tap/Tap-Hold State Machine, DBZ Grapple (a+b), & Multi-Round Persistent Damage
    errs = []
    for slug in FIGHTERS:
        cmd = cmds[slug]
        cns = cnss[slug]
        smap = dict(parse_cns_statedefs(cns))
        for blk in parse_cmd_blocks(cmd):
            val = get_block_value(blk)
            if val in ("1115", "1117"):
                errs.append(f"{slug}.cmd still binds Tap-R1 quick blast state {val}")
        if "value = 749" not in cmd or "p2bodydist x <= 165" not in cmd or "p2bodydist x > 165" not in cmd:
            errs.append(f"{slug}.cmd missing range-aware Tap-Then-Hold L1 split (745 <=165 / 749 >165)")
        if "var(38) = 1 && !var(21)" not in cmd or "749" not in smap:
            errs.append(f"{slug} missing L1 Tap-Then-Hold var(38)/var(21) latch or State 749 Ki Blast Deflect")
        if "ArmTapThenHoldOnSecondPress" not in smap.get("-2", "") or "CancelVanishOnSecondPress" not in smap.get("-2", ""):
            errs.append(f"{slug}.cns [Statedef -2] missing Tap-Then-Hold arm / Vanish cancel logic")
        if 'name = "dbz_grapple"' not in cmd or "command = a+x" not in cmd or 'name = "hold_x"' not in cmd or 'name = "hold_a"' not in cmd or "800" not in smap or "810" not in smap or "820" not in smap:
            errs.append(f"{slug} missing dedicated Square+Cross DBZ Grapple (dbz_grapple a+x, hold_x/hold_a kara-cancel + States 800/810/820)")
        if 'command = "hold_x" && command = "a"' not in cmd or 'command = "hold_a" && command = "x"' not in cmd:
            errs.append(f"{slug}.cmd missing 5-frame Square+Cross grapple kara-cancel triggers")
        air_txt = open(os.path.join(IKEMEN, "chars", slug, f"{slug}.air"), "r").read()
        m800 = re.search(r"\[Begin Action 800\].*?(?=\[Begin Action |\Z)", air_txt, re.S)
        m810 = re.search(r"\[Begin Action 810\].*?(?=\[Begin Action |\Z)", air_txt, re.S)
        if not m800 or "Clsn1" not in m800.group(0) or ",19," not in m800.group(0):
            errs.append(f"{slug}.air [Begin Action 800] missing Clsn1 grab hitbox or hands-reaching-out pose 19")
        if not m810 or ",19," not in m810.group(0) or ",20," not in m810.group(0) or ",21," not in m810.group(0) or ",15," in m810.group(0):
            errs.append(f"{slug}.air [Begin Action 810] must use Xenoverse poses 19->20->21 with zero pose 15 ape smash")
        if get_cns_poweradd(smap.get("740", "")) != -250:
            errs.append(f"{slug}.cns State 740 Instant Transmission poweradd must be -250")
        if not re.search(r"(?m)^IntPersistIndex\s*=\s*50\b", cns) or "PersistMatchDamageTier" not in smap.get("-2", ""):
            errs.append(f"{slug}.cns missing IntPersistIndex = 50 or var(50) multi-round persistent damage")
    record("AT-14", "Phase 2.6c Tap-R1 off, 250-Ki Instant Transmission, L1 Tap-Hold, Xenoverse Square+X Grapple (19->20->21) & kara-cancel verified", errs)

    # AT-15: Phase 3 Cinematic Combat Director (Director Ownership var(39), 3510..3515 Zero-Leak Cleanup, & Dedicated Gohan/Vegeta Ultimates)
    errs = []
    for slug in FIGHTERS:
        cns = cnss[slug]
        smap = dict(parse_cns_statedefs(cns))
        st_m2 = smap.get("-2", "")
        air_txt = open(os.path.join(IKEMEN, "chars", slug, f"{slug}.air"), "r").read()
        for cname in ("ReleaseDirectorOwnership", "CleanCinematicLetterbox", "CleanCinematicSpiritOrbs", "CleanCinematicClimax"):
            if cname not in st_m2:
                errs.append(f"{slug}.cns [Statedef -2] missing Phase 3 Director cleanup controller '{cname}'")
        for aid in ("2080", "2081", "2082", "2083", "2084", "2085", "2086", "2087", "2088", "2090", "2091", "2092", "2095", "3060", "3061"):
            if f"[Begin Action {aid}]" not in air_txt:
                errs.append(f"{slug}.air missing Phase 3 cinematic [Begin Action {aid}]")
        st3060 = smap.get("3060", "")
        if "ClaimDirectorOwnership" not in st3060 or "type = Zoom" not in st3060 or get_cns_poweradd(st3060) != -2000:
            errs.append(f"{slug}.cns [Statedef 3060] missing Director ownership, Zoom camera, or exact -2000 Ki")
        if "gohan" in slug:
            if "GokuCelestialSpirit" not in st3060 or "FatherSonBeamProj" not in st3060 or "anim = 2081" not in st3060 or "anim = 2090" not in st3060:
                errs.append(f"{slug} [Statedef 3060] is not dedicated Phase 3 Father-Son Kamehameha (Goku spirit 2081 / banner 2090 / beam 2082)")
        else:
            if "anim = 3061" not in st3060 or "FinalFlashLeftPalmOrb" not in st3060 or "FinalFlashRightPalmOrb" not in st3060 or "FinalFlashBeamProj" not in st3060 or "anim = 2091" not in st3060:
                errs.append(f"{slug} [Statedef 3060] is not dedicated Phase 3 Wide-Arms Final Flash (anim 3061 / twin orbs 2084 / banner 2091 / golden beam 2085)")
            st3065 = smap.get("3065", "")
            st3066 = smap.get("3066", "")
            st3067 = smap.get("3067", "")
            if "ClaimDirectorOwnership" not in st3065 or "anim = 2092" not in st3065 or get_cns_poweradd(st3065) != -2000:
                errs.append(f"{slug} [Statedef 3065] missing Phase 3 Pain Rush Director opener (banner 2092 / -2000 Ki)")
            if "ClimaxVioletGoldBeam" not in st3066 or "ClimaxSkyDomeDetonation" not in st3066 or "DirectorCameraTrack" not in st3066:
                errs.append(f"{slug} [Statedef 3066] missing Phase 3 Pain Rush Violet-Gold Climax / Sky-Dome / Zoom camera")
            if "ExplicitBlitzDamage" not in st3067 or "ExplicitClimaxDamage" not in st3067 or "value = 5050" not in st3067:
                errs.append(f"{slug} [Statedef 3067] missing explicit Pain Rush damage ticks or floor-safe 5050 exit")
    record("AT-15", "Phase 3 Cinematic Combat Director (var(39), 3510..3515 cleanup, Father-Son Kamehameha, Wide-Arms Final Flash, & Pain Rush) verified", errs)

    # VR-01: Protected Custom Scouter Health Meter & Ki Visor SHA-256 unchanged byte-for-byte
    errs = []
    for rel, expected in PROTECTED_HUD_SHA256.items():
        actual = sha256_file(rel)
        if actual != expected:
            errs.append(f"PROTECTED HUD MODIFIED: {rel} sha256={actual} != baseline {expected}")
    record("VR-01", "Protected Custom Scouter Health Meter & Ki Visor (fight.def/fight.sff) SHA-256 exact match", errs)

    # VR-02: Protected Screenpack & Locked Controller Config SHA-256 unchanged byte-for-byte
    errs = []
    for rel, expected in PROTECTED_SCREENPACK_CONFIG_SHA256.items():
        actual = sha256_file(rel)
        if actual != expected:
            errs.append(f"PROTECTED FILE MODIFIED: {rel} sha256={actual} != baseline {expected}")
    # Also verify JoystickConfig[0] exact DualSense button array intact
    cfg = json.load(open(os.path.join(IKEMEN, "save", "config.json"), "r", encoding="utf-8"))
    expected_btns = ["-3", "-4", "-1", "-2", "1", "2", "7", "0", "3", "5", "8", "4", "6", "9"]
    actual_btns = cfg.get("JoystickConfig", [{}])[0].get("Buttons", [])
    if actual_btns != expected_btns:
        errs.append(f"config.json DualSense JoystickConfig[0] changed: {actual_btns}")
    record("VR-02", "Protected Screenpack (system.def/sff) & Locked DualSense config.json SHA-256 exact match", errs)

    passed = sum(1 for _, _, ok, _ in results if ok)
    total = len(results)
    print(f"\nSUMMARY: {passed}/{total} Automated Static & Protected-Asset Regression Checks PASSED.")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(run_all_checks())
