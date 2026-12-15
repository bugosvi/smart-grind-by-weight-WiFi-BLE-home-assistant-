# Smart Grind-by-Weight (Wi-Fi · BLE · Home Assistant · Web Studio)

[![Hardware](https://img.shields.io/badge/hardware-Waveshare%20V1%20%7C%20V2%20(Rev1.1)-6f42c1)](docs/GRINDER_COMPATIBILITY.md)
[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-blue.svg)](LICENSE)

> [!NOTE]
> **Built on the shoulders of the original creators.** This project is made possible thanks to the original **[Smart Grind-by-Weight](https://github.com/jaapp/smart-grind-by-weight)** created by **[Jaap Pieroen (@jaapp)](https://github.com/jaapp)**, and the community-maintained V2/Wi-Fi/Home Assistant fork by **[Clinteastman](https://github.com/Clinteastman/smart-grind-by-weight)** and its contributors. All retained commit history preserves original authorship under GPLv3.

Turn a compatible coffee grinder (such as the **Eureka Mignon Specialità**) into a precise, touch-controlled grind-by-weight system using a **Waveshare ESP32-S3 1.64" AMOLED** board and a **T70 load cell**.
Smart Grind measures live coffee flow and post-stop coast delay, stops the motor predictively before the target weight, and uses controlled finishing pulses to land right on target — controllable from the touchscreen, a local Wi-Fi web studio, or Home Assistant.

> [!TIP]
> **Using Home Assistant?** Add automatic discovery, live local-push sensors,
> grinder controls and firmware-update reporting with the companion
> **[Smart Grind by Weight Home Assistant integration →](https://github.com/Clinteastman/smart-grind-home-assistant)**

**[Flash firmware (Web Flasher)](https://bugosvi.github.io/smart-grind-by-weight-WiFi-BLE-home-assistant-/)** ·
**[Verified Parts List (BOM)](#verified-v2-rev11-parts-list-bom)** ·
**[3D Disassembly & Assembly Guide](#interactive-browser-guides)** ·
**[Build & installation guide](docs/HARDWARE_INSTALLATION.md)** ·
**[Bench testing checklist](docs/BENCH_TESTING.md)** ·
**[Troubleshooting](docs/TROUBLESHOOTING.md)**

<table>
<tr>
<td width="50%" align="center">

<a href="https://bugosvi.github.io/smart-grind-by-weight-WiFi-BLE-home-assistant-/media/demo_portafilter_grind.mp4"><img src="media/demo_portafilter_grind.gif" alt="Live 18.0 g Portafilter grind demo on a Eureka Mignon Specialita (V2)" width="100%"></a><br>
<strong>▶ <a href="https://bugosvi.github.io/smart-grind-by-weight-WiFi-BLE-home-assistant-/media/demo_portafilter_grind.mp4">Watch full 18.0 g grind demo (HD MP4, 42 s)</a></strong>

</td>
<td width="50%" align="center">

<a href="media/build_v2_eureka_assembled.jpg"><img src="media/build_v2_eureka_assembled.jpg" alt="Finished Eureka Mignon Specialita with Waveshare 1.64 AMOLED V2" width="100%"></a><br>
<strong>Finished V2 build — Eureka Mignon Specialità</strong>

</td>
</tr>
</table>

## What's new in this fork

In addition to the full `jaapp` + `Clinteastman` baseline (V1 & V2 Waveshare support, Wi-Fi provisioning, OTA updates, and Home Assistant integration), this fork adds:

- **Italian Portafilter AMOLED grinding screen** (`Portafilter` layout) with an animated espresso mound fill, live dual-curve mini-chart (weight + flow rate), centered live readout, and final target deviation.
- **Morning Notes** — draw or type a note in Smart Grind Studio and display it on the AMOLED immediately (`Show now`), on a specific date, or on a daily morning schedule, with automatic browser timezone/DST sync, BLE heap pre-freeing (`/api/v1/note/prepare`), and pixel-shift AMOLED burn-in protection.
- **Smart Grind Studio & Coffee Period Analytics** — upgraded responsive PWA at `http://smartgrind.local` with period filtering (`Today`, `7 Days`, `30 Days`, `All saved`, `Custom`), daily coffee throughput bar chart, lifetime grinder stats (`/api/v1/stats`), 250 g bag equivalents, and CSV export.
- **Persistent 180° Display & Touch Rotation** — live `Rotate display 180° (upside-down mount)` toggle in Web Studio (`rotate_180`, stored in NVS) that flips both the framebuffer (V1 & V2) and capacitive touch coordinates immediately without rebooting.
- **Manual Mode Start/Stop ↔ Hold-to-Grind** — configurable toggle on both the touchscreen (`Menu → Grind Settings → Manual Hold`) and Smart Grind Studio so manual grinding works either tap-to-start/tap-to-stop or press-and-hold.
- **Zero-Shot + Adaptive Cross-Shot Coast Learning** — predicts motor stop without pre-training, gently refines learned coast across repeat shots (`EMA 30%`), applies fast-attack correction on predictive overshoot, and automatically resets to zero-shot when flow shifts by >25% (new beans or grind dial change).
- **Remote Safety & Guarded Restart** — Cup Interlock, No-Flow Watchdog, and interlocked Restart controls on both the touchscreen (`Menu → Restart`) and Web Studio (`POST /api/v1/reboot`).
- **Automated USB / HTTP / WebSocket Bench Test Runner** — [`tools/bench_test.py`](tools/bench_test.py) flashes V1 or V2, monitors serial boot logs, detects the board IP, and runs end-to-end API/WebSocket/safety checks before connecting mains power.

## Core features

- **Accurate grind-by-weight control** with predictive motor stopping,
  controlled finishing pulses and a configurable control tolerance of
  ±0.03 g.
- **Three editable profiles** for Single, Double and Custom doses, synchronized
  between the touchscreen and browser.
- **Target-free Manual mode** with selectable Start/Stop or Hold-to-Grind, large
  optional live weight and TARE controls, elapsed time, motor-only lifetime
  accounting and an independent 30-second safety cutoff.
- **Grind-by-time mode** for the original timed workflow, including pause and
  resume and operation without a load cell.
- **Responsive AMOLED interface** with Portafilter, Telemetry Chart, and Minimal
  Arc views, faster partial display updates, 180° mount rotation, and reliable
  short-swipe gestures.
- **Adjustable coast compensation** from 70% to 150% and **automatic or manual
  motor-latency tuning** (30–300 ms).
- **Built-in screensavers** (`Minimal`, `Orbit`, `Black`, `GaggiMate`) plus
  custom RGB565 image upload, configurable brightness, idle timeout, and an
  optional second delay to power the AMOLED panel completely off.
- **Wi-Fi setup on the device** with network scanning, a secured captive portal,
  QR access, Improv Serial provisioning, `smartgrind.local` discovery, and
  guarded Wi-Fi / BLE / USB firmware updates.

Network clients request a selected-profile start or stop through the same grind
controller used by the touchscreen; they never drive the relay directly. The
firmware remains responsible for load-cell checks, state transitions and motor
safety.

## Verified V2 (`Rev1.1`) Parts List (BOM)

These exact components were purchased and verified on a **Eureka Mignon Specialità + Waveshare 1.64" AMOLED `Rev1.1` (V2 / `SH8601`)** build (see [HARDWARE_INSTALLATION.md](docs/HARDWARE_INSTALLATION.md#parts-list) for full wiring diagrams and alternative links):

| Component | Variant / Approx. Price | Link | Notes & Real-World Warnings |
| --- | --- | --- | --- |
| **Waveshare / SpotPear ESP32-S3 1.64" AMOLED** | Touch + SD/IMU (~$27.50) | [AliExpress](https://a.aliexpress.com/_c4Nb41g9) | **⚠️ Not identical to the original V1 board!** Arrives printed `Rev1.1` on the back PCB — this is **V2 (`SH8601`)** with a different pinout/pad layout than early V1 guides. Always follow the V2 wiring diagram in [HARDWARE_INSTALLATION.md](docs/HARDWARE_INSTALLATION.md#installation-and-wiring) (`HX711 SCK = GPIO 1`, `DOUT = GPIO 3`, `Relay = GPIO 16`, **never GPIO 18**) and flash `--hardware v2`. Use a **data-capable USB-C cable** for initial flashing (charge-only cables power the screen without exposing a USB serial port). Includes 4 brass M2 standoffs on the corners. |
| **T70 1 kg Load Cell** | `Color: T70 1KG` (~$13.85) | [AliExpress](https://a.aliexpress.com/_c40xoaTn) | 70 × 22 × 15 mm (`: :` hole pattern); supports both dosing cups and portafilters. **5th shield wire note:** the yellow sleeve is only on the factory tip — once you shorten the cable to ~10 cm, it is a **bare uninsulated drain wire** that must be exposed and soldered to HX711 `GND`. |
| **HX711 ADC Module (Red, Shielded)** | `Color: red shield 1pcs` (~$1.78) | [AliExpress](https://a.aliexpress.com/_c2JDRQff) | 17.0 × 28.6 mm red board with metal EMI shield. **⚠️ Ships at 80 SPS (`J1` open)!** You **must solder-bridge pad `J1` to `GND`** on the back PCB to switch to `10 SPS` (otherwise firmware stops with `HX711 sample rate detected at 50PS`). Uses different silkscreen labels than green boards: `out+` (`E+`), `GND` (`E-`), `CK/TX` (`SCK`), `DO/RX` (`DOUT`). |
| **4-Pin Quick-Disconnect Connector for HX711 *(recommended)*** | 4-pin JST-XH / Dupont pair + angled header | Standard hardware / AliExpress | **💡 Strongly recommended for assembly & serviceability!** The HX711 board is too wide to pass through the front button cutout, so either route wires before soldering or add a 4-pin quick-disconnect plug between the ESP32 harness and HX711 to detach the front/back plates effortlessly. |
| **1000 µF 10 V Rubycon YXF Capacitors** | `10pcs` lot, 10×16 mm (~$2.24) | [AliExpress](https://a.aliexpress.com/_c3nfwMTJ) | **⚠️ Buy a 10-pack and test first:** our first capacitor was defective and pulled the 5 V rail down to **2.6 V**; replacing it from the pack fixed it immediately. Observe polarity: **long leg = `+5V`**, **short leg (white stripe) = `GND`**. |
| **3× WAGO 221-413 Lever Connectors *(optional)*** | 3-port compact splicing connectors | Standard hardware | Clean, tool-free way to join the cut Eureka harness, `1000 µF` capacitor leads, and Waveshare `5V` / `GND` / `GPIO 16` wires without soldering inside the tight top housing. |
| **JST-PH 4-Pin Cable** | *(Female — reference)* | [AliExpress](https://a.aliexpress.com/_c3tMArJT) | **⚠️ Gender note:** this link is **female** (we cut the Eureka plug and joined with WAGO 221 connectors). For plug-and-play without cutting, order a **MALE JST-PH 4-pin** plug instead — and **never trust Eureka wire colors** (on our Specialità, **Black = `+5V`** and **Red = `GND`**!). |
| **Hookup Wires** | Multi-color wire set | [AliExpress](https://a.aliexpress.com/_c4O89MrB) | Keep load cell → HX711 leads short (~10 cm). |
| **M3 × 8 mm Screws** | 8 mm length | [AliExpress](https://a.aliexpress.com/_c4Oaus5F) | For mounting the T70 load cell and cup/portafilter holder. |
| **4× M2 × 5 mm / 6 mm Screws** | Pan / socket head | Standard hardware | **⚠️ Missing from original BOM!** Needed to fasten the Waveshare board's 4 brass standoffs onto `Waveshare AMOLED 1_64 adapter.stl` (4.2 mm boss + ~1.6 mm PCB — do not exceed 6 mm). |

### Real V2 (`Rev1.1`) Build Photos

<table>
<tr>
<td width="25%" align="center"><strong>Assembled Eureka Mignon</strong><br><a href="media/build_v2_eureka_assembled.jpg"><img src="media/build_v2_eureka_assembled.jpg" alt="Assembled chrome Eureka Mignon Specialita with Waveshare 1.64 AMOLED and 3D printed mounts" width="100%"></a></td>
<td width="25%" align="center"><strong>Waveshare V2 <code>Rev1.1</code> PCB</strong><br><a href="media/build_v2_waveshare_rev11_pcb.jpg"><img src="media/build_v2_waveshare_rev11_pcb.jpg" alt="Waveshare 1.64 AMOLED V2 Rev1.1 back PCB silkscreen showing pin labels" width="100%"></a></td>
<td width="25%" align="center"><strong>Waveshare V2 Wiring</strong><br><a href="media/build_v2_waveshare_wiring.jpg"><img src="media/build_v2_waveshare_wiring.jpg" alt="Waveshare 1.64 AMOLED V2 back PCB soldered with GPIO 1, 3, 16 wiring" width="100%"></a></td>
<td width="25%" align="center"><strong>Red HX711 Pinout &amp; <code>J1</code></strong><br><a href="media/build_v2_hx711_red_pinout_j1.jpg"><img src="media/build_v2_hx711_red_pinout_j1.jpg" alt="Back of red shielded HX711 showing VCC, DO/RX, CK/TX, GND, out+, A-, A+, and J1 10 SPS jumper pad" width="100%"></a></td>
</tr>
<tr>
<td width="25%" align="center"><strong>Red Shielded HX711</strong><br><a href="media/build_v2_hx711_shielded.jpg"><img src="media/build_v2_hx711_shielded.jpg" alt="Red metal-shielded HX711 amplifier soldered with heat-shrink leads" width="100%"></a></td>
<td width="25%" align="center"><strong>Eureka 4-Pin Plug Colors</strong><br><a href="media/build_v2_eureka_4pin_plug.jpg"><img src="media/build_v2_eureka_4pin_plug.jpg" alt="Eureka Specialita 4-pin plug showing inverted Black +5V, Grey button, White motor, Red GND colors" width="100%"></a></td>
<td width="25%" align="center"><strong>Bottom Powerboard Plug</strong><br><a href="media/build_v2_eureka_powerboard_plug.jpg"><img src="media/build_v2_eureka_powerboard_plug.jpg" alt="4-pin connector on the bottom Eureka Mignon power board" width="100%"></a></td>
<td width="25%" align="center"><strong>WAGO Harness &amp; 1000 µF Cap</strong><br><a href="media/build_v2_eureka_harness_cap.jpg"><img src="media/build_v2_eureka_harness_cap.jpg" alt="Eureka internal harness connected with Wago levers and 1000uF 10V Rubycon capacitor" width="100%"></a></td>
</tr>
</table>

> **Soldering note on the Waveshare wiring photo:** On this build, the small PCB `GND` pad lifted during soldering, so the black `GND` leads were soldered directly to the **USB-C connector's metal shell** (which is tied to system `GND`). On a normal build, use the standard `GND` pad — and if you ever lift that pad, the USB-C shell works as a sturdy fallback (keep the solder joint clear of the USB-C opening and nearby components).

## Interactive browser guides

Launch these standalone interactive HTML guides directly in your browser (or open the local `.html` files after cloning):

| Guide | Live Browser Preview | Source File | What It Covers |
| --- | --- | --- | --- |
| **3D Grinder Disassembly & Assembly Guide** | [▶ Open live 3D guide](https://htmlpreview.github.io/?https://github.com/bugosvi/smart-grind-by-weight-WiFi-BLE-home-assistant-/blob/main/docs/assembly-guide-3D.html) | [`docs/assembly-guide-3D.html`](docs/assembly-guide-3D.html) | Interactive Three.js 3D step-by-step disassembly, wiring & mechanical reassembly guide for the **Eureka Mignon Specialità** |
| **AMOLED Touchscreen Simulator** | [▶ Open live simulator](https://htmlpreview.github.io/?https://github.com/bugosvi/smart-grind-by-weight-WiFi-BLE-home-assistant-/blob/main/docs/amoled-interactive-guide.html) | [`docs/amoled-interactive-guide.html`](docs/amoled-interactive-guide.html) | Interactive AMOLED touchscreen walkthrough (Portafilter layout, Manual Hold vs Start/Stop, menus) |
| **Smart Grind Studio Preview** | [▶ Open live preview](https://htmlpreview.github.io/?https://github.com/bugosvi/smart-grind-by-weight-WiFi-BLE-home-assistant-/blob/main/docs/smart-grind-studio-preview.html) | [`docs/smart-grind-studio-preview.html`](docs/smart-grind-studio-preview.html) | Responsive Desktop / Tablet / Mobile Web Studio preview with Coffee Stats analytics |
| **Portafilter AMOLED Preview** | [▶ Open live preview](https://htmlpreview.github.io/?https://github.com/bugosvi/smart-grind-by-weight-WiFi-BLE-home-assistant-/blob/main/docs/portafilter-amoled-preview.html) | [`docs/portafilter-amoled-preview.html`](docs/portafilter-amoled-preview.html) | Standalone live animation preview of the Portafilter grinding screen |

## Web interface

The responsive web interface is served directly by the grinder at
`http://smartgrind.local`; no cloud account or separate application is needed.
Choose a saved dose, start or stop it with the round grind control, follow the
current grind, review its full recorded trace, change grinder/display settings
and install the latest stable firmware from a browser on the same network. The
System & updates page checks this project's GitHub releases and selects the
matching V1 or V2 application image automatically; manual upload remains
available as an advanced fallback. The grinder also checks in the background
while idle: a green refresh symbol appears when an update is ready, and either
that symbol or **Menu → Wi-Fi → Install update** starts the same guarded update
flow. If mDNS is unavailable, use the IP address shown on the grinder's Wi-Fi
screen.

<table>
<tr>
<td width="50%"><strong>Live dashboard</strong><br><img src="media/web-ui-dashboard.png" alt="Smart Grind live web dashboard with Single, Double and Custom targets" width="100%"></td>
<td width="50%"><strong>Grind history</strong><br><img src="media/web-ui-history.png" alt="Smart Grind grind history and recorded weight and flow graph" width="100%"></td>
</tr>
</table>

<p align="center">
<strong>Grinder settings</strong><br>
<img src="media/web-ui-settings.png" alt="Smart Grind web settings for profiles and grind behaviour" width="75%">
</p>

The grinder retains the latest 10 logged sessions with accuracy, consistency,
weight and flow data. Each session can be downloaded as CSV, JSON or its
original raw record. BLE export and the Python analysis tools remain available
for longer-term archives and recovery workflows.

## Quick start

> [!CAUTION]
> This is an experimental mains-powered appliance modification. Disconnect the
> grinder from power before opening it, preserve protective earth and insulation,
> and ask a qualified person to handle mains wiring if you are not competent to
> do so. Build and use it at your own risk.

1. **Check compatibility and collect the parts.** Start with the
   [parts list](docs/HARDWARE_INSTALLATION.md#parts-list) and
   [grinder compatibility matrix](docs/GRINDER_COMPATIBILITY.md).
2. **Print the mounting parts.** Use the included STL files and review the
   [community 3D-print designs](docs/3D_PRINTS.md).
3. **Identify the controller generation before flashing.** The 1.64-inch V1
   and V2 boards require different display firmware and external GPIO wiring.
   Do not rely on the ambiguous `Rev1.1` PCB text alone; use the photographs and
   connector/component checks in
   [Display stays black after flashing](docs/TROUBLESHOOTING.md#display-stays-black-after-flashing-waveshare-164-v2).
4. **Flash the matching image.** Open the
   [Web Flasher](https://bugosvi.github.io/smart-grind-by-weight-WiFi-BLE-home-assistant-/)
   in Chrome or Edge on desktop/Android and explicitly select V1 or V2. USB
   recovery instructions and command-line alternatives are in the
   [development guide](docs/DEVELOPMENT.md).
5. **Wire, assemble and calibrate.** Follow the ordered
   [build and installation checklist](docs/DOC.md#start-here) and the
   [Eureka build video](https://youtu.be/-kfKjiwJsGM). On the verified V2
   installation, HX711 SCK is GPIO1 and the motor relay is GPIO16; GPIO18 is
   reserved by the touch controller.

The original timed mode remains available, and the documented Eureka
installation can be reversed without permanently modifying the grinder body.

For an uncomplicated target-free run, swipe to **Manual**, the first main-screen
page. If a scale is fitted, place the empty cup on it and tap **TARE**, then tap
**START**. Tap **STOP** when enough coffee has been ground. The large live weight
remains available before and after grinding. Manual mode never requires or
automatically tares the load cell and stops automatically after 30 seconds.

## How grinding works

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

Smart Grind uses a **physics-based predictive controller** (not a black-box ML model) and lets you choose between **two modes** via a live toggle in **Smart Grind Studio → Settings → Safety & Adaptive Grind**:

1. **New Adaptive Zero-Shot + Cross-Shot Algorithm *(default, `algorithm_enabled = true`)***
   - Works accurately from **shot #1 with zero pre-training ("Zero-Shot")** by confirming real coffee flow (`≥ 0.20 g` over `500 ms` after motor settle), expanding the flow window progressively (`500 → 1500 ms`), and clamping startup latency (`150–650 ms` + `50 ms` 10 SPS guard) so an empty morning chute cannot skew the stop point.
   - **Cross-shot coast learning (`NVS`):** after each `PREDICTIVE` phase settles, measures how much coffee actually fell after motor cutoff (`(settled - stop) / flow`) and gently blends it across shots (`EMA 30%`, bounded `100–900 ms`, `+12%` safety margin + `100 ms` 1-sample guard). If predictive coast alone overshoots, **fast-attack** adopts the higher coast immediately.
   - **Automatic bean/dial-change reset:** if flow rate shifts by **>25%** from the stored reference flow, learned coast is ignored and the controller falls back cleanly to pure Zero-Shot.
   - **Within-shot pulse learning:** learns real short-pulse delivery efficiency after each pulse (`EMA 50%`, `×1.15` overshoot-safe factor) and aims halfway inside `[target - tol, target]` to eliminate tiny "Zeno crawl" pulses.

2. **Original / Stock Upstream Algorithm *(kill-switch fallback, `algorithm_enabled = false`)***
   - Preserves the exact **1:1 original `jaapp` / `Clinteastman` algorithm** if you prefer classic behavior or want to A/B test.
   - Waits a fixed `1500 ms` after flow start, computes stop lead directly from raw `grind_latency_ms × coast_ratio × flow_rate` with no cross-shot memory, uses a fixed 95th-percentile pulse flow rate (`2500 ms` window), and aims at `target - tolerance`.

| Aspect | Original / Stock (`algorithm_enabled = false`) | New Adaptive (`algorithm_enabled = true`, default) |
| --- | --- | --- |
| **Flow-start confirmation** | Flow threshold only | Settled motor + `500 ms` window + `≥ 0.20 g` net gain (spike-proof) |
| **Flow estimation window** | Fixed `1500 ms` wait after flow start | Progressive `500 ms → 1500 ms` (better on short single doses) |
| **Predictive coast model** | Raw `measured_latency × coast_ratio` (no memory) | Bounded Zero-Shot + cross-shot `EMA 30%` coast (`+12% + 100 ms` guard) |
| **Bean / grind-dial change** | Re-measured every shot | Auto-resets to Zero-Shot when flow shifts `>25%` |
| **Overshoot recovery** | No learning | Fast-attack adopts observed predictive coast immediately |
| **Correction pulses** | Fixed 95th-percentile flow; aims at `target - tol` | Adapts pulse flow within shot (`EMA 50%`); aims mid-band to avoid Zeno crawl |

See **[docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md)** for the full mathematical details, motor-latency tuning (`Menu → Tune Pulses`), and safety watchdogs.

## Community development status

The released baseline supports both V1 and V2, with separate firmware builds.
The 1.5.8 candidate passed supervised V2 Wi-Fi installation, an 18 g grind with
saved history, and a live-settings check. Community V1 hardware testing is
welcome. See [release validation](docs/RELIABILITY_RELEASE.md) for coverage limits.

| Stage | Status | Outcome |
| --- | --- | --- |
| V1/V2 maintained baseline | Complete | Tested firmware targets, V2 wiring, simulator and faster/reliable display gestures |
| Public web flasher and releases | Complete | Explicit controller-generation selection and downloadable, reproducible V1/V2 packages |
| Wi-Fi provisioning and safe OTA | Complete | Reliable setup, `smartgrind.local` discovery, one-click stable-release updates and manual full-image upload |
| Shared live device API | Complete | Bounded 10 Hz WebSocket feed, correlated controller-backed grind/profile/tare requests, settings and history APIs |
| Live grinder web UI | Complete | Dashboard, live/completed graphs, settings, history/analytics, downloads, OTA and screensavers |
| Native Home Assistant integration | Complete | [Separate Zeroconf/local-push integration](https://github.com/Clinteastman/smart-grind-home-assistant), validated in Home Assistant 2026.8 against physical V2 hardware with correlated safe commands and a separate user-present one-second protocol motor acceptance |

The [community roadmap](docs/COMMUNITY_ROADMAP.md) records the detailed delivery
status, reviewed upstream work and contribution plan. The independently
implemented [Wi-Fi, Web and Home Assistant architecture](docs/WIFI_ARCHITECTURE.md)
uses lessons from mature ESP32 appliance projects without copying their source.

## TODO / Next Improvements

- [ ] **Widen the 58 mm dosing cup holder platform (`3d_files/58mm Cup holder.stl`):** The stock `58mm Cup holder.stl` measures only **49.0 mm** outer diameter (designed for narrow tapered dosing cups) and does not fit wider-base 58 mm dosing cups. Edit the model (or `3d_files/smart-grind-by-weight. Eureka Mignon.f3z`) to widen the cup resting platform and update the matching screw-hole cover if needed.

## Development and contributing

See [DEVELOPMENT.md](docs/DEVELOPMENT.md) for the PlatformIO targets, simulator,
tests and contribution workflow. Build and flash operations use a project lock,
and V1/V2 compiled-object caches are isolated to prevent board-specific LVGL
objects from mixing.

The complete editable Fusion 360 design is included at
`3d_files/smart-grind-by-weight. Eureka Mignon.f3z`.

Please report reproducible problems through
[GitHub Issues](https://github.com/Clinteastman/smart-grind-by-weight/issues),
including the board generation, firmware version and a diagnostic log where
possible. Tested V1 hardware feedback is particularly useful.

## Credits

- **Original Project & Creator:** Smart Grind-by-Weight was originally created by
  [Jaap Pieroen (@jaapp)](https://github.com/jaapp) ([jaapp/smart-grind-by-weight](https://github.com/jaapp/smart-grind-by-weight)).
  This fork retains Jaap's original commit history and remains licensed under
  GPLv3. The [upstream README](https://github.com/jaapp/smart-grind-by-weight#readme)
  preserves the original author's project introduction and personal note.
- **Community Fork & V2 / Wi-Fi / Home Assistant Foundation:** Built directly on
  [Clinteastman's community-maintained fork](https://github.com/Clinteastman/smart-grind-by-weight),
  which added Waveshare V2 (`SH8601`) support, Wi-Fi Web UI, OTA, desktop
  simulator, and the companion Home Assistant integration.
- v1.5 incorporates reviewed contributions from
  [Randy1st](https://github.com/Randy1st),
  [Woutifier](https://github.com/Woutifier),
  [quickcoffee](https://github.com/quickcoffee) and
  [FleischerT](https://github.com/FleischerT). See the
  [v1.5 changelog](CHANGELOG.md#community-contributions) for the source PRs.
- The project was inspired by
  [openGBW](https://github.com/jb-xyz/openGBW) by jb-xyz and
  [Coffee Grinder Smart Scale](https://besson.co/projects/coffee-grinder-smart-scale)
  by Besson.

## Releases and license

Read the versioned [changelog](CHANGELOG.md), download tested builds from
[Community Releases](https://github.com/Clinteastman/smart-grind-by-weight/releases),
or consult the [original release archive](https://github.com/jaapp/smart-grind-by-weight/releases).

Smart Grind-by-Weight is free software distributed under the
[GNU General Public License v3.0 or later](LICENSE).
