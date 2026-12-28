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
| **Phase 1 Combat** | *(HEAD after Phase 1 commit)* | Pure DBZ CMD (0 KFM ghosts), 5-frame buffer, strict `hold_z` isolation, locked Ki economy, `var(34)` transform latch, `var(35)` chain separation, overlay cleanup (`3510/3511/3512`), combo scaling, `tools/verify_phase1.py` (12/12 PASS) | Pushed to `origin/main` |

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
