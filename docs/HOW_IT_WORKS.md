# How Smart Grind Works

This page explains both the **original (stock upstream)** predictive grind-by-weight algorithm and the **new adaptive zero-shot + cross-shot** algorithm introduced in this fork, along with the motor-latency model and safety watchdogs.

**On this page:** [Shared multi-phase pipeline](#shared-multi-phase-pipeline) ·
[Original (Stock) vs. New (Adaptive) algorithm](#original-stock-vs-new-adaptive-algorithm) ·
[Motor response latency model](#motor-response-latency-model) ·
[Frequently asked questions](#frequently-asked-questions)

## Shared Multi-Phase Pipeline

Both algorithm modes run through the same real-time state machine on Core 1 (`src/controllers/grind_controller.cpp` & `src/controllers/weight_grind_strategy.cpp`):

1. **Initialization & Taring Phase**
   - Automatic tare on grind start (with Cup Interlock check on remote starts)
   - Guarded timeout protection (local 30 s default; configurable remote max time)
   - Noise-adaptive settling detection
2. **Grinder Saturation Phase** (Weight mode only)
   - Optional `0.1–2.5 g` saturation before main grind for consistent startup latency
   - **Prime mode:** keeps coffee, continues immediately after settling
   - **Purge mode:** pauses for confirmation so stale grounds can be discarded
3. **Predictive Phase**
   - Runs the motor continuously while measuring live flow rate (g/s)
   - Predicts how many grams will still fall after motor cutoff (coast) and stops the motor early so the dose lands just under target (overshoot cannot be undone)
   - Guarded by the **No-Flow Watchdog** (aborts if the hopper is empty or the chute jams)
4. **Settling & Pulse Correction Phase**
   - Waits for post-stop grounds and scale vibrations to settle, then checks settled weight against `target ± tolerance` (default `±0.03 g`)
   - Delivers short, bounded correction pulses (`motor_latency` up to `motor_latency + 225 ms`) until within tolerance, overshot, or pulse limit reached
   - Mechanical instability detection (3+ sudden weight drops triggers diagnostic stop)
5. **Top-up Pulses After Completion**
   - Dedicated `TIME_ADDITIONAL_PULSE` phase on the completion screen (`OK` + `+` pulse buttons)
   - Time mode: `100 ms` fixed pulse; Weight mode: `motor_latency + 100 ms`, re-settles and re-measures final weight (refused if cup is lifted)
   - The logged history session closes before any manual top-up and is not altered by it

---

## Original (Stock) vs. New (Adaptive) Algorithm

The firmware includes a runtime **master kill-switch** (`algorithm_enabled`, persisted in NVS under namespace `adgrind` and configurable in **Smart Grind Studio → Settings → Safety & Adaptive Grind** or `POST /api/v1/safety`). This lets you run the new adaptive controller by default or switch back to 1:1 stock upstream behavior at any time.

> **Note:** Both modes are deterministic **physics-based controllers** — not black-box ML models. Every parameter is strictly bounded and unit-tested (`sim/adaptive_grind_math_test.cpp`) for safe 220 V/110 V motor control.

### 1. Original / Stock Upstream Algorithm (`algorithm_enabled = false`)

Preserves the exact **1:1 behavior** of the original `jaapp` / `Clinteastman` firmware:

- **Flow confirmation:** confirms flow as soon as measured flow exceeds `GRIND_FLOW_DETECTION_THRESHOLD_GPS`.
- **Fixed predictive window:** waits a full `1500 ms` after flow start before computing the stop lead weight.
- **Purely reactive stop lead:** calculates `motor_stop_target_weight = (grind_latency_ms × coast_ratio / 1000) × current_flow_rate` directly from the current shot's startup delay — no clamping against cold/empty morning chutes and no memory carried across shots.
- **Fixed pulse flow rate:** snapshots the 95th-percentile flow rate (`2500 ms` window) at the end of `PREDICTIVE` and aims at `target - tolerance` on every pulse.

### 2. New Adaptive Zero-Shot + Cross-Shot Algorithm (`algorithm_enabled = true`, default)

Implemented in [`src/controllers/adaptive_grind_math.h`](../src/controllers/adaptive_grind_math.h) and [`src/controllers/weight_grind_strategy.cpp`](../src/controllers/weight_grind_strategy.cpp):

- **Why "Zero-Shot"?** You never need sacrificial calibration grinds after changing beans or adjusting the grind dial. Even with zero prior history (`sample_count == 0`), the controller lands accurately on shot #1 using:
  1. **Spike-proof flow confirmation:** requires a settled motor + `500 ms` flow window (5 HX711 samples at 10 SPS) + `≥ 0.20 g` real net weight gain so a motor-kick vibration cannot false-confirm flow or disarm the No-Flow Watchdog.
  2. **Progressive flow window (`500 ms → 1500 ms`):** begins computing accurate flow estimates after `500 ms` and expands smoothly up to `1500 ms`, improving accuracy on short single-dose shots.
  3. **Bounded Zero-Shot coast lead:** clamps startup latency to `150–650 ms` (+ `50 ms` half-sample 10 SPS guard) so an unusually slow empty morning chute cannot over-predict post-stop coast.
- **Gentle Cross-Shot Coast Learning (`enabled = true`, stored in NVS `adgrind`):**
  - After `PREDICTIVE` settles (before the first correction pulse), measures the true post-stop coast:
    `observed_coast_ms = clamp(((settled_weight - stop_weight) / predictive_flow_gps) × 1000, 100, 900)`
  - **Normal successful shots:** gently updates `learned_coast_time_ms` and `reference_flow_gps` with an exponential moving average (`EMA 30%`, `kCoastLearnAlpha = 0.30`).
  - **Fast-attack on predictive overshoot:** if the predictive phase alone landed past `target + tolerance`, the controller immediately adopts `max(blended, observed_coast_ms)` instead of averaging slowly — preventing repeated overshoots. (Overshoots caused later by a correction pulse, aborts, or timeouts are excluded.)
  - **Conservative safety guard:** when applying learned coast, adds a `+12%` undershoot margin (`1.12×`) plus `100 ms` (one full 10 SPS HX711 sample period) so sampling quantization cannot cause overshoot.
  - **Automatic reset on bean / grind-dial changes:** if `|current_flow - reference_flow| / reference_flow > 25%`, the controller treats it as a new grind regime, ignores the stale learned coast, falls back immediately to pure Zero-Shot, and re-learns for the new beans.
- **Within-Shot Adaptive Pulse Learning:**
  - Guarantees a clean `500 ms` precision settling window captured strictly *after* entering `PULSE_DECISION`.
  - After each correction pulse settles, measures real short-pulse efficiency (`delivered_g / productive_ms`, multiplied by `1.15×` overshoot-safe margin) and blends `50%` into `pulse_flow_rate` (clamped `0.85–3.00 g/s`). If a substantial pulse (`≥ 40 ms` productive) delivers `< 0.02 g`, gently decays estimated flow (`×0.85`) so the next pulse breaks through instead of stalling.
  - Aims halfway inside `[target - tolerance, target]` (`target - 0.5 × tolerance`) to eliminate "Zeno crawl" tiny repeated pulses while preserving headroom against clumps.
  - Caps post-predictive settling wait at `650 ms` and post-pulse settling wait at `300 ms` (plus motor settling time) for faster shots.

```mermaid
flowchart TD
  Start(("Start Grind")) --> Tare["1. Tare + Prime / Purge"]
  Tare --> Flow["2. Confirm Real Flow<br/>Motor settled · 500 ms · >= 0.20 g<br/>Progressive window 500 -> 1500 ms"]
  Flow --> Drift{"Flow shifted > 25%<br/>or no NVS history?"}
  Drift -->|"Yes (New beans / dial)"| ZeroShot["3a. Pure Zero-Shot Stop<br/>Bounded latency 150-650 ms + 50 ms guard"]
  Drift -->|"No (Repeat shot)"| Learned["3b. Learned Cross-Shot Coast<br/>NVS EMA 30% + 12% margin + 100 ms guard"]
  ZeroShot --> Settle["4. Cut Motor Early & Settle<br/>Measure true post-stop coast"]
  Learned --> Settle
  Settle --> Eval{"Within target +/- tol?"}
  Eval -->|"Under target"| Pulse["5. Adaptive Correction Pulse<br/>Aim target - 0.5*tol · Learn pulse flow (EMA 50%)"]
  Pulse --> Settle
  Eval -->|"On target / Overshot / Limit"| Commit["6. Complete + Optional '+' Top-up Pulse<br/>Save coast EMA 30% to NVS<br/>(Fast-attack immediately if predictive overshot)"]
  Commit -.->|"Next shot (NVS)"| Drift
```

### Side-by-Side Summary

| Feature | Stock Upstream (`algorithm_enabled = false`) | Adaptive (`algorithm_enabled = true`, default) |
| --- | --- | --- |
| Flow confirmation | Flow threshold only | Settled motor + `500 ms` + `≥ 0.20 g` net gain |
| Predictive flow window | Fixed `1500 ms` wait | Progressive `500 → 1500 ms` |
| Cold/unlearned coast | Raw `grind_latency × coast_ratio` | Clamped `150–650 ms` + `50 ms` guard × `coast_ratio` |
| Cross-shot coast memory | None | NVS-persisted `EMA 30%` (`100–900 ms`), `+12% + 100 ms` guard |
| Bean / dial change (`>25%` flow) | Re-measured every shot | Instant fallback to Zero-Shot + re-learn |
| Predictive overshoot | Ignored | Fast-attack immediate coast increase |
| Pulse flow adaptation | Fixed 95th-percentile (`2500 ms`) | Within-shot `EMA 50%` + `×1.15` safety margin |
| Pulse aim point | `target - tolerance` | `target - 0.5 × tolerance` (prevents Zeno crawl) |
| Reset / Override | N/A | Reset learned coast or toggle Kill-Switch in Web Studio |

---

## Motor Response Latency Model

The motor response latency represents the physical lag between relay activation and grounds production. This value is hardware-specific and accounts for:
- Relay closure time (solid-state vs mechanical relays)
- Motor inertia (110 V vs 220 V motors)
- Burr spin-up characteristics (different grinder models/designs)

Calibrate it via **Menu → Tune Pulses** (binary search with statistical verification) or adjust manually (`30–300 ms`, default `50 ms`) under **Grind Settings** or Smart Grind Studio.

---

## Frequently asked questions

**Will this modification work on grinders other than the Eureka Mignon Specialita?**

See the comprehensive **[Grinder Compatibility Matrix](GRINDER_COMPATIBILITY.md)** for detailed compatibility information across different grinder models, including confirmed compatible models, adaptation requirements, and installation methods.

**Can I use this to grind directly into a portafilter instead of a dosing cup?**

Yes, but requires modifications: use 1kg load cell (vs 0.3kg) for better accuracy with heavier portafilters. Design and 3D print custom portafilter holder mounting to load cell. The dosing cup holder design serves as reference for portafilter adapter.

---

## Troubleshooting

For common build and setup issues, see **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)**.

---

For additional support, use the
[community fork's issue tracker](https://github.com/Clinteastman/smart-grind-by-weight/issues)
and include the board generation, firmware version and a diagnostic log where
possible.

---

**Previous:** [Diagnostics and data](DIAGNOSTICS_AND_DATA.md) ·
**Back to:** [Documentation home](DOC.md)
