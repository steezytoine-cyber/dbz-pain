"""Check installed attack cels, timing and current remaps without opening IKEMEN."""
from pathlib import Path
import math
import re
import struct
import power_scale
import ultimate_forms
import last_blow
import wave
import io
import awakenings
import ego_reveal
import combat_audio

CHARS = Path(__file__).resolve().parents[1] / "ikemen/chars"
# First active tick (zero based), number of active ticks, total duration.
TIMING = {
    200: (3,5,16), 205: (2,5,15), 208: (3,6,18), 210: (5,7,30), 229: (3,7,19),
    218: (7,9,28), 225: (3,4,16), 230: (4,6,15), 240: (6,8,22),
    600: (3,6,15), 601: (3,6,15), 610: (5,4,17), 630: (4,7,17),
    631: (4,7,17), 640: (5,9,22), 1000: (9,8,28)
}


# Startup, active frames, total on miss. Down keeps the 410 check below.
DIRECTIONAL_TIMING = {
    "vegeta": {
        211: (6,6,31), 212: (5,5,25), 213: (7,6,31), 214: (8,6,34),
        216: (6,6,30), 217: (11,6,38), 219: (5,5,27),
    },
    "teen_gohan": {
        211: (7,5,29), 212: (7,6,29), 213: (6,5,27), 214: (5,5,25),
        216: (5,6,30), 217: (9,6,33), 219: (6,6,29),
    },
}


def verify(slug):
    path = CHARS / slug / slug
    vegeta = slug.startswith("vegeta")
    raw = path.with_suffix(".sff").read_bytes()
    start, count = struct.unpack_from("<II", raw, 36)
    sprites = set()
    portraits = set()
    panels = set()
    data = struct.unpack_from("<I", raw, 52)[0]
    for i in range(count):
        g, j, w, h, x, y = struct.unpack_from("<HHHHhh", raw, start + i*28)
        if g < 2000 and 100 <= j < 120:
            allowed = (400,1400,1900) if vegeta else (200,1200,1700)
            assert g in allowed, (slug,"form pose outside its bank",g,j)
        if g < 2000 and 38 <= j <= 119:
            assert (w,h,x,y) == (400,400,168,310), (slug,g,j)
        if g == 2800:
            assert (w,h) == ((960,300) if j >= 30 else (640,192)), (slug,j)
        if g == 2985 or (g == 2986 and j <= 2):
            assert (w,h,x,y) == (1440,810,720,405), (slug,"Ungraded transformation",g,j)
        if g == 2986 and j > 2:
            assert (w,h,x,y) == (480,270,240,135)
        if g == 2702 and j != 1:
            assert (w,h,x,y) == (1440,810,720,405), (slug,"Unprocessed cut-in",j)
            if j >= 10:
                pos, size = struct.unpack_from("<II", raw, start + i*28 + 16)
                panels.add(raw[data+pos+4:data+pos+size])
        if g == 9000 and j >= 2:
            assert (w,h,x,y) == (100,100,0,0)
            pos, size = struct.unpack_from("<II", raw, start + i*28 + 16)
            portraits.add(raw[data+pos+4:data+pos+size])
        assert (g,j) not in sprites
        sprites.add((g,j))
    banks = sorted(g for g,j in sprites if g < 500 and j == 5)
    assert len(banks) == (5 if vegeta else 3) - slug.endswith("_ssj")
    cns = path.with_suffix(".cns").read_text()
    assert cns.count("ifelse(var(56) >= 30, 960.0, 640.0)") == 2
    forms = 5 if vegeta else 2
    profile = "vegeta" if vegeta else "teen_gohan"
    assert power_scale.strength(profile, forms) in cns
    assert "enemynear, var(52) = [1,6]" in path.with_suffix(".cmd").read_text()
    for state in ((3060,3065,3068) if vegeta else (3060,3065)):
        attack = cns.split(f"[Statedef {state}]")[1].split("[Statedef")[0]
        assert attack.count("guardflag =\n") == attack.count("guardflag = H\n") == 1
        assert attack.count("guard.kill = 1") == 1 and "guard.ctrltime = 28" in attack
        assert attack.count("(enemynear, fvar(12)) - fvar(12)") >= 4
    # No duplicate portraits or poses hiding behind different form IDs.
    assert len(panels) == forms*4
    assert all((2702,form*10+cell) in sprites for form in range(1,forms+1) for cell in range(4))
    assert len(portraits) == forms and all((9000, form+1) in sprites for form in range(1, forms+1))
    assert "source = 9000, 0" in cns and "dest = 9000, 1 + var(40)" in cns
    for group in banks:
        for tier in (0,1000,1500):
            for j in range(38,100):
                assert (group+tier,j) in sprites, (slug,group,tier,j)
                if tier:
                    assert f"{group},{j} = {group+tier},{j}\n" in cns
    intro = cns.split("[Statedef 191]")[1].split("[Statedef")[0]
    assert "type = Explod" not in intro and "anim = 190" in intro
    assert "life = 1295" in cns
    directional = DIRECTIONAL_TIMING["vegeta" if vegeta else "teen_gohan"]
    actions = {}
    for block in path.with_suffix(".air").read_text().split("[Begin Action ")[1:]:
        index = int(block.split("]")[0])
        assert index not in actions, (slug,index)
        tick, active, keys, box = 0, [], [], False
        for line in block.splitlines()[1:]:
            if line.strip().startswith("Clsn1["):
                box = True
            if not re.match(r"^\d+,",line):
                continue
            g,j,_,_,duration = map(int,line.split(",")[:5])
            if g == 400 and 100 <= j < 120:
                assert (g,j) in sprites and 40000 <= index < 46000, (slug,index,g,j)
            if g in (2702,2703,2800,2801,2802,2803,2960,2961,2962) or index % 10000 in (20,21,100,101,102,105,106,107,130,131,132,755,*TIMING,*directional, 215, 410, 605, 1026) or 2357 <= index <= 2360 or 2700 <= index % 10000 <= 2780:
                assert (g,j) in sprites, (slug,index,g,j)
            keys.append((tick,j))
            if box:
                active.extend(range(tick,tick+duration))
                box = False
            tick += duration
        if 2600 <= index <= 2606:
            frames = [line.split(",") for line in block.splitlines() if re.match(r"^\d+,", line)]
            assert len({int(f[1]) for f in frames}) == 8
            assert all(int(f[0]) == 2800 for f in frames)
            assert all(int(f[4]) == 1 for f in frames)
            assert all(float(f[9]) <= 0 for f in frames), "Downward beams need a clockwise angle"
            width = 960 if index == 2606 else 640
            speed = ([35,33,33,0,0,0,42] if vegeta else [37,33,33,37,36,36,40])[index-2600]
            # Distance along the stage must keep pace even when the tail retracts.
            tips = [int(f[2]) + width * float(f[7]) * math.cos(math.radians(float(f[9]))) for f in frames]
            assert all(abs(b-a-speed) < 1.1 for a,b in zip(tips,tips[1:]))
        actions[index] = (tick,active,keys)
    for group in (2800,2810,2820,2830,2840,2850,2860):
        assert all(group+i in actions for i in range(8))
    assert "__STRUGGLE_COLOR__" not in cns
    assert {2600,2601,2602,2606} <= actions.keys()
    if not vegeta:
        assert {2603,2604,2605} <= actions.keys()
        for tier in (0,1000,1500):
            for pose in range(100,119):
                assert (200+tier,pose) in sprites
                assert f"200,{pose} = {200+tier},{pose}\n" in cns
        assert actions[21030][1] == list(range(9,15))
        assert actions[23065][1] == list(range(21,32))
        assert actions[23066][1] == list(range(36,46))
        assert actions[23050][2][2] == (14,118)
        assert actions[2980][0] == actions[2981][0] == actions[2982][0] == 102
        assert actions[2983][0] == 66 and actions[2984][0] == actions[202740][0]
        assert all((2983,i) in sprites for i in range(20))
        assert all((i,1) in sprites for i in range(2100,2105))
        assert "stateno = 3066 && time >= 38 && movehit" in cns
        assert "p2stateno = 3067" in cns and "anim = 23066" in cns
        assert actions[20000][0] == 73
        assert actions[20000][2][0] == (0,100)
        assert actions[20100][2][2] == (2,113)
        assert actions[20755][2] == [(0,110),(13,111)]
        for action in (800,810,1015,1019,3060,3101):
            assert all(pose not in (16,17,19,20,21) for _,pose in actions[20000+action][2])
        assert actions[23060][2][1:4] == [(14,117),(38,116),(42,117)]
        assert all(2930+i in actions for i in range(8))
        assert len({tuple(actions[bank*10000][2]) for bank in range(3 - len(banks), 3)}) == len(banks)
    if vegeta:
        # Damaged actors still draw the same choreography through RemapSprite.
        for tier in (0,1000,1500):
            for pose in range(100,120):
                assert (400+tier,pose) in sprites
                assert f"400,{pose} = {400+tier},{pose}\n" in cns
        assert [k[1] for k in actions[40000][2]] == list(range(100,106))
        assert actions[40003][0] == 19 and not actions[40003][1]
        assert "anim != 40003" in cns and "anim = 40003 && animtime = 0" in cns
        for move in (20,21,100,102,105,755,756,757,768,200,205,210,230,240,600,3066):
            ticks,active,keys = actions[40000+move]
            if move == 3066:
                assert ticks == 18 and (4,40) in keys and (10,43) in keys
            else:
                assert (ticks,active) == actions[30000+move][:2], (slug,move)
            assert keys != actions[30000+move][2], (slug,"shared movement",move)
        assert actions[40210][2][-1] == (26,100)
    expected = dict(TIMING)
    expected.update(directional)
    expected[215] = (4,4,22) if vegeta else (3,6,19)
    expected[410] = (5,6,21) if vegeta else (4,4,20)
    for bank in sorted({0, *(group // 100 for group in banks)}):
        base = bank*10000
        poses = {tuple(j for tick,j in actions[base+n][2] if tick in actions[base+n][1])
                 for n in (*directional, 210, 410)}
        assert len(poses) == 9, (slug, bank, "Repeated Triangle contact animation")
        ssj2 = not vegeta and base == 20000
        for action, (first,length,total) in expected.items():
            if ssj2 and action in (200,205):
                first = {200:2,205:1}[action]
            ticks,active,keys = actions[base+action]
            assert ticks == total and active == list(range(first,first+length)), (slug,bank,action,ticks,active)
            if action in (600,601,610,630,631):
                assert all(j >= 38 for _,j in keys), (slug,bank,action)
        for action in (200,205,208,225,600,601,229,230,630,631):
            _, active, keys = actions[base+action]
            kicks = action in (229,230,630,631)
            for tick, pose in keys:
                if tick in active:
                    assert pose in ({54,55,56,61,62,63,69} if kicks else {39,40,42,43,51,52,53,64,65,66}), (slug,action,pose)
        # Charge and release must keep their existing gameplay ticks across forms.
        transform = actions[base+3500][2]
        assert len(transform) >= 4 and transform[3] == (14,14) and actions[base+3500][0] == 38
        assert transform[2][1] == (18 if vegeta else 3)
        charge = 3061 if vegeta else 3060
        assert (44 if vegeta else 38, 116 if ssj2 else 17 if not vegeta and (bank == 1 or slug.endswith("_ssj")) else 13) in actions[base+charge][2]
        assert actions[base+charge][0] == (96 if vegeta else 88)
        assert ((11,13) in actions[base+1119][2] if vegeta else (12,118 if ssj2 else 17) in actions[base+1015][2])
        if vegeta:
            keys = dict(actions[base+1026][2])
            assert [keys[t] for t in range(3,32,4)] == [65,64,61,39,42,71,66,16]
    if not vegeta:
        ultimate_forms.validate()
        assert all((2086,i) in sprites for i in (1,2))
        assert all((g,2) in sprites for g in (2100,2104))
        assert all(actions[i][0]==168 for i in range(2742,2746))
        assert "projanim = ifelse(var(40) = 2,2082,2097-var(40))" in cns
        for charge in ("Forehead charge", "SideCoilCoreOrb", "Charge in the extended right palm"):
            assert "postype = p1" in cns.split(", " + charge + "]")[1].split("[State ")[0]
        for marker in ("GokuCelestialSpirit", "FatherSonBanner", "Winning call", "Spirit]", "Declaration"):
            block = cns.split(", "+marker,1)[1].split("[State ",1)[0]
            assert "var(40) = 2" in block, (slug,marker)
        for i in (2700,102700,2740,102740,2742,2743,2744,2745):
            block = path.with_suffix(".air").read_text().split(f"[Begin Action {i}]")[1].split("[Begin Action")[0]
            assert not re.search(r"(?m)^2702,(?:2|3|12|13|22|23),",block), (slug,i)
    # Every branch of the director references live art and ends at the pause boundary.
    for base, length in [(2740,180 if vegeta else 168)] + ([(2750,102)] if vegeta else []):
        assert actions[base][0] == actions[base+1][0] == length
        assert f"anim = {base} + var(40)*100000\n" in cns
        assert f"time = {length}\nmovetime = 0" in cns
        assert actions[base+20][0] == 66 and actions[base+23][0] == 96
        if base == 2750:
            for i in range(len(banks)):
                assert actions[base+2+10000*i][0] == length
    assert cns.index("[State 3500, AdvanceForm]") < cns.index("[State 3500, Form reveal]")
    assert "time = " + awakenings.hold(vegeta) + "\nmovetime = 0" in cns
    if vegeta:
        assert "max(0, var(57)-life)" in cns and "var(58) > 0 && var(42) < 8" in cns
        assert "AILevel > 0 && var(40) = 5 && var(59) > 0 && ctrl" in cns
    assert "anim = 2790 + var(40)" in cns and "2700 + var(40)*100000" in cns
    for form in range(1,forms+1):
        hold = {1:120,5:ego_reveal.HOLD}.get(form,60) if vegeta else (220 if form == 2 else 60)
        assert actions[2790+form][0] == actions[2780+form][0] == hold
        if vegeta and form in (1,5):
            assert all((2986,i) in sprites for i in range(3+len(ego_reveal.TIMES)))
            assert (ego_reveal.CUT,ego_reveal.RASTER) in actions[2785][2]
            assert actions[ego_reveal.RECEIVE][0] == ego_reveal.CUT
            assert "anim = 2994 + (enemynear, var(41))" in cns
            assert "triggerall = time = 14 && var(40) = 5 && numenemy" in cns
            assert all((t,3+ego_reveal.TIMES.index(src)) in actions[2795][2] for t,src in ego_reveal.CUTS)
            assert all((2987,i) in sprites for i in range(4))
            assert "2987,1," in path.with_suffix(".air").read_text().split("[Begin Action 2995]")[1].split("[Begin Action")[0]
            assert "facing = ifelse(var(40) = 5,1,facing)" in cns
        elif not vegeta and form == 2:
            assert all((2985,i) in sprites for i in range(len(awakenings.GOHAN)))
            assert [j for _,j in actions[2792][2]] == list(range(len(awakenings.GOHAN)))
        else:
            assert (20,10*form+1) in actions[2790+form][2]
        if vegeta or form == 2:
            assert (60,10*form+2) in actions[2740+100000*form][2]
        else:
            assert (60,0) in actions[102740][2]
        assert actions[2740+100000*form][0] == (180 if vegeta else 168)
        winner = actions[2700+100000*form]
        assert winner[0] == 138 and (4,10*form) in winner[2]
        assert ((24,10*form+2) if vegeta else (50,11 if form == 1 else 23)) in winner[2]
        if vegeta:
            assert (60,2 if form == 5 else 10*form+3) in actions[2750+100000*form][2]
            assert actions[2750+100000*form][0] == 102
    if vegeta:
        assert actions[2962][0] == actions[2964][0] == 180
        assert actions[2963][0] == 66 and actions[2961][0] == 24
        assert (60,1) in actions[2962][2]
        assert "2962,2," in path.with_suffix(".air").read_text().split("[Begin Action 502750]")[1].split("[Begin Action")[0]
        assert all((i,1) in sprites for i in range(2100,2105))
        assert "projhittime(3068)" in cns and "projanim = 2960" in cns
        assert actions[43068][0] == 101
        assert "value = 3068" in path.with_suffix(".cmd").read_text()
        for a in (2620,2621,2622):
            assert actions[a][0] == actions[a+20][0] == actions[a-20][0]
    assert actions[2700][0] == 138 and actions[2703][0] == 168
    assert "projhittime(3060)" in cns and "[Statedef 3107]" in cns
    assert "value = 768" in path.with_suffix(".cmd").read_text()
    assert "__MATCHUP__" not in cns and "[State 3100, Address " in cns
    assert "enemynear, name =" in cns and 2721 in actions
    data = path.with_suffix(".snd").read_bytes()
    count, pos = struct.unpack_from("<II",data,16)
    clips = set()
    for _ in range(count):
        nxt, size, group, idx = struct.unpack_from("<IIII",data,pos)
        if group == 9510:
            assert idx not in clips and size > 44 and data[pos+16:pos+20] == b"RIFF"
            assert pos+16+size <= len(data)
            clips.add(idx)
        pos = nxt
    # Every defender must be able to supply the current form on either side.
    for offset in range(len(banks) + int(slug.endswith('_ssj'))):
        assert actions[2992 + offset*10000][0] == last_blow.TOTAL
    if not vegeta:
        assert set(i for g,i in sprites if g==2990) == set(range(len(last_blow.TIMES)))
        for n in (2990,2991):
            assert actions[n][0] == last_blow.TOTAL
        assert max(last_blow.TIMES) < 69.5
        assert "enemynear, life <= 0" in cns and "anim = 2992 + (enemynear, var(41))" in cns
        assert "projhittime(3060) = [0,1] && (enemynear, movetype = H)" in cns
    # Keep the audio in both the base and alternate fighter archives.
    for i in range(len(banks)):
        strike = actions[ego_reveal.STRIKE+i*10000]
        assert strike[0] == ego_reveal.CUT and (ego_reveal.HIT,40) in strike[2]
    bank = dict(combat_audio.samples(data))
    if vegeta:
        assert bank[9520,39] == (CHARS.parents[1]/'assets/aftermath/vegeta_ego.wav').read_bytes()
        with wave.open(io.BytesIO(bank[9520,39])) as cue:
            assert cue.getframerate() == 24000 and cue.getnframes() == ego_reveal.HOLD*400
    if not vegeta:
        for index,ticks in [(8,189),(10,last_blow.TOTAL)]:
            with wave.open(io.BytesIO(bank[9510,index])) as cue:
                assert cue.getframerate()==24000 and cue.getnframes()==ticks*400
    for group, size in ((9520, 49), (9521, 8), (9522, 15)):
        for index in range(size):
            assert len(bank[group, index]) > 44, (slug, group, index)
    for state in (200, 400, 430, 410, 610, 1105, 1015, 3055, 3060):
        block = cns.split(f"[Statedef {state}]")[1].split("[Statedef ")[0]
        assert "hitsound = S9520," in block, (slug, state)
    assert {0,2,3,4,6,8} <= clips
    if vegeta:
        assert {5,7,9} <= clips
    for arena in ("rocky_wasteland","sunset_overpass"):
        stage = CHARS.parent / "stages" / arena
        layout = stage.with_suffix(".def").read_text()
        assert layout.count("[BG Ruins]") == 1 and "sctrlid = 8710" in layout
        archive = stage.with_suffix(".sff").read_bytes()
        start, count = struct.unpack_from("<II",archive,36)
        ids = {struct.unpack_from("<HH",archive,start+i*28) for i in range(count)}
        assert {(2,0),(2,1)} <= ids
    print(slug, len(banks)*3, "art banks and", len(expected)*len(banks), "attack timelines passed")


if __name__ == "__main__":
    for fighter in ("teen_gohan","teen_gohan_ssj","vegeta","vegeta_ssj"):
        verify(fighter)
