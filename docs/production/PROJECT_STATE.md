# DBZ Pain — Project State (Phase 0 Baseline)

Last Audited: 2026-12-28  
Baseline Commit Before Phase 1 Fixes: `c085c47` (`main`, synced with `origin/main`)  
Engine Binary: `ikemen/Ikemen_GO_MacOS` — **IKEMEN GO v0.99.0** (`Mach-O 64-bit x86_64`, 13,529,456 bytes)  
Platform: Intel macOS (`1280×720`, 60 FPS target, offline launcher `Play DBZ Pain (IKEMEN GO).command`)

---

## System Status Matrix

| System | Classification | Verified Evidence / Notes |
| :--- | :--- | :--- |
| **Native IKEMEN GO Engine (`ikemen/Ikemen_GO_MacOS`)** | Working and verified | Boots offline at `1280×720`, 60 FPS, `VRetrace: 1`, `MSAA: false`, `Motif: data/dbzpain/system.def`. |
| **Custom DBZ Scouter Health Meter & Ki Visor (`fight.def` / `fight.sff`)** | Working and verified (**PROTECTED**) | Sprites `900,0` (464×56), `901,0` (390×26), `910,0` (260×26), `911,0` (234×14) extracted and SHA-256 baselined. Visual design strictly locked. |
| **DBZ Pain Chrome Screenpack & Logo (`system.def` / `system.sff`)** | Working and verified (**PROTECTED**) | 11-character zero-duplicate Ruff Ryders–style chrome `DBZ PAIN` logo centered over Rocky Wasteland; Demo Mode disabled. |
| **PS5 DualSense Controller Config (`ikemen/save/config.json`)** | Working and verified (**LOCKED**) | `JoystickConfig[0]` Left Analog Stick (`-3,-4,-1,-2`, sensitivity `0.35`) + zero-duplicate DualSense Budokai/Xenoverse face & shoulder mapping. |
| **Playable Roster (`teen_gohan`, `vegeta`, `teen_gohan_ssj`, `vegeta_ssj`)** | **Working — Phase 2 Identity Split Complete** | Fully separated Gohan (`Masenko`, `Super Kamehameha`, melee anti-air `Super Dragon Flight`, all-range `Father-Son Kamehameha`) and Vegeta (`Spirit Breaking Cannon` rushdown, `Galick Gun`, `Big Bang Attack` sphere, distance-triggered `Pain Rush`/`Final Flash`) with distinct physics, Beam Clash rules, and updated R1 Special Arts palette cards. |
| **Input Parser & Command Priority (`.cmd`)** | Broken → **Fixed in Phase 1** | Phase 0 audit found 24 leftover stock `kfm720` motion-input specials/supers (`-330`/`-1000` Ki), unguarded `hold_z` fallthrough to normal kicks/punches on insufficient Ki, and `R1+X`/`R1+○` air Ki mismatches. |
| **Core Locomotion, Flight & Floor Recovery** | Working and verified | Walk, run/dash (`100`), skid-brake (`101`), backdash (`105`), air dash (`102/107`), Super Dash (`750`), 8-way Flight (`755`), and `c085c47` zero-underground floor recovery (`air.gethit.groundlevel = 0`). |
| **Canon Transformations & `RemapSprite` Persistence (`State 3500`)** | Working, minor held-button repeat → **Fixed in Phase 1** | Gohan (`Base→SSJ→SSJ2`) and Vegeta (`Base→SSJ→SSJ2→SSG→SSB→Ultra Ego`) persist across all 11 guard states and hitstun via `RemapSprite`; Phase 1 adds release latch to prevent double-trigger when holding `R2+L1`. |
| **Live Progressive Battle Damage (`<=65%` & `<=35%` HP)** | Working and verified | 256 alpha-clipped pixel-art sprites swapped via `[RemapPreset form*_d1/d2]` + cloth/armor debris burst. |
| **Cinematic Director & Cleanup (`3055/3056/3060/3065/3100/3500`)** | Partially implemented → **Safety cleanup added in Phase 1** | Budokai eye cut-ins, speedlines, white-out blasts, and beam struggles exist; Phase 1 adds explicit overlay IDs and `[Statedef -2]` interrupt/round-end cleanup. Dedicated per-character ultimates are Phase 3. |
| **Stages (`rocky_wasteland.def`, `sunset_overpass.def`)** | Working and verified | `1280×720` localcoord, horizontal pan (`-400..400`), zoom (`0.78..1.0`), vertical follow (`0.85`), cosmetic craters (`2300/2301`) & tumbling rocks (`2302..2304`). |
| **Audio Banks (`.snd` & Stage BGM)** | Partially implemented (Placeholder) | All 4 fighters currently copy stock `kfm.snd` (76,631 bytes); stage `bgmusic` is empty. Original audio & voices are Phase 6. |
| **JSON Move-Spec Research Pipeline & Training Debug Overlays** | Planned | Scheduled for Phase 7 (after Phases 1–6 stabilize combat, fighters, cinematics, stages, HUD polish, and audio). |
| **Legacy HTML5 Prototype (`index.html`, `js/`, `Play DBZ Pain.command`)** | Working (Archived reference) | Preserved untouched in repo root; active engine is IKEMEN GO. |

---

## Untracked Stock Engine Files Note
`git status` shows 21 stock IKEMEN GO runtime files in `ikemen/data/*.zss`, `ikemen/data/*.def`, `ikemen/save/stats.json`, and `ikemen/Ikemen_GO.command` that were intentionally left untracked to keep commits clean. Preserve untouched; do not delete.
