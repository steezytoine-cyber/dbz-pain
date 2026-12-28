# DBZ Pain — GitHub Checkpoint & Recovery Log

Configured Remote: `origin` → `https://github.com/steezytoine-cyber/DBZ-Pain.git` (redirect canonical: `steezytoine-cyber/dbz-pain`, Private)  
Primary Branch: `main`

---

## Verified Checkpoint History

| Checkpoint | Commit Hash | Summary | Sync Status |
| :--- | :---: | :--- | :--- |
| **M1–M2.1** | `11bb4af` | Native IKEMEN GO v0.99.0 Intel macOS build, DualSense Left Stick, dual-function L1/R1, Counter Breaker `Clsn1` fix | Pushed to `origin/main` |
| **M3 / M3.2** | `6cea739` | Scouter Health Meter & Ki Visor, 8-Way Flight, Super Dash, Beam Struggles, Clashes, 11-char Chrome Logo | Pushed to `origin/main` |
| **M4 / M4.1** | `aa35268` | Canon Transformation Ladders, hand-drawn SSJ2 Gohan (`assets/gohan-ss2.png`), flowing additive auras, 400-hit Pain Rush | Pushed to `origin/main` |
| **M4.2** | `da89c5c` | `RemapSprite` form lock across all 11 guard states, 256 alpha-clipped progressive battle-damage sprites, freestyle MvC chains + `Hold △` Dig-In | Pushed to `origin/main` |
| **M4.3 / M4.3b** | `c085c47` | Budokai eye cut-ins, white-out transforms, cosmic speedlines, mid-air specials/beams, floor-stuck knockdown fix (`air.gethit.groundlevel = 0`) | Pushed to `origin/main` |
| **Phase 0 Audit** | `ea243ef` | Phase 0 full repo/engine audit, protected Scouter HUD SHA-256 baseline, 11-document `docs/production/` suite | Pushed to `origin/main` |
| **Phase 1 Combat** | `b3ec1ba` | Pure DBZ CMD (0 KFM ghosts), 5-frame buffer, strict `hold_z` isolation, locked Ki economy, `var(34)` transform latch, `var(35)` chain separation, overlay cleanup (`3510/3511/3512`), combo scaling, `tools/verify_phase1.py` | Pushed to `origin/main` |
| **Phase 1.1 Hotfix** | `0b7897e` | Stripped unused KFM blocking states (`1300–1351`) referencing purged `blocking` command + added `AT-11` cross-check + live IKEMEN GO smoke test | Pushed to `origin/main` |
| **Phase 2 Split** | `41fb097` | Complete Teen Gohan vs. Vegeta identity split (`Masenko`, `Super Kamehameha`, melee anti-air `Super Dragon Flight` vs. `Spirit Breaking Cannon` rushdown, `Galick Gun`, `Big Bang Attack` sphere, distance-triggered dual-DNA Ults), updated R1 palette cards, 15/15 automated + live Lv.8 max-power AI match tests | Pushed to `origin/main` |
| **Phase 2.5 Auth** | `46258e0` | Authentic custom pixel-art poses (`gohan_masenko_poses`, `gohan_ss_masenko_poses`, `vegeta_special_poses`, `vegeta_ss_special_poses`), golden Masenko / cyan Kamehameha / electric-blue Big Bang mushroom-dome VFX, Vegeta Big Bang (`R1+△` 1000 Ki) & Galick Gun (`R1+○` 500 Ki) swap, Mid-Air Ki Charge (`731`) + Mid-Air Transform (`3500`) | Pushed to `origin/main` |
| **Phase 2.6 Polish** | *(HEAD after Phase 2.6 commit)* | 4-Star Dragon Ball Radial Special Wheel HUD (`△` Top, `○` Right, `×` Bottom, `□` Left), Tap-R1 disabled, exact L1 Tap (Vanish) / Tap-Then-Hold (Close Counter Break `745` / Mid-Far Ki Deflect `749`) / Pure-Hold-Nothing state machine, dedicated DBZ Grapples (`Cross+Circle` `800/810/820`), persistent multi-round battle damage (`IntPersistIndex = 50`, `var(50)`), 16/16 automated + 2-round live IKEMEN GO tests PASS | Pushed to `origin/main` |

---

## Recovery Procedure
To restore any verified checkpoint non-destructively (never force-push or rewrite history):
```bash
git status
git log --oneline -n 10
# Inspect a past checkpoint safely without losing current work:
git checkout -b inspect-<hash> <hash>
# Or revert a specific commit cleanly on main:
git revert <commit-hash>
```
