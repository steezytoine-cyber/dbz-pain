# DBZ Pain — Master Production Roadmap (V2.0)

Production Principle: **Quality and combat feel take precedence over roster size.** Every phase ends with a tested, verified GitHub checkpoint and creator review gate.

---

## Phase Gates

| Phase | Name | Status | Scope & Exit Criteria |
| :--- | :--- | :--- | :--- |
| **Phase 0** | **Repository Intelligence & Protection Lock** | **COMPLETE** | Full engine/fighter/HUD audit, visual baseline capture of protected DBZ Scouter health meter, controller lock, `docs/production/` suite, GitHub baseline verified. |
| **Phase 1** | **Combat Engine & Frame-Data Foundation** | **COMPLETE (`0b7897e`)** | Purged stock KFM ghost commands & dead blocking states, locked `R1` modifier isolation & insufficient-Ki rejection, eliminated whiff-cancels & held-button repeat deductions, enforced exact locked Ki economy (`500/1000/500/2000`), added cinematic overlay cleanup & progressive combo scaling; 13/13 automated + live IKEMEN GO smoke tests passed. |
| **Phase 2** | **Two-Fighter Vertical Slice (`teen_gohan` & `vegeta`)** | **COMPLETE (Awaiting Creator Sign-Off)** | Separated Gohan & Vegeta movesets completely: Gohan (`R1+□` **Masenko**, `R1+△` **Super Kamehameha**, `R1+○` **Super Dragon Flight** invulnerable-startup melee anti-air launcher) vs. Vegeta (`R1+□` **Spirit Breaking Cannon** rushdown combo, `R1+△` **Galick Gun**, `R1+○` **Big Bang Attack** explosive sphere), distinct physics/archetypes, fighter-specific Beam Clash rules, updated R1 Special Arts palette cards; 15/15 automated + live max-power AI match smoke tests passed. |
| **Phase 3** | **Cinematic Combat Director** | Planned (CD-09 Approved) | Reusable technical director (`camera ownership`, `resource validation`, `hit confirmation`, `explicit damage events`, `cleanup on interrupt/whiff/block/KO/reset`) powering completely distinct ultimates: Gohan **Father-Son Kamehameha** vs. Vegeta **Final Flash** (mid/long range) & **Pain Rush** (close-range alternate). |
| **Phase 4** | **Stage Destruction & Environmental Reaction** | Planned | Layered cosmetic battlefield damage model (`State 0 Intact → State 1 Localized Damage → State 2 Major Impact`) on **Rocky Wasteland** with parallax depth, bounded debris, lighting reactions, and clean round reset. |
| **Phase 5** | **Early-2000s Arcade Presentation & Supporting HUD** | Planned | Refine arcade feedback (`COUNTER`, `RUSH`, `GUARD BREAK`, `K.O.`, `PERFECT`, `VICTORY`) and menu polish strictly **around** the protected Scouter health meter; add optional CRT/reduced-flash/reduced-shake settings. |
| **Phase 6** | **Original Audio Identity** | Planned | Replace placeholder `kfm.snd` with original/authorized DBZ-style impacts, whooshes, Ki hums, beam roars, character vocalizations, and original early-2000s arcade stage BGM with dynamic audio contrast and anti-clipping. |
| **Phase 7** | **Move-Spec Pipeline & Training Tools** | Planned | JSON Move-Spec Schema (`v1.0.0`) validator, asset provenance ledger, and internal training/debug toggles (hitboxes, frame advantage, dummy behaviors, input history). |
| **Phase 8** | **Roster Expansion** | Blocked until Phases 1–7 Pass | Expand wave-by-wave only after Teen Gohan & Vegeta meet the Production-Ready Fighter standard. |
| **Phase 9** | **Release Preparation** | Planned | 60 FPS profiling on Intel macOS, accessibility verification, compatibility packaging, and release documentation. |
