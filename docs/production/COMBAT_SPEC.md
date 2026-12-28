# DBZ Pain — Combat Specification (Phase 0 Audit + Phase 1 Standard)

Simulation Rate: **60 Hz** (`1280×720` localcoord)

---

## Core State Registry (Verified Across `teen_gohan` & `vegeta`)

| State ID | Category | Command / Trigger | Ki Cost | Notes / Status |
| :--- | :--- | :--- | :---: | :--- |
| `0, 11, 20` | Locomotion | Neutral / Crouch / Walk | 0 | Overridden with `var(41)` form-persistent anims. |
| `100, 101` | Ground Dash + Brake | `F, F` | 0 | Blazing dash (`26.5 × speed_mult`) + dust skid-brake (`101`). |
| `105` | Backdash Hop | `B, B` | 0 | 7-frame `NotHitBy = SCA` invuln hop. |
| `102, 107` | Air Dashes | `F, F` / `B, B` (Air/Flight) | 0 | Mid-air directional dashes with `AfterImage`. |
| `120, 130–132, 140, 150–155, 720` | Guarding | Hold Back or Hold `L2` (`hold_w`) | 0 | All 11 guard states overridden with `var(41)` + `RemapSprite` lock. |
| `200, 205, 208` | Ground Light Chain | `Square` (`x`) | 0 | Sticky magnet step-in; `movecontact` hit-confirm chains only (whiff self-cancels removed in Phase 1). |
| `230` | Ground Kick | `Cross` (`a`) | 0 | Freestyle bidirectional link (`var(30) < 6`). |
| `210, 215` | Ground Heavy 1 & 2 | `Triangle` (`y`) | 0 | Heavy punch → heavy elbow (`215`); bidirectional `H→L` / `H→H→L`. |
| `218` | Heavy Sticky Dig-In | `Hold Triangle` (`var(33) >= 5` on contact) | 0 | 18f hitstop, `-1.4` pushback, 34f hitstun, target impact flash. |
| `400, 410, 430` | Crouching Normals / Launcher | `Down + □ / △ / ×` | 0 | `410` (`Down+△`) launches (`vel -3.2, -23.5`) into Air Chase (`605`). |
| `600, 630, 610` | Aerial Normals | `□ / × / △` (Air/Flight) | 0 | `610` (`j.△`) triggers Ground Bounce (`772`, floor-clamped). |
| `730` | Ki Charge | `Hold R2` (`hold_c`) | +16/tick | Flowing aura, ground ripples (`2330`), Budokai eye flash (`2410+`). |
| `740` | Instant Transmission | `Tap L1` (`var(24) = 1..10`) | `-1000` | Teleports behind opponent; 12f invuln. |
| `745, 746, 747` | Counter Breaker | `Hold L1` (`hold_d`) | 0 | `ReversalDef` + `Clsn1` parry + `HitOverride` blast deflect → 70f stun (`747`). |
| `748` | Z-Burst Combo Breaker | `Hold L1` while hitstunned | `-1000` | Invulnerable burst shockwave knocking attacker away. |
| `750, 754, 755` | Super Dash / Sky-Dash / Flight | `□+△`, `Up+□+△`, Air `Tap Up` | 0 | Homing pursuit (`750`) & 8-way DBZ Flight (`755`). |
| `760, 761` | Physical Heavy Clashes | Simultaneous close melee | 0 | Mutual flyback (`760`, failsafe timeout `55f`) & ground-skidding clash (`761`). |
| `770, 772` | Wall Bounce / Ground Bounce | From `1200` / `610` | 0 | Floor-clamped (`pos y = 0`) rebound states for combo extension. |
| `1000, 1200` | Chord Specials | `×+□` Rush Strike / `○+△` Breaker | 0 | Super-cancelable into `3055`, `1116`, `3060`, `3065` on `movecontact`. |
| `1105, 1106` | Soft Ki Blast (Ground / Air) | Standalone `Circle` (`b`) | 0 | Strictly isolated from `R1 + Circle` (`command != "hold_z"`). |
| `1115, 1117` | Hard Ki Blast / Air Barrage | `Tap R1` (`var(25) = 1..11`) | `-250` | Ground 2-hit blast (`1115`) / Air 3-shot explosive barrage (`1117`). |
| `1015/1016, 1018` | **R1 + Square** (Signature 1) | `hold_z + x` (Ground / Air) | **`-500`** | **Phase 2 Split:** Gohan = **Masenko** (fast golden burst beam, ground `1015` / downward air `1018`, beam-clash capable); Vegeta = **Spirit Breaking Cannon** (relentless Saiyan rushdown combo `1015→1016/1017` + point-blank gut detonation / homing air rush `1018`). |
| `3055, 3056` | **R1 + Triangle** (Super Beam) | `hold_z + y` (Ground / Air) | **`-1000`** | **Phase 2 Split:** Gohan = **Super Kamehameha** (blazing cyan-white multi-hit beam + Budokai Eye Cut-In); Vegeta = **Galick Gun** (crushing royal violet beam + Saiyan Saga downward-angled air Galick Gun). |
| `1116, 1118` | **R1 + Circle** (Technical) | `hold_z + b` (Ground / Air) | **`-500`** | **Phase 2 Split:** Gohan = **Super Dragon Flight** (invulnerable-startup melee rising anti-air uppercut launcher — cancelable on hit into Super Dash/Flight/Air Kamehameha, NOT a projectile); Vegeta = **Big Bang Attack** (palm-charged oversized explosive energy sphere `2206` with detonation `2320`). |
| `3065/3066, 3060` | **R1 + X** (Cinematic Ultimate) | `hold_z + a` (Ground) | **`-2000`** | **CD-09 Locked (Full Cinematic Director in Phase 3):** Gohan = **Father-Son Kamehameha** (`3060` at all ranges); Vegeta = Distance-triggered dual-DNA (**Pain Rush** `3065` at close range `<= 320px`, **Final Flash** `3060` at mid/long range `> 320px`). |
| `3100, 3105, 3106` | Beam Struggle | Opposing Super/Ultimate beams | 0 | Cosmic speedlines, 9-stage mash meter, white-out detonation. |
| `3500` | Canon Transformation | `Create`, `R2+L1`, `R1+L1` | `-1000` | Gohan `Base→SSJ→SSJ2`; Vegeta `Base→SSJ→SSJ2→SSG→SSB→Ultra Ego`. Phase 1 adds `var(34)` release latch. |

---

## Phase 1 Standardized Rules
1. **Zero KFM Ghost Commands:** All 24 legacy `kfm720` motion-input specials/supers (`3050, 3000, 1000–1420`) are removed from `.cmd`.
2. **Strict `R1` Modifier Isolation:** Unmodified normals require `command != "hold_z"`; pressing `R1 + Face` with insufficient Ki sets `var(23) = 1`, cleanly rejects the special, fires NO fallback normal, and triggers NO `Tap R1` blast on release.
3. **Hit-Confirm Cancel Integrity:** Normals only cancel on `movecontact` (never on whiff).
4. **Progressive Damage Scaling:** `[Statedef -2]` `AttackMulSet` applies progressive combo dampener (`max(0.35, 1.0 - enemynear, gethitvar(hitcount) * 0.045)`) multiplied by form/Ultra Ego bonus so long strings remain balanced.
5. **Exact Locked Ki Economy:** Every `R1+□` (`500`), `R1+△` (`1000`), `R1+○` (`500`), and `R1+×` (`2000`) deducts its exact locked Ki amount once per valid activation.
