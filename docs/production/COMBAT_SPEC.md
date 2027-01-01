# DBZ Pain — Combat Specification (Phase 0 Audit + Phase 1 Standard)

Simulation Rate: **60 Hz** (`1280×720` localcoord)

---

## Core State Registry (Verified Across `teen_gohan` & `vegeta`)

| State ID | Category | Command / Trigger | Ki Cost | Notes / Status |
| :--- | :--- | :--- | :---: | :--- |
| `0, 11, 20` | Locomotion | Neutral / Crouch / Walk | 0 | Overridden with `var(41)` form-persistent anims. |
| `100, 101` | Ground Dash + Brake | `F, F` | 0 | Fighter-specific acceleration, approach slowdown, short brake and carry into attacks. |
| `105, 106` | Backdash Hop | `B, B` | 0 | First four ticks evade normal and special strikes. The landing is vulnerable. |
| `102, 107` | Air Dashes | `F, F` / `B, B` (Air/Flight) | 0 | One forward or backward burst per jump. The last part can lead into attacks. |
| `120, 130–132, 140, 150–155, 720` | Guarding | Hold Back or Hold `L2` (`hold_w`) | 0 | All 11 guard states overridden with `var(41)` + `RemapSprite` lock. |
| `200, 205, 208` | Ground Light Chain | `Square` (`x`) | 0 | All three light contacts use hand poses. A timed fourth punch can step back in on hit. |
| `230` | Ground Kick | `Cross` (`a`) | 0 | The second Cross plays action 229 after a hit. A delayed kick can refresh the normal chain once. |
| `210, 215` | Ground Heavy 1 & 2 | `Triangle` (`y`) | 0 | Heavy punch → follow-up (`215`). Vegeta steps in with a kick. |
| `211–214, 216, 217, 219` | Directional heavy | Direction + Triangle | 0 | See the grounded move list below. |
| `218` | Heavy Sticky Dig-In | `Hold Triangle` (`var(33) >= 5` on contact) | 0 | 12f attacker hitstop, `-1.4` pushback, 18f hitstun, target impact flash. |
| `400, 410, 430` | Crouching Normals / Launcher | `Down + □ / △ / ×` | 0 | `410` (`Down+△`) launches at Y −26 for Gohan and −21.5 for Vegeta. Up or Square confirms the chase (`605`). |
| `600, 630, 610` | Aerial Normals | `□ / × / △` (Air/Flight) | 0 | `610` (`j.△`) triggers Ground Bounce (`772`, floor-clamped). |
| `730, 731` | Ki Charge (Ground & Mid-Air / Flight) | `Hold R2` (`hold_c`) | +16/tick | Ground (`730`) & Mid-Air/Flight Hover (`731`) Ki charging with glowing aura, SSJ2 lightning, and Budokai eye flash (`2410+`). |
| `740` | Instant Transmission | `Tap L1` (`var(24) = 1..10`) | `-1000` | Teleports behind opponent; 12f invuln. |
| `745, 746, 747` | Counter Breaker | `Hold L1` (`hold_d`) | 0 | `ReversalDef` + `Clsn1` parry + `HitOverride` blast deflect → 70f stun (`747`). |
| `748` | Z-Burst Combo Breaker | `Hold L1` while hitstunned | `-1000` | Invulnerable burst shockwave knocking attacker away. |
| `750, 754, 755` | Super Dash / Sky-Dash / Flight | `□+△`, `Up+□+△`, Air `Tap Up` | 0 | Homing pursuit (`750`) & 8-way DBZ Flight (`755`). |
| `760, 761` | Physical Heavy Clashes | Simultaneous close melee | 0 | Mutual flyback (`760`, failsafe timeout `55f`) & ground-skidding clash (`761`). |
| `770, 772` | Wall Bounce / Ground Bounce | From `1200` / `610` | 0 | Floor-clamped (`pos y = 0`) rebound states for combo extension. |
| `1000, 1200` | Chord Specials | `×+□` Rush Strike / `○+△` Breaker | 0 | Super-cancelable into `3055`, `1116`, `3060`, `3065` on `movecontact`. |
| `1105, 1106` | Soft Ki Blast (Ground / Air) | Standalone `Circle` (`b`) | 0 | Strictly isolated from `R1 + Circle` (`command != "hold_z"`). |
| `1115, 1117` | Hard Ki Blast / Air Barrage | `Tap R1` (`var(25) = 1..11`) | `-250` | Ground 2-hit blast (`1115`) / Air 3-shot explosive barrage (`1117`). |
| `1015/1016, 1018` | **R1 + Square** (Signature 1) | `hold_z + x` (Ground / Air) | **`-500`** | **Phase 2.5 Authentic:** Gohan = **Masenko** (forehead stacked-palm charge `pose 16` + golden spark `2060` → high double-palm thrust `pose 17` firing jagged golden-amber beam `2061/2062`); Vegeta = **Spirit Breaking Cannon** (relentless Saiyan rushdown `1015→1016/1017` + point-blank gut detonation / air dive-rush `1018`). |
| `3055, 3056` | **R1 + Triangle** (Super Tier) | `hold_z + y` (Ground / Air) | **`-1000`** | **Phase 2.5 Authentic:** Gohan = **Kamehameha** (SSJ2 Flash Kamehameha) (blazing electric cyan-blue beam `2063/2064` + Budokai Eye Cut-In); Vegeta outside Ultra Ego = **Big Bang Attack** (Super Tier! One-arm straight-out open-palm stance `pose 16`, crackling electric-blue sphere `2070`, massive `ampl=-16` screen shake, 480×420 sky-pillar mushroom-dome explosion `2071`, crater `2301`). |
| `1116, 1118` | **R1 + Circle** (Technical) | `hold_z + b` (Ground / Air) | **`-500`** | **Phase 2.5 Authentic:** Gohan = **Super Dragon Flight** (invulnerable-startup melee rising anti-air uppercut launcher — cancelable on hit into Super Dash/Flight/Air Kamehameha); Vegeta outside Ultra Ego = **Galick Gun** (authentic Saiyan Saga side-coil charge `pose 17` → royal violet-magenta beam `2072/2200` + downward air Galick Gun). |
| `3065/3066, 3060, 3068` | **R1 + X** (Cinematic Ultimate) | `hold_z + a` (Ground) | **`-2000`** | **See Ultra Ego destruction techniques below for form 5.** Gohan uses **Super Kamehameha** in base, **Raging Masenko** in SSJ and **Father-Son Kamehameha** in SSJ2. SSJ2 forward + R1 + Cross selects **Two Blows**. Vegeta = Distance-triggered dual-DNA (**Pain Rush** `3065` at close range `<= 320px`, **Final Flash** `3060` at mid/long range `> 320px`). |
| `3100, 3105, 3106` | Beam Struggle | Opposing Super/Ultimate beams | 0 | Cosmic speedlines, 9-stage mash meter, white-out detonation. |
| `3500` | Canon Transformation | `R2+L1` | `-1000` | Gohan `Base→SSJ→SSJ2`; Vegeta `Base→SSJ→SSJ2→SSG→SSB→Ultra Ego`. Phase 1 adds `var(34)` release latch. |

---

## Phase 1 Standardized Rules
1. **Zero KFM Ghost Commands:** All 24 legacy `kfm720` motion-input specials/supers (`3050, 3000, 1000–1420`) are removed from `.cmd`.
2. **Strict `R1` Modifier Isolation:** Unmodified normals require `command != "hold_z"`; pressing `R1 + Face` with insufficient Ki sets `var(23) = 1`, cleanly rejects the special, fires NO fallback normal, and triggers NO `Tap R1` blast on release.
3. **Hit-Confirm Cancel Integrity:** Normals only cancel on `movecontact` (never on whiff).
4. **Progressive Damage Scaling:** `[Statedef -2]` `AttackMulSet` applies progressive combo dampener (`max(0.35, 1.0 - enemynear, gethitvar(hitcount) * 0.045)`) multiplied by form/Ultra Ego bonus so long strings remain balanced.
5. **Exact Locked Ki Economy:** Every `R1+□` (`500`), `R1+△` (`1000`), `R1+○` (`500`), and `R1+×` (`2000`) deducts its exact locked Ki amount once per valid activation.


## Phase 1/2 route checkpoint

- Gohan can chain □ → □ → ↓+△ → Up → □ → × → △. Square during launch hitstop queues pursuit and the first punch together. Variable 18 holds that request until the chase resolves or is interrupted.
- Vegeta can step in with □ → □ → △ → △ and cancel into R1+□ for 500 Ki. Seven strike contacts occur at ticks 3 through 27, four ticks apart. The blast and defender launch share tick 31.
- Rebuild command, animation and state files with `python3 tools/build_ikemen.py --combat-only`. This mode reads the local checkout and skips sprite generation.
- Run `python3 tools/test_routes.py` on macOS. It copies IKEMEN to a temporary folder, injects inputs via AssertInput, records both fighters in the Lua match loop and removes the copy on exit. Keep controllers neutral during tests.

## Timed links and defense

- For the longer air route, use □ → □ → ↓+△ → Up → □ → × → delayed □ → × → △. Let the first kick connect and press Square as the impact pause releases. A second re-entry is locked out until landing or interruption.
- For extended pressure, use □ → □ → △ → △ → delayed □ → □ → △ → △ → R1+□. The first delayed Square steps in and reopens the chain. A third light can also lead into this step. Blocks and misses never earn a step.
- Both links check MoveHit ticks 2 through 5. The regular face-button buffer still applies. Variables 13 and 14 track the air and ground links respectively.
- During hitstun release L2 and tap it just before the next normal lands. A three-tick deflection sends the attacker into recoil. Press Square to punish. A miss leaves the defender vulnerable. Holding L2 before the string still guards normally.
- The deflection covers close normals, the launcher and air normals above 40 units. It excludes throws, specials, beams and cinematic sequences. Variables 15 and 16 track a fresh L2 press and a 40-tick cooldown. States 765, 766 and 767 handle the attempt, turnover and recoil.
- Run `python3 tools/build_ikemen.py --arcade-fx` on macOS with Swift to rebuild the spark, streak and dust sprites from `tools/arcade_fx.swift`. Run `--combat-only` separately to rebuild the fighter scripts.

## Reactions and displaced air

On macOS with Swift, run `python3 tools/build_ikemen.py --reactions` against the existing fighter archives. Follow with `python3 tools/build_ikemen.py --combat-only` to regenerate the combat scripts and action tables.

The palette pass uses the gold Vegeta drawing from the same damage tier. Each of the 22 poses has its own hair outline. The compiler checks the forehead and the area around the eyes, nose and cheeks before applying the tint. If a source drawing changes, review its outline and skin coordinates together. Only the three grapple drawings use this pass in base form.

The rig bakes indices 22–37 from index 9 for each appearance. Eight expressions control the eyes and mouth before the neck rotates. Gohan and Vegeta have different shoulder and hip timing. The ground keys plant the boots and the air keys let them trail and rotate into a landing.

Actions 5130–5136 advance the pose during hit shake. Cannon alternates body and high reactions before launching. Keep hit actions 5000–5199 in the engine's standard range, even after a transformation. RemapSprite selects the correct artwork. Offsetting the action numbers causes common state 5030 to restart the rise and skip the transition. The native tests compare all eight hit times and the defender's state and action on each tick from first damage through the bounce for base and transformed fighters.

Effects 2354–2356 play behind the fighters on fast movement, takeoff and confirmed impact. Each has a separate ID so a long hit pause cannot stack copies. Rebuild them with `--arcade-fx` and regenerate action tables with `--combat-only`.

## Offensive poses and contact

The first impact still begins on the same animation element. Each later contact key repeats the original attack box through the end of its active window. Preserve these ticks when changing the drawings. The game still uses the original hit pause and cancel rules.

Gohan crouches before driving up and tucks his leg as he catches the opponent in the air. A delayed second Square changes action 600 to 601 and the following kick changes 630 to 631. The state numbers remain 600 and 630. The second pair changes shoulder and boot height. His overhead windup leads into a descending punch. Vegeta uses a shorter load, a low cross, a high straight and a turning kick. He finishes air strings with a downward kick. His Cannon opener uses the knee pose. Its seven hits lead into a palm blast on tick 31.

The attack rig uses the shoulder, elbow, spine and supporting knee. It anchors the foot for grounded punches and joins the upper body to the existing flight legs at the belt. The head keeps its original outlines and hairline. Effects 2357–2360 draw the paths of an uppercut, kick, downward strike or straight behind the attacking limb.

Run `python3 tools/build_ikemen.py --attacks` to rebuild the offensive sprites. Use `--arcade-fx` for trails and `--combat-only` for action tables, commands and remaps. Run `python3 tools/verify_attacks.py`, `python3 tools/verify_phase1.py` and `python3 tools/test_routes.py` before publishing.

## Mac playtest

Open `DBZ Pain Playtest.command` from Finder. Select a fighter and either practice or fight a level 4 CPU. Practice leaves P2 available for a second player. Combo practice starts close. Movement practice starts 640 units apart. Combo and movement practice start with 1500 Ki. Beam practice starts 1130 units apart with 3000 Ki. The launcher copies the latest installed engine, fighters and controls to a temporary directory per match. Local saves and settings stay in the project. Esc exits the match and the selector returns after the game closes. Done closes the selector.

For one match from Terminal, use `python3 tools/playtest.py gohan`, `vegeta`, `gohan-cpu`, `vegeta-cpu`, `gohan-move`, `vegeta-move`, `gohan-range` or `vegeta-range`. The launcher requires the local macOS IKEMEN binary. The launcher prints the route for Player 1. On the keyboard A is Square, S is Triangle, Z is Cross, D is R1 and W is L2.

## Movement and impact framing

Double-tap forward and hold the second tap. Gohan builds speed over two steps and slides farther on release. Vegeta bursts earlier and plants harder. Press light, kick, heavy or launcher during the approach to carry some speed into the first attack. Guard stops the run. Double-tap back from idle guard before pressure reaches you to retreat. A backstep cannot cancel blockstun.

Jump and double-tap forward or back. Gohan travels faster on approach. Vegeta has a lower ground retreat. Flight eases toward the held direction. The opening of each air dash commits to the direction before control returns.

The launcher, spike, timed reversal and Cannon detonation can trigger a 12-tick camera move. The offset is relative to the current view and fades with the zoom. Hitstun, round end, a wide separation or the super director releases it.

## Scouter portraits

R2 + L1 or C + Q spends 1000 Ki to transform. R2 or C charges. The small portrait follows the current form on either side. Vegeta's two golden forms share body art and SSJ2 gains blue electrical accents in the portrait. The original small and large faces stay in slots 9000,0 and 9000,1. Run `python3 tools/build_ikemen.py --portraits` after changing form art. The damage remaps reset sprite mappings, so the portrait is reapplied after every tier change. The native engine clears form mappings at the round boundary.

To check this visually, transform both players in practice, take damage through a clothing change, finish the round and check the opening portraits. Repeat with Vegeta as P1 to check the opposite side.

## Face buttons and beam travel

Both fighters have 1295 life. Square punches, Cross kicks and Circle fires a small Ki shot. Triangle starts a heavy and can follow a punch with a kick for Vegeta. Existing chords and the R1 wheel still take priority. A neutral standing heavy has five startup ticks and seven active ticks. On a miss it lasts 30 ticks. On contact the fighter can chain or recover earlier.

Try □ → × → □ → × → delayed × → □ → △ → △. On the fourth contact, let the hit pause end and tap Cross on hit ticks 2–5. The second kick and Square step share one refresh per string. Holding guard or missing the kick prevents the refresh. The defender can still interrupt with a fresh timed guard.

Projectile heads keep their hitboxes and damage. Actions 2600–2606 grow at the corresponding projectile velocity. Actions 2610–2616 round the trailing edge as it leaves the hand. Aerial variants match the launch angle. The clash uses the current separation and mash lead to place the meeting point. The two scripted finish effects scale to the victim’s position.

## Cinematic timing

The form advances on element four at move tick 14. A 60-tick super pause shows the new face for 18 ticks after a two-tick flash, then settles on the silhouette for 40 ticks. Both fighters resume from the held simulation frame. Control returns at move tick 38. Air transformations skip floor effects.

Form selection uses var(40), including the two golden Vegeta forms that share a body bank in var(41). Actions 2791–2795 select the reveal and 2781–2785 select the aura. Add 100000 times the form number to 2740 for solo charges, 2750 for Pain Rush and 2700 for the struggle winner. Group 2702 uses indices 10 × form plus panel 0–3. Keep the spirit on Gohan’s charge and release panels. Check both facings and confirm the HUD changes with the body.

### Ultra Ego

The [Granolah arc recap](https://en.dragon-ball-official.com/news/01_1272.html) and [fight against Gas](https://en.dragon-ball-official.com/news/01_1331.html) informed the risk and recovery behavior. The numbers below are game balance decisions.

- When Vegeta loses life in hit stun outside guard, add twice the life lost as Ki, capped at 95 per tick. Add one stack per damaging tick, up to eight. Each adds 0.04 to the attack multiplier before combo scaling. Health and hit stun still apply. Variables 57 and 58 track life and the current loss.
- The first frame back in control shows a violet flare. Variable 59 gives the CPU a short chance to retaliate at close range, expiring on attack or after 24 controllable ticks. Human players retain control.
- Use `vegeta-form` in the playtest launcher for Blue against CPU Gohan, or `gohan-form` for SSJ Gohan against CPU Ultra Ego. Press R2 + L1 or C + Q to transform, then R1 + Cross or D + Z to spend the remaining 2000 Ki. The launcher changes only the temporary fighter definitions.

#### Ultra Ego movement and expressions

Use `DBZ Pain Playtest.command ego-practice` to observe the movement, or `ego-cpu` to start in Ultra Ego against CPU SSJ2 Gohan. The normal roster still starts in base form. The performance takes its cue from [Vegeta smiling under pressure in chapter 75](https://animehunch.com/dbs-chapter-75-breakdown-ultra-ego-vegeta-isnt-done-yet/) and the fight against Gas. Allow the first jolt to read before bringing his eyes back up.

Group 400 and its two damaged variants use the same choreography. The added poses occupy 100–119. The walk passes through a narrow step, the dash leads with the shoulder and the jab extends from an open chest. Use the original body bank for the other four transformations. The six idle keys run for 34 ticks. Action 40003 plays a 19-tick chin lift and forward lean only on a fresh recovery in standing neutral. It never changes control or velocity. An attack, guard or movement can interrupt it immediately. The normal hit actions keep their engine numbers for launches and knockdowns.

For a manual check, take one standing punch and wait for the shoulder roll to settle. Repeat and press Square or L2 as soon as control returns. Try □ □ △ △ R1+□ at close range, then repeat from the other side. Compare the miss recovery and active frames against Blue. Check a launch, a knockdown and both costume damage levels. Rebuild with `--reactions`, `--attacks` and `--combat-only` in separate invocations after changing the pose rig.

### Ultimate release timing

Gohan’s ultimate moves from the stance to a side charge, then releases on tick 38. Vegeta’s wide charge releases on tick 44. The camera eases back before either projectile needs the wide view. The fast specials keep their original release ticks and return to guard through a separate recovery pose.

The timing study used recording 14 at 6.28–10.95 seconds for silhouette, hold, close-up and release. Recording 15 at 37.16 and 111.46 seconds shows the airborne reach and readable space between the fighters. The game uses its own existing art.

During Pain Rush state 3067, variables 6 and 7 track the current and last observed attack tick. The twenty flurry contacts land at ticks 4 through 80 in steps of four. The finishing damage lands at ticks 92, 100 and 108 after beam release at 88. A stalled attack tick cannot deal damage twice.

## Grounded Triangle moves

Read arrows facing right. Mirror left and right when you switch sides. Press the direction with Triangle on the ground. For the three upward inputs, press Triangle before takeoff. In the air Triangle keeps its spike. The R1 wheel and button chords keep priority.

| Direction | State | Gohan | Vegeta |
| --- | --- | --- | --- |
| ↑ | 216 | Rising intercept | Vertical heel |
| ↗ | 217 | Flying knee | Leaping overhand |
| → | 211 | Step-through straight | Driving side kick |
| ↘ | 213 | Shin kick | Low driving punch |
| ↓ | 410 | High launcher | Short launcher |
| ↙ | 214 | Duck and dig | Boot sweep |
| ← | 212 | Slip and return | Pullback check |
| ↖ | 219 | Fadeaway heel | Retreating uppercut |

The low attacks are Gohan’s shin kick and Vegeta’s driving punch and sweep. Guard them crouching. Both up-forward attacks, Gohan’s fadeaway heel and Vegeta’s vertical heel require standing guard on the ground. Try Square into a directional heavy, then Down + Triangle on a grounded hit and Up to chase. Missing commits you to the full recovery.

The same point damage now takes about 15% less of a full bar. The ratio is 1100 / 1295. Run `python3 tools/test_heavies.py` on macOS to exercise all nine inputs from both sides against a standing target.

### Gohan at the Cell Games

Base keeps its original bounce and guard. Super Saiyan stays compact and ready to intercept. SSJ2 settles into a 73-tick low-hand stance with intermittent lightning. The first two standing punches connect one tick earlier, while a miss still commits Gohan to recovery. He gathers for one tick before accelerating into a dash. The air dash, launcher follow-up and Super Dragon Flight emphasize sudden acceleration. The [official Gohan profile](https://en.dragon-ball-official.com/news/01_1166.html) informed the contrast between restraint and a decisive attack.

In SSJ2, R1 + Cross carries the right-palm pose from the Father-Son Kamehameha cut-in into the playable charge, release and clash. R1 + Square keeps both hands on Masenko. Pose indices 100–118 in groups 200, 1200 and 1700 cover the new SSJ2 movement and attack art across damage levels.

Run the playtest launcher with `cell-practice` for close-range drills or `cell-cpu` to face Ultra Ego Vegeta. Try Square, Square, Down + Triangle, Up, then Square, Cross, Square, Cross, Triangle with a separate press for each hit. To regenerate Gohan's sprites and combat data, run `python3 tools/build_ikemen.py --gohan`, then `python3 tools/verify_phase1.py` and `python3 tools/verify_attacks.py`.

### SSJ2 directional specials and finishers

The [official Cell Games profile](https://en.dragon-ball-official.com/news/01_1166.html) describes two punches against Cell, Gohan countering a huge beam, and his last right-handed Kamehameha. The names, frame data and directional inputs here are gameplay choices. Forward is relative to the opponent. These changes apply on the ground.

| Input | Ki | How to play |
| --- | ---: | --- |
| Forward + R1 + Square | 500 | Flash Kick covers a short gap. Tap Up on a clean hit to chase into an air string. A miss or block leaves Gohan grounded. Neutral keeps Masenko. |
| R1 + Triangle | 1000 | Flash Kamehameha releases on action tick 14 instead of 18. It has higher projectile priority against ordinary shots. It cannot answer an ultimate in a beam struggle. |
| Forward + R1 + Cross | 2000 | Two Blows starts with a 102-tick cut-in. The first punch is live on ticks 21–31. Its dash stops after 11 ticks and cannot turn around. The second hit on follow-up tick 36 sends a pressure wave across the sky and changes the arena only after contact. |
| Neutral R1 + Cross | 2000 | Only SSJ2 has Father-Son Kamehameha, at any range. SSJ2 charges alone before the camera reveals Goku. The right-hand release stays in the clash victory shot. |

The opponent can time L1 against the first punch. A sufficiently stronger standing guard can brace it and take chip. During an incoming ultimate beam's response window, even a forward input yields to the beam route. The kick and two blows never start a struggle. Super Dragon Flight remains on R1 + Circle. Aerial commands retain their prior behavior.

Use `python3 tools/build_ikemen.py --cell-games` to rebuild the SSJ2 wheel, pressure wave and scripts. Run `python3 tools/verify_phase1.py` and `python3 tools/verify_attacks.py` afterward. Use `cell-cpu` for a match or `cell-practice` to drill confirms.

### Gohan’s SSJ2 awakening

Only SSJ → SSJ2 uses the recording. Base → SSJ keeps its 60-tick hold. The 220-tick insert spans the bird crossing the eye, the pause against black, the red snap, release and stillness. The fighters freeze together. The live form changes at state 3500 tick 14 before the full-screen cover, so on return the portrait and remap already match. Gameplay costs and live startup are unchanged.

The checked-in fighter banks contain the 53 video-only cels. To rebake them on macOS, pass the supplied 1180 × 946 recording (`ScreenRecording_12-30-2026 01-44-45_1.mov`) to `python3 tools/build_ikemen.py --awakening "/path/to/recording.mov"`. The source video and audio are outside Git. Use `gohan-form` for the test match. The idle rig rolls the rear shoulder forward five source pixels without changing the face, planted boots or palm release.

### Cinematic color and Vegeta’s debuts

The original game panels, the video-only Gohan cels and the new manga prints all use `tools/arcade_grade.swift` at build time. The 480 × 270 lattice, fixed dither, indigo ink, 16 color levels per channel and 3× scan rows are shared. Use `awakenings.compile_cinema` when adding a new opaque cinematic source. Lettering stays on an independent layer. For a complete rebuild preserve the supplied recording cels from the installed bank. No video path is needed at runtime.

Vegeta’s first Super Saiyan reveal takes 120 ticks. It opens with a fist, cuts to the eyes and settles on the armored grin. Ultra Ego takes 720 ticks. The active opponent supplies action 2994 plus their form offset. Vegeta supplies action 2995 from dedicated group 2987 in black hair and compact chest armor without a scouter, tail, hip flaps or shoulder guards irrespective of the live form. The screen-space hit at tick 18 changes neither health nor position. The wound appears at 54, the laugh at 81 and the line at 155. The roar starts at 299. The guitar cue starts at 456, the ear close-up at 504 and the last smirk at 706. Screen direction remains fixed on both sides. SSJ2, God and Blue retain 60 ticks. The [Android arc account](https://en.dragon-ball-official.com/news/01_3878.html) and [Granolah account](https://en.dragon-ball-official.com/news/01_1574.html) inform the two choices. No audience ranking is implied.

Use `python3 tools/build_ikemen.py --royal-panels` to rebuild the Vegeta panels. Use `prince-form`, `vegeta-form` and `gohan-form` in the launcher to test SSJ, Ultra Ego and SSJ2 respectively. Press R2 + L1 or C + Q at 1000 Ki to trigger the change.

### Match music

IKEMEN discovers `external/mods/dbz_score.lua` in the menu build. Direct matches start before mod discovery, so `tools/playtest.py` loads that same module in the test copy of CommonLua. Leave the controller config in the checkout untouched. Use the playtest launcher for quick matches.

The playlist opens on the first active round tick. Vegeta in player one, Sunset Overpass, or an Ultra Ego opponent at spawn selects Abyss followed by Iron. Other Rocky Wasteland matches open with Canyon followed by Iron. The playlist is chosen once each round.

| Change | Music entry | Return to play |
| --- | --- | --- |
| Teen Gohan SSJ to SSJ2 | Fracture at the red snap, hold tick 116 | Continue under player control |
| Vegeta base to SSJ | Pride at the gold flash, hold tick 60 | Continue under player control |
| Vegeta entering Ultra Ego | At tick 456 play `ultra-ego.mp3` from the stage music folder | Without that file the current track continues from the same playhead |
| Other changes or already transformed at spawn | No cue | Continue the active track |

One native music stream follows the match mixer. Another scored reveal takes over immediately. A tie on the same tick goes to P1. At natural completion, the decoder playhead advances the playlist. Missing cue files leave the current track alone. When adding forms, match the previous and new logical form in state 3500. Count from the first held tick and verify against the animation. Never infer a transition from a sprite bank alone.

Run `python3 -B tools/verify_score.py` on the Mac for three disposable matches with the game mixer muted. It checks the cue offsets, interrupted and uninterrupted themes, and the handoff to Iron. Also listen with the audio on after changing a mix.

### Ultra Ego reveal assets

Run `python3 tools/build_ikemen.py --ego-film "/path/to/ScreenRecording_01-01-2027 5.mov"` to import the supplied 1180 × 628 fan animation. Use `--royal-panels` without the movie to preserve the installed film cels. The source is the user's recording of [Renan Roque’s fan animation](https://youtu.be/PH71ZLSGNdE). The recording stays outside Git. Only the solo shots selected in `tools/ego_reveal.py` enter group 2986. Each uses the shared arcade grade at 480 × 270 with one reusable 1440 × 810 scanline overlay. New opponents must supply action 2994 per bank, with a screen-left windup and contact on tick 18.

The twelve-second cue in `assets/aftermath/vegeta_ego.wav` combines approved efforts B01, B02 and T04 with the recording's isolated laugh and two lines. The separate 22.15-second theme in `ikemen/data/dbzpain/music/ultra-ego.mp3` comes from the same upload (151.87–174.02 s). The mix compensates for volume changes under dialogue. After the excerpt, the round playlist advances. Verify with `python3 tools/verify_score.py` on macOS. Use the `vegeta-form` tester and R2 + L1 to play the transition.

### Ultra Ego destruction techniques

Only Vegeta in form 5 uses the following kit. His Dragon Ball wheel changes names with the form. The buttons, Ki costs and Scouter layout stay the same.

| Input | Ki | Result |
| --- | ---: | --- |
| R1 + Square | 500 | Spirit Breaking Cannon |
| R1 + Triangle | 1000 | Hakai, a single compact destruction projectile on ground or in air |
| R1 + Circle | 500 | Double Galick Cannon, two streams on one hit timeline on ground or in air |
| R1 + Cross up close | 2000 | Hakai rush at 320 body units or less, ending in a point-blank collapse |
| R1 + Cross at range | 2000 | Sphere of Destruction at over 320 body units |
| Forward + R1 + Cross | 2000 | Final Flash at any ground distance |

An opposing beam in its response window selects Final Flash even without forward. Neither the rush nor the sphere can start a beam clash. Read the palm before the dash, or wait for the sphere to approach and press L1 just before it hits. The 180-tick sphere insert starts on move tick 14. The projectile leaves his hands on tick 52. Only a clean hit breaks the stage.

The close finish uses an 18-tick loop with two attacks per full cycle. Nine impacts after the opener and three pulses at the palm make 13 hits. Confirm against a fresh opponent on the opposite side of the screen to check the mirrored panel and camera. The new inserts use the existing wind and impact effects. Dedicated move dialogue has not been recorded.

The [official Granolah recap](https://en.dragon-ball-official.com/news/01_1272.html) informs the damage-driven form behavior. The [Cell Games recap](https://en.dragon-ball-official.com/news/01_4593.html) informs Gohan’s placement. Move routing, choreography and cross-era ranks are game adaptations.

Use `python3 tools/build_ikemen.py --destruction` to rebuild the four arcade panels, animated projectiles, wheel labels and fighter scripts. Verify with `python3 tools/verify_phase1.py` and `python3 tools/verify_attacks.py`. Launch `./"DBZ Pain Playtest.command" ego-cpu` for Ultra Ego against CPU SSJ2 Gohan.

## Ultimate direction and arena damage

Use the finisher fights in the playtest menu for a 3000 Ki start against a CPU with 2000 Ki. On the ground, R1 + Cross spends 2000 Ki. Both fighters stay live for the response window. A solo move then holds both fighters on tick 14, before the rush or projectile, and hands control back to the defender before contact.

| Move | Charge hold | Release | Clean hit |
| --- | ---: | --- | --- |
| Base Gohan, Super Kamehameha | 168 ticks | Solo cyan charge and two-hand release on tick 38. | Blue column and stage break |
| SSJ Gohan, Raging Masenko | 168 ticks | Overhead gold charge and two-hand release on tick 38. | Blue column and stage break |
| SSJ2 Gohan, Father-Son Kamehameha | 168 ticks | Goku joins Gohan for the one-handed charge. Projectile on move tick 38. | Blue column, shattered wasteland or bridge |
| Vegeta, Final Flash | 180 ticks | Push in on two widely separated charges. Projectile on move tick 44. | Orbital blast and burning terrain |
| Vegeta, Pain Rush | 102 ticks | Close approach at or below 320 body distance. Attack starts on move tick 21. | Confirmed rush, violet dome and rubble |

A clean hit plays the 66-tick destruction insert. No damage bonus is attached to the insert. Both arenas swap to a second parallax landscape with drifting cinders. The swap survives the rest of the round and resets during the next introduction. Collision and camera limits stay in place.

### Guard and cross-era strength

R1 specials leave 12 ticks of block stun with roughly 5% chip per contact. Ordinary slips do not bypass ultimate hits. Tap L1 for 250 Ki during the last six predicted ticks before impact, even while holding L2. A successful read crosses behind the attacker. An early read is vulnerable and consumes the attempt. Evade a rush at its opener.

Use `tools/power_scale.py` for matchup balance. A fighter needs at least a 12-point lead and a standing guard to brace an ultimate. A smaller lead, equal strength, or a weaker defender means full damage and guard break. A successful brace still takes potentially lethal damage, slams the fighter back and locks them in guard stun for 28 ticks after the last hit. Wider leads at 20 and 30 reduce that damage in steps. No clean-hit insert plays on a brace.

Ranks are tuning values, independent of attack scaling and body banks. Register each fighter and era separately and list forms in var(40) order. The current scale puts Cell Games SSJ2 Gohan just above SSJ2 Vegeta and a full bracket below God. Base Vegeta cannot brace that attack. For new entries test the same attack unguarded, against a peer, and across each threshold on both sides. Rebuild with `python3 tools/build_ikemen.py --combat-only`.

### Struggle rules

Start two beam ultimates within 12 live ticks. A timely response selects Final Flash even up close. Rushes and spheres cannot enter a beam battle. Tap any face button from struggle ticks 4 to 153. One fresh press per tick counts. The CPU competes every nine ticks. The verdict at 156 awards one win or separates both fighters on equal scores. Only the winner of an ultimate struggle gets the full character insert and landscape break. Regular beam clashes use their own startup checks.

### Adding a rival and a cut-in

1. Register fighter definition names, including transformed aliases, in `tools/rivals.py`. Add each two-turn exchange once in speaking order in `DUELS`. Supply mono 24 kHz PCM16 WAV clips under `assets/aftermath/`. Each turn has 78 ticks and captions are generated at build time. Use the generic caption fallback for unregistered opponents.
2. Add the fighter's timing, art and effects in `tools/finishers.py`. All full-screen fighter PNGs start with the roster slug. The shared Swift renderer converts them to a 480 × 270 pixel grid with stepped colors, ink shadows, halftones and dry-brush corners. Bind the resulting `arcade-` sprites to group 2702 at 1440 × 810 with axis 720,405. Keep illustration text out of the art so facing can mirror.
3. Run `python3 tools/build_ikemen.py --finishers`, `python3 tools/verify_attacks.py` and `python3 tools/verify_phase1.py`. Check both player sides, guard, evasion, ties, KO and round reset in IKEMEN. Keep the cinematic insert separate from simulation damage.

### Energy animation

All beam trails, heads and palm bursts cycle eight cels. Sprite groups 2800 through 2803 hold the shaft, leading edge, hand flare and clash. The struggle reads the original attack once on entry. A simultaneous ultimate uses Gohan's cyan, amber or blue-white energy according to form. The contact point uses the actual shaft width of 640 or 960 pixels. Regular struggles use Masenko amber, Kamehameha cyan, Galick violet. The hit-confirmed Pain Rush finish has a violet and gold beam.

Use the existing projectile velocity, facing, angle and start offset for travel. Each trail keeps its head aligned to the projectile and retracts at the palm. The shared clash uses one animated center, owned by Player 1. Both beams scale against the live score and separation. The visual effects have no independent attack boxes.
