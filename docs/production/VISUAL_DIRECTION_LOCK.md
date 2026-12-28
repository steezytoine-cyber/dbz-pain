# DBZ Pain — Visual Direction & Protected Asset Lock

**CREATIVE AUTHORITY:** Project Creator (Creator, Creative Director, Visual Director)  
**POLICY:** Preservation-first. No protected asset may be redesigned, replaced, recolored, resized, repositioned, simplified, regenerated, or reinterpreted without explicit creator approval. Any new interface elements must adapt to the protected health meter — never the reverse.

---

## PROTECTED ASSET #1: Custom DBZ Scouter Health Meter & Ki Visor

### Source Files & SHA-256 Regression Baseline (Captured 2026-12-28)
| File / Sprite | Dimensions & Axis | Exact SHA-256 Baseline | Status |
| :--- | :--- | :--- | :--- |
| `ikemen/data/dbzpain/fight.def` | `localcoord = 1280,720` (44,024 bytes) | `980187160853e333f897e50fd02931e52da90c1f1bd6420efb51071d636898d1` | **PROTECTED / UNMODIFIED** |
| `ikemen/data/dbzpain/fight.sff` | 88 sprites (235,708 bytes) | `6525138da5a092ed162fe3f4b651a1cb0102b498a93bffbdc4dd9d92da33de6e` | **PROTECTED / UNMODIFIED** |
| `fight.sff` Sprite `900,0` (Health Frame) | `464×56`, axis `464,0` (PNG32) | `4f498566240d5372...` (verified via visual inspection) | **PROTECTED** |
| `fight.sff` Sprite `901,0` (Health Fill) | `390×26`, axis `390,0` (PNG32) | `43afb610126128c9...` (verified via visual inspection) | **PROTECTED** |
| `fight.sff` Sprite `910,0` (Ki Bar Frame) | `260×26`, axis `260,0` (PNG32) | `4e0a71b42dbcced8...` (verified via visual inspection) | **PROTECTED** |
| `fight.sff` Sprite `911,0` (Ki Bar Fill) | `234×14`, axis `234,0` (PNG32) | `2b5640326910673d...` (verified via visual inspection) | **PROTECTED** |

### Documented Visual Identity & Composition (`fight.def`)
- **Silhouette & Artwork (`900,0`):** Sculpted white/metallic Saiyan Scouter earpiece with dark acoustic dome and glowing emerald status LED on outer side, extending into a chamfered translucent dark-emerald Scouter visor lens with gridlines and inner targeting crosshair reticle.
- **Health Fill & Palette (`901,0`):** 20-segment smooth energy gradient from crimson (critical) → amber → gold → lime → vivid emerald → white-mint (full) with crisp top specular band and vertical segment dividers.
- **Placement (`[Lifebar]`):**
  - P1: `pos = 590,30`, `bg1.spr = 900,0`, `front.spr = 901,0`, `front.offset = -10,15`, `range.x = -10,-400`
  - P2: `pos = 690,30`, `facing = -1`, `front.offset = 10,15`, `range.x = 10,400`
- **Ki Visor Placement (`[Powerbar]`):**
  - P1: `pos = 590,90`, `bg1.spr = 910,0`, `front.spr = 911,0`, `front.offset = -8,6`, `range.x = -8,-242`, emerald counter font `80,255,130`
  - P2: `pos = 690,90`, `facing = -1`, `front.offset = 8,6`, `range.x = 8,242`
- **Portrait Relationship (`[Face]`):** P1 `pos = 20,20` (`9000,0`), P2 `pos = 1260,20` (`facing = -1`, `9000,0`).
- **Baseline Reference Captures Stored Locally (Untracked Scratch):** `<artifactDir>/scratch/hud_baseline/spr_{900,901,910,911}_0.png` — visually inspected and verified before any Phase 1 work.

---

## OTHER PROTECTED VISUAL ELEMENTS
1. **11-Character Zero-Duplicate Ruff Ryders–Style Chrome `DBZ PAIN` Logo** (`assets/logo.png`, `ikemen/data/dbzpain/system.sff` sprite `999,0`, SHA-256 `system.sff`: `93890eec799b8d563ea0315e2e5a8774bb67c5e47aee201d450e2faef3e301f8`). Zero infinity loop, zero repeated characters.
2. **Hand-Drawn Standing-Up Spiky SSJ2 Teen Gohan Sprite Sheet** (`assets/gohan-ss2.png`) and all verified Base / SSJ / SSG / SSB / Ultra Ego fighter sprite banks & portraits (`9000,0`, `9000,1`).
3. **Live Progressive Pixel-Art Battle Damage** (`<=65%` & `<=35%` HP) and **Existing Transformation / Clash Dialogue Overlays** (`2400–2405`, `2220–2221`, `2410–2414`).
4. **Rocky Wasteland Primary Combat Stage** (`ikemen/stages/rocky_wasteland.def/.sff`).
