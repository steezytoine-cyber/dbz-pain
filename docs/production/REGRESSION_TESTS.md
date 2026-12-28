# DBZ Pain — Mandatory Regression Test Matrix (Section 20)

Tests are strictly separated into **Automated Static/Integrity Verification** (`python3 tools/verify_phase1.py`), **Visual Baseline Hash Verification**, **Runtime/Manual DualSense Gameplay Tests**, and **Performance Measurements**. No test is marked Passed unless actually executed.

---

## Automated Static & Asset Regression Suite (`tools/verify_phase1.py`)

Last Executed: 2026-12-28 (`python3 tools/verify_phase1.py`) — **15/15 PASSED** (+ 8-file CMD/CNS syntax check PASSED + Live IKEMEN GO Lv.8 `-maxpowermode` Base & SSJ AI Match Smoke Tests PASSED with zero `Ikemen.log` errors)

| Test ID | Section 20 Scenario | Verification Method | Status |
| :--- | :--- | :--- | :--- |
| **AT-01** | Both fighters + `_ssj` alts exist with zero duplicate `[Statedef]`s and valid `.def`/`.cmd`/`.cns`/`.air`/`.sff`/`.snd` | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-02** | Zero stock `kfm720` motion-input ghost specials/supers (`3050, 3000, 1020, 1070, 1120, 1220, 1420`), fallback kicks, or taunt clash | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-03** | Locked `R1` special commands map to exact Ki costs (`R1+□=500`, `R1+△=1000`, `R1+○=500`, `R1+×=2000`, `Tap R1=250`, `Transform=1000`) | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-04** | Standalone `Circle` (`b`) strictly requires `command != "hold_z"`; `R1+Circle` strictly requires `command = "hold_z"` | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-05** | All unmodified face-button normals (`200..800`) guard `command != "hold_z"` (insufficient Ki never falls through to normals) | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-06** | `R1 + Face` sets `var(23) = 1` in `[Statedef -2]` (`LatchR1OnAnyFacePress`) so insufficient-Ki presses never leak into `Tap R1` on release | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-07** | 5-frame command buffer (`command.buffer.time = 5`) active and zero stock normal whiff-cancels present | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-08** | Transformation (`State 3500`) has `var(34)` held-button release latch, `var(35)` separated from `var(30)`, & all 14 `RemapPreset` blocks resolve | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-09** | Cinematic overlays (`3510, 3511, 3512`) have explicit IDs, `[Statedef -2]` interrupt/round-end cleanup, and progressive combo scaling | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-10** | Floor recovery integrity (`air.gethit.groundlevel = 0`, `down.bounce.groundlevel = 0`, `stateno != [5000, 5210]`) | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-11** | Zero undefined `command = "..."` references across all fighter `.cmd` and `.cns` files (stripped dead KFM `1300..1351` blocking states) | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-12** | **Phase 2 Fighter Identity Split:** Gohan (`Masenko`, `Super Kamehameha`, melee anti-air `Super Dragon Flight`, all-range `Father-Son Kamehameha`) vs. Vegeta (`Spirit Breaking Cannon` rushdown, `Galick Gun`, `Big Bang Attack` sphere `2206`, distance-triggered `Pain Rush`/`Final Flash`) | `verify_phase1.py` | **PASSED (Automated)** |
| **AT-13** | Character-aware Beam Struggle rules (melee specials excluded), Phase 2 `.air` actions (`1015, 1116, 2206, 2207`), zero unresolved placeholders | `verify_phase1.py` | **PASSED (Automated)** |
| **RT-01** | **Live IKEMEN GO Max-Power Match Smoke Tests** (`teen_gohan` vs `vegeta` on `rocky_wasteland` + `teen_gohan_ssj` vs `vegeta_ssj` on `sunset_overpass`, AI Lv.8, `-maxpowermode`) | `Ikemen_GO_MacOS` | **PASSED (Live Engine)** |
| **VR-01** | **Protected Custom Scouter Health Meter & Ki Visor** (`fight.def`, `fight.sff` SHA-256 unchanged byte-for-byte) | `verify_phase1.py` | **PASSED (SHA-256 Verified)** |
| **VR-02** | **Protected Screenpack & Locked Controller Config** (`system.def`, `system.sff`, `config.json` SHA-256 unchanged + DualSense array exact) | `verify_phase1.py` | **PASSED (SHA-256 Verified)** |

---

## Manual DualSense & Runtime Verification Queue (Tests 01–28)

**Current Status:** **NOT YET VERIFIED** (requires live interactive playtest in `Play DBZ Pain (IKEMEN GO).command` on PS5 DualSense + 60 FPS match profiling)

- **TEST 01–03:** Both fighters load cleanly; neutral stance shows zero unexpected state transitions; movement/dash/flight responsive.
- **TEST 04–09:** Test `R1+□`, `R1+△`, `R1+○`, `R1+×` with full Ki **and** with `< 500` Ki (verify zero normal attack fallback, zero `Tap R1` leak on release, single Ki deduction, zero held-button repeat on Transform `R2+L1`).
- **TEST 10–14:** Hit, block, whiff recovery, launcher (`↓+△`) aerial juggle, corner wall-bounce (`○+△`), ground-bounce (`j.△`), zero floor-clip/freeze.
- **TEST 15–20:** Transformations (`Base→SSJ2` Gohan / `Base→Ultra Ego` Vegeta), cinematic interrupt cleanup, KO resolution during cinematic, repeated rounds without lingering overlays/helpers.
- **TEST 21–28:** Controller reconnect, protected Scouter health meter visual match & depletion accuracy, 60 FPS stability check across full matches.
