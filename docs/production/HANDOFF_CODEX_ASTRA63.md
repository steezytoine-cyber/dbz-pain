# DBZ Pain — Multi-Agent Handoff Package (Codex Astra 6.3 / Claude Opus 5.5)

- **Repository:** `https://github.com/steezytoine-cyber/dbz-pain.git` (`origin` branch `main`)
- **Workspace Root (macOS):** `/Users/shaquilledavis/Desktop/steezocodez/DBZ Pain`
- **Engine:** Native **IKEMEN GO v0.99.0** (`ikemen/Ikemen_GO_MacOS`, Intel macOS `x86_64`, `1280×720`, 60 FPS)
- **Offline Launcher:** `Play DBZ Pain (IKEMEN GO).command`
- **Last Verified Production Checkpoint:** `fec5231` (Phase 3 — Cinematic Combat Director, 17/17 automated & protected-asset checks + live 3000-Power OpenGL AI smoke test PASSED)

---

## 1. Non-Negotiable Protection Locks (NEVER Modify Without Explicit Creator Approval)
Run `python3 tools/verify_phase1.py` after every change; `VR-01` and `VR-02` enforce byte-exact SHA-256 locks on:
- `ikemen/data/dbzpain/fight.def` (`980187160853e333f897e50fd02931e52da90c1f1bd6420efb51071d636898d1`) — **Protected Custom DBZ Scouter Health Meter & Ki Visor**
- `ikemen/data/dbzpain/fight.sff` (`6525138da5a092ed162fe3f4b651a1cb0102b498a93bffbdc4dd9d92da33de6e`)
- `ikemen/data/dbzpain/system.def` (`4387d7697ec14570387f1962dc2a42e9ecb19b06f7c88434ceb14901c1fb4b1b`) — **Protected Chrome DBZ PAIN Logo & Screenpack**
- `ikemen/data/dbzpain/system.sff` (`93890eec799b8d563ea0315e2e5a8774bb67c5e47aee201d450e2faef3e301f8`)
- `ikemen/save/config.json` (`12b8fe016aa4284a492cfda44cc0f2c4b819b32c63f71525e958aff5c60be06e`) — **Locked PS5 DualSense Controller Mapping**

---

## 2. Single Source of Truth Architecture
- **DO NOT hand-edit** `ikemen/chars/*/*.cmd`, `.cns`, `.air`, or `.sff` directly — they are generated deterministically by `tools/build_ikemen.py`.
- **Custom Sprite Slicer & VFX Renderer:** `tools/build_phase25_assets.swift` (native macOS Swift/CoreGraphics — zero PIL dependency; slices 2D connected components on `#FF00FF`, applies HSV yellow-hue hair masking for Base/SSG/SSB/Ultra Ego, and renders authentic anime VFX/banners).
- **Exact Rebuild Pipeline:**
  ```bash
  /usr/bin/swiftc -O -module-cache-path /tmp/swift_cache tools/build_phase25_assets.swift -o /tmp/build_phase25_assets && \
  /tmp/build_phase25_assets "$(pwd)" /tmp/dbz_pain_phase25_assets && \
  python3 tools/build_ikemen.py --scripts-only && \
  python3 tools/verify_phase1.py
  ```
- **NEVER run `python3 tools/build_ikemen.py` without `--scripts-only`** (full mode requires legacy `/tmp/ikemen_slices/manifest.json` and overwrites base sprites).
- **Preserve 21 untracked stock IKEMEN GO runtime files** (`ikemen/data/*.zss`, `ikemen/save/stats.json`, etc.) — do not stage or delete them.

---

## 3. Locked Mechanics, Controls & Creator Decisions
- **DualSense Layout (`config.json`):** `a=Cross(1)`, `b=Circle(2)`, `c=R2(7)`, `x=Square(0)`, `y=Triangle(3)`, `z=R1(5)`, `s=Create(8)`, `d=L1(4)`, `w=L2(6)`.
- **Hold `R1` = 4-Star Dragon Ball Radial Special Wheel (`2100..2104`):** `△` Top (`1000` Ki), `○` Right (`500` Ki), `×` Bottom (`2000` Ki), `□` Left (`500` Ki). **Tap `R1` alone does NOTHING** (`Circle` is the single dedicated Soft Ki Blast).
- **Teen Gohan (`Base→SSJ→SSJ2`):** `R1+□` **Masenko** (forehead pose `16` → thrust `17`, golden beam), `R1+△` **Super Kamehameha** (cyan beam), `R1+○` **Super Dragon Flight** (invulnerable melee anti-air launcher), `R1+×` **Father-Son Kamehameha** (all ranges, Goku celestial spirit `2081`, double-helix beam `2082/2083`).
- **Vegeta (`Base→SSJ→SSJ2→SSG→SSB→Ultra Ego`):** `R1+□` **Spirit Breaking Cannon** (rushdown combo + point-blank gut detonation), `R1+△` **Big Bang Attack** (Super Tier, one-arm palm `pose 16`, massive shake, 480×420 sky-pillar dome `2071`), `R1+○` **Galick Gun** (side-coil `pose 17`, violet beam), `R1+×` **Pain Rush** (`<=320px` close-range hit-confirmed 4-angle Z-Vanish blitz + violet-gold climax) / **Final Flash** (`>320px` mid/long-range wide-arms `pose 18` + twin golden palm orbs + planet-buster golden beam).
- **Exact `L1` State Machine:** `Tap L1` = 250-Ki chainable Instant Transmission (`740`); `Tap-Then-Hold L1` = Close Counter Breaker (`745` `<=165px`) or Mid/Far Ki Blast Deflect (`749` `>165px`) with one-shot `var(21)=1` hold latch; Pure Hold `L1` = NOTHING.
- **Xenoverse Grapple (`Square+Cross`, `a+x`):** 5-frame kara-cancel out of `200/230/400/430`, triggers at any distance with unmistakable hands-reaching-out `pose 19` (`State 800`), punishable 24f whiff recovery, and character-specific Xenoverse throws (`810`: Gohan clinch-knee → hurl; Vegeta collar chokehold → point-blank gut blast).
- **Air Ki Charge (`731`), Mid-Air Transform (`3500`), & Persistent Multi-Round Battle Damage (`IntPersistIndex = 50`, `var(50)`):** All live and verified.
- **Used CNS Variables (DO NOT collide!):** `20, 21, 22, 23, 24, 26, 27, 28, 29, 30, 32, 33, 34, 35, 36, 37, 38, 39 (Director Ownership), 40, 41, 42, 43, 44, 45 (RemapSprite cache), 46, 47, 48, 50 (Persistent Match Damage)`.

---

## 4. Immediate Next Priorities (Creator Feedback + Master Roadmap)
1. **Optional Phase 3 Cinematic Elevation Pass (Creator said Phase 3 is "pretty straight, could be a little better"):**
   - Replace/upgrade procedural Goku Spirit & beam VFX with true hand-crafted multi-frame anime sakuga sprites/plates (Blender 3D-to-2D VFX renders or custom pixel-art keyframe sequences), deeper dramatic camera pacing/cutaway angles (e.g., Goku-behind-Gohan dramatic close-up frame, Final Flash planet-horizon curvature shot, Pain Rush multi-elevation sky-launch → ground-spike finish), and tighter impact freeze/timing.
2. **Phase 4 — Stage Destruction & Environmental Reaction:**
   - Layered cosmetic battlefield destruction (`State 0 Intact → State 1 Localized Damage → State 2 Major Impact`) on `rocky_wasteland.def` with parallax depth, bounded debris, sky lighting reactions, and clean round reset.
3. **Phase 5 — Early-2000s Arcade Presentation & Supporting HUD** (strictly *around* the protected Scouter HUD).
4. **Phase 6 — Original Audio Identity** (replace placeholder `kfm.snd` with DBZ-style impacts, beam roars, character vocalizations, and arcade BGM).
5. **Phase 7–9:** JSON Move-Spec pipeline, training tools, wave-based roster expansion, 60 FPS Intel macOS profiling & release packaging.
