# DBZ Pain — Master Production Roadmap (V2.0)

Production Principle: **Quality and combat feel take precedence over roster size.** Every phase ends with a tested, verified GitHub checkpoint and creator review gate.

---

## Phase Gates

| Phase | Name | Status | Scope & Exit Criteria |
| :--- | :--- | :--- | :--- |
| **Phase 0** | **Repository Intelligence & Protection Lock** | **COMPLETE** | Full engine/fighter/HUD audit, visual baseline capture of protected DBZ Scouter health meter, controller lock, `docs/production/` suite, GitHub baseline verified. |
| **Phase 1** | **Combat Engine & Frame-Data Foundation** | **COMPLETE (`0b7897e`)** | Purged stock KFM ghost commands & dead blocking states, locked `R1` modifier isolation & insufficient-Ki rejection, eliminated whiff-cancels & held-button repeat deductions, enforced exact locked Ki economy (`500/1000/500/2000`), added cinematic overlay cleanup & progressive combo scaling; 13/13 automated + live IKEMEN GO smoke tests passed. |
| **Phase 2** | **Two-Fighter Vertical Slice (`teen_gohan` & `vegeta`)** | **COMPLETE (`552e1fb`)** | Separated Gohan & Vegeta movesets completely, authentic CPS-3 pixel-art poses & VFX, 4-Star Dragon Ball Radial Special Wheel, 250-Ki chainable Instant Transmission, range-aware L1 Tap-Then-Hold, Xenoverse `Square+Cross` Grapple (`19→20→21`) + 5f kara-cancel, and persistent multi-round battle damage. |
| **Phase 3** | **Cinematic Combat Director** | **COMPLETE (Awaiting Creator Sign-Off)** | Reusable technical Cinematic Combat Director (`var(39)` ownership, engine-native `Zoom` camera tracking, tracked Explods `3510..3515` with guaranteed zero-leak cleanup on interrupt/whiff/block/KO/reset) powering completely distinct ultimates: Gohan **Father-Son Kamehameha** (Celestial Goku Spirit `2081`, double-helix beam `2082/2083`, banner `2090`) vs. Vegeta **Final Flash** (wide-arms `pose 18` + twin golden palm orbs `2084`, storm lightning `2095`, planet-buster golden beam `2085/2086`, banner `2091`) & **Pain Rush** (hit-confirmed 4-angle Z-Vanish blitz, violet-gold climax beam `2087` + Big Bang sky-dome `2071`, banner `2092`). |
| **Phase 4** | **Stage Destruction & Environmental Reaction** | Planned | Layered cosmetic battlefield damage model (`State 0 Intact → State 1 Localized Damage → State 2 Major Impact`) on **Rocky Wasteland** with parallax depth, bounded debris, lighting reactions, and clean round reset. |
| **Phase 5** | **Early-2000s Arcade Presentation & Supporting HUD** | Planned | Refine arcade feedback (`COUNTER`, `RUSH`, `GUARD BREAK`, `K.O.`, `PERFECT`, `VICTORY`) and menu polish strictly **around** the protected Scouter health meter; add optional CRT/reduced-flash/reduced-shake settings. |
| **Phase 6** | **Original Audio Identity** | Planned | Replace placeholder `kfm.snd` with original/authorized DBZ-style impacts, whooshes, Ki hums, beam roars, character vocalizations, and original early-2000s arcade stage BGM with dynamic audio contrast and anti-clipping. |
| **Phase 7** | **Move-Spec Pipeline & Training Tools** | Planned | JSON Move-Spec Schema (`v1.0.0`) validator, asset provenance ledger, and internal training/debug toggles (hitboxes, frame advantage, dummy behaviors, input history). |
| **Phase 8** | **Roster Expansion** | Blocked until Phases 1–7 Pass | Expand wave-by-wave only after Teen Gohan & Vegeta meet the Production-Ready Fighter standard. |
| **Phase 9** | **Release Preparation** | Planned | 60 FPS profiling on Intel macOS, accessibility verification, compatibility packaging, and release documentation. |
