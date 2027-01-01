"""Hit-confirmed cutaways and round-scoped arena damage for IKEMEN GO."""
from pathlib import Path
import io
import math
import random
import struct
import subprocess
import tempfile
import wave
import rivals
import destruction
import cell_games
import awakenings
import last_blow

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "aftermath"
FORMS = ROOT / "assets" / "forms"
STAGES = ("rocky_wasteland", "sunset_overpass")
TRACKS = {"rear": (0,13), "front": (13,13), "vista": (26,20),
          "ash": (46,12), "burst": (58,2), "wind": (60,13)}

STAGE_LAYER = """
[BG Ruins]
type = parallax
id = 8710
spriteno = 2, 0
start = 0, 620
delta = 0.65, 0.85
xscale = 1, 1.16
yscalestart = 100
mask = 0

[BG Cinders]
type = normal
id = 8710
spriteno = 2, 1
start = 0, 0
delta = 0.94, 0.86
velocity = -0.73, -1.49
tile = 1, 1
mask = 1
trans = addalpha
alpha = 178, 256
"""

STAGE_SWITCH = """
[BGCtrlDef Damage]
ctrlid = 8710

[BGCtrl Ruined]
type = visible
sctrlid = 8710
time = 0, 9999999
value = 0
"""


def stage(text):
    if "[BG Ruins]" in text:
        return text
    return text.replace("[BG Distant Dust]", STAGE_LAYER + "\n[BG Distant Dust]") + STAGE_SWITCH


# Counted at 60 Hz. Pause only after the shared 12-tick response window.
HOLD = {"g": 168, "v": 180, "r": 102}
AFTER = 66


def windup(vegeta, rush=False, sphere=False):
    blows = rush and not vegeta
    duration = HOLD["r" if rush else "v" if vegeta else "g"]
    action = 2750 if rush else 2740
    # The world, combat clock and both player inputs resume together.
    pose = f"""
[State 3065, Rush anticipation]
type = Explod
trigger1 = time = 14
trigger1 = {1 if blows else "var(40) = 0"}
anim = {"2982" if blows else "2752 + var(41)"}
id = 8722
postype = left
pos = 640,360
facing = facing
supermovetime = 240
removetime = -2
sprpriority = 34
ontop = 1
ownpal = 1
""" if rush else ""
    if not vegeta and not rush:
        pose = """
[State 3060, Solo charge silhouette]
type = Explod
trigger1 = time = 14 && var(40) < 2
anim = 2742 + var(40)
ID = 8722
postype = left
pos = 640,360
facing = facing
supermovetime = 240
removetime = -2
sprpriority = 34
ontop = 1
ownpal = 1

[State 3060, Solo charge light]
type = Explod
trigger1 = time = 14 && var(40) < 2
anim = 2744 + var(40)
ID = 8723
postype = left
pos = 640,360
facing = facing
supermovetime = 240
removetime = -2
sprpriority = 35
ontop = 1
ownpal = 1

[State 3060, SSJ Masenko call]
type = PlaySnd
trigger1 = time = 14 && var(40) = 1
value = 9521, 5
channel = 15
"""
    return f"""
[State 3060, End the small eye insert before the full-screen portrait]
type = RemoveExplod
trigger1 = time = 14
id = 3510

[State 3060, Clear my label]
type = RemoveExplod
trigger1 = time = 14
id = 2250

[State 3060, Clear opponent label]
type = RemoveExplod
trigger1 = time = 14 && numenemy
redirectid = enemynear, id
id = 2250

[State 3060, Cinematic charge]
type = SuperPause
trigger1 = time = 14
time = {duration}
movetime = 0
darken = 0
p2defmul = 1
anim = -1
endcmdbuftime = 3

[State 3060, Charge plate]
type = Explod
trigger1 = time = 14
anim = {"2980" if blows else "2962" if sphere else str(action)+" + var(40)*100000"}
id = 8720
postype = left
pos = 640,360
facing = facing
supermovetime = 240
removetime = -2
sprpriority = 33
ontop = 1
ownpal = 1

{pose}
[State 3060, Wind pressure]
type = Explod
trigger1 = time = 14
anim = {"2981" if blows else "2964" if sphere else action+1 if vegeta else "ifelse(var(40) = 2,2984,2741)"}
id = 8721
postype = left
pos = 640,360
facing = facing
supermovetime = 240
removetime = -2
sprpriority = 35
ontop = 1
ownpal = 1

[State 3060, Gathering energy]
type = PlaySnd
trigger1 = time = 14
value = 9510, {7 if rush else 6}
channel = 14
volumescale = 23

[State 3060, Declaration]
type = PlaySnd
trigger1 = time = 14
trigger1 = {"0" if sphere or blows else "var(40) != 5" if rush else "1" if vegeta else "var(40) = 2"}
value = 9510, {9 if rush else 8}
channel = 15
"""


def impact(vegeta):
    contact = "projhittime(3060) = [0,1] || (stateno = 3105 && time = 5 && var(53))"
    if vegeta:
        contact += " || projhittime(3068) = [0,1] || (stateno = 3066 && time = 92 && (enemynear, stateno = 3067))"
    else:
        contact = contact.replace("projhittime(3060) = [0,1]", "(projhittime(3060) = [0,1] && (var(40) != 2 || projhittime(3060) = 1))")
        contact += " || (stateno = 3066 && time >= 38 && movehit)"
    layers = []
    for i, name in enumerate(("Sky and landscape", "Spirit", "Form", "Blast and cinders")):
        if i == 1 and vegeta:
            continue
        anim = str(2700+i)
        if i == 0:
            anim += " + var(40)*100000"
        if i == 2:
            anim += " + var(41)"
        condition = ""
        if i in (0,3):
            anim = f"ifelse(stateno = 3105, {anim}, {2760+i} + ifelse(stateno = 3066, 10, 0))"
        else:
            # Only the winner of a struggle still needs a character shot.
            condition = " && stateno = 3105"
        if not vegeta and i == 1:
            condition += " && var(40) = 2"
        if vegeta and i == 0:
            anim = f"ifelse(stateno = 3068 || (stateno = 3066 && var(40) = 5), 2963, {anim})"
        if not vegeta and i == 0:
            anim = f"ifelse(stateno = 3066, 2983, {anim})"
        if not vegeta and i == 3:
            condition += " && stateno != 3066"
        layers.append(f"""
[State -2, {name}]
type = Explod
trigger1 = var(51) = 1{condition}
anim = {anim}
ID = {8711+i}
postype = left
pos = 640, 360
facing = facing
pausemovetime = 180
supermovetime = 180
removetime = -2
sprpriority = {29+i}
ontop = 1
ownpal = 1
ignorehitpause = 1
""")
    return f"""
[State -2, Reset the arena during introductions]
type = ModifyBGCtrl
trigger1 = roundstate < 2 && teamside = 1 && !ishelper
id = 8710
value = 0

[State -2, Arm on release]
type = VarSet
trigger1 = roundstate < 2 || (stateno = 3060 && time <= 1)
trigger2 = (stateno = 3066 || stateno = 3068 || stateno = 3100) && time <= 1
v = 51
value = 0

{"" if vegeta else last_blow.trigger()}
[State -2, First clean hit only]
type = VarSet
triggerall = roundstate >= 2 && !ishelper && !var(51)
trigger1 = {contact}
v = 51
value = 1
ignorehitpause = 1

[State -2, Clear ability label]
type = RemoveExplod
trigger1 = var(51) = 1
id = 3512
ignorehitpause = 1

[State -2, Break the arena]
type = ModifyBGCtrl
trigger1 = var(51) = 1
id = 8710
value = 1
ignorehitpause = 1

[State -2, Keep system callouts out of the insert]
type = AssertSpecial
trigger1 = var(51) = 1 || numexplod(8711) || numexplod(8720) || ((stateno = 3060 || stateno = 3065 || stateno = 3068 || stateno = 3500) && time = 14)
flag = nobardisplay
ignorehitpause = 1

[State -2, Hide the other player's power tag during the insert]
type = RemoveExplod
trigger1 = var(51) = 1 && numenemy
redirectid = enemynear, id
ID = 2250
ignorehitpause = 1

[State -2, Hold both players during the shot]
type = Pause
trigger1 = var(51) = 1
time = ifelse(stateno = 3105, 138, {AFTER})
movetime = 0
pausebg = 0
endcmdbuftime = 3
ignorehitpause = 1

[State -2, Impact sound]
type = PlaySnd
trigger1 = var(51) = 1
value = 9510, ifelse(stateno = 3105, 0, 2)
channel = 14
volumescale = ifelse(stateno = 3105, 22, 42)
ignorehitpause = 1

[State -2, Winning call]
type = PlaySnd
trigger1 = var(51) = 1 && stateno = 3105{" && var(40) = 2" if not vegeta else ""}
value = 9510, 4
channel = 15
ignorehitpause = 1

{"".join(layers)}
[State -2, Lock out the remaining projectile hits]
type = VarSet
trigger1 = var(51) = 1
v = 51
value = 2
ignorehitpause = 1
"""


def actions(lines, vegeta, banks):
    """Independent windup, clean hit, and struggle victory shots."""
    def action(n):
        lines.append(f"\n[Begin Action {n}]")

    def frame(group, index, ticks, scale=2.68, x=0, y=0, blend=""):
        if group == 2702 and index != 1:
            scale *= 1672/1440
        lines.append(f"{group},{index}, {x},{y}, {ticks}, ,{blend}, {scale:.4f},{scale:.4f}")

    last_blow.actions(action,frame,banks,vegeta)
    awakenings.ego_reveal.strikers(action,frame,banks,vegeta)
    if vegeta:
        destruction.actions(lines)
    else:
        cell_games.actions(action,frame)
    rivals.actions(lines, "vegeta" if vegeta else "teen_gohan")

    # Form IDs and pose banks are deliberately separate. Vegeta shares
    # bank 100 across both golden forms but has different cut-in drawings.
    forms = range(1,6 if vegeta else 3)
    for form in forms:
        if awakenings.custom(action,frame,vegeta,form):
            continue
        action(2790+form)
        frame(2700,59,2)
        for i in range(9):
            frame(2702,10*form,2,0.80+0.025*i,-10*i,3*i)
        for i in range(20):
            u = i/19
            z = (1-u)**3
            # Settle from the eyes to the entire silhouette.
            frame(2702,10*form+1,2,0.78+0.32*z,0,round(104*z))
        action(2780+form)
        for i in range(30):
            frame(2703,10*form+i%10,2)

    # Solo arts hold on the actual attack pose, with separate gathering light.
    # The shared plates in 2702/2,3,12,13 all contain the father's silhouette.
    if not vegeta:
        for form in (0,1):
            bank = banks[form][1]
            action(2742+form)
            frame(2702,1,60)
            for i in range(36):
                u = 1 - (1-i/35)**3
                z = 4.0 - 1.42*u
                x = -45 if form else 18
                y = round((224 if form else 190)*z)
                frame(bank,16 if form else 4,3,z,x,y+(i%3-1)*2)
            action(2744+form)
            frame(2702,1,60)
            for i in range(36):
                u = 1 - (1-i/35)**3
                z = 4.0 - 1.42*u
                x = (-45 if form else 18) + (19 if form else -38)*z
                y = (-6 if form else 19)*z
                frame(2802,(0 if form else 10)+i%8,3,
                      .33+1.29*(i/35)**2, round(x), round(y), "AS225D210")

    def focus(form):
        if not vegeta and form < 2:
            for i in range(21):
                frame(2702,11 if form else 0,2,.78+.006*i,-i,0)
            return
        for i in range(21):
            frame(2702,10*form+(3 if form and not vegeta else 2),2,0.78+0.105*(1-(1-i/20)**2),-i,0)

    for rush in range(2 if vegeta else 1):
        group = 2700 + rush
        kind = "r" if rush else "v" if vegeta else "g"
        duration = HOLD[kind]
        # Start on an ink portrait. Gohan pulls out from the spirit to the
        # shared pose. Vegeta holds the two charges apart, then compresses.
        for form in (0,*forms):
            action(2740+10*rush+form*100000)
            if not vegeta and form == 2:
                # The hand tightens, then the camera pulls out to reveal the spirit.
                for i in range(10):
                    frame(2702,21,3,0.8+0.025*i,0,4*i)
                for i in range(10):
                    frame(2702,20,3,1.07+0.035*i,-143-i*16,54+7*i)
                for i in range(36):
                    t = min(1,i/27)
                    ease = t*t*(3-2*t)
                    frame(2702,22,3,1.48-0.68*ease,round(-391*(1-ease)),round(-106*(1-ease)))
                continue
            frame(group,58,3)
            frame(group,59,3)
            for i in range(18):
                f = i/17
                frame(2702,10*form,3,0.78+0.31*f,round(-158*f),0 if vegeta else round(76*f))
            if rush:
                for i in range(14):
                    if form == 5:
                        frame(2962,2,3,0.91+0.016*i,-6*i,2*i)
                    elif form:
                        frame(2702,10*form+3,3,0.78+0.018*i,-8*i,2*i)
                    else:
                        frame(group,i%13,3)
            else:
                for i in range((duration-60)//3):
                    u = i/((duration-60)//3-1)
                    ease = u*u*(3-2*u)
                    if vegeta:
                        frame(2702,10*form+2,3,0.78+0.24*ease,round(-48*ease),round(48*ease))
                    else:
                        frame(2700,i%13,3)
        action(2741+10*rush)
        frame(2702,1,60)
        for i in range((duration-60)//3):
            frame(group,60+(i%13),3)
        # A rush pose is sandwiched between the streaks and flying rubble.
        if rush:
            for offset, bank in banks:
                action(2752+offset)
                frame(2702,1,60)
                for i in range(14):
                    frame(bank,(38,64,92,39)[i//4],3,3.2+i*0.052,-260+10*i,474+i*5)
        action(2760+10*rush)
        frame(group,58,3)
        for i in range(20):
            frame(group,26+i,3)
        frame(group,59,3)
        action(2763+10*rush)
        frame(2702,1,AFTER-6)
        for i in range(12):
            frame(group,46+i,3)
        if rush:
            continue
        # The winner of a shared struggle did not play a solo introduction.
        base = 2700
        lead = 66 if vegeta else 24
        for form in (0,*forms):
            action(base+100000*form)
            frame(group,58,2)
            frame(group,59,2)
            for i in range(10):
                # A held ink drawing with a camera push toward the eyes.
                zoom = 0.78 + (0.036 if vegeta else 0.028) * i
                frame(2702,10*form,2,zoom,-18*i,8*i if not vegeta else 0)
            if vegeta:
                focus(form)
            for i in range(13):
                frame(group,i,2)
            if not vegeta:
                focus(form)
            for i in range(20):
                frame(group,26+i,2)
            frame(group,59,2)
            frame(group,58,4)

        if not vegeta:
            action(base+1)
            frame(2702,1,lead)
            for i in range(13):
                frame(2081,0,2,2.02+i*0.017,-452+3*i,383+i*4,"AS196D225")

        for offset, bank in banks:
            action(base+2+offset)
            frame(2702,1,lead)
            for i in range(13):
                if vegeta and i < 3:
                    pose = 18
                    frame(bank,pose,2,3.55,-186+8*i,523)
                else:
                    shake = (0,-4,5,-2)[i%4]
                    frame(bank,13 if vegeta or not bank else 116 if bank == 200 else 17,2,3.69+i*0.024,-202+3*i,525+i*3+shake)

        action(base+3)
        frame(2702,1,lead)
        for i in range(13):
            frame(group,13+i,2)
        frame(2702,1,40 if vegeta else 82)
        for i in range(12):
            frame(group,46+i,3)


def impact_sound(kind, duration=None):
    """Original non-musical effects with transients at the three camera cuts."""
    rate = 24000
    rng = random.Random(67)
    out = bytearray()
    bass = air = 0.0
    extra = duration/60-1.5 if duration else 0.7
    for i in range(int((2+extra)*rate)):
        t = i/rate
        noise = rng.uniform(-1,1)
        bass += (noise-bass)*0.035
        air += (noise-air)*0.32
        value = 0.0
        for start, decay, strength in ((0,19,0.85), (0.40,5,0.6), (0.86+extra,4,0.72), (1.5+extra,7,1.0)):
            dt = t-start
            if 0 <= dt <= 0.65:
                kick = math.sin(2*math.pi*(38*dt+1.25*(1-math.exp(-dt*94))))
                value += strength*math.exp(-decay*dt)*(kick*0.46+air*0.78+bass*3)
        if 0.28 < t < 1.51+extra:
            f = (t-0.28)/(1.23+extra)
            sweep = (0.8 if kind == "g" else 1.2)*f
            value += (air*0.44+bass*1.45)*math.sin(f*math.pi)
            value += (noise-air)*0.15*f*f
            value += math.sin(750*sweep+1300*sweep*sweep)*0.058*math.sin(f*math.pi)
            if kind == "r" and int(t*24)%3 == 0:
                value += air*0.35
        out.extend(struct.pack("<h",round(25300*math.tanh(value))))
    buffer = io.BytesIO()
    with wave.open(buffer,"wb") as snd:
        snd.setparams((1,2,rate,0,"NONE","not compressed"))
        snd.writeframes(out)
    return buffer.getvalue()


def lead_in(wav, ticks):
    with wave.open(io.BytesIO(wav)) as source:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as dest:
            dest.setparams(source.getparams())
            dest.writeframes(bytes(800*ticks)+source.readframes(source.getnframes()))
        return buf.getvalue()


def father_son_call(gohan, father):
    """Sequence two approved takes inside one paused cinematic, at 60 Hz."""
    def pcm(clip):
        with wave.open(io.BytesIO(clip)) as src:
            if src.getparams()[:3] != (1, 2, 24000) or not src.getnframes():
                raise ValueError("Expected nonempty mono 24 kHz PCM16 dialogue")
            return src.readframes(src.getnframes())

    # Move tick 14 starts the freeze. The shot leaves the hand on tick 38.
    # Shorten only the quiet pre-roll in the current take if the reply needs it.
    first = pcm(gohan)
    reply = pcm(father)
    end = (HOLD["g"] + 38 - 14 - 3) * 800
    excess = len(first) + 3 * 800 + len(reply) - end
    if excess > 0 and excess <= 30 * 800:
        prefix = struct.unpack(f"<{excess//2}h", first[:excess])
        if max(map(abs, prefix)) < 128:
            first = first[excess:]
    if len(first) + 3 * 800 + len(reply) > end:
        raise ValueError("Trim dialogue before mixing to avoid overlap at release")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as dst:
        dst.setparams((1,2,24000,0,"NONE","not compressed"))
        dst.writeframes(first + bytes(end-len(first)-len(reply)) + reply)
    return buf.getvalue()


def update_sound(path, sounds):
    data = path.read_bytes()
    count, pos = struct.unpack_from("<II",data,16)
    result = bytearray(data[:pos])
    clips = []
    for _ in range(count):
        nxt, length, group, idx = struct.unpack_from("<4I",data,pos)
        if group != 9510:
            clips.append((group,idx,data[pos+16:pos+16+length]))
        pos = nxt
    clips.extend((9510,i,wav) for i,wav in sorted(sounds.items()))
    struct.pack_into("<I",result,16,len(clips))
    for g,j,clip in clips:
        result.extend(struct.pack("<4I",len(result)+16+len(clip),len(clip),g,j))
        result.extend(clip)
    path.write_bytes(result)


def bake(replace, prebuilt=None):
    """Rebuild from checked-in art and generated pixel effects, keeping old sprites."""
    with tempfile.TemporaryDirectory(prefix="pain-finish-") as tmp:
        folder = Path(tmp)
        fx = prebuilt or folder
        if not prebuilt:
            awakenings.compile_cinema(ROOT/"tools",folder,"finisher_fx.swift",folder/"fx")
            art = [p for slug in rivals.ROSTER for p in sorted(ART.glob(slug+"*.png"))]
            art.extend(sorted(FORMS.glob("*.png")))
            subprocess.run([str(folder/"fx"),str(folder),*map(str,art)],check=True)

        def sprite(g, j, path, x=240, y=135):
            return dict(grp=g,idx=j,path=path,ax=x,ay=y)

        for slug in STAGES:
            plate = folder / (slug+".png")
            subprocess.run(["sips","-z","1238","2200",str(ART/plate.name),"--out",str(plate)],
                           stdout=subprocess.DEVNULL,check=True)
            stage_path = ROOT/"ikemen/stages"/slug
            stage_def = stage_path.with_suffix(".def")
            text = stage_def.read_text()
            if "[BG Ruins]" in text:
                text = text[:text.index("[BG Ruins]")].rstrip()+"\n\n"+text[text.index("[BG Distant Dust]"):].split("[BGCtrlDef Damage]")[0].rstrip()+"\n"
            stage_def.write_text(stage(text))
            replace(stage_path.with_suffix(".sff"),[sprite(2,0,plate,1100,965),
                                                    sprite(2,1,fx/"embers.png")])
        subprocess.run(["swiftc","-module-cache-path",str(folder/"modules"),
                        str(ROOT/"tools/banter.swift"),"-o",str(folder/"card")],check=True)
        for slug,kinds in (("teen_gohan","g"),("vegeta","vr")):
            sprites = [sprite(2702,0,fx/("arcade-"+slug+".png"),720,405),sprite(2702,1,fx/"clear.png")]
            if slug == "vegeta":
                sprites.extend(destruction.sprites(fx))
            sprites.append(sprite(2702,2,fx/("arcade-"+slug+"_focus.png"),720,405))
            if slug == "teen_gohan":
                sprites.extend(cell_games.sprites(fx))
                sprites.append(sprite(2702,3,fx/"arcade-teen_gohan_charge.png",720,405))
            for form in range(1,6 if slug=="vegeta" else 3):
                for cell in range(4):
                    sheet = fx/f"arcade-{slug}-{form}-{cell}.png"
                    sprites.append(sprite(2702,10*form+cell,sheet,720,405))
                for i in range(10):
                    sprites.append(sprite(2703,10*form+i,fx/f"surge-{form}-{i}.png"))
            # Both definitions expose all the shared energy actions, including
            # the other fighter's colours, for custom states and mirror matches.
            for i in range(8):
                sprites.append(sprite(2803,i,fx/f"ki-2803-{i}.png",220,210))
                for palette in range(6):
                    index = 10*palette+i
                    for group in (2800,2801,2802):
                        x,y = (0,150 if palette>=3 else 96) if group==2800 else (200,180)
                        sprites.append(sprite(group,index,fx/f"ki-{group}-{index}.png",x,y))
            for group,kind in enumerate(kinds,2700):
                for name,(first,count) in TRACKS.items():
                    for i in range(count):
                        sprites.append(sprite(group,first+i,fx/f"{kind}-{name}-{i}.png"))
            sounds = {0:impact_sound(kinds[0]),2:impact_sound(kinds[0],AFTER)}
            sounds[4] = (ART/(slug+"_finish.wav")).read_bytes()
            if slug == "vegeta":
                sounds[5] = (ART/"vegeta_rush.wav").read_bytes()
            for i,k in enumerate(kinds):
                sounds[6+i] = impact_sound(k,HOLD[k])
                sounds[8+i] = lead_in(sounds[4+i], {"g":64,"v":67,"r":8}[k])
            # Slot 8 is gated by form in windup. Slot 4 stays solo on clash victory.
            father = ART / "teen_gohan_father.wav"
            if slug == "teen_gohan" and father.is_file():
                sounds[8] = father_son_call(sounds[4], father.read_bytes())
            if slug == "teen_gohan":
                sounds[10] = (ART/"teen_gohan_walk.wav").read_bytes()
            rivals.bake(folder,slug,sprite,ART,sprites,sounds)
            for name in (slug,slug+"_ssj"):
                target = ROOT/"ikemen/chars"/name/name
                replace(target.with_suffix(".sff"),sprites)
                update_sound(target.with_suffix(".snd"),sounds)
