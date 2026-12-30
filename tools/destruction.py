"""Ultra Ego's destruction techniques. State 3068 is intentionally not a beam."""


def sprites(folder):
    for i in range(4):
        yield dict(grp=2962, idx=i, path=folder/f"arcade-vegeta_hakai-{i}.png", ax=720, ay=405)
    for group, center in ((2960,128), (2961,144)):
        for i in range(8):
            yield dict(grp=group, idx=i, path=folder/f"ki-{group}-{i}.png", ax=center, ay=center)


def actions(lines):
    lines.append("\n[Begin Action 2960]")
    # Three overlapping strips approximate the round energy surface.
    lines.append("Clsn1Default: 3\n Clsn1[0] = -79,-30,79,30\n Clsn1[1] = -60,-60,60,60\n Clsn1[2] = -30,-79,30,79")
    lines.append("Loopstart")
    for i in range(8):
        lines.append(f"2960,{i}, 0,0, 2")
    for i in range(8):
        lines.append(f"\n[Begin Action {2970+i}]\n2960,{i}, 0,0, 1")
    lines.append("\n[Begin Action 2961]")
    for i in range(8):
        lines.append(f"2961,{i}, 0,0, 3")

    def panel(index, count, start, end, drift):
        for i in range(count):
            t = i/(count-1)
            ease = t*t*(3-2*t)
            scale = start + (end-start)*ease
            x = round(drift*(scale-0.9))
            lines.append(f"2962,{index}, {x},0, 3, , , {scale:.4f},{scale:.4f}")

    lines.append("\n[Begin Action 2962]")
    panel(0,20,.91,1.18,-185)
    panel(1,40,1.32,.91,162)
    lines.append("\n[Begin Action 2963]")
    lines.append("2700,58, 0,0, 3, , , 2.68,2.68")
    panel(3,20,.91,1.23,0)
    lines.append("2700,59, 0,0, 3, , , 2.68,2.68")
    lines.append("\n[Begin Action 2964]")
    for i in range(90):
        lines.append(f"2703,{50+i%10}, 0,0, 2, , , 2.68,2.68")


SPHERE = """
[Statedef 3068]
type = S
movetype = A
physics = N
anim = 43068
velset = 0,0
ctrl = 0
poweradd = -2000

[State 3068, Consume R1]
type = VarSet
trigger1 = time = 0
v = 23
value = 1

[State 3068, Claim director]
type = VarSet
trigger1 = time = 0
v = 39
value = 1

[State 3068, Charge protection]
type = NotHitBy
trigger1 = time < 50
value = SCA, NA, SA, NP, SP, NT, ST

__SPHERE_WINDUP__

[State 3068, Violet shadow]
type = BGPalFX
trigger1 = time = [15,51]
time = 2
mul = 134,70,178
color = 170

[State 3068, Pull fragments into the field]
type = Explod
trigger1 = time = [16,44] && time % 4 = 0
anim = 2355
postype = p1
pos = ifelse(time%8, -120, 240), -12
vel = ifelse(time%8, 9, -9), -21
removetime = 18
sprpriority = -1
ownpal = 1
removeongethit = 1

[State 3068, Lift and pitch into the throw]
type = Explod
trigger1 = time = [15,51]
anim = 2970+(time/2)%8
postype = p1
pos = 6+max(0,time-44)*22, -452+max(0,time-44)*30
scale = min(2.18,0.40+(time-15)*0.065), min(2.18,0.40+(time-15)*0.065)
removetime = 1
sprpriority = ifelse(time < 46,-1,5)
ownpal = 1
removeongethit = 1

[State 3068, Collapse]
type = PlaySnd
trigger1 = time = 52
value = 0,4

[State 3068, Compression wave]
type = EnvShake
trigger1 = time = 52
time = 18
freq = 112
ampl = -11

[State 3068, Sphere of Destruction]
type = Projectile
trigger1 = time = 52
ProjID = 3068
projpriority = 100
projanim = 2960
projhitanim = 2961
projremanim = 2961
projscale = 2.18,2.18
projremove = 1
projremovetime = 74
projhits = 1
velocity = 34,0
offset = 182,-208
attr = S, HP
damage = 235, 0
animtype = Heavy
guardflag =
hitflag = MAF
pausetime = 0,16
sparkno = -1
hitsound = 5,4
guardsound = 6,0
ground.type = High
ground.slidetime = 24
ground.hittime = 30
ground.velocity = -33,-16
air.velocity = -31,-15
fall = 1
fall.recover = 0

[State 3068, Release]
type = ChangeState
trigger1 = time >= 101
value = 0
ctrl = 1
"""
