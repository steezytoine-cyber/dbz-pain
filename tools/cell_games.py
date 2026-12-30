"""SSJ2 Gohan's directional arts, timed in live IKEMEN ticks."""
WHEEL = [
    ("sq", "left", "MASENKO", "+F FLASH KICK", "500"),
    ("tri", "top", "FLASH KAMEHAMEHA", "", "1000"),
    ("cir", "right", "SUPER DRAGON", "FLIGHT", "500"),
    ("x", "bottom", "FATHER-SON / +F TWO HITS", "", "ULT 2000"),
]

ROUTES = """
[State -1, Two decisive blows]
type = ChangeState
value = 3065
triggerall = var(40) = 2 && power >= 2000 && command = "holdfwd"
triggerall = command = "hold_z" && command = "a"
triggerall = !(enemynear, var(52)) && !(enemynear, stateno = 3060)
trigger1 = statetype != A && (ctrl || stateno = 720)
trigger2 = (stateno = [200,240]) && movehit
trigger3 = (stateno = [400,440]) && movehit

[State -1, Flash Kick]
type = ChangeState
value = 1030
triggerall = var(40) = 2 && power >= 500 && command = "holdfwd"
triggerall = command = "hold_z" && command = "x"
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200,240]) && movecontact
trigger3 = (stateno = [400,440]) && movecontact

[State -1, Flash Kick chase on clean contact]
type = ChangeState
value = 605
triggerall = stateno = 1030 && movehit
trigger1 = command = "holdup" || var(18) = 1
"""


def sprites(folder):
    for i in range(20):
        yield dict(grp=2983,idx=i,path=folder/f"wake-{i}.png",ax=240,ay=135)


def poses(act, hurt):
    # Disappear into a short low dash. There is no tracking after takeoff.
    act(1030, [(106,3),(105,2),(112,2),(68,2),(69,3),(63,3),(61,3),(114,6),(100,7)],
        hurt, clsn1_on={4:"22,-247,135,-111",5:"20,-241,132,-105"})
    act(3065, [(100,14),(106,4),(105,2),(39,1),(40,6),(40,5),(41,5),(104,7),(114,8),(100,3)],
        hurt, clsn1_on={4:"-20,-270,102,-72",5:"-20,-270,102,-72"})
    act(3066, [(40,8),(41,4),(104,4),(100,10),(106,5),(38,3),(42,2),(43,5),(43,5),
               (42,4),(41,4),(114,8),(109,5),(100,10)],
        hurt, clsn1_on={7:"-25,-365,248,-70",8:"-25,-365,248,-70"})


def actions(action, frame):
    # Three independent levels: tunnel to eye, fighter, then foreground arcs.
    action(2980)
    for i in range(20):
        frame(2700,i%13,3)
    for i in range(14):
        frame(2702,20,3,1.58-0.038*i,-346+14*i,119-i*5)
    action(2981)
    for i in range(34):
        frame(2703,20+i%10,3)
    action(2982)
    for i in range(20):
        z = 2.9 + i*0.06 + max(0,i-14)*0.32
        frame(200,100 if i<13 else 106 if i<17 else 105,3,z,0,round(143*z))
    frame(2702,1,42)
    action(2983)
    frame(2700,58,3)
    for i in range(20):
        frame(2983,i,3)
    frame(2700,59,3)
    # A brief blue-white electrical front for the SSJ2 beam charge.
    action(2984)
    for i in range(56):
        frame(2703,20+i%10,3)


STATES = """
[Statedef 1030]
type = S
movetype = A
physics = N
anim = 21030
velset = 0,0
ctrl = 0
poweradd = -500

[State 1030, Consume R1]
type = VarSet
trigger1 = time = 0
v = 23
value = 1

[State 1030, Remember Up during contact freeze]
type = VarSet
trigger1 = movehit && command = "holdup" && command != "hold_z"
v = 18
value = 1
ignorehitpause = 1

[State 1030, Launch]
type = VelSet
trigger1 = time = 3
x = min(49,max(0,(p2dist x-150)/6.0))

[State 1030, Plant]
type = VelSet
trigger1 = time >= 9 || p2dist x < 141
x = 0

[State 1030, Pressure wave]
type = Explod
trigger1 = time = 3
anim = 2330
pos = 0,0
scale = 1.4,0.83
sprpriority = -1
ownpal = 1

[State 1030, Slipstream]
type = AfterImage
trigger1 = time = 4
time = 8
length = 5
palbright = 70,58,20
trans = add

[State 1030, Spark]
type = Explod
trigger1 = time = 7
anim = 2040
pos = 85,-12
bindtime = 6
removetime = 8
ownpal = 1
removeongethit = 1

[State 1030, Boot]
type = HitDef
trigger1 = time = 9
attr = S, SA
damage = 99, 4
animtype = Up
guardflag = MA
hitflag = MAF
pausetime = 8,12
guard.pausetime = 5,8
guard.hittime = 10
guard.ctrltime = 10
guard.velocity = -12
sparkno = 3
sparkxy = -8,-210
hitsound = 5,3
guardsound = 6,0
ground.type = High
ground.hittime = 26
ground.velocity = -5,-24
air.velocity = -5,-21
fall = 1
fall.recover = 0

[State 1030, Land]
type = ChangeState
trigger1 = animtime = 0
value = 0
ctrl = 1

[Statedef 3065]
type = S
movetype = A
physics = N
anim = 23065
velset = 0,0
ctrl = 0
poweradd = -2000

[State 3065, Consume R1]
type = VarSet
trigger1 = time = 0
v = 23
value = 1

[State 3065, ClaimDirectorOwnership]
type = VarSet
trigger1 = time = 0
v = 39
value = 1

__WINDUP_3065__

[State 3065, Hold the stare]
type = Zoom
trigger1 = time < 21
scale = 1+0.14*sin(time*0.15)
lag = 0.35
pos = max(-65,min(65,(screenpos x - 640)*0.13)),0
stagebound = 1
camerabound = 1

[State 3065, Narrow the light]
type = BGPalFX
trigger1 = time = 2
time = 21
mul = 54,56,96

[State 3065, Push off]
type = Explod
trigger1 = time = 20
anim = 2330
pos = -30,0
scale = 1.65,1
sprpriority = -1
ownpal = 1

[State 3065, Vanish]
type = AfterImage
trigger1 = time = 20
time = 11
length = 6
palbright = 85,73,18
trans = add

[State 3065, No pursuit after a sidestep]
type = VelSet
trigger1 = time = [21,31]
x = ifelse(movecontact || p2dist x < 155,0,38)

[State 3065, End burst]
type = VelSet
trigger1 = time = 32
x = 0

[State 3065, First blow]
type = HitDef
trigger1 = time = 21
attr = S, HA
damage = 72, 0
kill = 0
animtype = Heavy
guardflag =
hitflag = MAF
pausetime = 8,8
sparkno = 3
sparkxy = -8,-175
hitsound = 5,4
guardsound = 6,0
ground.velocity = 0,0
p1stateno = 3066
p2stateno = 3067

[State 3065, Recoil on brace]
type = VelSet
trigger1 = moveguarded && time < 32
x = -6

[State 3065, Whiff recovery]
type = ChangeState
trigger1 = time >= 54
value = 0
ctrl = 1

[Statedef 3066]
type = S
movetype = A
physics = N
anim = 23066
velset = 0,0
ctrl = 0

[State 3066, Do not push apart during the fold]
type = PlayerPush
trigger1 = time < 37
value = 0

[State 3066, Settle into the body blow]
type = TargetBind
trigger1 = time < 36 && numtarget
pos = 177+min(time,10),0
time = 1

[State 3066, Hold the shot]
type = NotHitBy
trigger1 = time < 42
value = SCA

[State 3066, Letterbox]
type = Explod
trigger1 = time = 0
anim = 2080
ID = 3513
postype = left
pos = 0,0
removetime = 57
sprpriority = -2
ownpal = 1
removeongethit = 1

[State 3066, First impact]
type = EnvShake
trigger1 = time = 0
time = 8
freq = 105
ampl = -7

[State 3066, Close on the breath then open up on release]
type = Zoom
trigger1 = time < 52
scale = 1.0 + 0.24*min(1,min((time+1)/9.0,(52-time)/16.0))
lag = 0.34
pos = max(-92,min(92,(screenpos x + facing*75 - 640)*0.19)),0
stagebound = 1
camerabound = 1

[State 3066, Stillness]
type = BGPalFX
trigger1 = time = 1
time = 33
mul = 64,55,85
color = 55

[State 3066, Inhale]
type = Explod
trigger1 = time = 24
anim = 2040
pos = 0,-12
removetime = 12
ownpal = 1
sprpriority = 3

[State 3066, White out]
type = BGPalFX
trigger1 = time = 35
time = 2
color = 0
invertall = 1

[State 3066, Ink]
type = PalFX
trigger1 = time = 35
time = 2
mul = 16,12,40

[State 3066, Second blow]
type = HitDef
trigger1 = time = 36
attr = S, HA
damage = 190,0
animtype = Up
hitflag = MAF
pausetime = 10,14
sparkno = 3
sparkxy = -8,-245
hitsound = 5,4
ground.type = High
ground.hittime = 30
ground.velocity = -34,-17
air.velocity = -34,-17
fall = 1
fall.recover = 0
envshake.time = 19
envshake.ampl = -14
envshake.freq = 110

[State 3066, Displaced air]
type = Explod
trigger1 = time = 37 && movehit
anim = 2330
postype = p1
pos = 105,-6
scale = 2.2,1.1
removetime = 13
ownpal = 1

[State 3066, Return]
type = ChangeState
trigger1 = time >= 76
value = 0
ctrl = 1

[Statedef 3067]
type = S
movetype = H
physics = N
velset = 0,0
ctrl = 0

[State 3067, Fold]
type = ChangeAnim
trigger1 = time = 0
value = 5131

[State 3067, Stagger]
type = ChangeAnim
trigger1 = time = 15
value = 5130

[State 3067, Restore control if interrupted]
type = SelfState
trigger1 = !numenemy || time > 65
trigger2 = time > 2 && (enemynear, stateno != 3066)
trigger3 = time > 2 && (enemynear, time > 46)
value = 0
ctrl = 1
"""
