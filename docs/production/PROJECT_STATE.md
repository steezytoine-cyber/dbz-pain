# DBZ Pain — Project State (Phase 3 Handoff Snapshot)

Last Audited: 2026-12-28  
Current Verified Build: **Phase 3 — Cinematic Combat Director (`fec5231`+)** (`main`, synced with `origin/main`)  
Engine Binary: `ikemen/Ikemen_GO_MacOS` — **IKEMEN GO v0.99.0** (`Mach-O 64-bit x86_64`, 13,529,456 bytes)  
Platform: Intel macOS (`1280×720`, 60 FPS target, offline launcher `Play DBZ Pain (IKEMEN GO).command`)

---

## System Status Matrix

| System | Classification | Verified Evidence / Notes |
| :--- | :--- | :--- |
| **Native IKEMEN GO Engine (`ikemen/Ikemen_GO_MacOS`)** | Working and verified | Boots offline at `1280×720`, 60 FPS, `VRetrace: 1`, `MSAA: false`, `Motif: data/dbzpain/system.def`. |
| **Custom DBZ Scouter Health Meter & Ki Visor (`fight.def` / `fight.sff`)** | Working and verified (**PROTECTED — SHA-256 LOCKED**) | Sprites `900,0` (464×56), `901,0` (390×26), `910,0` (260×26), `911,0` (234×14). Checked on every run via `VR-01` in `tools/verify_phase1.py`. |
| **DBZ Pain Chrome Screenpack & Logo (`system.def` / `system.sff`)** | Working and verified (**PROTECTED — SHA-256 LOCKED**) | 11-character zero-duplicate Ruff Ryders–style chrome `DBZ PAIN` logo centered over Rocky Wasteland; Demo Mode disabled. Verified by `VR-02`. |
| **PS5 DualSense Controller Config (`ikemen/save/config.json`)** | Working and verified (**LOCKED — SHA-256 LOCKED**) | `JoystickConfig[0]` Left Analog Stick (`-3,-4,-1,-2`, sensitivity `0.35`) + zero-duplicate DualSense mapping (`a=1` Cross, `b=2` Circle, `c=7` R2, `x=0` Square, `y=3` Triangle, `z=5` R1, `s=8` Create, `d=4` L1, `w=6` L2). |
| **4-Star Dragon Ball Radial Special Wheel (`2100..2104`)** | Working and verified (**CREATOR LOVED**) | `Hold R1` opens Dragon Ball radial wheel (`△` Top, `○` Right, `×` Bottom, `□` Left). Tap R1 alone intentionally triggers nothing (`Circle` handles quick Ki Blast). |
| **Playable Roster (`teen_gohan`, `vegeta`, `teen_gohan_ssj`, `vegeta_ssj`)** | **Working — Phase 2.5–3 Complete** | Fully separated kits with authentic CPS-3 poses & VFX: Gohan (`Masenko`, `Super Kamehameha`, melee `Super Dragon Flight`, `Father-Son Kamehameha`) vs. Vegeta (`Spirit Breaking Cannon`, `Big Bang Attack` Super Tier, `Galick Gun`, close `Pain Rush` / mid-long `Final Flash`). |
| **Exact `L1` State Machine & `Square+Cross` Xenoverse Grapple** | Working and verified | `Tap L1` = 250-Ki chainable Instant Transmission (`740`); `Tap-Then-Hold L1` = Close Counter Breaker (`745` `<=165px`) or Mid/Far Ki Blast Deflect (`749` `>165px`) w/ one-shot `var(21)` latch; Pure Hold `L1` = nothing. `Square+Cross` = 5f kara-cancel Xenoverse Grapple (`800` hands-reaching-out `pose 19` + punishable whiff → `810` Gohan knee-hurl / Vegeta collar chokehold gut-blast). |
| **Core Locomotion, Flight, Air Ki Charge & Floor Recovery** | Working and verified | Walk, dash (`100`/`101`), backdash (`105`), air dash (`102/107`), Super Dash (`750`), 8-way Flight (`755`), Ground & Mid-Air Ki Charge (`730/731`), Mid-Air Transform (`3500`), zero-underground floor recovery (`air.gethit.groundlevel = 0`). |
| **Canon Transformations & Persistent Multi-Round Battle Damage** | Working and verified | `IntPersistIndex = 50` (`var(50)`) carries torn gi / ripped-off shirt / shattered armor across Rounds 1→2→3 (`RemapSprite` locked across poses `0..21`, all forms & 11 guard states) + Round 2+ warrior rise dust/grit pulse. |
| **Phase 3 Cinematic Combat Director (`var(39)`, `3060`, `3065..3067`)** | **Working — Ready for Polish Pass + Phase 4** | Engine-native `Zoom` camera, 6-layer tracked Explod registry (`3510..3515`) w/ guaranteed `[Statedef -2]` zero-leak cleanup, Gohan **Father-Son Kamehameha** (Goku celestial spirit `2081`, double-helix beam `2082/2083`, banner `2090`), Vegeta **Final Flash** (wide-arms `pose 18` + twin golden palm orbs `2084`, storm lightning `2095`, golden beam `2085/2086`, banner `2091`), Vegeta **Pain Rush** (hit-confirmed 4-angle Z-Vanish blitz + violet-gold climax `2087` + Big Bang sky-dome `2071`, banner `2092`). Creator notes Phase 3 is solid ("pretty straight") and can be pushed even further in visual polish/cinematic craft before or alongside Phase 4. |
| **Stages (`rocky_wasteland.def`, `sunset_overpass.def`)** | Working — **Phase 4 Next** | `1280×720` localcoord, horizontal pan (`-400..400`), zoom (`0.78..1.0`), vertical follow (`0.85`). Layered battlefield destruction (`State 0→1→2`) is **Phase 4**. |
| **Early-2000s Supporting HUD & Arcade Polish** | Planned (**Phase 5**) | Polish `COUNTER`, `RUSH`, `GUARD BREAK`, `K.O.`, `VICTORY` & menus strictly *around* the protected Scouter HUD. |
| **Audio Banks (`.snd` & Stage BGM)** | Placeholder (**Phase 6**) | All 4 fighters still use placeholder `kfm.snd`; stage `bgmusic` is empty. Original DBZ impacts, beams, vocalizations, and arcade BGM are **Phase 6**. |
| **JSON Move-Spec Pipeline & Training Tools** | Planned (**Phase 7**) | Scheduled after Phases 1–6 stabilize combat, cinematics, stages, HUD, and audio. |
| **Legacy HTML5 Prototype (`index.html`, `js/`, `Play DBZ Pain.command`)** | Working (Archived reference) | Preserved untouched in repo root; active engine is IKEMEN GO. |

---

## Single Source of Truth Build & Verification Commands
- **Re-slice custom pixel-art poses & render VFX/banners (no PIL needed, native macOS Swift):**
  ```bash
  /usr/bin/swiftc -O -module-cache-path /tmp/swift_cache tools/build_phase25_assets.swift -o /tmp/build_phase25_assets && /tmp/build_phase25_assets "$(pwd)" /tmp/dbz_pain_phase25_assets
  ```
- **Regenerate all 4 fighters' `.cmd`/`.cns`/`.air` + upsert poses/VFX/Dragon Ball wheel into `.sff` (NEVER run without `--scripts-only` unless rebuilding base 0..15 sheets):**
  ```bash
  python3 tools/build_ikemen.py --scripts-only
  ```
- **Run full 17-check static & protected-asset SHA-256 verification suite:**
  ```bash
  python3 tools/verify_phase1.py
  ```
- **Live IKEMEN GO OpenGL max-power AI smoke test (verify zero `Ikemen.log` errors):**
  ```bash
  cd ikemen && rm -f Ikemen.log && ./Ikemen_GO_MacOS -p1 teen_gohan -p2 vegeta -p1.ai 8 -p2.ai 8 -p1.power 3000 -p2.power 3000 -rounds 1 -s stages/stage1.def &
  PID=$!; sleep 9; kill $PID 2>/dev/null || true; wait $PID 2>/dev/null || true
  test -f Ikemen.log && cat Ikemen.log || echo "NO_ERRORS_CLEAN_BOOT"
  ```
