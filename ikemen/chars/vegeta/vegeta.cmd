; DBZ Pain Standardized Command Table — Vegeta (Phase 2 — Spirit Breaking Cannon / Galick Gun / Big Bang Attack / Dual-DNA Ult)

[Remap]
x = x
y = y
z = z
a = a
b = b
c = c
s = s

[Defaults]
; Five ticks by default. Shorter face-button windows prevent reusing a tap after hitstop.
command.time = 15
command.buffer.time = 5

;-| Core Movement & Buttons |-----------------------------------------------
[Command]
name = "FF"
command = F, F
time = 10
buffer.time = 1

[Command]
name = "BB"
command = B, B
time = 10
buffer.time = 1

[Command]
name = "recovery"
command = x+y
time = 1

[Command]
name = "down_a"
command = /$D,a
time = 1

[Command]
name = "down_b"
command = /$D,b
time = 1

[Command]
name = "a"
command = a
time = 1
buffer.time = 2

[Command]
name = "b"
command = b
time = 1

[Command]
name = "c"
command = c
time = 1

[Command]
name = "x"
command = x
time = 1
buffer.time = 2

[Command]
name = "y"
command = y
time = 1
buffer.time = 2

[Command]
name = "z"
command = z
time = 1

[Command]
name = "start"
command = s
time = 1

[Command]
name = "holdfwd"
command = /$F
time = 1

[Command]
name = "holdback"
command = /$B
time = 1

[Command]
name = "holdup"
command = /$U
time = 1

[Command]
name = "holddown"
command = /$D
time = 1

; --- DBZ Pain Budokai / Xenoverse / Hyper DBZ Zero-Duplicate DualSense Commands ---
[Command]
name = "hold_c"
command = /c
time = 1

[Command]
name = "hold_w"
command = /w
time = 1
buffer.time = 1

[Command]
name = "hold_z"
command = /z
time = 1

[Command]
name = "d"
command = d
time = 1

[Command]
name = "hold_d"
command = /d
time = 1

[Command]
name = "hold_x"
command = /x
time = 1
buffer.time = 1

[Command]
name = "hold_a"
command = /a
time = 1
buffer.time = 1

[Command]
name = "dbz_grapple"
command = a+x
time = 8

[Command]
name = "dbz_chord_by"
command = b+y
time = 4

[Command]
name = "dbz_superdash"
command = x+y
time = 4

[Command]
name = "dbz_airdash_f"
command = F, F
time = 12
buffer.time = 1

[Command]
name = "dbz_airdash_b"
command = B, B
time = 12
buffer.time = 1

[Command]
name = "dbz_up_tap"
command = U
time = 1

[Command]
name = "hold_y"
command = /y
time = 1
buffer.time = 1

[Command]
name = "heavy_DF"
command = /DF
time = 1
buffer.time = 1

[Command]
name = "heavy_DB"
command = /DB
time = 1
buffer.time = 1

[Command]
name = "heavy_UF"
command = /UF
time = 1
buffer.time = 1

[Command]
name = "heavy_UB"
command = /UB
time = 1
buffer.time = 1

[Command]
name = "heavy_F"
command = /F
time = 1
buffer.time = 1

[Command]
name = "heavy_B"
command = /B
time = 1
buffer.time = 1

[Command]
name = "heavy_U"
command = /U
time = 1
buffer.time = 1

[Command]
name = "fresh_x"
command = x
time = 1
buffer.time = 1

[Command]
name = "fresh_y"
command = y
time = 1
buffer.time = 1

[Command]
name = "fresh_a"
command = a
time = 1
buffer.time = 1

[Command]
name = "fresh_b"
command = b
time = 1
buffer.time = 1

[Command]
name = "fresh_d"
command = d
time = 1
buffer.time = 1

[Statedef -1]

; --- DBZ Pain Zero-Duplicate Priority Actions ---
; A fresh L1 during an ultimate commits to a read, even from held guard.
; The attacker's clock stops in the cinematic. A bad read cannot queue
; a delayed ordinary teleport when L1 is released.
[State -1, Read the incoming ultimate]
type = ChangeState
value = ifelse((enemynear, var(52) = [1,6]) && power >= 250, 740, 769)
triggerall = roundstate = 2 && alive && numenemy && command = "fresh_d"
triggerall = (enemynear, var(52) > 0) && !var(54)
trigger1 = ctrl || stateno = 720 || stateno = 755 || stateno = 100
trigger2 = stateno = [120,132]

[State -1, Manual challenge]
type = ChangeState
value = 795
triggerall = roundstate = 2 && ctrl && statetype = S && stateno = 0
trigger1 = map(pain_taunt) = 1

; MID-MATCH CANON TRANSFORMATION (Works on Ground, Mid-Air, Flight, Guard, OR directly out of Hold-R2 Ki Charge — var(34) prevents double-trigger!)
[State -1, DBZ Canon Transformation]
type = ChangeState
triggerall = !(enemynear, var(52))
value = 3500
triggerall = roundstate = 2 && power >= 1000
triggerall = var(40) < var(43) && var(34) = 0
triggerall = (ctrl || stateno = 730 || stateno = 731 || stateno = 720 || stateno = 755)
trigger1 = command = "hold_c" && command = "hold_d"

; EFFORTLESS DOUBLE-JUMP -> FREE 8-WAY DBZ FLIGHT (Tap Up in mid-air to float & fly anywhere around the stage!)
[State -1, DBZ Effortless Mid-Air Flight]
type = ChangeState
value = 755
trigger1 = roundstate = 2 && statetype = A && ctrl && pos y < -45 && stateno != 755
trigger1 = command = "dbz_up_tap" || (command = "holdup" && time >= 10)
trigger1 = stateno != 605 || time >= 8

; Guard plus a fresh L1 press slips through the incoming attack.
[State -1, Slip]
type = ChangeState
triggerall = !(enemynear, var(52))
value = 768
triggerall = roundstate = 2 && alive && !var(54) && command != "hold_z"
triggerall = command = "hold_w" && command = "fresh_d"
trigger1 = ctrl || stateno = 720 || stateno = 755

; TAP-THEN-HOLD L1 (d) AT CLOSE RANGE (<= 165px): Timed Counter Breaker Stance -> Stuns opponent wide open!
; Requires genuine Hold (>= 6 ticks on second press) so rapid double-taps chain Instant Transmission cleanly!
; Pure long hold does NOTHING; continuing to hold after triggering does NOTHING (var(21)=1 latch)!
[State -1, DBZ Tap-Then-Hold L1 Close Counter Breaker]
type = ChangeState
triggerall = !(enemynear, var(52))
value = 745
triggerall = command = "hold_d" && var(38) = 1 && !var(21) && var(20) >= 6
triggerall = p2bodydist x <= 165
trigger1 = statetype != A && ctrl
trigger2 = stateno = 720
trigger3 = (stateno = [120, 155])

; TAP-THEN-HOLD L1 (d) AT MID/FAR RANGE (> 165px): Authentic DBZ Small Ki Blast Deflection Slap!
; Pure long hold does NOTHING; continuing to hold after triggering does NOTHING (var(21)=1 latch)!
[State -1, DBZ Tap-Then-Hold L1 Mid/Far Ki Blast Deflect]
type = ChangeState
triggerall = !(enemynear, var(52))
value = 749
triggerall = command = "hold_d" && var(38) = 1 && !var(21) && var(20) >= 6
triggerall = p2bodydist x > 165
trigger1 = statetype != A && ctrl
trigger2 = stateno = 720
trigger3 = (stateno = [120, 155])

; SINGLE / RAPID TAP L1 (d): Effortless Instant Transmission / Z-Vanish Counter (250 Ki — chainable Ground, Air, Flight, Dash, Guard & Normals!)
[State -1, DBZ Tap-L1 Instant Transmission Counter]
type = ChangeState
triggerall = !(enemynear, var(52))
value = 740
triggerall = var(24) = 1
triggerall = power >= 250
trigger1 = ctrl
trigger2 = stateno = 720 || stateno = 755 || stateno = 100
trigger3 = (stateno = [120, 155])
trigger4 = (stateno = [200, 240]) && movecontact
trigger5 = (stateno = [400, 440]) && movecontact
trigger6 = (stateno = [600, 640]) && movecontact
trigger7 = stateno = 740 && time >= 6

; Fresh L2 in hitstun can catch the next normal. Ordinary held guard stays separate.
[State -1, Turn the next strike]
type = ChangeState
value = 765
triggerall = roundstate = 2 && alive && var(15) = 1 && var(16) = 0
triggerall = stateno = [5000, 5050]
triggerall = movetype = H && p2movetype = A && p2dist x = [0, 320]
triggerall = enemynear, time = [1, 6]
triggerall = !(enemynear, movecontact)
trigger1 = (enemynear, stateno = [200, 230]) && statetype != A
trigger2 = (enemynear, stateno = 410) && statetype != A
trigger3 = ((enemynear, stateno = 600) || (enemynear, stateno = 610) || (enemynear, stateno = 630)) && statetype = A && pos y < -40

[State -1, Retreat from neutral guard]
type = ChangeState
value = 105
trigger1 = stateno = 720 && !inguarddist && command = "BB"

; L2 (w): Dedicated Normal Blocking (Stand & Crouch)
[State -1, DBZ L2 Active Block on Incoming Attack]
type = ChangeState
value = 120
triggerall = command = "hold_w"
triggerall = inguarddist
trigger1 = ctrl
trigger2 = stateno = 720
trigger3 = (stateno = 102 || stateno = 107) && time >= 3
trigger4 = stateno = 105 && time >= 5

[State -1, DBZ L2 Dedicated Guard Stance]
type = ChangeState
value = 720
triggerall = command = "hold_w"
triggerall = !inguarddist
trigger1 = statetype != A && ctrl

; === HOLD R1 (hold_z) DRAGON BALL RADIAL SPECIAL WHEEL ARTS (LOCKED KI ECONOMY: R1+□=500, R1+△=1000, R1+○=500, R1+×=2000!) ===
; NOTE: Tapping R1 alone intentionally triggers NOTHING (Circle already handles quick Ki Blasts!).

; VEGETA — PHASE 2.5 APPROVED KIT (CD-08/09 — BIG BANG & GALICK GUN SWAPPED!):
;   R1+Square (500): Spirit Breaking Cannon (Rush Combo) | R1+Triangle (1000): BIG BANG ATTACK (Super Sphere + Cataclysmic Dome)
;   R1+Circle (500): GALICK GUN (Side-Coil Violet Beam)  | R1+Cross (2000): Close (<=320px) Pain Rush | Mid/Long (>320px) Final Flash

; MID-AIR R1 + Triangle (y) at 1000+ Power: AERIAL BIG BANG ATTACK (One-Arm Palm Super Sphere + Massive Sky-Dome Detonation!)
[State -1, Vegeta Mid-Air Big Bang Attack]
type = ChangeState
value = 3056
triggerall = command = "hold_z" && command = "y"
triggerall = power >= 1000 && numprojid(3056) < 1
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact
trigger4 = stateno = 1018 && time >= 12
trigger5 = stateno = 1118 && time >= 10
trigger6 = stateno = 750 && movecontact

; MID-AIR R1 + Square (x) at 500+ Power: Aerial Spirit Breaking Rush (homing dive-rush -> cancelable into Air Big Bang!)
[State -1, Vegeta Mid-Air Spirit Breaking Rush]
type = ChangeState
value = 1018
triggerall = command = "hold_z" && command = "x"
triggerall = power >= 500
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact
trigger4 = stateno = 750 && movecontact

; MID-AIR R1 + Circle (b) at 500+ Power: Saiyan Saga Downward Aerial Galick Gun!
[State -1, Vegeta Mid-Air Galick Gun]
type = ChangeState
value = 1118
triggerall = command = "hold_z" && command = "b"
triggerall = power >= 500
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact
trigger4 = stateno = 750 && movecontact

; NOTE: Tapping R1 in mid-air intentionally triggers NOTHING (Circle handles Air Soft Ki Blast!).

; R1 + Cross (a) at 2000+ Power — CLOSE RANGE (<= 320px): PAIN RUSH (CD-09 Dual-DNA Close-Range Alternate!)
[State -1, Vegeta R1+Cross Close-Range Pain Rush]
type = ChangeState
value = 3065
triggerall = !(enemynear, var(52))
triggerall = command = "hold_z" && command = "a"
triggerall = var(40) != 5 || command != "holdfwd"
triggerall = power >= 2000 && p2bodydist x <= 320 && !(enemynear, stateno = 3060)
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
trigger5 = stateno = 1016 && time >= 16

; Ultra Ego. Neutral at distance, forward reserves Final Flash.
[State -1, Sphere of Destruction]
type = ChangeState
value = 3068
triggerall = command = "hold_z" && command = "a" && command != "holdfwd"
triggerall = power >= 2000 && var(40) = 5 && p2bodydist x > 320
triggerall = !(enemynear, var(52)) && !(enemynear, stateno = 3060)
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
trigger5 = stateno = 1016 && time >= 16

; R1 + Cross (a) at 2000+ Power — MID/LONG RANGE (> 320px): FINAL FLASH!
[State -1, Vegeta R1+Cross Final Flash]
type = ChangeState
value = 3060
triggerall = !(enemynear, var(52)) || ((enemynear, stateno = 3060) && (enemynear, time <= 12))
triggerall = command = "hold_z" && command = "a"
triggerall = power >= 2000 && (p2bodydist x > 320 || (enemynear, stateno = 3060) || (var(40) = 5 && command = "holdfwd"))
trigger1 = statetype != A && (ctrl || stateno = 720 || stateno = [120,132])
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
trigger5 = stateno = 1016 && time >= 16

; R1 + Triangle (y) at 1000+ Power: BIG BANG ATTACK (One-Arm Palm Super Sphere + Massive Screen Shake + Mushroom-Dome Detonation!)
[State -1, Vegeta R1+Triangle Big Bang Attack]
type = ChangeState
value = 3055
triggerall = command = "hold_z" && command = "y"
triggerall = power >= 1000 && numprojid(3055) < 1
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact
trigger5 = stateno = 1016 && time >= 16
trigger6 = stateno = 1116 && time >= 14

; R1 + Square (x) at 500+ Power: SPIRIT BREAKING CANNON (Relentless Saiyan Rush-Down Combo + Point-Blank Gut Blast!)
[State -1, Vegeta R1+Square Spirit Breaking Cannon]
type = ChangeState
value = 1015
triggerall = command = "hold_z" && command = "x"
triggerall = power >= 500
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact

; R1 + Circle (b) at 500+ Power: GALICK GUN (Iconic Saiyan Saga Side-Coil Royal Violet Beam!)
[State -1, Vegeta R1+Circle Galick Gun]
type = ChangeState
value = 1116
triggerall = command = "hold_z" && command = "b"
triggerall = power >= 500
trigger1 = statetype != A && ctrl
trigger2 = (stateno = [200, 240]) && movecontact
trigger3 = (stateno = [400, 440]) && movecontact
trigger4 = (stateno = 1000 || stateno = 1200) && movecontact


; Square + Cross (x+a, not holding R1): Dedicated Authentic DBZ Grapple / Throw!
; Triggers at ANY distance (including 5-frame kara-cancel out of Square/Cross normal startup so staggered human thumb presses NEVER drop!).
; Enemy out of close-grab reach -> fighter visibly reaches out empty-handed & recovers open to punish!
[State -1, DBZ Grapple Throw (Square+Cross)]
type = ChangeState
value = 800
triggerall = command != "hold_z" && statetype != A
trigger1 = command = "dbz_grapple" && (ctrl || stateno = 100)
trigger2 = (stateno = 200 || stateno = 400) && time <= 5 && !movecontact && (command = "dbz_grapple" || (command = "hold_x" && command = "a"))
trigger3 = (stateno = 230 || stateno = 430) && var(35) <= 1 && anim != 229 + var(41) && time <= 5 && !movecontact && (command = "dbz_grapple" || (command = "hold_a" && command = "x"))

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

; Hold R2 (c): Budokai Ki Charge (Ground)
[State -1, DBZ Hold-R2 Ki Charge]
type = ChangeState
value = 730
triggerall = command = "hold_c"
triggerall = statetype = S && ctrl
trigger1 = power < powermax

; Hold R2 (c) in Mid-Air or 8-Way Flight: Authentic Anime Mid-Air Hover Ki Charge!
[State -1, DBZ Hold-R2 Mid-Air Hover Ki Charge]
type = ChangeState
value = 731
triggerall = command = "hold_c" && power < powermax
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755

; === M3.2 DBZ MOBILITY: SKY-DASH -> 8-WAY FLIGHT (Up+Square+Triangle), HOMING SUPER DASH (Square+Triangle), AIR DASH! ===
; Up + Square + Triangle (x+y): SKY-DASH INTO FREE 8-WAY DBZ FLIGHT MODE!
[State -1, DBZ Sky-Dash into Flight]
type = ChangeState
value = 754
triggerall = command != "hold_z" && command = "dbz_superdash" && command = "holdup"
trigger1 = ctrl
trigger2 = stateno = 755

; Square + Triangle (x+y, not holding Up): HOMING Z-SUPER DASH (Ground, Air, Flight, or Cancel after Launcher/Heavies!)
[State -1, DBZ Homing Z-Super Dash]
type = ChangeState
value = 750
triggerall = command != "hold_z" && command = "dbz_superdash" && command != "holdup"
trigger1 = ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [200, 240]) && movecontact
trigger4 = stateno = 410 && movehit


; Mid-Air Forward & Back Air Dash (Double-Tap F,F / B,B in mid-air!)
[State -1, DBZ Air Dash Forward]
type = ChangeState
value = 102
triggerall = !var(10) && statetype = A && command = "dbz_airdash_f"
trigger1 = ctrl && pos y < -45
trigger2 = stateno = 755

[State -1, DBZ Air Dash Back]
type = ChangeState
value = 107
triggerall = !var(10) && statetype = A && command = "dbz_airdash_b"
trigger1 = ctrl && pos y < -45
trigger2 = stateno = 755

; Aerial Soft Ki Blast (Circle in mid-air or Flight!)
[State -1, DBZ Air Soft Ki Blast]
type = ChangeState
value = 1106
triggerall = command != "hold_z" && command = "b" && numprojid(2000) < 2
trigger1 = statetype = A && ctrl
trigger2 = stateno = 755
trigger3 = (stateno = [600, 640]) && movecontact

; === M4.2 FREESTYLE BIDIRECTIONAL MvC / FIGHTERZ STICKY COMBO TREE & HOLD-TRIANGLE DIG-IN! ===
; Supports L->L->H, L->H->L, H->L, H->H->L, K->L->H, AND Square->Square->Hold Triangle Bone-Crunching Dig-In (218)!
[State -1, DBZ Air Rave Super-Jump Chase after Launcher]
type = ChangeState
value = 605
triggerall = stateno = 410 && movehit && command != "hold_z"
trigger1 = command = "holdup" || command = "y" || command = "x"
trigger2 = var(18) > 0

; A confirmed Square during the launch carries into the first airborne light.
[State -1, Chase punch]
type = ChangeState
value = 600
triggerall = command != "hold_z" && stateno = 605 && time >= 3
trigger1 = var(18) = 2


[State -1, Heavy DF]
type = ChangeState
value = 213
triggerall = command != "hold_z" && command = "y" && command = "heavy_DF"
trigger1 = statetype != A && ctrl
trigger2 = stateno = 40
trigger3 = var(35) < 6 && (movehit || (moveguarded && var(35) < 4))
trigger3 = stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225 || stateno = 230
trigger4 = (stateno = 400 || stateno = 430) && movecontact

[State -1, Heavy DB]
type = ChangeState
value = 214
triggerall = command != "hold_z" && command = "y" && command = "heavy_DB"
trigger1 = statetype != A && ctrl
trigger2 = stateno = 40
trigger3 = var(35) < 6 && (movehit || (moveguarded && var(35) < 4))
trigger3 = stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225 || stateno = 230
trigger4 = (stateno = 400 || stateno = 430) && movecontact

[State -1, Heavy UF]
type = ChangeState
value = 217
triggerall = command != "hold_z" && command = "y" && command = "heavy_UF"
trigger1 = statetype != A && ctrl
trigger2 = stateno = 40
trigger3 = var(35) < 6 && (movehit || (moveguarded && var(35) < 4))
trigger3 = stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225 || stateno = 230
trigger4 = (stateno = 400 || stateno = 430) && movecontact

[State -1, Heavy UB]
type = ChangeState
value = 219
triggerall = command != "hold_z" && command = "y" && command = "heavy_UB"
trigger1 = statetype != A && ctrl
trigger2 = stateno = 40
trigger3 = var(35) < 6 && (movehit || (moveguarded && var(35) < 4))
trigger3 = stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225 || stateno = 230
trigger4 = (stateno = 400 || stateno = 430) && movecontact

[State -1, Heavy F]
type = ChangeState
value = 211
triggerall = command != "hold_z" && command = "y" && command = "heavy_F"
trigger1 = statetype != A && ctrl
trigger2 = stateno = 40
trigger3 = var(35) < 6 && (movehit || (moveguarded && var(35) < 4))
trigger3 = stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225 || stateno = 230
trigger4 = (stateno = 400 || stateno = 430) && movecontact

[State -1, Heavy B]
type = ChangeState
value = 212
triggerall = command != "hold_z" && command = "y" && command = "heavy_B"
trigger1 = statetype != A && ctrl
trigger2 = stateno = 40
trigger3 = var(35) < 6 && (movehit || (moveguarded && var(35) < 4))
trigger3 = stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225 || stateno = 230
trigger4 = (stateno = 400 || stateno = 430) && movecontact

[State -1, Heavy U]
type = ChangeState
value = 216
triggerall = command != "hold_z" && command = "y" && command = "heavy_U"
trigger1 = statetype != A && ctrl
trigger2 = stateno = 40
trigger3 = var(35) < 6 && (movehit || (moveguarded && var(35) < 4))
trigger3 = stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225 || stateno = 230
trigger4 = (stateno = 400 || stateno = 430) && movecontact

; A late Square re-enters once per grounded string. A buffered mash takes the usual route.
[State -1, Timed step through]
type = ChangeState
value = 225
triggerall = command != "hold_z" && command = "x" && command != "holddown"
triggerall = !var(14) && movehit = [2, 5] && p2movetype = H && p2statetype != A
trigger1 = stateno = 208 || stateno = 215

[State -1, Timed step follow-up]
type = ChangeState
value = 210
triggerall = command != "hold_z" && stateno = 225 && movehit
trigger1 = command = "y" && command != "holddown"

; HOLD TRIANGLE (hold_y >= 5 ticks on hit/block): Heavy Bone-Crunching Sticky Dig-In Finisher (State 218!)
[State -1, DBZ Hold-Triangle Heavy Sticky Dig-In]
type = ChangeState
value = 218
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "hold_y" && command != "holddown"
triggerall = var(33) >= 5 && stateno != 218
triggerall = command != "x" && command != "a"
trigger1 = (stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 230) && movecontact

; On a clean hit, grounded directional strikes can convert into the launcher.
[State -1, Confirm directional heavy]
type = ChangeState
value = 410
triggerall = command != "hold_z" && command = "y" && command = "holddown"
triggerall = command != "heavy_DF" && command != "heavy_DB"
trigger1 = stateno = [211,214] && movehit && p2statetype != A
trigger2 = stateno = 219 && movehit && p2statetype != A

; Down + Triangle Launcher (410) cancelable out of EVERY ground normal including Heavy 2 (215) & Hold-Triangle Dig-In (218)!
[State -1, DBZ Sticky Chain -> Down+Triangle Launcher]
type = ChangeState
value = 410
triggerall = command != "hold_z" && command = "y" && command = "holddown"
trigger1 = (stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225 || stateno = 230) && movehit

; Heavy -> Heavy 2 (Triangle -> Triangle: Crushing Elbow Gut-Buster 215!)
[State -1, DBZ Heavy->Heavy Chain]
type = ChangeState
value = 215
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "y" && command != "holddown"
trigger1 = stateno = 210 && movecontact

; Light / Kick / Dig-In -> Heavy (210)
[State -1, DBZ Sticky Chain -> Heavy]
type = ChangeState
value = 210
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "y" && command != "holddown"
trigger1 = (stateno = 200 || stateno = 205 || stateno = 208 || stateno = 230) && movecontact

; Bidirectional Heavy -> Light (210->205) & Kick -> Light (230->205) & Light 1 -> Light 2 (200->205)!
[State -1, DBZ Freestyle Light 2 (L->L, H->L, K->L!)]
type = ChangeState
value = 205
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "x" && command != "holddown"
trigger1 = (stateno = 200 || stateno = 225) && movecontact
trigger2 = (stateno = 210 || stateno = 230) && movecontact

; Bidirectional Heavy-Heavy -> Light (215->208) & Dig-In -> Light (218->208) & Light 2 -> Light 3 (205->208)!
[State -1, DBZ Freestyle Light 3 (L->L->L, H->H->L, Dig-In->L!)]
type = ChangeState
value = 208
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "x" && command != "holddown"
trigger1 = stateno = 205 && movecontact
trigger2 = (stateno = 215 || stateno = 218) && movecontact

; Cross alone can double up once. A late second kick earns the same
; one-time re-entry as a timed Square. A missed or guarded kick never resets.
[State -1, Follow kick]
type = ChangeState
value = 230
triggerall = command != "hold_z" && command = "a" && command != "holddown"
triggerall = stateno = 230 && anim = 230 + var(41) && movehit
trigger1 = var(35) < 6 || var(14) = 2

; Freestyle Kick Mixup (Any Light or Heavy -> Kick 230!)
[State -1, DBZ Sticky Chain -> Kick]
type = ChangeState
value = 230
triggerall = var(35) < 6 && (movehit || var(35) < 4)
triggerall = command != "hold_z" && command = "a" && command != "holddown"
trigger1 = (stateno = 200 || stateno = 205 || stateno = 208 || stateno = 210 || stateno = 215 || stateno = 218 || stateno = 225) && movecontact

; Flight Attacks (Square / Cross / Triangle straight out of 8-Way DBZ Flight!)
[State -1, DBZ Flight Light]
type = ChangeState
value = 600
trigger1 = stateno = 755 && command != "hold_z" && command = "x"

[State -1, DBZ Flight Kick]
type = ChangeState
value = 630
trigger1 = stateno = 755 && command != "hold_z" && command = "a"

[State -1, DBZ Flight Spike]
type = ChangeState
value = 610
trigger1 = stateno = 755 && command != "hold_z" && command = "y"

; One timed re-entry on the kick before the spike.
[State -1, Timed air link]
type = ChangeState
value = 600
triggerall = command != "hold_z" && command = "x" && !var(13)
trigger1 = stateno = 630 && movehit = [2, 5] && p2statetype = A && p2movetype = H

; Air Rave Chains: j.Square(600) -> j.Cross(630) -> j.Triangle Ground-Slam Spike(610)!
[State -1, DBZ Air Rave j.Square->j.Kick]
type = ChangeState
value = 630
triggerall = statetype = A && command != "hold_z" && command = "a"
trigger1 = stateno = 600 && movecontact

[State -1, DBZ Air Rave j.Light/Kick->j.Heavy Spike]
type = ChangeState
value = 610
triggerall = statetype = A && command != "hold_z" && command = "y"
trigger1 = (stateno = 600 || stateno = 630) && movecontact

; === PHASE 1 CLEAN DBZ MOVEMENT & R1-GUARDED NORMALS (ZERO KFM GHOST MOVES / ZERO WHIFF CANCELS!) ===
[State -1, DBZ Run Fwd]
type = ChangeState
value = 100
triggerall = command = "FF" && command != "hold_w" && stateno != 100
trigger1 = statetype = S && ctrl
trigger2 = stateno = 720 && !inguarddist

[State -1, DBZ Backdash Hop]
type = ChangeState
value = 105
triggerall = command = "BB" && stateno != 105
trigger1 = statetype = S && ctrl
trigger2 = stateno = 720 && !inguarddist

[State -1, DBZ Stand Light Attack]
type = ChangeState
value = 200
triggerall = command != "hold_z" && command = "x" && command != "holddown"
trigger1 = statetype = S && ctrl

[State -1, DBZ Stand Heavy Attack]
type = ChangeState
value = 210
triggerall = command != "hold_z" && command = "y" && command != "holddown"
trigger1 = statetype = S && ctrl

[State -1, DBZ Stand Kick]
type = ChangeState
value = 230
triggerall = command != "hold_z" && command = "a" && command != "holddown"
trigger1 = statetype = S && ctrl

[State -1, DBZ Crouch Light Attack]
type = ChangeState
value = 400
triggerall = command != "hold_z" && command = "x" && command = "holddown"
trigger1 = statetype = C && ctrl

[State -1, DBZ Crouch Launcher]
type = ChangeState
value = 410
triggerall = command != "hold_z" && command = "y" && command = "holddown"
trigger1 = statetype = C && ctrl
trigger2 = (stateno = 400 || stateno = 430) && movecontact
trigger3 = (stateno = 100 || stateno = 101) && ctrl

[State -1, DBZ Crouch Kick]
type = ChangeState
value = 430
triggerall = command != "hold_z" && command = "a" && command = "holddown"
trigger1 = statetype = C && ctrl
trigger2 = stateno = 400 && movecontact

[State -1, DBZ Jump Light Attack]
type = ChangeState
value = 600
triggerall = command != "hold_z" && command = "x"
trigger1 = statetype = A && ctrl

[State -1, DBZ Jump Heavy Spike]
type = ChangeState
value = 610
triggerall = command != "hold_z" && command = "y"
trigger1 = statetype = A && ctrl

[State -1, DBZ Jump Kick]
type = ChangeState
value = 630
triggerall = command != "hold_z" && command = "a"
trigger1 = statetype = A && ctrl
