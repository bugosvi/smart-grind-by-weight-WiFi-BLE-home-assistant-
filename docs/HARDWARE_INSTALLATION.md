# Hardware and Installation

Use this guide to collect the parts, print the mounts, wire the low-voltage
components and physically install Smart Grind. Start at the
[documentation home](DOC.md) if you have not yet identified the display
generation or confirmed grinder compatibility.

> [!CAUTION]
> Disconnect the grinder from mains before opening it. Preserve protective
> earth and insulation, and use a qualified person for mains work if needed.
> Bench-test the controller, HX711 and load cell using USB power before the
> motor-control lead is connected.

**On this page:** [Parts](#parts-list) · [3D-printed parts](#3d-printed-parts) ·
[3D disassembly & assembly guide](#interactive-3d-disassembly--assembly-guide) ·
[Assembly video](#assembly-video) · [Wiring](#installation-and-wiring) ·
[Installation steps](#installation-steps)

## Parts list

### Verified V2 (`Rev1.1`) Builder BOM & Field Notes

The following exact parts were purchased and physically verified on a **Eureka Mignon Specialità + Waveshare 1.64" AMOLED `Rev1.1` (SH8601 / V2)** build:

| Component | Variant / Approx. Price | Verified Link | Practical Builder Notes |
| --- | --- | --- | --- |
| **Waveshare / SpotPear ESP32-S3 1.64" AMOLED** | Touch + SD/IMU (~$27.50) | [AliExpress](https://a.aliexpress.com/_c4Nb41g9) | **⚠️ Not identical to the original V1 board!** Ships marked `Rev1.1` on the back PCB — this is **V2 (`SH8601`)** with a different pinout/pad layout than early V1 guides. Always follow the [V2 wiring diagram below](#installation-and-wiring) (`SCK = GPIO 1`, `DOUT = GPIO 3`, `Relay = GPIO 16`, **never GPIO 18**) and flash `--hardware v2`. Use a **data-capable USB-C cable** for initial flashing (charge-only cables power the screen but do not enumerate a USB serial port). Includes 4 brass M2 standoffs on the corners. |
| **T70 1 kg Load Cell** | `Color: T70 1KG` (~$13.85) | [AliExpress](https://a.aliexpress.com/_c40xoaTn) | 70 × 22 × 15 mm rectangular 4-hole pattern (`: :`); handles both dosing cups and heavy portafilters (`STCELLS T70 1KG C3`, `2.000 mV/V`). **5th shield wire note:** the yellow sleeve only covers the factory tip — once you shorten the cable to ~10 cm, expose the **bare drain/shield wire** and solder it to `GND`. |
| **HX711 ADC Module (Red, Shielded)** | `Color: red shield 1pcs` (~$1.78) | [AliExpress](https://a.aliexpress.com/_c2JDRQff) | 17.0 × 28.6 mm **red shielded** variant with metal EMI cover. **⚠️ Ships set to 80 SPS (`J1` open)!** You **must solder-bridge pad `J1` to `GND`** on the back PCB to configure `10 SPS` (otherwise the firmware rejects it with `ERROR: HX711 sample rate detected at 50PS`). Uses labels `out+` (`E+`), `GND` (`E-`), `CK/TX` (`SCK`), `DO/RX` (`DOUT`). |
| **4-Pin Quick-Disconnect Connector for HX711 *(recommended)*** | 4-pin JST-XH / Dupont pair + angled header | Standard hardware / AliExpress | **💡 Strongly recommended for assembly & serviceability!** The HX711 board is too wide to fit through the front button cutout, and soldering all 4 ESP32 wires directly means future disassembly requires cutting/desoldering. Adding a 4-pin quick-disconnect plug makes both routing and servicing effortless. |
| **1000 µF 10 V Rubycon YXF Capacitors** | `10pcs` lot, 10×16 mm (~$2.24) | [AliExpress](https://a.aliexpress.com/_c3nfwMTJ) | **⚠️ Buy a multi-pack (e.g. 10 pcs) and test before powering the ESP32!** On our build, the very first capacitor out of the bag was faulty and dragged the 5 V rail down to **2.6 V**. Replacing it with a fresh capacitor immediately restored a solid 5.0 V rail. Polarity: **long leg = `+5V`**, **short leg (white stripe) = `GND`**. |
| **3× WAGO 221-413 Lever Connectors *(optional)*** | 3-port compact splicing connectors | Standard hardware | Clean, solder-free way to join the cut Eureka harness, `1000 µF` capacitor leads, and Waveshare `5V` / `GND` / `GPIO 16` wires inside the top housing. |
| **JST-PH 4-Pin Cable (Eureka harness)** | *(Female — reference only)* | [AliExpress](https://a.aliexpress.com/_c3tMArJT) | **⚠️ Plug gender warning:** This specific link is a **female** connector, so we cut the plug off and wired with WAGO 221 lever connectors. If you want a plug-and-play connection to the Eureka cable, **order a MALE JST-PH 4-pin connector instead!** |
| **Silicone / Hookup Wires** | Multi-color wire set | [AliExpress](https://a.aliexpress.com/_c4O89MrB) | Used for HX711, power, and motor control routing. Keep the load cell → HX711 run short (~10 cm). |
| **M3 × 8 mm Screws** | 8 mm length | [AliExpress](https://a.aliexpress.com/_c4Oaus5F) | Used for mounting the T70 load cell (`Back plate` and `Cup / Portafilter holder`). |
| **4× M2 × 5 mm (or M2 × 6 mm) Screws *(missing from original BOM!)*** | Pan / socket head | Standard hardware / AliExpress | **Required to fasten the Waveshare 1.64" AMOLED board to `Waveshare AMOLED 1_64 adapter.stl`!** The original parts list omitted these. The 3D-printed screen adapter has 4.2 mm deep bosses (+ ~1.6 mm PCB thickness), so **M2 × 5 mm** or **M2 × 6 mm** pan/socket-head screws fit cleanly into the board's brass M2 standoffs (do **not** exceed 6 mm or the screw tips can press into the front glass/bezel). |

#### Real V2 (`Rev1.1`) Build Reference Photos & Live Demo

> ▶ **[Watch the finished V2 grinder running a live 18.0 g Portafilter grind (HD MP4, 42 s)](https://bugosvi.github.io/smart-grind-by-weight-WiFi-BLE-home-assistant-/media/demo_portafilter_grind.mp4)**

<table>
<tr>
<td width="25%" align="center"><strong>Assembled Eureka Mignon</strong><br><a href="../media/build_v2_eureka_assembled.jpg"><img src="../media/build_v2_eureka_assembled.jpg" alt="Assembled chrome Eureka Mignon Specialita with Waveshare 1.64 AMOLED and 3D printed mounts" width="100%"></a></td>
<td width="25%" align="center"><strong>Waveshare V2 <code>Rev1.1</code> PCB</strong><br><a href="../media/build_v2_waveshare_rev11_pcb.jpg"><img src="../media/build_v2_waveshare_rev11_pcb.jpg" alt="Waveshare 1.64 AMOLED V2 Rev1.1 back PCB silkscreen showing pin labels" width="100%"></a></td>
<td width="25%" align="center"><strong>Waveshare V2 Wiring</strong><br><a href="../media/build_v2_waveshare_wiring.jpg"><img src="../media/build_v2_waveshare_wiring.jpg" alt="Waveshare 1.64 AMOLED V2 back PCB soldered with GPIO 1, 3, 16 wiring" width="100%"></a></td>
<td width="25%" align="center"><strong>Red HX711 Pinout &amp; <code>J1</code></strong><br><a href="../media/build_v2_hx711_red_pinout_j1.jpg"><img src="../media/build_v2_hx711_red_pinout_j1.jpg" alt="Back of red shielded HX711 showing VCC, DO/RX, CK/TX, GND, out+, A-, A+, and J1 10 SPS jumper pad" width="100%"></a></td>
</tr>
<tr>
<td width="25%" align="center"><strong>Red Shielded HX711</strong><br><a href="../media/build_v2_hx711_shielded.jpg"><img src="../media/build_v2_hx711_shielded.jpg" alt="Red metal-shielded HX711 amplifier soldered with heat-shrink leads" width="100%"></a></td>
<td width="25%" align="center"><strong>Eureka 4-Pin Plug Colors</strong><br><a href="../media/build_v2_eureka_4pin_plug.jpg"><img src="../media/build_v2_eureka_4pin_plug.jpg" alt="Eureka Specialita 4-pin plug showing inverted Black +5V, Grey button, White motor, Red GND colors" width="100%"></a></td>
<td width="25%" align="center"><strong>Bottom Powerboard Plug</strong><br><a href="../media/build_v2_eureka_powerboard_plug.jpg"><img src="../media/build_v2_eureka_powerboard_plug.jpg" alt="4-pin connector on the bottom Eureka Mignon power board" width="100%"></a></td>
<td width="25%" align="center"><strong>WAGO Harness &amp; 1000 µF Cap</strong><br><a href="../media/build_v2_eureka_harness_cap.jpg"><img src="../media/build_v2_eureka_harness_cap.jpg" alt="Eureka internal harness connected with Wago levers and 1000uF 10V Rubycon capacitor" width="100%"></a></td>
</tr>
</table>

> **Soldering note on the Waveshare wiring photo:** On this build, the small PCB `GND` pad lifted during soldering, so the black `GND` wires were soldered to the **USB-C connector's metal shell** (which is electrically connected to system `GND`). Normally you should solder to the standard `GND` pad — and if you ever accidentally lift that pad, the USB-C shell is a reliable recovery point (just keep solder away from the USB-C opening and nearby SMD parts).

### Original Reference Parts List

> **Note:** The links below are **for reference only** — sellers and items are **not personally verified** unless explicitly stated.

- **[Waveshare ESP32-S3 1.64" AMOLED Touch Display](https://www.waveshare.com/esp32-s3-touch-amoled-1.64.htm)** — Main controller. Waveshare has shipped incompatible V1 and V2 display revisions; confirm the revision before flashing.
- **[HX711 ADC module](https://nl.aliexpress.com/item/1005006851380544.html)** — Load cell amplifier
- **MAVIN or T70 load cell** (0.3 – 1 kg range) — Weight sensor
  ⚠️ Avoid cheap unshielded small load cells — accuracy will suffer
  - **Required dimensions:** 70 × 22 × 15 mm (L × H × D)
  - **Screw pattern:** 4 holes in rectangular layout (`: :` pattern), NOT linear (`. . . .`)
  - **1 kg:** Recommended. Suits portafilter use cases.
  - **0.3 kg:** Only suitable for dosing cups.
  - **Examples:**
    - [AliExpress T70](https://nl.aliexpress.com/item/1005009409460619.html)
    - [TinyTronics MAVIN](https://www.tinytronics.nl/en/sensors/weight-pressure-force/load-cells/mavin-load-cell-0.3kg)
    - [NA6 (Mavin) 0.3 / 1 kg](https://www.alibaba.com/product-detail/subject_1601564701384.html) - [NA6 that delivers to Germany](https://de.aliexpress.com/item/1005002600322988.html)
    - [T70 1 kg](https://nl.aliexpress.com/item/1005008658337192.html)
    - [P70 1 kg](https://nl.aliexpress.com/item/1005006257978435.html) (looks compatible with T70, not personally tested)
  - **Tested:** Only the 1 kg T70 and 0.3 kg Mavin load cells have been personally verified
- **6× M3 screws** (≈8–10 mm) — Load cell & cup holder mounting hardware
- **4× M2 × 5 mm / 6 mm screws** — Waveshare screen-to-adapter mounting hardware
- **1000 µF capacitor** (≥10 V) — Brownout protection. Smaller values may work; larger voltage ratings (e.g. 25V) are fine but physically bigger, so check fitment. [Example (untested)](https://nl.aliexpress.com/item/1005006037906723.html)
- **Wires & Dupont connectors** — General wiring
  Example: [22 AWG silicone wire set](https://www.aliexpress.com/item/2255800441309579.html)
- **Dupont connector kit** — [Example (untested)](https://nl.aliexpress.com/item/1005008995345289.html)
- **Angled pin headers** — [Example (untested)](https://nl.aliexpress.com/item/1005006149080284.html)
- **[JST-PH 4-pin male connector (optional)](https://nl.aliexpress.com/item/1005009479983500.html)** — Optional solder-free connection to Eureka

[<img src="../media/waveshare_board_wired_up_1.jpg" alt="Wired Waveshare Board" width="30%">](../media/waveshare_board_wired_up_1.jpg)

### 3D Printed Parts

All parts designed to print **without supports**. Keep the orientation of the STL files. Some holes are covered with thin plastic layers that you can easily remove.

**Print Settings:**
- **Material**: PETG (preferred) - Flexible enough for snap fits to work properly
- **Layer Height**: 0.2mm
- **Alternative**: PLA might work but will offer a reduced experience due to brittleness

**Default Eureka Parts** (`3d_files/`):

- **[Screen adapter](../3d_files/Waveshare%20AMOLED%201_64%20adapter.stl)** - Mounts Waveshare screen to Eureka location
- **[Back plate](../3d_files/Back%20plate.stl)** - Mounts to Eureka and holds HX711/load cell
- **[Cover plate](../3d_files/Cover.stl)** - Clean finishing cover
- **Cup holder** - Connects to load cell for dosing cup
  - **[54mm cup holder](../3d_files/54mm%20Cup%20holder.stl)** - For 54mm dosing cups
  - **[58mm cup holder](../3d_files/58mm%20Cup%20holder.stl)** - For tapered 58mm dosing cups *(⚠️ **TODO:** current platform outer diameter is only **49 mm**, which is too narrow for wider-base 58 mm cups — edit/widen the platform in `smart-grind-by-weight. Eureka Mignon.f3z` or the STL)*
- **Screw hole covers** - Hides screws and protects against coffee grounds
  - **[54mm hole cover](../3d_files/54mm%20Cup%20holder%20hole%20cover.stl)**
  - **[58mm hole cover](../3d_files/58mm%20Cup%20holder%20hole%20cover.stl)**

**Community Designs:**

Looking for grinder-specific mounts or portafilter holders? See **[Community 3D Designs](3D_PRINTS.md)** for portafilter holders, alternative screen mounts, and adaptations for other grinder models.

### Fusion 360 Source Files
- **[All components](https://a360.co/3HYgubb)** - Customizable source files

Use these to adjust mounts for your specific grinder. Cup holders available for 54mm and 58mm dosing cups.
Compatible dosing cup: [AliExpress 54mm Cup](https://nl.aliexpress.com/item/1005006526852408.html)

---

## Interactive 3D Disassembly & Assembly Guide

Explore every disassembly, wiring, and reassembly step of the **Eureka Mignon Specialità** in an interactive Three.js 3D viewer:

- **[▶ Open Interactive 3D Disassembly & Assembly Guide (live in browser)](https://htmlpreview.github.io/?https://github.com/bugosvi/smart-grind-by-weight-WiFi-BLE-home-assistant-/blob/main/docs/assembly-guide-3D.html)**
- Local standalone HTML file: [`docs/assembly-guide-3D.html`](assembly-guide-3D.html)

---

## Assembly video

Watch the complete Eureka Mignon Specialita assembly process: **[YouTube Assembly Guide](https://youtu.be/-kfKjiwJsGM)**

---

## Installation and wiring

**V1 hardware** (original CO5300 display):

[<img src="../media/wiring_diagram_v1.png" alt="Wiring diagram for V1 hardware" width="50%">](../media/wiring_diagram_v1.png)

**V2 hardware** (newer SH8601 display, may be marked Rev1.1):

[<img src="../media/wiring_diagram_v2.png" alt="Wiring diagram for V2 hardware" width="50%">](../media/wiring_diagram_v2.png)

Both diagrams show 5V in red and ground in black whatever colours your grinder harness uses, and draw the HX711 pins in a tidy order rather than their physical order. Match connections by label and plug position, not by colour or position. Editable sources are in `../media/wiring_diagram_v1.svg` and `../media/wiring_diagram_v2.svg`; the original photo-style diagram is still available as [`wiring_diagram.png`](../media/wiring_diagram.png).

### Pin Configuration

**HX711 Load Cell Amplifier Connections:**
```
ESP32-S3 GPIO 2 (V1) / GPIO 1 (V2) → HX711 SCK
ESP32-S3 GPIO 3    →    HX711 DOUT
ESP32-S3 3.3V      →    HX711 VCC
ESP32-S3 GND       →    HX711 GND
```

**Load Cell to HX711 Wiring:**
```
Load Cell (T70)     Green HX711     Red Shielded HX711
Red (EXC+)       →  E+           /  out+
Black (EXC-)     →  E-           /  GND
White (SIG-)     →  A-           /  A-
Green (SIG+)     →  A+           /  A+
Shield (Bare)    →  GND          /  GND  (solder together with Black)
```

**ESP32 to Red Shielded HX711 Labels:** `SCK` is labeled **`CK/TX`**, and `DOUT` is labeled **`DO/RX`** (see [`build_v2_hx711_red_pinout_j1.jpg`](../media/build_v2_hx711_red_pinout_j1.jpg)).

> [!IMPORTANT]
> **Red Shielded HX711 `J1` Jumper (80 SPS → 10 SPS):** The red metal-shielded HX711 module ships with pad **`J1` open = 80 SPS**, which causes the firmware to reject the scale (`ERROR: HX711 sample rate detected at 50PS`). Before installing, **bridge the two `J1` pads with a blob of solder** (tying `RATE` to `GND`) to switch the board to **`10 SPS`**.

- Connect the load cell shield wire to HX711 `GND`. On the STCELLS T70, the yellow sleeve is only on the factory tip — once you shorten the cable to ~10 cm, strip the outer jacket to expose the **bare uninsulated drain wire** and solder it to `GND` alongside the black wire.
- **Tip**: Keep the load cell wire as short as possible (~10 cm) to reduce noise.

### Recommended Wire Lengths

Advised lengths:
- **Load cell → HX711:** ~10 cm
- **Eureka → Waveshare board:** ~15 cm (image shows a slightly shorter lead; 15 cm gives comfortable slack)
- **Grinder harness → HX711:** ~30 cm to route from the housing feed-through to the amplifier without strain

These lengths fit the Eureka Mignon layout shown here; other grinders may require different cable lengths.

[<img src="../media/wiring%20length.jpg" alt="Wire Length Example" width="25%">](../media/wiring%20length.jpg)

**Eureka Mignon Connections:**

⚠️ **CRITICAL WARNING:** Always verify your specific Eureka's wiring independently! Wire colors vary between units and cannot be trusted. Use the numbered pin positions shown in the reference image.

Using the 4-pin Eureka plug pinout (see `../media/4-pin_Eureka_plug_pinout.png`), counting from left to right with the plug oriented with 'ribs' towards you:

[<img src="../media/4-pin_Eureka_plug_pinout.png" alt="4-Pin Eureka Plug Pinout" width="50%">](../media/4-pin_Eureka_plug_pinout.png)

```
ESP32-S3 5V        →    Pin 1 (5V power)
                        Pin 2 (Button signal - not used in this project)
ESP32-S3 GPIO 18 (V1) / GPIO 16 (V2) → Pin 3 (Motor control signal)
ESP32-S3 GND       →    Pin 4 (Ground)
```

**4-Pin Eureka Plug Reference (Left to Right):**
- **Pin 1**: 5V power supply
- **Pin 2**: Button signal (unused in this project)
- **Pin 3**: Motor control signal *(active-high — the motor runs when the revision-specific GPIO drives this pin to ~3.3V)*
- **Pin 4**: Ground

> [!WARNING]
> On V2, do not connect motor control to GPIO 18. It is shared with the touchscreen interrupt (`TP_INT`) and its pull-up circuitry can leak voltage into the grinder control input. The physically verified V2 wiring uses GPIO 16 for motor control and GPIO 1 for HX711 SCK.

⚠️ **VERIFY 5V & MOTOR PIN WITH A MULTIMETER (DO NOT TRUST COLORS!):** Wire colors vary wildly between Eureka Mignon Specialità revisions — **even `+5V` and `GND` can be inverted!**
- On our verified **220 V Specialità (`Rev1.1` V2 build)** (see [`build_v2_eureka_4pin_plug.jpg`](../media/build_v2_eureka_4pin_plug.jpg)):
  - **Pin 1 (`+5V`) = Black** *(inverted from standard electronics!)*
  - **Pin 2 (unused button) = Grey** (`OL` to GND — leave disconnected and insulated)
  - **Pin 3 (motor control) = White** (`~12 MΩ` to GND via the powerboard NPN transistor)
  - **Pin 4 (`GND`) = Red** *(inverted!)*
- On an earlier verified V2 Specialità unit, Pin 3 (motor) was **grey** and Pin 2 (button) was **white**.
- **30-second verification procedure:**
  1. With the grinder plugged in (careful — mains voltage inside!), measure DC voltage across the outer pins (Pin 1 & Pin 4) with a multimeter to confirm **exact `+5.0 V` polarity** (verify which lead is `+5V` and which is `GND` before connecting the capacitor or Waveshare!).
  2. **Unplug the grinder**, then measure resistance from Pin 2 and Pin 3 to `GND`: the **motor control lead** reads a finite high impedance (e.g. `~12 MΩ` through the driver transistor), while the **unused button lead** reads open circuit (`OL`). Connecting the wrong signal wire causes the grinder to spin continuously the moment it is plugged in! Leave Pin 2 disconnected and insulated.

### Installation Steps

1. **Flash the firmware** on the Waveshare board using a **data-capable USB-C cable** and the
   [firmware and first-setup guide](FIRMWARE_SETUP.md)
2. **Add the 1000 µF capacitor** between `+5V` (long leg) and `GND` (short leg / white stripe) for brownout protection — **verify `+5.0 V` with a multimeter** after adding the capacitor before connecting the Waveshare (a faulty or reversed capacitor will drag the rail down to ~2.6 V and prevent boot)
3. **Prepare the HX711 (do NOT lock yourself out of routing!):**
   - On the red shielded HX711, **solder-bridge `J1`** for `10 SPS`
   - Keep the load-cell leads short (~10 cm) and solder the bare shield drain wire to `GND`
   - **Routing order warning:** The HX711 PCB is too wide to pass through the front button hole — either fit a **4-pin quick-disconnect plug** (recommended) or fish the 4 ESP32 wires through the front button cutout *before* soldering them to the HX711
4. **For Eureka Mignon assembly:**
   - Disassemble top plate and front plate
   - Remove the button: unscrew from front plate, open grinder from below, unplug the 4-pin connector from the powerboard (see [`build_v2_eureka_powerboard_plug.jpg`](../media/build_v2_eureka_powerboard_plug.jpg)), store plug+cable to revert mod later
   - Connect the Eureka harness to the Waveshare (`5V`, `GND`, `GPIO 16` on V2 / `GPIO 18` on V1) using a **male JST-PH 4-pin plug** or **3× WAGO 221-413 lever connectors**
   - **WARNING:** Wire colors vary significantly between Eureka units (even Black=`+5V` / Red=`GND`) — always verify pin functions with a multimeter before connecting!
   - Mount the Waveshare screen onto the 3D-printed adapter using **4× M2 × 5–6 mm screws**, then mount where the original screen sat (reusing the original mounting screws). *Tip: if you accidentally mount the AMOLED upside-down, you do **not** need to disassemble — simply enable **Rotate display 180°** (`rotate_180`) in Smart Grind Studio → Settings → Display, layout & screensaver.*
   - Fish the 4 HX711 wires through the housing, exiting via the button hole
   - Mount load cell and HX711 to 3D printed back plate
   - Clip 3D printed back plate onto Eureka Mignon
   - Connect plug (or solder) to HX711
   - Add 3D printed cover plate and screw down
   - Add 3D printed dosing cup holder on load cell and screw down
   - Hide screws with 3D printed screw covers
5. **Calibrate the load cell** using the
   [firmware and first-setup guide](FIRMWARE_SETUP.md#initial-calibration).

---

**Next:** [Install firmware and calibrate →](FIRMWARE_SETUP.md)
