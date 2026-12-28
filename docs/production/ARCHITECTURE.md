# DBZ Pain — Technical Architecture

## Runtime Stack
- **Engine:** IKEMEN GO `v0.99.0` (`ikemen/Ikemen_GO_MacOS`, Mach-O 64-bit `x86_64`)
- **Resolution & Rate:** `1280×720` (`localcoord = 1280,720`), `60 Hz` (`Framerate = 60`, `GameFramerate = 60`, `VRetrace = 1`)
- **Offline Entry Point:** `Play DBZ Pain (IKEMEN GO).command` → launches `./Ikemen_GO_MacOS -AppleMagnifiedMode YES` inside `ikemen/`
- **Configuration:** `ikemen/save/config.json` (`Motif = "data/dbzpain/system.def"`, `ControllerStickSensitivity = 0.35`, `MaxExplod = 512`, `MaxHelper = 56`, `MaxPlayerProjectile = 256`, `MaxAfterImage = 128`)

---

## Directory Layout

| Path | Role |
| :--- | :--- |
| `ikemen/data/dbzpain/system.def` & `system.sff` | DBZ Pain Screenpack (chrome logo title screen, character select, versus, Demo Mode disabled) |
| `ikemen/data/dbzpain/fight.def` & `fight.sff` | **PROTECTED** Fight HUD (custom DBZ Scouter health meter `900,0`/`901,0` & Ki visor `910,0`/`911,0`) |
| `ikemen/data/select.def` | Active roster (`teen_gohan`, `vegeta`, `teen_gohan_ssj`, `vegeta_ssj`) and stages |
| `ikemen/data/common1.cns.zss` | Stock IKEMEN GO common states (Select states `0, 11, 20, 100, 101, 105, 120, 130–132, 140, 150–155` are overridden per fighter in `.cns` for form persistence & `L2` guard support) |
| `ikemen/chars/<slug>/` | Compiled fighter bundles (`.def`, `.cmd`, `.cns`, `.air`, `.sff`, `.snd`) |
| `ikemen/stages/` | `rocky_wasteland.def/.sff` (primary combat arena) and `sunset_overpass.def/.sff` |
| `tools/build_ikemen.py` | Master Python build generator for stages, fighters, screenpack, HUD wiring, and config |
| `tools/verify_phase1.py` | Automated static combat, Ki-economy, state-integrity, and protected-HUD SHA-256 regression suite |
| `assets/` | Source visual assets (`logo.png`, `gohan-ss2.png`, base/SSJ sheets, stage art) |
| `docs/production/` | Persistent production intelligence across Antigravity sessions |

---

## Fighter State & Variable Allocation (`teen_gohan`, `vegeta` + `_ssj` alts)

### Shared Engine Variable Map (CNS `var(n)`)
| Var | Owner / Purpose |
| :--- | :--- |
| `var(20)` | Hold-L1 (`hold_d`) frame counter (Tap `1..10` = Instant Transmission vs. Hold `>=3/8` = Counter Breaker) |
| `var(21)` | Counter Breaker once-per-hold latch |
| `var(22)` | Hold-R1 (`hold_z`) frame counter (`>=9` shows flush Special Palette HUD) |
| `var(23)` | R1 Palette used/attempted latch (prevents `Tap R1` firing after `R1 + Face` press, including insufficient Ki) |
| `var(24)` | L1 release snapshot for Tap-L1 Instant Transmission detection |
| `var(25)` | R1 release snapshot for Tap-R1 Hard Ki Blast detection |
| `var(26)` | Physical Heavy Clash cooldown (`115` ticks) |
| `var(27)` | Beam Struggle (`State 3100`) button-mash score counter |
| `var(28)` | Beam Struggle 9-stage tug-of-war meter cache |
| `var(29)` | Beam Struggle cooldown |
| `var(30)` | Bidirectional ground chain-switch counter (resets when `p2movetype != H`; caps infinite loops at `< 6`) |
| `var(31)` | Reserved / Beam Struggle state tracking |
| `var(32)` | Beam Struggle dialogue card selector |
| `var(33)` | Hold-Triangle (`hold_y`) frame counter for `State 218` Heavy Sticky Dig-In |
| `var(34)` | Transformation (`State 3500`) held-input release latch (added in Phase 1 to prevent double-transform deductions) |
| `var(40)` | Current Canon Form (`0` Base, `1` SSJ, `2` SSJ2, `3` SSG, `4` SSB, `5` Ultra Ego) |
| `var(41)` | Active `.air` Animation Bank Offset (`0`, `10000`, `20000`, `30000`, `40000`) |
| `var(42)` | Ultra Ego Manga damage-to-power rage stack (`0..8`) |
| `var(43)` | Max form cap (`2` Teen Gohan, `5` Vegeta) |
| `var(44)` | Starting form init flag (`0` Base slots, `1` `_ssj` alt slots) |
| `var(45)` | Last applied `RemapSprite` composite key (`var(41) + var(46)`) |
| `var(46)` | Live battle-damage tier (`0` Fresh `>65%`, `1` Torn `<=65%`, `2` Shredded/Bloodied `<=35%`) |
| `var(47)` | Current target `RemapSprite` composite key (`var(41) + var(46)`) |
| `var(48)` | Last triggered cloth/armor tear debris burst tier |

### Tracked Explod ID Map
- `2100..2104`: Hold-R1 Flush Special Palette HUD
- `2499`: Pre-Fight Intro Dialogue Banner
- `3101`, `3102`, `3105`, `3110`, `3115`: Beam Struggle Shaft, Dialogue Card, Orb, 9-Stage Meter, Speedlines
- `3510`, `3511`, `3512`: Cinematic Budokai Eye Cut-In, Cosmic Speedlines, Dramatic Dialogue Card (auto-cleaned on interrupt / round end in Phase 1)
- `7300`: Ki Charge Aura
