# Cosplay Arc Reactor (MK II)

An Iron Man arc reactor for cosplay, built on an ESP8266 (NodeMCU) with WS2812B LEDs and controlled from your phone through a web page.

![Render of the assembled arc reactor](images/render.jpg)

<p align="center"><em>Rendered in Blender from the printable parts in this repo, with the coils, tube and LEDs modeled after the real build.</em></p>

## The real thing

| Finished | Powered on |
|:---:|:---:|
| <img src="images/finished.jpg" width="400" alt="Finished reactor with copper coils"> | <img src="images/powered-on.jpg" width="400" alt="Reactor glowing blue"> |
| **Test fit, before winding the coils** | **LED ring in its tray** |
| <img src="images/test-fit.jpg" width="400" alt="White printed ring with the center piece inside"> | <img src="images/led-ring.jpg" width="400" alt="Close-up of the WS2812B LEDs"> |
| **Center LEDs wired with copper arcs** | **Running from the NodeMCU** |
| <img src="images/center-leds.jpg" width="400" alt="Three LEDs on the center base joined by bent copper wires"> | <img src="images/with-nodemcu.jpg" width="400" alt="Reactor connected to the NodeMCU board"> |

## Hardware

- NodeMCU ESP8266 with a CP2102 USB-to-serial chip (you need the Silicon Labs CP210x driver)
- A 24-LED WS2812B ring, plus 3 center LEDs chained after it (indexes 0–23 are the ring, 24–26 are the center)
- LED data on pin **D6**, GRB color order
- Clear plastic tube, bent into a ring above the LEDs (the holes in the holder are about 9 mm)
- Copper wire for the ten coils and the arcs in the center
- 3D-printed parts, see below

## 3D-printed parts

<p align="center"><img src="images/exploded.jpg" width="460" alt="Exploded view of the reactor"></p>

From top to bottom:

| Part | Qty | What it does |
|---|:---:|---|
| [`center_top.stl`](3D%20files/center_top.stl) | 1 | silver front grille |
| [`spacer.stl`](3D%20files/spacer.stl) | 3 | posts that hold the grille above the base |
| [`center_bottom.stl`](3D%20files/center_bottom.stl) | 1 | base for the 3 center LEDs |
| [`tube_holder.stl`](3D%20files/tube_holder.stl) | 1 | main ring with ten coil spools, holds the tube |
| [`led_ring_tray_v2.stl`](3D%20files/led_ring_tray_v2.stl) | 1 | tray for the 24-LED ring |

[`led_ring_tray_v1.stl`](3D%20files/led_ring_tray_v1.stl) is the older tray with a floor 0.7 mm thicker. Print only one of the two.

The main ring is about 102 mm across. To wear the reactor on straps, print [`tube_holder_with_loops.stl`](3D%20files/tube_holder_with_loops.stl) instead: it adds two flat loops on the sides and two small round ones at the bottom, which makes it 112 mm wide.

## Features

- **Boot sequence on power-up:** sparks in the center, then plasma spins around the ring and speeds up, then a flash as the reactor comes online. You can set the spin-up length from 2 to 30 s.
- **Modes:**
  - Reactor (idle glow)
  - Spin
  - Pulse (heartbeat)
  - Rainbow
  - Rave (128 BPM strobe)
  - Overload
- **Actions:** replay the boot sequence, or fire the Unibeam (charge-up, then a blast)
- **Settings:** ring and center color (with presets), animation speed, brightness
- Settings are saved to flash, so they survive a power cycle.

## Control

The ESP creates its own Wi-Fi network, so you don't need a router:

| | |
|---|---|
| Wi-Fi | `MK2` |
| Password | `jarvis2008` (to change it, edit `AP_PASS` in `src/main.cpp`) |
| Web page | http://mk2.local or http://192.168.4.1 |

On most phones the page opens on its own after you connect (captive portal). Some phones don't support `mk2.local`. If it doesn't open, use `192.168.4.1`.

You can also send commands over serial (115200 baud):

- `b <0-255>` sets the brightness.
- `g` replays the boot sequence.

For example, `python send.py g`. The serial port is set in `send.py` (COM9).

## Build and flash

The project uses [PlatformIO](https://platformio.org/):

```
pip install platformio
pio run -t upload
```

At high brightness, the 27 LEDs can draw up to about 1.6 A. A PC USB port can't reliably supply that much, and it drains batteries fast. Keep the brightness at about 150 or lower.

## Project layout

- `src/main.cpp`: the firmware (animations, Wi-Fi access point, web server, mDNS, saved settings)
- `src/web.h`: the web control page
- `send.py`: sends serial commands from a PC
- `platformio.ini`: the build configuration
- `3D files/`: printable parts
- `render/render.py`: the Blender scene behind the images above. Run `blender --background --python render/render.py -- hero out.png` (or `exploded`).

## License

- **Code** (`src/`, `send.py`, `render/`): [MIT](LICENSE)
- **3D models and images** (`3D files/`, `images/`): [CC BY 4.0](LICENSE-CC-BY-4.0.txt). You can use, change and share them, including commercially, as long as you credit [bikytyn](https://github.com/bikytyn).

This is an unofficial fan project, not affiliated with or endorsed by Marvel.
