# USB Screen

Free, open-source software for the small USB "system monitor" screens (Turing Smart Screen and similar).
It replaces the bundled vendor app with a visual layout editor, **animated GIFs**, now playing, weather and more.

> **Hardware status:** tested on real hardware **only on the Turing Smart Screen 3.5" (revision A,
> USB VID 1A86 PID 5722)**. Support for other models is being added and will be marked *experimental*
> until someone confirms it on a real device. If you own another model, feedback is very welcome.

## Features

- **Visual editor** (opens as an app window): drag, resize, snap to grid and widgets, alignment, undo/redo,
  color picker with palettes, layout manager with thumbnails, export/import layouts (`.usbscreen` files).
- **Animated GIFs** with transparency, smart partial updates so they stay smooth on the slow USB link.
- **Widgets:** clock, date, text/values, bars, arcs, rings, graphs, per-core CPU, boxes/cards, images, GIFs,
  weather (now, forecast, icons, single values), now playing (title, artist, cover, progress).
- **Data:** CPU/GPU usage and temperatures, VRAM, RAM, disk, network, uptime, game FPS (via RTSS),
  media playing on Windows (Spotify, browsers, players), weather (Open-Meteo, no API key).
- **Conditional visibility** ("show when"), e.g. an FPS card only while a game runs, or now playing only
  when something is playing; game mode that switches layout automatically.
- **Alerts:** temperature thresholds recolor values and show a banner; rain-coming alert.
- **Tray icon:** switch layouts, toggle features, turn the screen off, open the editor.
- Starts with Windows, reconnects if the cable is unplugged, turns the screen off when Windows shuts down.
- Interface in English, Portuguese, Spanish and Chinese. Text on the screen supports Japanese, Chinese,
  Korean, Thai and color emoji.

## Install (release build)

1. Download the latest release zip and extract it to a folder of your choice.
2. Close the vendor software (only one program can use the screen's serial port).
3. Run `USBScreen.exe`: the setup panel creates the shortcuts and starts the screen.

Optional: [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) for
temperatures, [RivaTuner Statistics Server](https://www.guru3d.com/download/rtss-rivatuner-statistics-server-download/) for game FPS.

## Run from source

```
pip install -r requirements.txt
python usbmon.py dashboard     # drive the screen with the active layout
python editor.py               # layout editor at http://127.0.0.1:8765/
python build_exe.py            # build USBScreen.exe (PyInstaller)
```

## Project layout

| Path | What |
|---|---|
| `turing35.py` | screen driver (serial protocol) |
| `renderer.py` | draws layouts and sends only the changed regions |
| `layout.py`, `layouts/` | layout format and the bundled themes |
| `editor.py`, `editor.html`, `i18n.js` | web editor (server + page) and translations |
| `datasources.py`, `sensors.py`, `gpupdh.py`, `rtss.py`, `media.py`, `weather.py` | data sources |
| `setup_gui.py`, `appctl.py`, `tray.py`, `usbmon.py` | setup panel, app launcher, tray icon, CLI |
| `samples/gifs/`, `tools_make_sample_gifs.py` | sample GIFs and their generator |
| `weather_icons/`, `tools_make_weather_icons.py` | weather icon packs (pre-rendered) and their generator |

## Support the project

USB Screen is free. If it is useful to you, you can support its development on
[Ko-fi](https://ko-fi.com/erikcomelli) (card or PayPal). In Brazil you can also use Pix: open
**☕ Support** in the editor for the QR code.

## License

Copyright (C) 2026 Erik Comelli

This program is free software: you can redistribute it and/or modify it under the terms of the
GNU General Public License as published by the Free Software Foundation, either version 3 of the License,
or (at your option) any later version. See `LICENSE`.

Third-party assets and libraries are listed in `THIRD_PARTY_NOTICES.md`.
"Turing" and other product names are trademarks of their respective owners; this project is not
affiliated with or endorsed by any screen manufacturer.
