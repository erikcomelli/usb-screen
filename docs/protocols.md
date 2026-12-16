# Screen protocols (clean-room specification)

Written from public facts (manufacturer documents, permissively licensed projects, issue discussions and
blog posts). No third-party source code was copied. Facts that were only available in GPL-3 projects are
tagged **[GPL fact]**: only values (bytes, sizes, timings, IDs) were taken from them, never code.
Confidence: CONFIRMED (2+ sources), SINGLE (1 source), UNCERTAIN (conflicting or inferred).

## Summary

| Family | Sizes (native buffer) | USB VID:PID | Identify by | Transport | Confidence |
|---|---|---|---|---|---|
| Turing rev A | 3.5" 320x480; "UsbPCMonitor" 3.5"/5" 480x800/7" 600x1024 | 1A86:5722 | iManufacturer `Turing` + iSerial `USB35INCHIPSV2` (rev A 3.5"); iManufacturer `2017-2-25` + iSerial `USB35INCHIPSV2` = UsbPCMonitor (size from HELLO: six bytes 01/02/03) | CDC serial, 6-byte commands | tested on hardware |
| Turing rev C | 2.1"/2.8" round 480x480, 5" 800x480 (landscape buffer), 8.8" 480x1920 (portrait buffer) | awake: 1D6B:0106 (5"), 1D6B:0121 (2.1"), 0525:A4A7 (8.8"); asleep (wake MCU): 1A86:5722 iSerial `USB7INCH`, 1A86:CA21 `CT21INCH`, 1A86:CA88 `CT88INCH` | awake iSerial `20080411`; HELLO reply starts `chs_` | CDC serial, 250-byte blocks with `EF 69` | CONFIRMED (2.1/5/8.8) |
| Turing USB (TUR_USB) | 2.8" round, 4.6", 5.2", 8", 8.8" V1.x, 9.2", 12.3"... | VID 1CBE, PID = model | VID 1CBE (vendor bulk, not a COM port) | 512-byte DES-CBC packets + PNG/JPEG full frames | CONFIRMED core |
| XuanFang rev B / flagship | 3.5" 320x480 | 1A86:5722 | iSerial `2017-2-25`, iProduct `XFZX` | CDC serial, 10-byte commands | CONFIRMED |
| Kipye/Qiye rev D | 3.5" 320x480 | 454D:4E41 | iProduct `MEAN PANEL` | CDC serial, ASCII-letter commands, 64-byte pixel packets | SINGLE [GPL fact] |
| WeAct Display FS V1 | 3.5" 320x480, 0.96" 80x160 | 1A86:FE0C | iSerial prefix `AB` (3.5") / `AD` (0.96") | CDC serial, commands end in `0A` (official sheet) | CONFIRMED (3.5") |

1A86:5722 is shared by several products: tell them apart by the USB strings (on Windows, pyserial exposes
iSerial as `serial_number`) before sending anything. `USB7INCH` is a sleeping rev C 5" (its wake MCU):
never drive it as rev A.

## Rev C ("chs_" protocol)

- Two USB devices: a small MCU (enumerates while asleep; opening and closing its port wakes the screen)
  and a Linux SoC (CDC gadget) that takes all display traffic. Wake: open/close the MCU port at 115200,
  once per second, up to 15 times, until the SoC port appears; wait ~1 s; HELLO. [GPL fact]
- Serial: 115200 8N1 nominal (USB high speed); DTR+RTS on; read timeout ~1 s.
- Everything is written in **250-byte blocks**. Command block: `op, EF, 69, BE32 length, 00 00 00, args...`,
  zero padded to 250. Length = 1 for argument-less commands, arg count for inline args, or byte length of a
  following data phase. Exception: START_DISPLAY_BITMAP = 250 x `2C`.
- Data phase: 249 data bytes + one `00` filler per 250-byte block, last block zero padded.
- Replies: ASCII, read up to 1024 bytes (HELLO: 23 bytes).

| Op | Command | Block (before padding) | Notes |
|---|---|---|---|
| 01 | HELLO | `01 EF 69 00 00 00 01 00 00 00 C5 D3` | reply `chs_<model>.dev1_rom<x.yy>`; 2.1" units also say `5inch`: take the model from VID:PID |
| 2C | START_DISPLAY_BITMAP | 250 x `2C` | before each full frame |
| 79 | STOP_VIDEO | `79 EF 69 00 00 00 01` | send after HELLO |
| 96 | STOP_MEDIA | `96 EF 69 00 00 00 01` | reply contains `media_stop` |
| 7B | BRIGHTNESS | `7B EF 69 00 00 00 01 00 00 00 LL` | 0..255 |
| 7D | OPTIONS (persistent) | `7D EF 69 00 00 00 05 00 00 00 BB MM 00 FF SS` | avoid routine use |
| 83 | TURN OFF | `83 EF 69 00 00 00 01` | port disappears; prefer brightness 0 |
| 84 | RESTART | `84 EF 69 00 00 00 01` | re-enumerates |
| 86 | PRE_UPDATE_BITMAP | `86 EF 69 00 00 00 01` | before first full frame |
| C8 | DISPLAY_BITMAP | `C8 EF 69 <BE32 W*H*4> 00 00 00` + data phase | full frame BGRA |
| CC | UPDATE_BITMAP | `CC EF 69 <BE32 n> 00 00 00 <BE32 seq>` + data phase | partial |
| CF | QUERY_STATUS | `CF EF 69 00 00 00 01` | reply `needReSend:<0/1>|renderCnt:<n>` |

- Full frame: `86` (once), 250 x `2C`, `C8` header, BGRA data (A=FF, native buffer orientation),
  read reply (`full_png_sucess`), `CF` + read. Resets the partial sequence counter to 0.
- Partial: data = records `[BE24 index (row*native_w+col), BE16 count, pixels]`, then `EF 69`;
  n = record bytes + 2; seq increments per partial. Pixels: 4-byte BGRA on 8.8" or ROM >= 1.89,
  3-byte otherwise (2.1", 5" ROM <= 1.88); 5" ROM 1.89+ UNCERTAIN. 3-byte = `[B|3, G|3, R]` (low 2 bits
  of B and G set = opaque). After each partial: `CF`, read; `needReSend:1` = send a full frame next.
  Keep partials small (tiles <= 80x80, < 64 KB).
- No device rotation: the host rotates into the native buffer (5" landscape 800x480, 8.8" portrait
  480x1920, 2.1" 480x480).
- Re-enumeration (after off/restart/sleep timer, sometimes on its own): always re-find the port by
  identity. Never abort a data phase midway (the port may NAK until replug).
- Throughput: 5" full frame ~0.6 s; partials ~10 KB per refresh.

## XuanFang rev B / flagship

- 115200 8N1, DTR+RTS. 320x480 portrait. Every command = 10 bytes: `cmd, 8 payload bytes, cmd`.
- HELLO `CA 'HELLO' 00 00 00 CA`, read 10 bytes: `CA 48 45 4C 4C 4F 0A <sub> <?> CA`.
  sub: 01 rev B on/off brightness, 02 flagship on/off, 11 rev B 0..255, 12 flagship 0..255.
- `CB`: orientation (byte1 00 portrait / 01 landscape; reverse = rotate 180 on host).
- `CC`: bitmap, bytes 1-8 = x0, y0, x1, y1 as BE16, x1/y1 inclusive; then w*h*2 bytes RGB565 **big-endian**.
- `CD`: flagship RGB LEDs (R, G, B). `CE`: brightness (0..255 ranged; on/off-only polarity UNCERTAIN).
- No clear command: send a full bitmap. No acknowledgements.

## Kipye / Qiye rev D (SINGLE, [GPL fact])

- 454D:4E41, 115200, 320x480 portrait. Opcodes are ASCII letters, values BE.
- `43 48 00 00` portrait, `43 47 00 00` 180; `43 43 BE16` backlight 0..500 (send twice);
  `43 42 BE16 rgb565` fill (clear); `43 41 x0 x1 y0 y1` (BE16, inclusive, note order) window;
  `44 00 00 00` start pixels; packets `50 + 63 bytes` RGB565 BE; `41 00 00 00` end.
  Device acks in an unknown format: discard input after each command.

## WeAct Display FS V1 (official sheet)

- 1A86:FE0C; iSerial `AB...` = 3.5", `AD...` = 0.96". Packets end in `0A`, values little-endian.
- `02 x 0A` orientation (0 portrait, 1 reverse portrait, 2 landscape, 3 reverse landscape);
  `03 x y_l y_h 0A` brightness 0..255 with fade ms; `04 xs ys xe ye c 0A` fill rect (clear);
  `05 xs ys xe ye 0A` bitmap (inclusive, LE16), data must follow within 500 ms, RGB565 LE (3.5");
  `07 0A` free (built-in screen); `06 y 0A` humidity report; `C2 0A` firmware version (hello).
- The device rotates; coordinates are in the current orientation.

## Turing USB (VID 1CBE)

- Vendor bulk device (needs WinUSB/libusb), interface 0, OUT 0x01 / IN 0x81. PID gives model/size.
- Command: 500-byte plaintext (`cmd, 00, 1A, 6D, LE32 ms-since-midnight, args...`), zero pad to 504,
  DES-CBC with key = IV = `slv3tuzx`, then `00 x6, A1, 1A` = 512 bytes; payload follows unencrypted.
  Reply 512 bytes, success 0xC8 at byte 1 or 8.
- 10 sync, 14 brightness (0..102), 101 JPEG / 102 PNG full frame (BE32 length at 8), max 1 MiB.
- Not implemented yet (needs a USB driver install on Windows).

## Sources

- WeAct Studio, "Display Communication protocol v1.1" (sourceforge.net/projects/weact-studio-system-monitor, Doc).
- usausa/turing-smart-screen (MIT); CheshirCa/WeAct35 (MIT); colmarius/display-fs (MIT).
- turing-smart-screen-python issues #90 and #1030; tteoh.com "Repurposing a USB display".
- [GPL fact] mathoudebine/turing-smart-screen-python and slipalison/bezel reverse-engineering notes
  (GPL-3, facts only).
