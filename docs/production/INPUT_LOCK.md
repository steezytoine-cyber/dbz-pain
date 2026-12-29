# DBZ Pain — Locked Controller Configuration (`INPUT_LOCK`)

**STATUS: STRICTLY LOCKED — DO NOT MODIFY WITHOUT EXPLICIT CREATOR APPROVAL.**

Source File: `ikemen/save/config.json`  
Baseline SHA-256: `12b8fe016aa4284a492cfda44cc0f2c4b819b32c63f71525e958aff5c60be06e`

---

## PS5 DualSense Slot 0 Mapping (`JoystickConfig[0]`)
- `Joystick`: `0`
- `ControllerStickSensitivity`: `0.35` (Left Analog Stick primary directional input)
- `Buttons`: `["-3", "-4", "-1", "-2", "1", "2", "7", "0", "3", "5", "8", "4", "6", "9"]`

| Engine Slot | DualSense Input | Primary Gameplay Function | Modifier Behavior |
| :--- | :--- | :--- | :--- |
| Up / Down / Left / Right | Left Analog Stick (`-3,-4,-1,-2`) | 8-Way Move, Jump, Crouch, Double-Tap Dash, Air Tap-Up Flight | Unchanged |
| `a` (`1`) | **Cross (`×`)** | Kick / Menu Confirm | **`□+×` = DBZ Grapple (`800`)**; **`R1 + ×` = 2000 Ki Ultimate** |
| `b` (`2`) | **Circle (`○`)** | **Standalone Dedicated Soft Ki Blast (`1105/1106`)** | `○+△` = Overhead Breaker; **`R1 + ○` = 500 Ki Technical Special** |
| `c` (`7`) | **R2** | **Hold to Charge Ki — Ground (`730`) & Mid-Air / Flight (`731`)** | `Hold R2 + L1` = Transform (`3500`, Ground & Mid-Air) |
| `x` (`0`) | **Square (`□`)** | Light Attack (3-hit & bidirectional chains) | `□+△` = Super Dash; **`□+×` = DBZ Grapple (`800`)**; **`R1 + □` = 500 Ki Special 1** |
| `y` (`3`) | **Triangle (`△`)** | Neutral heavy (`210/215`) / Directional heavy (see [move list](COMBAT_SPEC.md#grounded-triangle-moves)) / `Hold △` Dig-In (`218`) / `↓+△` Launcher (`410`) | **`R1 + △` = 1000 Ki Super Tier Signature** |
| `z` (`5`) | **R1** | **Tap R1 = Nothing** (Creator Approved); **Hold R1** = 4-Star Dragon Ball Radial Special Wheel (`△` Top, `○` Right, `×` Bottom, `□` Left) | Never triggers normal buttons or quick blasts |
| `s` (`8`) | **Create** | Mid-Match Canon Transformation (`3500`, 1000 Ki, Ground & Mid-Air) | Also works via `R2+L1` or `R1+L1` |
| `d` (`4`) | **L1** | **Tap L1** = **250 Ki Instant Transmission (`740`, chainable Ground/Air/Flight)**; **Tap-Then-Hold L1** = Close Counter Breaker (`745` `<=165px`) OR Mid/Far Small Ki Blast Deflection (`749` `>165px`); **Pure Hold L1 = Nothing** | One-shot `var(21)` hold latch prevents repeat while still holding; Tap `L1` in hitstun = Z-Burst (`748`) |
| `w` (`6`) | **L2** | **Hold L2** = Dedicated Normal Guard (`720` / `120–155`) | Standing & crouching block |
| `m` (`9`) | **Options** | Pause / Menu | Unchanged |

---

## Locked Special Command Contract (Section 07)
| Locked Input | Ki Cost | Category | Isolation Rules Verified in Phase 1 |
| :--- | :---: | :--- | :--- |
| **`R1 + Square`** | `500` | Rush combo | Sets `var(23)=1`; blocked on `<500` Ki without normal fallback or `Tap R1` leak. |
| **`R1 + Triangle`** | `1000` | Signature attack | Ground (`3055`) & Air (`3056`) strictly bound to `hold_z + y`; `1000` Ki deducted once. |
| **`R1 + Circle`** | `500` | Character-specific technical special | Audited independently from standalone `Circle` (`b`): `hold_z` required for `R1+○`, `!hold_z` required for standalone `○`. |
| **`R1 + X`** | `2000` | Cinematic ultimate | Ground close/mid (`3065`) & long (`3060`); never fires at `1000` Ki in air; cleanly rejected on `<2000` Ki. |

## Timing additions

- Hold L2, then tap L1 (W + Q) to slip forward. Tap L1 alone retains Instant Transmission.
- Answer a grounded R1 + Cross (D + Z) with your own within 12 ticks. Both fighters need 2000 Ki. Tap Square, Cross, Triangle or Circle to push the beam. Holding a button earns no repeated pushes.
