"""Lethal-only sequences. Defender actions always come from the current victim."""
from pathlib import Path
import tempfile
import subprocess
import awakenings

# Clean attacker and energy shots in the supplied Dec 31 edit. No opponent frames.
HAND = [47.98,48.08,48.17,48.25,48.34,48.43]
BREAK = [48.96,49.13,49.27,49.44,50.1,50.27,50.44,50.61]
WAVE = [54.3 + i*.19 for i in range(12)]
STEPS = [63.54+i*.125 for i in range(34)] + [68.51+i*.12 for i in range(10)]
# Source walk cycles repeat. Discard full-field flashes and cut before the
# edit returns to the original opponent. Only allowlisted cells enter SFF.
TAKE = [0,2,3,4,5,9,14,15,16,17,18,19,26,27,29,30,31,33,34,35,37,38,39,41,59,60,62,63,64,66,67]
TIMES = [(HAND + BREAK + WAVE + STEPS)[i] for i in TAKE]


def bake(root, source, replace):
    with tempfile.TemporaryDirectory(prefix='pain-walk-') as tmp:
        folder = Path(tmp)
        program = folder/'walk'
        awakenings.compile_cinema(root/'tools',folder,'awakening.swift',program)
        subprocess.run([str(program),str(source),tmp,'--walk',*map(str,TIMES)],check=True)
        art = [dict(grp=2990,idx=i,path=folder/f'awakening-{i}.png',ax=720,ay=405)
               for i in range(len(TIMES))]
        for slug in ('teen_gohan','teen_gohan_ssj'):
            dest = root/'ikemen/chars'/slug/(slug+'.sff')
            replace(dest,art)
            if dest.stat().st_size >= 100*1024**2:
                raise ValueError('Archive exceeds repository limit')

# Each pass lasts exactly the length of the world pause. The victim supplies
# their own pose bank, which also handles a mirror fight without a name lookup.
TOTAL = 324
VICTIM = 2992
SCENES = {('teen_gohan', 2, 3060): (2990, TOTAL)}


def actions(action, frame, banks, vegeta):
    for offset, bank in banks:
        action(VICTIM+offset)
        frame(2702,1,66)
        for i in range(12):
            pose = (22,23,26,23,27,27,28,27,28,28,30,28)[i]
            frame(bank,pose,3,3.5+i*.09,100+i*13,595+14*i)
        frame(2702,1,132)
        for i in range(18):
            pose = (27,28,30,31,36,30)[i//3]
            scale = 2.6 - .086*i
            frame(bank,pose,3,scale,55+i*19,round(150*scale)-i*10,
                  f"AS{min(256,32*(18-i))}D{max(0,(i-10)*31)}")
        frame(2702,1,36)
    if vegeta:
        return

    action(2990)
    # Hand, release, shock wave, victim, walk and final engulfment.
    for i in range(4):
        frame(2990,i,6,.93+.022*i)
    for i in range(8):
        frame(2990,4 if i < 6 else 5,3,.94+i*.018)
    for i in range(6):
        frame(2990,6+i,3,.93)
    for i in range(12):
        frame(2700,i,3)
    for i in range(44):
        frame(2990,12+i%12 if i < 36 else min(30,24+i-36),3,.91+i*.0028,0,round(-i*.54))
    for i in range(18):
        frame(2990,6+i%6,3,.94+i*.015)
    for i in range(11):
        frame(2700,35+i,3)
    frame(2700,59,3)

    action(2991)
    frame(2702,1,66)
    for i in range(12):
        frame(2802,30+i%8,3,.74+i*.09,-250+i*22,18,'AS212D248')
    frame(2702,1,132)
    for i in range(18):
        frame(2803,i%8,3,.46+.14*i,60+i*18,-10*i,'AS215D256')
    frame(2702,1,36)


def trigger():
    # State 51 values 1/2 belong to the ordinary impact. A later lethal
    # projectile tick may still take priority. 3 marks a consumed finisher.
    form, projectile = 2, 3060
    plate, ticks = SCENES["teen_gohan", form, projectile]
    layers = []
    for index,anim in enumerate((plate, VICTIM, plate+1)):
        victim = index == 1
        layers.append(f"""
[State -2, Lethal layer {index}]
type = Explod
trigger1 = var(51) = 5
{'redirectid = enemynear, id' if victim else ''}
anim = {anim}{' + (enemynear, var(41))' if victim else ''}
id = {8790+index}
postype = left
pos = 640,360
facing = {'-facing' if victim else 'facing'}
pausemovetime = {ticks+8}
supermovetime = {ticks+8}
removetime = -2
sprpriority = {50+index}
ontop = 0
ownpal = 1
ignorehitpause = 1
""")
    return f"""
[State -2, Let the damage settle before KO]
type = AssertSpecial
triggerall = !ishelper && alive && var(40) = {form}
trigger1 = projhittime({projectile}) = [0,1]
trigger2 = stateno = 3105 && var(53) && time = [0,5]
flag = nokoslow
flag2 = noko
ignorehitpause = 1

[State -2, Lethal direct hit or won ultimate struggle]
type = VarSet
triggerall = !ishelper && alive && var(40) = {form} && var(51) != 3
triggerall = numenemy && (enemynear, life <= 0) && (enemynear, animexist({VICTIM} + var(41)))
trigger1 = projhittime({projectile}) = [0,1] && (enemynear, movetype = H)
trigger2 = stateno = 3105 && var(53) && time = [2,6] && (enemynear, stateno = 3106)
v = 51
value = 5
ignorehitpause = 1

[State -2, Lethal hold]
type = Pause
trigger1 = var(51) = 5
time = {ticks}
movetime = 0
pausebg = 0
ignorehitpause = 1

[State -2, Ruined arena]
type = ModifyBGCtrl
trigger1 = var(51) = 5
id = 8710
value = 1
ignorehitpause = 1

[State -2, Clear label]
type = RemoveExplod
trigger1 = var(51) = 5
id = 3512
ignorehitpause = 1

[State -2, Clear victim tag]
type = RemoveExplod
trigger1 = var(51) = 5
redirectid = enemynear, id
id = 2250
ignorehitpause = 1

[State -2, Lethal sound]
type = PlaySnd
trigger1 = var(51) = 5
value = 9510, 10
channel = 14
ignorehitpause = 1
{''.join(layers)}
[State -2, Hide KO overlays until return]
type = AssertSpecial
trigger1 = numexplod(8790)
flag = nobardisplay
flag2 = nokoslow
flag3 = noko
ignorehitpause = 1

[State -2, Consume lethal cut]
type = VarSet
trigger1 = var(51) = 5
v = 51
value = 3
ignorehitpause = 1
"""
