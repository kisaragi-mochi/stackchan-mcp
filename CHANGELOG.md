# Changelog

All notable changes to this repository are documented here.

The format is based on
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and this
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Two release series ship from this repository:

- **Gateway** — version tags `vX.Y.Z` track the Python MCP gateway
  published to PyPI as `stackchan-mcp`. Changes appear under a
  `Gateway` subsection of the release entry.
- **Firmware** — version tags `firmware-vX.Y.Z` track the ESP32
  firmware distributed via GitHub Releases (built through
  `firmware/scripts/release.py`). Changes appear under a `Firmware`
  subsection of the release entry. The upstream xiaozhi-esp32 firmware
  version is currently `v2.2.6`; firmware-v* tags advance independently
  of the upstream version.

When a tagged release also makes documentation changes that are not
specific to one side, those go under a `Docs` subsection of the release
entry.

See `CONTRIBUTING.md` for the release promotion process. The firmware
release workflow refuses to publish if the new tag does not have a
matching dated `## [firmware-vX.Y.Z] - YYYY-MM-DD` section in this
file, so promotion of `[Unreleased]` entries is enforced rather than
documented-only.

## [Unreleased]

### Gateway

- The HTTP TTS engines (VOICEVOX, Irodori, ElevenLabs, Fish Audio) now treat
  their timeout as a deadline for the whole synthesis call. Before, httpx
  applied it to each read, so a server that kept sending small chunks could
  hold `say` open indefinitely. On expiry the call fails with a
  `TimeoutError` that names the engine. (#368)

## [0.21.0] - 2026-12-14

### Gateway

- Photos (`take_photo`) and avatar sets (`load_avatar_set`,
  `STACKCHAN_AVATAR_SET_PATH`) no longer need `VISION_HOST` on a LAN. With
  `VISION_URL` and `VISION_HOST` both unset, the gateway gives each device the
  address it already reached over its WebSocket, as `upgrade_firmware` does;
  before, it fell back to `127.0.0.1`, which the device cannot reach. Either
  variable still overrides this.
- Reload a configured avatar set on every ESP32 connect via
  `STACKCHAN_AVATAR_SET_PATH` (optional `STACKCHAN_AVATAR_SET_MODE` /
  `STACKCHAN_AVATAR_SET_TIMEOUT`). Custom faces live in PSRAM, so this
  is what brings them back after a robot reboot without a manual
  `load_avatar_set`. Mode is inferred only from an exact layered or
  matrix file size; unknown sizes fail closed unless mode is set.
  The transfer runs in the background: the built-in idle face and the
  ready log are not held for the fetch timeout. After a successful load
  the firmware repaints the current face from the new set, including a face
  requested during the transfer. The task is cancelled
  if that device disconnects, is replaced, or the gateway shuts down.
  **Behavior change:** when an avatar set is configured, the same hook
  re-enables autonomous blink on that device (firmware starts with blink
  off). Blink is not forced on when `STACKCHAN_AVATAR_SET_PATH` is unset.
- Add `upgrade_firmware(firmware_path)` to flash a local `xiaozhi.bin` over
  Wi-Fi without USB. Before contacting the device the gateway checks the
  image (ESP32-S3 app image, project `xiaozhi`, board name, appended
  SHA-256, fits the OTA slot); it then serves the file once from a random
  `/firmware/{id}` URL on the capture port that expires after 120 s, calls
  the device's `self.upgrade_firmware`, waits for the reboot and reconnect,
  and confirms the running ELF SHA-256. Works with existing firmware
  (firmware-v1.18.0 tested); no firmware change.
- Security: bump the locked `cryptography` to 50.0.2 and `setuptools` to
  83.0.0 (PYSEC-2026-3447). `pip-audit` on the all-extras lock export reports
  no known vulnerabilities. Re-locking also moves `onnxruntime` for
  Python 3.10 only from 1.24.3 to 1.23.2 (the STT extra); Python 3.11+ keeps
  1.26.0. Supersedes #396.
- Pin the gateway's ruff lint rules to the previous default (`E4`, `E7`,
  `E9`, `F`) in `gateway/pyproject.toml`, so bumping `ruff` to 0.17 does
  not expand CI lint to its new rule groups.
- **Breaking:** the gateway now requires Python 3.11 or later. Python 3.10
  reached end of life on 2026-10-01 and no longer gets security fixes. On
  3.10, `pip` / `pipx` keep installing the last release that supports it
  (0.20.0); to move up, reinstall with a newer interpreter, e.g.
  `pipx reinstall --python python3.12 stackchan-mcp`. The `tomli` dependency
  is gone. Locked versions for Python 3.11+ are unchanged.

### Tools

- `firmware/scripts/Image_Converter`: Pillow 11.3.0 -> 13.0.0 (security
  advisories). The converter already uses `Image.Resampling.LANCZOS`.

### Compatibility and known limitations

- Recommended pairing: gateway **0.21.0** with firmware **1.18.0**. There is no
  new firmware in this release.
- A matrix avatar set is 3.4 MB. On a slow Wi-Fi path the transfer can exceed
  the timeout, and until it ends, face changes are held back and other device
  calls may time out. The built-in face stays in that case.

## [0.20.0] - 2026-10-23

### Gateway

- Expose `set_external_power_auto_off(enabled)` and
  `get_external_power_auto_off` in `tools/list`, relayed to the device's
  `self.power.*` tools. Requires firmware-v1.18.0 or later. (#424)
- Tests only: merge the duplicated `move_head` pitch-rejection tests into one
  parametrized test (same boundaries and type cases; no runtime change). (#421)

### Compatibility and known limitations

- Recommended pairing: gateway **0.20.0** with firmware **1.18.0**.
  `set_external_power_auto_off` / `get_external_power_auto_off` need
  firmware-v1.18.0 or later; everything else in this release works as in
  gateway 0.19.0.

## [firmware-v1.18.0] - 2026-10-23

### Firmware

- **Behaviour change:** on external power (USB, battery not discharging) the
  device no longer dims after 60 s idle or powers itself off after 300 s idle.
  On battery it still does. Previously the idle timer was meant to stop on
  external power but only reacted to a battery/external *transition*, so a
  device that booted on USB kept dimming and powering off. The current power
  source is now applied from the first battery poll after boot and on every
  change. The idle timer still never counts while the gateway is connected.
- New persistent opt-in `external_power_auto_off` (NVS namespace `stackchan`,
  key `ext_auto_off`, **off when unset**) restores the idle dim/power-off on
  external power too. Applied immediately. New device tools
  `self.power.set_external_power_auto_off` and
  `self.power.get_external_power_auto_off`. (#424)
- Head touch: a TAP or STROKE now needs level H (3) on some channel, whether
  the screen is on or off. Before, a lit screen also accepted taps that only
  reached level M, or level L held for 300 ms, and a STROKE needed no
  particular level. An untouched head produced 17 phantom TAPs in 3.5 minutes
  on the untagged 2026-10-22 build of firmware-v1.18.0 (L/M bursts on one or
  all channels, often every ~4 s) and one phantom STROKE from a two-channel M
  burst; none of them reached H. In the recorded hands-on sessions 40 of 43
  finger taps and 47 of 49 strokes reached H, so normal and light touches
  still register; a very light touch that never gets past M no longer does. A
  press that lights all three zones on its first sample is a TAP only if two
  of them are at H then: the rarer burst `0x3A` (M, M, H on all zones at once,
  150 ms) also reached H, while the real taps that started on all zones had
  two at H. This replaces the level-M / 300 ms TAP rule and the
  screen-off-only level-H rule described in the head-touch rework below.
  (#423)
- Added a persistent, opt-in runtime toggle for the AXP2101 charge protection
  introduced in firmware-v1.17.0. `charge_protection` is stored in NVS
  (namespace `stackchan`, key `chg_protect`) and is **off when unset**, so
  existing devices behave exactly as before. When on, charging is disabled at
  the upper threshold (70% by default) and resumes at the lower threshold
  (30% by default); both thresholds are runtime-configurable and persisted
  (`chg_on_below` / `chg_off_above`). Turning protection off enables the
  charger immediately so the PMIC can finish a full charge; turning it back
  on re-evaluates the current battery level at once. New device tools
  `self.power.set_charge_protection`, `self.power.get_charge_protection`,
  `self.power.set_charge_thresholds`.
- Reworked head-touch (Si12T) detection to stop phantom STROKE events on an
  untouched head (#103) and to catch short taps (#2):
  - The chip is now soft-reset and configured per the datasheet on every
    boot (SRST, CH1-3 enabled, baseline reset released, registers read back
    and logged). Previously the ESP32 reset left whatever baseline the chip
    already held, and CH2/CH3 were often "pressed" from power-up.
  - TAP / STROKE are decided by finger movement, not hold time. STROKE means
    the finger slid from the zone it started on to another zone, or the
    level-weighted centre of the touched zones moved by one zone or more (a
    wide, fast finger never fully leaves its start zone); TAP is a
    100..500 ms press with no movement that reached level M or lasted
    300 ms or more (a one-tick spike or a lone short level-L blip is dropped).
    While the screen is off, a press that started asleep must reach level H to
    count as a TAP and wake the screen: on a still, untouched head the sensor
    shows short bursts of L/M readings across several channels (measured up to
    ~18 per minute with the screen off) and none of them reaches H. A hand resting on the head, or a
    channel stuck "pressed", no longer produces events. A channel that stays
    non-zero for 15 s has its baseline reset on the chip and is ignored until
    it reads 0 again. The first 10 s after boot (the chip's fast-calibration
    window) never produce events. A level-L blip shorter than 300 ms is not a
    TAP. When charging or the backlight switches, power-rail changes make a
    single channel flicker for up to ~1 s, so for 1 s a press that starts
    inside the window can only end as a STROKE (a finger sliding across
    zones; a stationary press is dropped), a press already on is tracked as
    usual, and the chip baseline is reset once the window is over (after a
    finger that is really on the pad lets go).
  - Polling is now every 50 ms (was 100 ms) and the screen-off timer is only
    woken by a confirmed TAP/STROKE, so a stuck channel can no longer keep the
    display on. Face reactions are shorter (TAP 1.2 s, STROKE 1.5 s).
  - `get_touch_state` also reports `enabled`, `masked`, `recalibrations`, and
    `boot_grace`. The event sent to the gateway keeps its shape
    (`touch` / `tap|stroke` / `duration_ms`); a STROKE `duration_ms` is now
    the length of the press in which the finger moved.
  - **Behavior change:** head-touch stays **on when `touch/enabled` was never
    saved**, as before (`set_touch_sensor_enabled(false)` still turns it off and
    a saved value is kept as is), but with the default settings the robot now
    reacts differently: the chip is always re-initialised at boot, resting
    hands and stuck channels no longer count, very short or weak touches are
    dropped, and while the screen is off only a firm touch (level H) wakes it.

### Compatibility and known limitations

- Recommended pairing: firmware **1.18.0** with gateway **0.20.0**.
  Firmware 1.18.0 also works with gateways 0.18.0 and 0.19.0, but the
  charge-protection controls need gateway 0.19.0 or later and the
  `external_power_auto_off` controls need gateway 0.20.0.
- On external power the device now stays on when idle; set
  `external_power_auto_off` to restore the previous dim/power-off.
- Charge protection stays **off** until enabled; existing devices behave
  as before. Head-touch keeps its `touch/enabled` setting, but see the
  behavior change above for how the default settings now react.
- Existing devices should use the app-only `xiaozhi.bin` update at `0x20000`
  to preserve NVS/Wi-Fi configuration.

## [0.19.0] - 2026-10-22

### Gateway

- Bump the locked `certifi` to 2026.10.19, which drops the
  `emSign ECC Root CA - G3` root after the eMudhra intermediate CA key
  compromise (October 2026).
- `listen()` honours `STACKCHAN_LISTEN_LANGUAGE` when the tool call
  omits `language` (still `ja` when unset). The MCP `listen` schema no
  longer advertises a `language` default, so clients that materialize
  schema defaults do not override the env.
- New `fish-audio` TTS engine backed by the hosted
  [Fish Audio](https://fish.audio) API, selectable per call with
  `say(voice="fish-audio")` or globally via
  `STACKCHAN_TTS_ENGINE=fish-audio`. It requests 16-bit mono PCM at the
  device's own 16 kHz, so unlike Irodori it needs no decoder and unlike
  Edge TTS no `ffmpeg` — the `tts-fish-audio` extra is a no-op alias over
  `[tts]`. Configured through `STACKCHAN_FISH_AUDIO_KEY` (required) plus
  optional `_MODEL`, `_BACKEND`, and `_URL` overrides.
- The gateway now holds multiple concurrent ESP32 connections keyed by
  the `Device-Id` header instead of a single connection slot. An optional
  `device_id` argument on `say`, `listen`, `load_avatar_set`, and every
  hardware-relay tool selects which unit a call targets, and is declared in
  each of those tools' published schemas (the follow/beat streaming helpers
  and `get_status` always act on the default device). Two new tools, `list_devices` and
  `set_default_device`, list the connected units and change the default
  target. Callers that omit `device_id` are unaffected: the default target
  is the first device that connects, as before. Audio recording (`listen`
  and device-driven capture) is still one gateway-wide slot: while one unit
  is recording, a `listen` on another unit waits for the slot instead of
  running in parallel.
- Expose `set_charge_protection(enabled)`, `get_charge_protection`, and
  `set_charge_thresholds(on_below, off_above)` in `tools/list` and relay them
  to the device's `self.power.*` tools. Requires a firmware that includes the
  persistent charge protection (firmware-v1.18.0).

### Compatibility and known limitations

- Recommended pairing: gateway **0.19.0** with firmware **1.18.0**.
  The charge-protection tools need firmware 1.18.0 or later; everything else
  in this release works with firmware 1.17.0.
- Audio recording (`listen`) is still one gateway-wide slot across devices
  (see the multi-device entry above).

## [0.18.0] - 2026-10-03

### Gateway

- Isolate mDNS gateway SRV targets and exclude known VM bridges/VPN tunnels while retaining all LAN IPv4 addresses for wildcard HOST (all-address fallback if none remain). (#375)
- Expose `set_off_timeout(seconds: 0..86400)` and `get_off_timeout` in
  `tools/list` so MCP clients can discover the existing screen-off controls.
  The default is 300 seconds; `0` disables screen-off. Requires firmware
  1.17.0 or later. (#378)
- Added an ElevenLabs TTS engine (`STACKCHAN_TTS_ENGINE=elevenlabs`)
  alongside Irodori: official REST API with `eleven_v3` as the default
  model, per-speaker voice ids via `STACKCHAN_ELEVEN_VOICE_<SPEAKER>`
  environment variables, and MP3 decoding through the decoder path shared
  with Irodori. The API key is read from the environment only and is never
  persisted or logged. (#372)
- `take_photo` now returns the captured JPEG as an inline `image/jpeg`
  MCP content block alongside the unchanged text receipt, so LLM clients
  see the frame directly instead of only a file path. Inlining is limited
  to JPEGs inside the capture directory and at most 200 KB; any failure
  degrades to the original text-only receipt. (#373)
- `get_status` now reports the WebSocket `session_id` alongside the
  connection flags. The id changes on every (re)connection, so a polling
  host can detect a device reboot even when the reconnect lands between
  polls and `connected` never reads false. (#357)
- Dispatch `set_off_timeout` / `get_off_timeout` MCP calls through to the
  device's `self.screen.set_off_timeout` / `self.screen.get_off_timeout`
  tools, so the new firmware screen-off timeout is reachable over the
  gateway. (#361)

### Compatibility and known limitations

- Recommended pairing: gateway **0.18.0** with firmware **1.17.0**.
  Existing tools remain compatible with firmware 1.16.0; the photo image
  block, ElevenLabs, and `session_id` do not require a firmware update.
  Screen-off configuration through the gateway requires both new versions.
- `take_photo` now returns an image block in addition to its text receipt;
  custom clients that assume text-only results must handle MCP ImageContent.
  The existing text-only fallback remains available when inlining fails.
- HTTP TTS timeouts are not a deadline for the entire synthesis (#368);
  relay-based recording can return empty audio (#350). These remain open
  limitations, not fixes delivered by this release.

## [firmware-v1.17.0] - 2026-10-03

### Firmware

- Include mDNS gateway discovery in distributed StackChan firmware, which clean release builds previously compiled out. Distributed builds since firmware-v1.9.0 were affected. (#381)
- Added an active firmware-side WebSocket keepalive that detects silent
  network breaks and triggers the existing reconnect path. A periodic
  Ping (every 15 s) probes the connection; the Pong response refreshes
  a liveness timestamp via `WebSocket::OnPong` (esp-ml307 #49). If no
  frame arrives within 60 s, the connection is considered dead and a
  graceful reconnect is forced without a device reboot. (#239, #240)
- Added a persistent StackChan screen-off timeout (300 seconds by default,
  `0` to disable) with touch, voice-session (including gateway `say`), avatar,
  emotion, and MCP wake paths. Activity resets both screen-off and system
  power-save deadlines. Includes `self.screen.set_off_timeout` /
  `self.screen.get_off_timeout` controls. (#361)
- Added opt-in, compile-time configurable AXP2101 charge hysteresis for StackChan. The feature is disabled by default; when enabled, startup first allows charging, protection disables it at 70% or above, and charging resumes at 30% or below. An unreadable fuel gauge fails safe to charging enabled. `self.power.set_charge_enabled` and `self.power.get_charge_state` provide manual control and state inspection. (#360)

### Compatibility and known limitations

- Recommended pairing: firmware **1.17.0** with gateway **0.18.0**.
  Keepalive and default screen-off also work with gateway 0.17.0;
  discovering the timeout controls requires gateway 0.18.0.
- The screen now sleeps and turns its backlight off after **300 seconds**
  of inactivity by default. Touch, voice, avatar, and MCP activity wake it;
  `set_off_timeout(seconds=0)` disables it. The timeout is saved in NVS
  (`display.off_timeout`); older firmware ignores the new key. Screen-off
  does not disconnect the gateway or put the whole device to sleep.
- Automatic charge protection is **OFF by default**, enabled only with the
  compile-time opt-in `STACKCHAN_CHARGE_AUTO=1`. Charging starts enabled;
  opt-in protection stops it at >=70% and resumes it at <=30%. Manual
  charge controls are device-side only, absent from the standard gateway's
  tool list and relay map. The runtime protection toggle in #362 is not included.
- Transient PMIC I2C errors can still trigger a reboot (#367). Existing
  servo-hang (#100) and initial-connection (#104) reports are not resolved
  by this release; verify affected paths on hardware before publishing.
- Firmware release numbering is independent of the upstream
  `PROJECT_VER=2.2.6`; the convenience archive remains `v2.2.6_stackchan.zip`.
  Existing devices should use the app-only `xiaozhi.bin` update at `0x20000`
  to preserve NVS/Wi-Fi configuration.

### Docs

- Added avatar authoring notes (`docs/avatar-authoring-notes.md`):
  frame-geometry consistency, full-frame exports from layered sources,
  the avatar-set fetch window, and blink cadence tuning. (#358)
- Correct the CoreS3 hardware specification to 8 MB Quad PSRAM in
  `firmware/AGENTS.md`; firmware configuration is unchanged.

## [0.17.0] - 2026-07-12

### Gateway

- Added runtime-adjustable beat-mode onset sensitivity for venue tuning; the
  default maps to the real-device verified 0.004 RMS floor, and metadata
  snapshots report both the selected sensitivity and effective floor. (#301)
- Added gateway-only beat mode MCP tools for continuous ambient audio capture
  through the existing `listen` wire path, dependency-free BPM estimation,
  beat-synced head sway/base-ring LED flashes, polling metadata snapshots, and
  WAV clip export from a bounded rolling buffer. (#301)
- Beat mode now requests the raw `listen` capture profile so ambient music
  reaches the gateway without device-side speech AFE suppression. (#349)
- Lowered the beat tracker's minimum onset RMS floor (0.025 → 0.004 full
  scale) to match real-device microphone levels; onset detection now works
  against actual ambient music (verified on device). The adaptive threshold
  continues to prevent false onsets in quiet rooms. (#301)

## [firmware-v1.16.0] - 2026-07-12

### Firmware

- Added an optional inbound `listen.profile` field with `voice` (default) and
  `raw` modes; raw streams pre-AFE microphone PCM through the existing Opus
  audio path for beat analysis. (#349)

## [0.16.0] - 2026-07-11

### Gateway

- Added a `color_order` option (`grb` default, `rgb`) for Port B/C WS2812
  gateway tools and `stackchan_follow_led_stream`, allowing RGB-wired LEDs to
  render correct colors by swapping R/G in the gateway before relay. (#343)
- Added `stackchan_follow_led_stream`, a gateway-side WebSocket LED-frame
  subscriber for driving the base ring or a Port B WS2812 strip from external
  `event` / `continuous` color frames. (#335)
- Log ESP32 WebSocket disconnect close codes, reasons, close class, last-frame
  age, and connection lifetime, and make the gateway keepalive policy explicit.
  (#338)
- Exposed the Port C WS2812 device tools and added `port_c` as a
  `stackchan_follow_led_stream` target. (#340)

## [firmware-v1.15.0] - 2026-07-11

### Firmware

- Added `self.port_c.ws2812.{init,set_pixel,set_strip,refresh,clear}` for a
  WS2812-compatible strip on Grove Port C signal 1 (GPIO 17). (#340)

## [0.15.0] - 2026-07-09

### Gateway

- Re-dispatch the emoji-selected avatar face after successful speech playback,
  so emoji+text `say` calls keep the expression visible after lip-sync stops.
  (#296)

## [firmware-v1.14.0] - 2026-07-09

### Firmware

- Added a small on-screen listening indicator on the stack-chan LCD while STT
  capture is active. (#332)

## [firmware-v1.13.1] - 2026-07-06

### Firmware

- Fixed server-driven listen activation on an already connected WebSocket to arm
  the logical audio session in place instead of rebuilding the transport, so the
  gateway capture window remains bound to the live connection. (#328)

## [0.14.0] - 2026-07-03

### Gateway

- Auto-render the idle avatar after a new ESP32 device session finishes
  initialization and tool discovery, unless `set_avatar` was already sent
  on that connection. (#77)
- Fail in-flight `load_avatar_set` calls with `disconnected` immediately
  when the ESP32 connection drops, instead of waiting for the avatar
  load timeout. (#228)
- Scoped the gateway ownership lock per WS port (`owner-<ws_port>.lock`
  instead of the machine-global `owner.lock`), so one gateway per device
  can run on separate WS ports on the same host without the second
  gateway being rejected at startup. Single-instance use is unaffected
  (the default lock is simply named `owner-8765.lock`) and a duplicate
  start on the same port is still rejected; `--check` reads the per-port
  lock. (#320)
- Fixed `/capture` rejecting photo uploads with HTTP 413 on aiohttp >= 3.14.
  The capture app raised the per-request body cap with `client_max_size=0`
  (so `/pcm` can stream long PCM), but aiohttp's multipart reader treats `0`
  as a zero-byte limit — unlike `request.read()`/`.post()` — so every upload
  carrying a non-empty `question` field was rejected with 413. Use a large
  finite `client_max_size` instead; `/capture`'s real limit stays the explicit
  per-route byte cap.
- Hardened `/capture` to tolerate a non-UTF-8 `question` field (decode with
  `errors="replace"`) instead of failing the upload with HTTP 500.

## [0.13.0] - 2026-07-02

### Gateway

- Added optional user-local `user-defaults.toml` support for gateway-side
  MCP argument defaults, starting with `stackchan_follow_pose_stream`. Explicit
  MCP call arguments still take precedence, while absent, empty, or invalid
  config files fall back to schema defaults. (#311)
- Added `set_touch_sensor_enabled` and `get_touch_sensor_enabled` MCP
  wrappers for the firmware head-touch enable flag. (#312)
- `stackchan_follow_pose_stream` now exposes `smoothing_window` as an
  MCP tool argument (integer, default 5, range 1..20; 1 = passthrough).
  Callers whose upstream pose source already applies smoothing can
  disable the redundant gateway-side moving average. Omitting the
  argument preserves the previous behaviour. (#309)
- Lowered `stackchan_follow_pose_stream.downsample_hz` schema maximum
  from 60 to 20 to match the SCS0009 servo's observed sustained
  `WritePos` rate. Continuous command rates above ~20 Hz triggered
  UART hangs during real-device dogfood. **BREAKING**: callers that
  previously set values above 20 will now be rejected with
  "downsample_hz must be a number in (0, 20]". The schema default
  (20) is unchanged, so calls that omit the argument behave the
  same. (#315)
- Added `edge-tts` TTS engine — a subprocess-based engine using
  Microsoft's Edge TTS CLI and ffmpeg, registered as `edge-tts`.
  Provides natural English and multilingual voices (`voicevox` is
  Japanese-only by default). Setup: install `edge-tts` CLI on PATH
  (e.g. `pip install edge-tts`) plus `ffmpeg`. Default voice is
  `en-GB-SoniaNeural`, overridable per-call via the new
  `say(speaker_name=...)` argument (added to the say() schema as a
  string field, distinct from `speaker_id` integer and the `voice`
  engine selector) or globally via the `STACKCHAN_EDGE_TTS_DEFAULT_VOICE`
  env var. (#317)
- Exposed the optional Port A I2C `scl_speed_hz` argument in the gateway
  schemas for `i2c_read`, `i2c_write`, and `i2c_write_read`, matching the
  firmware-side 100000..1000000 Hz range so schema-driven MCP clients can
  discover slower per-transaction I2C clocks. Behaviour is unchanged when
  omitted. (#321)

## [firmware-v1.13.0] - 2026-07-02

### Firmware

- Added an optional `scl_speed_hz` property (default `400000`, range
  `100000`–`1000000`) to the Port A I2C tools `self.i2c.read`,
  `self.i2c.write`, and `self.i2c.write_read`, applied to the per-call
  `i2c_master_bus_add_device` config. This lets slow Units that cannot
  sustain the hardcoded 400 kHz clock be driven without recompiling the
  firmware (e.g. the RCWL-9620 ultrasonic ranger, which ACKs a probe but
  fails the transfer with `ESP_ERR_INVALID_STATE` at 400 kHz and only
  reads stably at 100 kHz). Behaviour is unchanged when the property is
  omitted. (#319)
- Added the NVS-backed `touch.enabled` field, handler guards, and
  `self.robot.set_touch_sensor_enabled` /
  `self.robot.get_touch_sensor_enabled` MCP tools so users can disable
  head-touch detection while stopping both local reactions and
  `stackchan/event` emission. (#312)

## [0.12.0] - 2026-06-20

### Gateway

- Added `stackchan_follow_pose_stream` MCP tool. Subscribes to an
  arbitrary external WebSocket pose-stream and drives the
  Stack-chan head to follow incoming yaw/pitch frames 1:1 within
  the SCS0009 working range (yaw ±90°, pitch 5..85°), with
  downsampling, moving-average smoothing, per-axis flip,
  angular-velocity clamping, initial-pose seeding from the device
  on connect, and WebSocket reconnect with exponential backoff.
  `action` switches between `start` / `stop` / `status`. The
  upstream server's protocol (zero-offset commands, source
  dispatching, transport) is intentionally outside this gateway's
  scope. Lifecycle operations remain callable while the ESP32 is
  disconnected (HTTP transport `BYPASS_TOOLS` allow-list entry).
  (#304)
- `stackchan_follow_pose_stream` now toggles ESP32 WiFi power-save
  to `none` while a stream is active and restores the previously
  observed mode (or `min_modem` as a fallback) on stop. This
  eliminates the ~800 ms TCP send jitter caused by the IEEE 802.11
  DTIM beacon cycle when `set_head_angles` is dispatched in tight
  loops. Real-device verification confirmed round-trip drops from
  a bimodal 20 ms / 800-1100 ms distribution down to a steady
  15-100 ms band, and the sustained command rate rises from
  4-10 Hz up to the spec'd 20+ Hz cap. Outcome is surfaced via
  the tool's `status` response under `wifi_ps_apply_result` /
  `wifi_ps_restore_result`. Failures are tolerated and never block
  start / stop. (#304)
- `start_follow` / `stop_follow` lifecycle ops are now serialised
  with a module `asyncio.Lock`; `start_follow` also holds a local
  reference to the follower it created so a racing stop cannot
  make the final `status()` call dereference `None`.
  `get_follow_status` remains lock-free (snapshot read). This
  resolves #305 in line with the design tracked there.
- `stackchan_follow_pose_stream` retries the start-time WiFi PS
  apply on the in-stream and connect-time seed paths when the
  device was disconnected at start, and invalidates the cached
  seed + WiFi PS state when `set_head_angles` reports a
  device-disconnect error so the next reachable frame re-seeds
  from the live head pose before issuing a command. Hardening for
  the related clean ESP32 mid-stream reboot case is tracked
  separately in #307. (#304)

## [firmware-v1.12.0] - 2026-06-20

### Firmware

- Added `self.wifi.set_power_save({mode})` MCP tool on the
  stackchan board. Wraps `esp_wifi_set_ps` / `esp_wifi_get_ps`
  with a string-keyed enum (`none` / `min_modem` / `max_modem`)
  and returns `{ok, previous, current}` so the gateway can toggle
  ESP32 WiFi power-save at runtime. Used by
  `stackchan_follow_pose_stream` to disable modem sleep while a
  pose-stream subscription is active. (#304)

## [0.11.0] - 2026-06-13

### Gateway

- Added `gateway_config_get` and `gateway_config_set` MCP wrappers for the
  firmware runtime WebSocket gateway configuration tools. (#292)
- Added gateway-side MCP wrappers for
  `self.port_b.ws2812.{init,set_pixel,set_strip,refresh,clear}`, forwarding
  Port B (GPIO 9) WS2812 calls to firmware and JSON-encoding
  `set_strip.colors` for the device MCP property layer. (#224)
- Add emoji-driven expression handling to `say`: a supported emoji
  switches the avatar face in the same MCP call, Irodori receives emoji
  verbatim for voice style, and non-emoji-aware engines strip emoji before
  synthesis. Emoji-only text changes the face and reports speech skipped
  after stripping. (#289)
- Add the Irodori TTS engine as a second selectable synthesis engine
  alongside VOICEVOX. It calls an external MP3 synthesis service (decoded
  to PCM via the new `tts-irodori` extra) and reuses the existing
  `say` → Opus → WebSocket pipeline. The endpoint and optional API key
  are read from the environment only (`STACKCHAN_IRODORI_URL` is required,
  no default), and a new `STACKCHAN_TTS_ENGINE` variable can change the
  default engine; VOICEVOX stays the default when it is unset. (#286)
- Harden ownership lock stale detection by recording and verifying the
  owning process start time, preventing recycled PIDs from being treated
  as the original live gateway. (#253)

## [firmware-v1.11.0] - 2026-06-13

### Firmware

- Added `self.gateway_config.get` and `self.gateway_config.set` MCP tools for
  reading and updating the NVS-backed WebSocket gateway URL, fallback URL, and
  token presence at runtime without exposing the token value. (#292)
- Added standalone CMake host-test infrastructure for firmware pure C++ helpers,
  covering mDNS gateway candidate extraction edge cases. (#279)
- Clamp positive `speed_dps` values below 15 dps to the step-safe floor in
  `WriteHeadAngles`, avoiding sub-step servo interpolation while preserving the
  existing slow-motion preset behavior. (#252)

## [0.10.0] - 2026-06-09

### Gateway

- Add periodic IP-change detection to the mDNS advertiser; the gateway now
  re-registers its mDNS service automatically when the host's primary IPv4
  changes (DHCP lease renewal, Wi-Fi switch, sleep/wake, dock/undock).
  Recovery latency is bounded by approximately `2 × refresh_interval` (one
  polling interval to observe the address change, plus one debounce-confirm
  interval before re-registering; default 30 s → worst case ~60 s).
  Pair with Firmware v1.10.0+ for automatic device-side recovery — earlier
  firmware versions may still get stuck on the stale mDNS instance until
  manual reboot. (#277)

### Examples

- Added `examples/cloudflare-relay/` — optional Cloudflare Workers
  relay example for reaching the gateway from outside the local LAN.
  Includes a WebSocket proxy Worker with constant-time Bearer token
  authentication, deployment instructions, and a shared-secret
  rotation guide. The Worker uses only generally-available Cloudflare
  primitives (Workers WS API, Cloudflare Tunnel public hostnames).

## [firmware-v1.10.0] - 2026-06-09

### Firmware

- mDNS gateway discovery now considers all supported `_stackchan-mcp._tcp.local.`
  service instances in one browse, not only the first. Combined with Gateway
  v0.10.0+ mDNS IP refresh, the device recovers automatically from a gateway
  host-IP change even while a stale mDNS instance is still in the cache. The
  existing `websocket_protocol.cc` per-candidate fallback (5→30 s reconnect
  backoff) handles the additional candidates. (#277)

## [0.9.1] - 2026-06-08

### Gateway

- Restored: Windows `win_amd64` wheel build (bundled native
  `libopus`) by retiring the byte-identical SHA256 guard against the
  pinned `EXPECTED_OPUS_DLL_SHA256` (which had become non-matchable
  under the `windows-latest` → `windows-2025-vs2026` runner-image
  transition — MSVC under the new image embeds non-deterministic
  build info, so the produced `opus.dll` differs across runs). The
  publish gate is now the functional smoke test in the publish job
  (load `opus.dll` via `opuslib` and run an Opus encode round-trip
  on a real Windows runner). The `VCPKG_PIN` (the reviewed vcpkg
  release tag) still locks the supply chain to a known port. Pairs
  with reverting the v0.9.0 hotfix
  ([PR #274](https://github.com/kisaragi-mochi/stackchan-mcp/pull/274))
  that temporarily disabled the `build-windows-wheel` job and
  removed it from the publish job's `needs`.

## [firmware-v1.9.0] - 2026-06-08

### Firmware

- Added: `Application::SendStackChanEvent(...)` and appended touch-event
  emission after the existing Si12T tap / stroke local reaction flow so
  connected gateways can receive additive `stackchan-event` WebSocket
  frames. (#260)

- Added `WriteHeadAngles(yaw, pitch, speed_dps)` overload for speed-based motion control on the user-driven `move_head` path. Existing duration-based overload preserved; boot-init path unchanged in this PR. Adds `MAX_SPEED_DPS=240` (SCS0009 datasheet ceiling) safety clamp and `MIN_SMOOTH_SPEED_DPS=72` documented smoothness floor (sub-floor speeds are permitted with an `ESP_LOGW` warning so the gateway `"low"` preset can deliver deliberately slow motion). (#129)

- Add `kUncertain` state to `TorqueState`: an `EnableTorque(OFF)` (or
  `ON`) attempt that loses its ACK no longer publishes `kEngaged` from
  cached state. Subsequent motion or manual `set_servo_torque(...)`
  calls now issue a real bus frame instead of short-circuiting on stale
  state, guaranteeing forward progress without requiring a PMIC OFF/ON
  cycle. The `kUncertain` publish itself is guarded by a
  `compare_exchange` against a pre-bus state observation, so a
  concurrent `MarkReleasing()` is not erased. The
  `MaybeAutoReleaseTorque()` guard treats `kUncertain` as engaged so
  the #168 Phase 4 cumulative-WritePos mitigation continues to retry
  the OFF after an ACK loss rather than stranding torque physically
  ON; the retry short-circuits via the idempotent path if the OFF was
  actually delivered. Closes the Phase 4 ACK-loss trade-off carved
  out from #168. (#170)

- Changed: split `set_servo_torque` MCP response field `short_circuited` into orthogonal `idempotent_short_circuit` and `wait_exhausted` flags to distinguish degraded-bus wait-budget exhaustion (where no `EnableTorque` bus frame went out) from idempotent no-op success (where state already matched the request). The `ok` field now correctly returns `false` on wait-exhaustion. **Breaking change** for callers reading the old `short_circuited` field directly. (#171)

- Fixed: empty WebSocket gateway discovery results now fall through to the shared reconnect failure path, clearing the intentional-close latch so retries continue after a gateway restart.

- Fixed: post-handshake WebSocket disconnects re-arm the existing reconnect timer without double-advancing backoff.

- Changed: the device no longer auto-enters Listening after a TTS
  utterance ends. The `Application::OnIncomingJson` handler for the
  `tts.stop` event used to fall through to
  `SetDeviceState(kDeviceStateListening)` whenever `listening_mode_`
  was anything other than `kListeningModeManualStop`, mirroring the
  upstream xiaozhi conversational-agent UX. In an MCP-gateway
  deployment that auto-listening path is a footgun: when the TTS
  pipeline stalls (we observed `audio_input` task watchdog timeouts
  firing every 10 s for over two minutes during long playback), the
  deferred `tts.stop` event arrives long after the user expected the
  conversation to be quiescent, and the device then records ~30 s of
  ambient room audio that the gateway happily posts as a user
  utterance — repeatedly per session. With this change `tts.stop`
  unconditionally returns the device to Idle; listening is now started
  only by the user (touch / button / external command) or by the AI
  (gateway-issued `StartListening`). Loop-style `Listening → Speaking
  → Listening` flows belong on the gateway side, where the gateway
  can reason about the conversation's actual state. Avatar mouth
  animation cleanup via `OnTtsStop()` still fires unconditionally.
  Contributed via
  [PR #225](https://github.com/kisaragi-mochi/stackchan-mcp/pull/225).

- Added: when the primary NVS `websocket.url` is empty, the firmware can discover a local stackchan-mcp gateway via mDNS before falling back to `CONFIG_DEFAULT_WEBSOCKET_URL`. The feature is controlled by `CONFIG_STACKCHAN_MDNS_DISCOVERY` and keeps the existing WebSocket candidate fallback loop.

- Added: `self.port_b.ws2812.{init, set_pixel, set_strip, refresh, clear}`
  MCP tools — five generic tools to drive any WS2812-compatible LED
  strip attached to the official kit's Port B (CoreS3 HY2.0-4P digital
  OUTPUT, GPIO 9). Same hardware-boundary-as-contract pattern as the
  Port A I2C generic tools from
  [PR #196](https://github.com/kisaragi-mochi/stackchan-mcp/pull/196):
  the base firmware exposes a generic capability of the official
  expansion port at the MCP layer; accessory-specific semantics live
  outside the base repository. Driver: `espressif/led_strip` ~3.0.2
  (already a dependency in `firmware/main/idf_component.yml`; the
  stackchan board is the first stackchan-side consumer), RMT backend,
  single strip per `init`, `led_count` set at `init()` time (1..256
  parameter-clamped). Hardware path is fully independent of the
  on-board PY32-driven 12-LED base strip (I2C → PY32 → PY32-internal
  WS2812 engine, separate from RMT); existing `self.led.*` behaviour
  is byte-for-byte unchanged. Contributed via
  [PR #223](https://github.com/kisaragi-mochi/stackchan-mcp/pull/223).

- Fixed: the Si12T head-touch driver's TAP / STROKE log line printed
  `duration=lums raw=0xNNNN` instead of human-readable values, because
  ESP-IDF's nano-printf cannot parse the `%llums` specifier and the
  failed parse stops `va_arg` from advancing past `duration_ms` — so
  the following `%02X` consumed the long-long's bytes rather than the
  Si12T Output1 register. `zones=000 raw=0x00` was also misleading
  because the snapshot fields were overwritten every poll tick and
  read the post-release zero state by the time the falling-edge
  handler logged. The log line now uses `%u ms`, captures the
  rising-edge sensor state separately into `press_start_*`, and reports
  it as
  `start_zones=NNN start_raw=0xNN ch=CCCC release_raw=0xNN duration=NN ms`,
  with `ch=CCCC` decoding Output1's four 2-bit channel levels as
  `0/L/M/H` (CH4 should always be `0`; a non-`0` CH4 character flags
  wiring noise / EMI). `HandleTap` also receives the duration so the
  400-600 ms grey-zone TAPs print their timing. The rising-edge
  capture also fires on the cooldown-suppressed branch so a touch
  whose press started during the post-reaction cooldown but released
  after cooldown expired logs its own start state instead of the
  previous touch's. Purely a logging change — touch detection logic
  and timing constants are unchanged. Contributed via
  [PR #206](https://github.com/kisaragi-mochi/stackchan-mcp/pull/206).

- Added: AvatarSet matrix mode (90 pre-rendered frames totalling
  ~3.3 MB in PSRAM) on top of the PR-E1 layered pipeline.
  `set_avatar_expression(name)` indexes into the matrix table to
  blend face / eyes / mouth into a single full-screen frame rather
  than compositing three regions at draw time, which removes the
  layered-mode draw-call cost for boards / personas where the
  artistic style is best expressed as full hand-drawn frames. Mode
  is per-AvatarSet (= a persona's set declares one or the other),
  switched only at `load_avatar_set` time. Contributed via
  [PR #211](https://github.com/kisaragi-mochi/stackchan-mcp/pull/211).

- Added: dynamic avatar-set transfer pipeline. A new `AvatarSet`
  scaffold (layered face / eyes / mouth, ~537 KB total in RGB565)
  can be staged on the gateway and fetched into PSRAM at runtime via
  a new `avatar_set_fetch` WebSocket protocol, replacing the old
  build-time `avatar_images.cc` table. The fetch path uses a small
  `AvatarSetFetcher` HTTP client that streams the raw payload
  straight into a PSRAM staging buffer, validates SHA256, then hands
  the buffer over to `AvatarSet::AdoptOwnedBuffer()` (an
  ownership-transfer load, no memcpy). This caps the load-time
  PSRAM peak at `old + new_size` instead of the pre-fix `old +
  staging + new_size`, which was overshooting the 8 MB PSRAM budget
  in matrix-mode (~3.3 MB) loads and producing `Load: PSRAM
  allocation failed (size=3456000)`. Expression-change commands
  arriving during a fetch are deferred until completion so the
  display does not flicker between the old set and the partially
  loaded new set. A small `%zu` → `%u` adjustment in two ESP_LOG
  call-sites keeps nano-printf from crashing on those format
  specifiers. Contributed via
  [PR #210](https://github.com/kisaragi-mochi/stackchan-mcp/pull/210).

- Fixed: `Protocol::SendText` was protected, so board-side code that
  wants to push a board-initiated WS message (e.g. an `avatar_set_loaded`
  reply from the AvatarSet fetcher) had no clean entry point.
  Exposed as public; no behavioral change for existing callers.
  Contributed via
  [PR #210](https://github.com/kisaragi-mochi/stackchan-mcp/pull/210).

- Fixed: a server-side close arriving between the WebSocket server
  hello and the main task resuming no longer cancels the reconnect
  timer that the per-socket `OnDisconnected` lambda just armed.
  `OpenAudioChannelInternal()` now uses a per-candidate
  acquire/release atomic flag captured by `OnDisconnected` (stored
  with release before `ScheduleReconnect()`, loaded with acquire
  immediately after `xEventGroupWaitBits()` returns the server-hello
  event) and bails out with `return false` before the success-path
  `StopReconnectTimer()`. The earlier `websocket_->IsConnected()`
  guard was insufficient because the underlying `connected_` is a
  plain bool with no acquire/release ordering against the close-side
  callback path. The reconnect-timer caller observes the false return
  and waits for the already-armed retry. Happy path (no concurrent
  close) is unchanged. Closes
  [#189](https://github.com/kisaragi-mochi/stackchan-mcp/issues/189).

- Fixed: the `OGG_POPUP` listening cue was only triggered on wake-word
  activation paths (`HandleWakeWordDetectedEvent` /
  `ContinueWakeWordInvoke`), so callers of the public
  `Application::StartListening()` API — board-level touch buttons,
  server-driven listen, etc. — silently lost the audible "listening
  started" feedback. `HandleStartListeningEvent` now arms
  `play_popup_on_listening_` itself, after the early-return branches
  for `kDeviceStateActivating` / `kDeviceStateWifiConfiguring` /
  null-protocol but before the Idle / Speaking-abort listening
  dispatches, so the flag is only latched when the function is
  actually going to transition the device toward listening. The
  public `Application::StartListening()` stays a thin event setter
  (`xEventGroupSetBits` + return) so the write happens entirely on
  the main task, matching the wake-word path that already flips the
  flag from the main task before calling `ContinueWakeWordInvoke`.
  No behaviour change for the wake-word path (the flag was already
  true there before this function ran). Contributed via
  [PR #207](https://github.com/kisaragi-mochi/stackchan-mcp/pull/207).

- Added (stackchan): touch-driven listen UX overhaul. The FT6336
  short-tap behavior now models stack-chan as a single-shot
  push-to-talk device (touch → listen → touch → submit) rather than
  xiaozhi's default continuous-conversation model. Concretely: (a) a
  short tap while in `kDeviceStateListening` now calls
  `StopListening()` instead of `CloseAudioChannel()`, so the gateway
  receives `listen.stop` (= record-then-flush) instead of a transport
  teardown that aborts the in-flight capture; (b) a short tap from
  idle / speaking now calls `StartListening()` (which forces
  `ManualStop`) instead of `ToggleChatState()` (which uses
  `AutoStop`), so the device does not re-arm listening immediately
  after `tts.stop` and the next tap is reliably interpreted as a new
  `listen.start`; (c) 300 ms press-after-release debounce on
  FT6336 chatter; (d) 30-second auto-`StopListening` for users who
  start a listen and then walk away; (e) RGB LED tap feedback (green
  on activation, off on submit) via a small `SetAllRgbLeds` helper
  that shares the I2C path used by the `set_all_leds` MCP tool;
  (f) `%lld` → `%d (int)cast` for the existing duration log,
  matching the nano-printf-safe pattern already used in this file's
  motion driver. Stack-chan-only — other board UX is unchanged.
  Contributed via
  [PR #208](https://github.com/kisaragi-mochi/stackchan-mcp/pull/208).

- Fixed: WebSocket candidate fallback is now fail-fast when a server
  hello is malformed (missing/non-string `transport`, missing/empty
  `session_id`, or unsupported `transport`). A new
  `WEBSOCKET_PROTOCOL_SERVER_HELLO_FAILED` event bit is set by
  `ParseServerHello()` on each rejection path, and
  `OpenAudioChannelInternal()` now distinguishes the three outcomes
  (success, rejection, full timeout). Rejected candidates fall back
  to the next URL within ~100 ms instead of waiting out the full
  10 s server-hello timeout. Happy path and no-hello timeout path
  are byte-for-byte unchanged. Contributed via
  [PR #205](https://github.com/kisaragi-mochi/stackchan-mcp/pull/205).

- Added: generic Grove Port A I2C bus and four `self.i2c.*` MCP tools
  (`scan` / `read` / `write` / `write_read`) so attached M5Stack Unit
  modules (ENV III, ToF, gas sensor, PaHub, etc.) can be driven from
  the gateway without recompiling firmware per Unit. Port A runs on
  I2C controller 0, physically independent from the controller-1
  internal bus (PMIC, AW9523, touch, audio codec, IMU), so the generic
  tools cannot accidentally reach safety-critical ICs. `addr` is
  constrained to 0x08..0x77 (I2C reserved ranges excluded), and
  `bytes` / `write_bytes` payloads are capped at 256 items (matching
  the `n_bytes` read cap). Contributed via
  [PR #196](https://github.com/kisaragi-mochi/stackchan-mcp/pull/196).

- Added: `kPropertyTypeArray` for MCP tool parameters, supporting
  integer arrays (with optional per-element range) and string arrays.
  An optional `set_max_items` setter caps the array length in the
  emitted JSON Schema (`maxItems`) and rejects oversized arrays in
  `set_value()` validation before they reach the tool callback. (The
  parse-time `std::vector::reserve(array_size)` in `DoToolCall` still
  runs before the cap is checked, so the cap acts as a
  payload-acceptance guard rather than a pre-allocation guard;
  tightening to a pre-allocation guard is tracked separately.) The
  generic default-value constructor explicitly rejects
  `kPropertyTypeArray` so future array tools must use the
  element-type-aware constructor. Contributed via
  [PR #195](https://github.com/kisaragi-mochi/stackchan-mcp/pull/195).

- Fixed: WiFi association now retries with a brief delay and cancels
  the in-flight `esp_wifi_connect()` on attempt timeout (via
  `esp_wifi_disconnect()` on the `bits == 0` path), so access points
  that respond slowly or drop the first 802.11 Association Comeback
  frame no longer cause the device to fail WiFi at boot. The retry
  log message also distinguishes timeout vs. driver-reported failure
  to ease real slow-AP debugging. Contributed via
  [PR #186](https://github.com/kisaragi-mochi/stackchan-mcp/pull/186).

- mDNS browse reliability fixes (Issue #245):
  - Raise the caller-side `DiscoverStackchanGateway` timeout from 1500ms to 5000ms to accommodate typical Wi-Fi multicast round trips
  - Add a 3-attempt in-call retry loop with a 200ms gap around `mdns_query_ptr` to mitigate single-packet multicast drops
  - Disable Wi-Fi power-save (`esp_wifi_set_ps(WIFI_PS_NONE)`) around the browse window and restore the previous mode after the browse completes, to reduce multicast frame loss while the STA is otherwise in `LOW_POWER (MAX_MODEM)`
  - Boot-time passive browse pre-warm (Issue #245 Step C) is deferred for evaluation after Steps A/B/D have been verified in the field

## [0.9.0] - 2026-06-08

### Gateway

- Changed: restructured the README EN/JP `Optional: enable event
  notifications` section as a tri-channel guide. Each of `channels`,
  `jsonl`, and `legacy_event` now has its own subsection with the
  `notify.yml` enable block, a delivered payload example, and the
  intended use case. The supported event subtypes are listed in a
  structure that allows additional `touch` subtypes or new
  top-level types to be appended without rewriting the section.
  (#268)

- Fixed: align the `stdio_server.py` `InitializationOptions.server_name`
  and `StackChanServer` constructor argument from the legacy
  `stackchan-mcp` string to the canonical `stackchanmcp` (no hyphen)
  introduced in PR #266 (#265). Without this rename the host MCP
  client logs `Channel notifications skipped: server stackchan-mcp
  not in --channels list for this session` and the Channels delivery
  path is blocked end-to-end. The `STACKCHAN_CHANNEL_INSTRUCTIONS`
  prompt example tag is also synced to the on-the-wire form
  `<channel source="plugin:stackchanmcp:stackchanmcp" ...>`, and the
  README EN/JP `Optional: enable event notifications` section is
  rewritten to match the post-PR-#266 reality:
  `plugin:stackchanmcp@kisaragi-mochi-channels` as the canonical
  `--channels` form, a Plugin installation step using
  `claude plugin install`, a Host environment setup step covering
  `.mcp.json` `mcpServers` key alignment, `settings.local.json`
  `enabledMcpjsonServers` whitelist, and the system-wide
  `/Library/Application Support/ClaudeCode/managed-settings.json`
  `allowedChannelPlugins` entry, the
  `--dangerously-load-development-channels` requirement noted as
  currently required (approved-allowlist-only without this flag has
  been verified not to deliver notifications), and a Migration
  section listing the rename targets for users on the older
  `stackchan-mcp` (hyphenated) server-name form. (#271)

- Changed: rephrased the default notification message templates from
  mechanical event-name labels (`(head pat)` / `(head stroke,
  {duration_ms}ms)`) to experiential English (`head was tapped` / `head
  was stroked for {duration_ms}ms`) so the receiving LLM agent reads
  them as first-person narration. `notify.example.yml` now demonstrates
  the override surface with a casual-tone example instead of mirroring
  the defaults, and both README.md and README.ja.md gain a "Customizing
  event message wording" subsection documenting the experiential framing
  intent, the override mechanism, and a worked example. Existing
  `action` values (`head_pat` / `head_stroke`) are kept stable for
  downstream consumers. `test_event_dispatch.py` content expectations
  now reference `DEFAULT_MESSAGE_TEMPLATES[("touch", "tap")].template`
  directly, decoupling dispatch-path tests from future wording edits.
  (#270)

- BREAKING: gateway event emission paths now default to all OFF instead of
  legacy `stackchan/event` notifications plus JSONL logging. Added three
  independent opt-in switches (`legacy_event`, `channels`, `jsonl`) via
  `~/.config/stackchan-mcp/notify.yml`, plus an additive `action` field in
  event payloads for the human-axis avatar action. To restore the previous
  behavior, create:

  ```yaml
  legacy_event:
    enabled: true
  jsonl:
    enabled: true
    path: ~/.claude/stackchan-events.jsonl
  ```

  README now documents the host-side receiver setup required to consume
  the Channels path: load this repository as a Claude Code plugin via
  `claude --plugin-dir <repo-checkout>` so Claude Code subscribes to the
  advertised `claude/channel` capability. Marketplace publication is
  tracked as a follow-up. The JSONL fallback remains for hosts without
  a Channels receiver.

  The Channels notification instructions now use `source="stackchan-mcp"`
  to match the plugin / MCP server identifier (Claude Code derives the
  channel source from the loaded plugin name, not from notification
  params). README EN/JP also document that pre-plugin `~/.claude.json`
  wiring does not receive `<channel ...>` injections, that switching
  paths requires releasing the existing ESP32 ownership lock, and that
  `legacy_event` / `jsonl` remain compatible for users who keep the
  pre-plugin wiring.

  The README startup command for the Channels path now includes the
  required `--channels server:stackchan-mcp` argument (loading the plugin via
  `--plugin-dir` alone is insufficient: Claude Code only attaches a
  channel source and injects `<channel source="stackchan-mcp" ...>`
  blocks when the server is explicitly registered in the session's
  channels list). When allowlist restrictions block development
  servers, the documented fallback is
  `--dangerously-load-development-channels server:stackchan-mcp`. (#266)

- Added: `stackchan/event` experimental MCP capability and server-initiated
  notification bridge for firmware-originated touch events (`tap` /
  `stroke`) forwarded from additive `stackchan-event` WebSocket frames.
  Pinned the `mcp` runtime dependency to `>=1.27,<2.0` and added a
  startup compatibility guard for the private SDK members the bridge
  depends on (`Server._experimental_handlers` /
  `Server._handle_message`) so any incompatible future SDK shape fails
  fast with a clear error instead of silent breakage. (#260)

- Added: JSONL event log helper that appends each validated
  `stackchan-event` frame to `~/.claude/stackchan-events.jsonl`
  (override via `STACKCHAN_EVENTS_PATH`) so MCP client hooks can pick
  events up between the firmware reaction and the next conversational
  turn. Entries older than 7 days are pruned exactly once on gateway
  startup via an atomic rename. Persistence failures are logged and
  swallowed; the MCP notification path remains the primary delivery
  channel for capability-aware clients. (#260 follow-up)

- Added: function-dark #178 Phase B chunk 1 command queue module with an
  environment-configurable bounded FIFO, correlation metadata for response
  routing, a single-flight dispatcher loop, and a standardized queue-full
  error payload helper.

- Added: #178 Phase B chunk 2 ownership lock diagnostics metadata
  (`mode`, `http_endpoint`, `started_by`) while preserving #177-format
  stdio lock files and existing-format `--check` output.

- Added: #178 Phase B chunk 3 `stackchan-mcp serve` CLI with permanent
  `--transport stdio` compatibility and a Streamable HTTP daemon
  placeholder that releases ownership before the chunk 4 wiring lands.

- feat(gateway): Streamable HTTP daemon transport with bounded command
  queue and saturation backpressure. (#178)

- docs(gateway): daemon setup and Phase B migration notes. (#178)

- Fixed: mDNS advertise list now drops interface IPs that equal their
  subnet's network address. Previously such an address slipped past the
  existing network/broadcast filter when it appeared in the prefix-less
  socket source, causing zeroconf to crash with `EADDRNOTAVAIL` and
  hang gateway startup in `async_wait_for_start`. The IPv4 enumerator
  now adopts the ifaddr prefix for matching socket-source addresses,
  and `AsyncZeroconf` is constrained to the advertised IPv4 set via
  `interfaces=`. (#267)

- Fixed: #178 Phase B stage 3 HTTP daemon — cancel-safe queue dispatch
  drops items for cancelled HTTP requests before ESP32 dispatch and
  drains pending items on lifespan shutdown with a JSON-RPC
  server-shutdown error. Narrowed unauthenticated `/healthz` to a
  liveness-only payload and moved device, queue, and owner detail to
  the authenticated `/status` endpoint (now includes `owner_id`).
  (#178)

- Fixed: #178 Phase B chunk 2+3 ownership lock cleanup safety. The
  streamable-http `serve` placeholder now guards its `finally` cleanup with
  an `acquired` flag so an `OwnershipError` raised by an existing owner is
  not followed by an erroneous `release_lock()` that would unlink the
  existing owner's lock file. The shared `_acquire_startup_lock` helper
  now wraps the post-claim ack-print plus `atexit.register` step in a
  `try/except BaseException` that releases the just-claimed lock and
  re-raises, so a stderr-write failure (or any other intermediate failure
  between `acquire_lock` returning and the caller's own `try/finally`)
  cannot strand a live-pid lock — this safety now covers both the stdio
  gateway path and the streamable-http placeholder. `acquire_lock` itself
  also now rejects `http_endpoint` and `started_by` metadata when
  `mode="stdio"` so daemon-mode diagnostics cannot silently leak into
  `#177`-baseline stdio lock files via public API misuse. `read_lock` now
  treats invalid or unknown optional metadata (for example a future-mode
  value or a non-string `http_endpoint`) as missing fields rather than as
  a full read failure, so the four required `#177` base fields remain
  authoritative for the claim/refuse decision and `acquire_lock` cannot
  silently unlink a live owner's lock under schema drift. The shared
  ownership-cleanup path is now owner-scoped via a new
  `release_lock_if_owner(info)` helper that only unlinks the lock file
  when `owner_id`, `pid`, and `start_ts` still match the caller's
  claimed `LockInfo`. Both the `atexit.register` callback inside
  `_acquire_startup_lock` and the explicit `finally` cleanup in the
  stdio gateway and streamable-http placeholder now use this
  owner-aware release, so a stale exit-callback from a previously-
  released first process cannot unlink a successor process's live
  lock. The legacy `release_lock()` primitive is kept for backward
  compatibility but is no longer used by chunk 2+3 CLI cleanup paths.

- Add ownership lock for concurrent gateway startup (refuse-mode MVP).
  Second process refuses with deterministic stderr error and exit code 1
  instead of silently breaking the first owner's WebSocket. Lock file:
  `~/.stackchan-mcp/owner.lock`. Use `stackchan-mcp --check` to inspect
  current owner. The previous configuration/port diagnostic remains
  available as `stackchan-mcp --preflight`. Queue and preempt modes are
  follow-ups. (#177)

- Added optional `speed` parameter to `move_head` MCP tool. Accepts `"low"` / `"mid"` / `"high"` presets or a raw degrees-per-second integer. Internal resolution forwards `speed_dps` to the firmware; omitting `speed` preserves prior behavior. (#129)

- Fixed: mDNS advertiser no longer interferes with the host OS Bonjour
  hostname. The SRV `server` field is now a fixed `stackchan-mcp.local.`
  instead of the system hostname, so the Python zeroconf library does
  not register A records that overlap with the OS Bonjour responder
  (previously this could cause macOS to change the user's
  `LocalHostName`, e.g. `MacBook-Pro` -> `MacBook-Pro-2`).

- Fixed: when zeroconf assigns a modified instance name (e.g. a stale
  registration from an ungraceful shutdown is still visible on the
  network), the advertiser now logs a clear WARNING instead of silently
  renaming. The firmware browses by service type so the advertisement
  remains discoverable; the warning surfaces operationally so the stale
  state is visible to the operator.

- Added: SIGTERM signal handler in the CLI entry point so `kill <pid>`
  triggers graceful shutdown and mDNS unregistration via
  `gateway.stop()`. Previously SIGTERM bypassed the `try/finally` that
  unregisters the mDNS service, leaving stale registrations on the
  network until their TTL expired.

- Added: optional device-driven listen audio capture forwarding via
  `STACKCHAN_AUDIO_HOOK_URL`. When set, inbound device-initiated
  listen captures (wake-word, button, LCD touch — any path that calls
  `Application::ToggleChatState` / `WakeWordInvoke` / `StartListening`
  on the firmware) are buffered through the existing `audio_stream`
  recording slot, packed into an Ogg/Opus container, and POST'd as
  `Content-Type: audio/ogg` (with optional `Authorization: Bearer`
  from `STACKCHAN_AUDIO_HOOK_TOKEN` / `STACKCHAN_TOKEN`) to the
  configured URL. Default-OFF and opt-in: with the env var unset,
  inbound device-driven listen frames are still logged at debug and
  discarded as before. Coexists with MCP-driven `listen()` by sharing
  the same single recording slot — the two sources defer to each
  other rather than clobber: a device-driven listen.start arriving
  while `listen()` is capturing is ignored with a warning log, and
  conversely an MCP `listen()` invoked while a device-driven capture
  is buffering is declined with an explicit error. Pure-Python
  RFC 7845 / RFC 3533 Ogg packing, no new runtime dependencies.
  Contributed via
  [PR #209](https://github.com/kisaragi-mochi/stackchan-mcp/pull/209).

- Fixed: mDNS now advertises the host's IPv4 addresses ordered by LAN
  reachability instead of in interface-enumeration order. On a host with
  multiple interfaces (a CGNAT `100.64.0.0/10` overlay address, several LAN
  segments), the firmware tries candidates in advertised order and could spend
  several seconds timing out on an unreachable candidate before reaching a
  LAN-reachable one. Addresses are now stably sorted so RFC1918 private ranges
  (`192.168.0.0/16`, `10.0.0.0/8`, `172.16.0.0/12`) are tried first and
  everything else follows; no reachable address is dropped. Subnet network and
  broadcast addresses (e.g. a `.0` network address or `.255`-style broadcast),
  which are never valid host endpoints, are now excluded when the interface
  prefix is known — guarded so `/31` and `/32` host addresses are never
  dropped. Contributed via
  [PR #232](https://github.com/kisaragi-mochi/stackchan-mcp/pull/232).

- Added: the gateway now advertises `_stackchan-mcp._tcp.local.` over mDNS/DNS-SD by default so fresh firmware can discover the WebSocket endpoint on the local network. A new `--no-mdns` flag disables advertising.

- Added: `POST /pcm` HTTP endpoint on the capture server that consumes
  external PCM uploads and pipes them through `send_pcm_stream` to the
  device. Lets non-MCP producers (sound-effect players, alternative TTS
  stacks, browser bridges) hand audio to stack-chan over plain HTTP
  without registering a `TTSEngine`. Accepts raw PCM with the source
  sample rate carried in an `X-Sample-Rate` header, requires
  Bearer-token auth, streams chunks to the device as they arrive so
  latency stays low for long uploads. Contributed via
  [PR #214](https://github.com/kisaragi-mochi/stackchan-mcp/pull/214).

- Fixed: aiohttp's default 1 MiB `client_max_size` cap on the capture
  `web.Application` was aborting `POST /pcm` requests mid-stream for
  long PCM uploads (multi-minute TTS, live mixes, persistent audio
  feeds). The cap is meaningful only as a body-size limit for buffered
  request bodies, and `/pcm` is intentionally a streaming endpoint —
  the byte total of an utterance is bounded by the producer, not by
  what fits in a single buffer. Setting `client_max_size=0` on the
  capture app disables the cap. A per-route 8 MiB cap
  (`CAPTURE_MAX_BYTES`) is added to `/capture` to retain a body-size
  guard there, since that endpoint streams JPEG uploads to disk;
  oversized uploads are rejected with `413 Payload Too Large` (with
  partial files cleaned up). The PCM route remains uncapped because
  external producers intentionally stream arbitrarily long audio
  there. Contributed via
  [PR #215](https://github.com/kisaragi-mochi/stackchan-mcp/pull/215).

- Added: `send_pcm_stream(gateway, async_iter, source_rate=...)`
  incremental variant of `send_pcm_audio`. Consumes an async
  iterable of PCM chunks, opus-encodes and pushes them frame-by-frame
  to the device as they arrive, with the same protocol gating /
  concurrency lock as the buffered variant. Lets producers start
  playback before the full audio is synthesised (HTTP streaming
  upload, real-time TTS engines, etc.). Contributed via
  [PR #213](https://github.com/kisaragi-mochi/stackchan-mcp/pull/213).

- Added: `send_pcm_audio(gateway, pcm, source_rate=...)` helper
  extracted from `synthesize_and_send`'s encode-and-push back-half.
  External producers — HTTP PCM bridges, sound-effect players,
  alternative voice stacks that already produce PCM — can now push
  pre-synthesised audio to the device without registering a
  `TTSEngine`. `synthesize_and_send` is unchanged from the caller's
  perspective; it now delegates to `send_pcm_audio` after running
  the engine. Resampling to the device's 16 kHz mono is done via
  the existing `resample_pcm16_linear` helper, so producers at
  non-device rates work without manual resampling. Contributed via
  [PR #TBD-A1](https://github.com/kisaragi-mochi/stackchan-mcp/pull/TBD-A1).

- Added: `load_avatar_set` MCP tool + supporting HTTP staging /
  WebSocket fetch protocol for the firmware's dynamic AvatarSet
  pipeline (PR-E1 firmware side). The gateway stages a raw RGB565
  payload on its capture HTTP server (one-time fetch, Bearer-token
  auth, GC'd after 120 s), notifies the device over WebSocket, and
  awaits the device's `avatar_set_loaded` reply. The tool takes a
  filesystem `archive_path` rather than inline bytes so the MCP JSON
  transport stays free of multi-MB base64 payloads. Contributed via
  [PR #210](https://github.com/kisaragi-mochi/stackchan-mcp/pull/210).

- Fixed: `pip install stackchan-mcp[tts]` did not work out-of-the-box
  on Windows because `opuslib` calls `find_library("opus")`, which on
  Windows requires a discoverable `opus.dll` — but pip-installable
  upstream opus binaries do not exist for Windows. The publish
  workflow now produces a platform-specific `*-win_amd64.whl` that
  bundles `opus.dll` built from upstream Opus source via a pinned
  vcpkg release (`VCPKG_PIN=2026.04.27` → Opus 1.5.2 port-version 1)
  on a Windows runner, with the produced DLL's SHA256 verified against
  an `EXPECTED_OPUS_DLL_SHA256` env in the workflow before the wheel
  is built (the build fails on mismatch or unset expected value, so a
  silent vcpkg-side or runner-image drift cannot ship a different
  native binary than the one reviewed for the release). The sdist
  and `py3-none-any` wheel published from the Ubuntu runner ship
  without the binary so non-Windows installs and non-x64 Windows
  installs stay clean. The Windows job also installs the `tts` extra
  (`uv sync --frozen --extra tts`) before the post-build smoke test
  so the test exercises the same `opuslib` import path users hit,
  closing a release-only `ModuleNotFoundError` gap PR CI did not
  cover. The package init prepends `stackchan_mcp/_libs/` to `PATH`
  and registers it via `os.add_dll_directory()` (handle retained at
  module scope so the registration survives garbage collection),
  guarded on `platform.machine() == "AMD64"` so a sdist install on
  a non-x64 Windows host falls back to the same clean "no opus"
  failure mode it had before this fix instead of trying to load an
  architecture-mismatched DLL. The native binary itself is no longer
  tracked in git — see `gateway/.gitignore` and
  `stackchan_mcp/_libs/SOURCES.md`. The BSD-3-Clause + Xiph notice
  for the bundled `opus.dll` ships alongside the gateway's MIT
  `LICENSE` as `LICENSE-THIRD-PARTY`, included in every distribution
  form so license scanners pointed at any wheel variant can see it.
  Contributed via
  [PR #217](https://github.com/kisaragi-mochi/stackchan-mcp/pull/217).

- Added: MCP tool surface for the firmware-side Grove Port A generic
  I2C bus introduced in
  [PR #196](https://github.com/kisaragi-mochi/stackchan-mcp/pull/196) —
  `i2c_scan` (discover attached Units), `i2c_read` (raw read at a 7-bit
  address), `i2c_write` (raw write), and `i2c_write_read`
  (Repeated-Start write-then-read for the register-pointer idiom).
  Exposes the firmware tools so LLM clients can drive attached
  M5Stack Unit modules from the gateway side.

- Fixed: MCP tool schemas for `i2c_read` / `i2c_write` / `i2c_write_read`
  now constrain the `addr` parameter to the I2C 7-bit address range
  `0x08..0x77`, matching the `i2c_scan` probe range and the firmware-side
  `Property` range introduced in
  [PR #196](https://github.com/kisaragi-mochi/stackchan-mcp/pull/196).
  The previous JSON Schema advertised `0..127`, which let LLM callers
  attempt reserved-range addresses (0x00 General Call, 0x78–0x7F
  reserved); the firmware tool property still rejected these at the
  request-handling layer, so this closes a tool-surface inconsistency
  rather than a functional gap. Tool descriptions now state the
  constraint explicitly.

### Docs

- Add Issue #178 Phase A spike doc — HTTP transport choice analysis
  (SSE vs streamable HTTP), API sketch, #177 / #169 / #73 compatibility
  checks. Implementation deferred to follow-up PRs. (#178)

- Added: tracked `AGENTS.md` files at four levels (root, `gateway/`,
  `firmware/`, `firmware/main/boards/stackchan/`) with review guidelines
  for automated code review and public developer guides covering build,
  flash, troubleshooting, servo/touch behavior, layer architecture,
  license boundary, and attribution. Previously all `AGENTS.md` files
  were gitignored; personal local configuration now uses
  `AGENTS.local.md` (gitignored). Added migration guide and review
  priorities section to `CONTRIBUTING.md`.

## [firmware-v1.8.0] - 2026-05-20

### Firmware

- Fixed: device booted to `idle` without connecting to the gateway,
  leaving MCP tools (`set_avatar`, `set_leds`, `move_head`, etc.)
  unreachable until a touch or wake-word trigger first opened an
  audio session. `WebsocketProtocol::Start()` now connects to the
  configured gateway at boot via `OpenAudioChannelInternal(report_error=false,
  arm_audio_channel=false)`, decoupling the physical WebSocket
  transport from the logical audio-session state introduced in
  [#192](https://github.com/kisaragi-mochi/stackchan-mcp/pull/192).
  Two coupled fixes ride along: (a) the `OpenAudioChannelInternal`
  failure-exit now clears `intentional_close_` and arms
  `ScheduleReconnect()` so a gateway-down boot (or any subsequent
  failed retry) continues to retry automatically instead of silently
  latching into a no-reconnect state — restoring the apparent intent
  of the constructor's reconnect-timer lambda, whose own redundant
  `ScheduleReconnect()` call is removed to prevent double-advancing
  `reconnect_interval_ms_` per failed retry; (b)
  `Application::CanEnterSleepMode()` now also blocks the legacy
  60-second `PowerSaveTimer` deep-sleep entry while a new
  `Protocol::IsTransportConnected()` virtual returns true, closing
  the regression in which a boot-time WS connect with
  `arm_audio_channel=false` would still trip the timer because
  `audio_channel_open_` stays false. The transport-state predicate
  is backed by a `std::atomic<bool> transport_connected_` flag
  updated at server-hello success / disconnect / prologue /
  destructor, avoiding the use-after-free race that would result
  from reading `websocket_` directly on `ESP_TIMER_TASK`. External
  reproduction confirmation by @tjkang. Closes
  [#169](https://github.com/kisaragi-mochi/stackchan-mcp/issues/169).

- Fixed: WebSocket was torn down on every user-initiated
  `CloseAudioChannel()` (touch in listening mode, audio session abort),
  making MCP control surfaces (LEDs, avatar, head movement, etc.)
  unreachable until the next wake / touch reopened the channel. The
  teardown is now skipped — the device transitions back to idle while
  the WebSocket stays connected for continued MCP control. Contributed
  via
  [PR #136](https://github.com/kisaragi-mochi/stackchan-mcp/pull/136).

- Fixed: gateway-driven `tts.start` / `listen.start` MCP messages were
  silently dropped after a user-initiated `CloseAudioChannel()`,
  because the audio-channel-state drop guard introduced alongside
  [#136](https://github.com/kisaragi-mochi/stackchan-mcp/pull/136)
  did not distinguish current-session messages from stale ones.
  Replaced the binary `audio_channel_open_` predicate with a
  `session_id` mismatch check: current-session messages flow through
  to drive the firmware state machine while stale messages from
  superseded WebSocket sessions remain blocked. Binary-frame gating
  now runs up-front via an early `kDeviceStateSpeaking` check,
  avoiding `BinaryProtocol2/3` header parse and `AudioStreamPacket`
  payload allocation on the closed-channel path. The public WebSocket
  protocol contract (`firmware/docs/websocket.md`,
  `firmware/docs/websocket_zh.md`) now requires a non-empty string
  `session_id` in the server hello. Carved-out follow-ups:
  [#190](https://github.com/kisaragi-mochi/stackchan-mcp/issues/190)
  (audio-operation-level identifier for same-session delayed
  messages),
  [#191](https://github.com/kisaragi-mochi/stackchan-mcp/issues/191)
  (fail-fast on invalid server hello). Closes
  [#187](https://github.com/kisaragi-mochi/stackchan-mcp/issues/187).

### Docs

- Corrected the stack-chan project attribution in `README.md` and
  `README.ja.md`. The hero blurb, the self-built-stack-chan note,
  and the "Related projects" entry previously credited the project
  to "Takawo-san" (mongonta0716 / Takao Akaki) and linked to a
  personal fork; the project originator is **Shinya Ishikawa**
  (ししかわ / 石川真也), with public release in 2021, and the
  canonical upstream is `stack-chan/stack-chan`. The "Related
  projects" section now also separately credits Takao Akaki
  (mongonta0716) via the `stack-chan/stackchan-arduino` entry,
  which is the implementation lineage actually referenced by this
  firmware. A new `Trademarks` / `商標` section is appended to
  both READMEs acknowledging that "StackChan" / "スタックチャン"
  is a registered trademark of Shinya Ishikawa. Closes
  [#184](https://github.com/kisaragi-mochi/stackchan-mcp/issues/184).


## [0.8.0] - 2026-05-19

### Gateway

- Added the `set_auto_torque_release(enabled, timeout_ms)` MCP tool
  exposure on the gateway, the runtime configuration surface for the
  firmware-side Phase 4 auto-torque-release feature
  ([#152](https://github.com/kisaragi-mochi/stackchan-mcp/issues/152)
  Phase 4). `timeout_ms` is clamped by the firmware to `500..600000`
  ms; the gateway forwards the request and returns the firmware's
  response including the `clamped` flag and the
  `torque_released_at_call` state. Refs
  [#168](https://github.com/kisaragi-mochi/stackchan-mcp/issues/168).

- Added the `set_servo_torque(yaw_enabled, pitch_enabled)` MCP tool
  exposure on the gateway. The tool is a per-axis SCS0009 torque
  toggle primitive originally introduced as a diagnostic probe for the
  Phase 4 design work but also useful as a standalone power-management
  primitive. The gateway forwards the request and returns the
  firmware's response including the `short_circuited` flag indicating
  whether the bus call was actually issued. Closes
  [#163](https://github.com/kisaragi-mochi/stackchan-mcp/issues/163).

- Added hardware-lane aware dispatch for ESP32 tool calls. Independent
  hardware lanes (servo, LED, avatar/display, screen, audio, camera,
  touch, status) now pipeline concurrently on the gateway side, while
  ordering within the same lane is preserved. The existing
  `ESP32Manager.call_tool()` API remains compatible. `tools/call`
  send-failure handling is also hardened: WebSocket send failures now
  mark the ESP32 connection disconnected and no longer leave
  unobserved pending future exceptions. Refs
  [#73](https://github.com/kisaragi-mochi/stackchan-mcp/issues/73)
  (firmware-side `tools/call` execution remains serialized by
  `Application::Schedule()`, so Issue #73 stays open as the
  firmware-side follow-up).


## [firmware-v1.7.0] - 2026-05-19

### Firmware

- Fixed: STROKE-triggered touch wobble previously commanded
  `target_pitch = 0` per step, forcing the SCS0009 pitch axis toward
  the lower mechanical end-stop (raw `pos ≈ 620`) on every touch. The
  wobble now preserves the pre-wobble pitch by reading
  `pitch_motion_.current_deg` (already protected by the active
  `motion_mutex_` hold at this point in `ServoWobbleStepAdvance()`);
  yaw continues to oscillate `±SERVO_WOBBLE_AMPLITUDE_DEG`. This
  eliminates the single-STROKE `#165` onset path that
  [#146](https://github.com/kisaragi-mochi/stackchan-mcp/pull/146)
  introduced by hardcoding the pitch target, which subsequently became
  reachable on every touch once
  [PR #173](https://github.com/kisaragi-mochi/stackchan-mcp/pull/173)
  made `auto_idle → reengagement → wobble` a routine cycle. On-device
  verification: single STROKE shows `target_deg=44` (pre-wobble pitch)
  across all four wobble steps; eight strokes in 60 s and a 60-min
  representative motion load each report zero `WritePos retries
  exhausted` events. Closes
  [#175](https://github.com/kisaragi-mochi/stackchan-mcp/issues/175).

- Added `set_auto_torque_release(enabled, timeout_ms)` and automatic
  SCS0009 torque release after motion idle timeout for #152 Phase 4.

- Fixed: mitigated #165 cumulative WritePos protection-mode exposure by
  reducing session-wide WritePos accumulation during idle periods.

- Added a `self.robot.set_servo_torque(yaw_enabled, pitch_enabled)`
  MCP tool that toggles SCS0009 torque on each axis independently via
  `ScsBus::EnableTorque(id, enable)`. Originally introduced as a
  diagnostic probe for the #152 Phase 4 auto-torque-release design,
  the tool also stands on its own as a power-management primitive.
  On disable, the firmware cancels any in-flight MotionDriver
  interpolation, marks the axis position unknown, bumps the per-axis
  freshness token (via `InvalidateAxisToken`), and cancels any
  in-flight wobble sequence before issuing the `EnableTorque` bus
  frame; this narrows the window in which a stale `Tick` snapshot
  could emit one last `WritePos`. On enable, the bus frame is the
  only side effect; re-anchoring `current_deg` is left to the caller
  (`get_head_angles` + a fresh `set_head_angles` is the documented
  pattern). Closes
  [#163](https://github.com/kisaragi-mochi/stackchan-mcp/issues/163).

- Fixed the `ServoDelegatedMotionDriver` Phase 0' / `set_servo_torque`
  cancellation boundary by adding an `InvalidateAxisToken(axis_id)`
  override that both bumps the per-axis `request_token` and clears the
  per-`AxisServo` private dispatch / retry state
  (`pending_dispatch_`, `dispatch_failures_`,
  `readmove_failures_`) atomically under the caller-held
  `motion_mutex_`. Without the private-state reset, a pre-reset
  `Stage()` could leave `pending_dispatch_=true`, causing the next
  `Update()` tick to issue a `WritePos` for the stale staged target
  even though the visible `AxisMotion` fields had been reset by
  Phase 0' or by the `set_servo_torque` disable path. The host
  interpolation path is unaffected (no equivalent private-state
  surface), so this PR completes the cancellation boundary on the
  delegated path. Closes
  [#160](https://github.com/kisaragi-mochi/stackchan-mcp/issues/160).

- Fixed a same-millisecond `StartMove` race in
  `HostInterpolationMotionDriver` by replacing the `move_start_ms`
  equality check used for `Tick()` write-back freshness with a
  per-driver monotonic `next_request_token_` counter. The
  `move_start_ms` field is sourced from
  `esp_timer_get_time() / 1000` (1 ms resolution), so two `StartMove`
  calls landing inside the same millisecond shared the guard value
  and a stale `Tick` snapshot could overwrite the newer move's state.
  The `next_request_token_` counter is incremented in `StartMove` and
  written into `AxisMotion::request_token` (a struct field that has
  existed since PR #154 / Phase 2 and was previously only consumed by
  `ServoDelegatedMotionDriver`). To preserve the freshness invariant
  across Phase 0' direct `AxisMotion` mutations, this PR also adds
  a new `MotionDriver::InvalidateAxisToken(axis_id)` hook with a
  base-class no-op default; `HostInterpolationMotionDriver` overrides
  it to bump the per-driver counter, and `InitializeServo()` Phase 0'
  calls the hook inside its existing `motion_mutex_` critical section
  after every direct `AxisMotion` mutation. `move_start_ms` is
  retained for its arithmetic role in `AdvanceAxisLinear`
  (`elapsed = now_ms - move_start_ms`); only its identity / freshness
  role is replaced. Closes
  [#158](https://github.com/kisaragi-mochi/stackchan-mcp/issues/158).

- #152 Phase 3 — replaced normal-runtime `HostInterpolationMotionDriver`
  linear interpolation with `smooth_ui_toolkit` spring physics
  (`AnimateValue` per axis, m5stack/StackChan-equivalent default spring,
  `duration_ms`-driven stiffness/damping mapping, and real-elapsed-time
  spring ticks). The default `CONFIG_STACKCHAN_SERVO_FEETECH=y` path now
  uses natural-spring host-side interpolation for MCP `move_head` and touch
  wobble; boot-time `InitializeServo()` slow climb remains on
  duration-bounded linear interpolation to avoid wake-up snap motion. The
  `CONFIG_STACKCHAN_SERVO_DELEGATED_MOTION=y` opt-in path is unchanged
  from Phase 2 / PR #154.

## [firmware-v1.6.0] - 2026-05-17

### Firmware

- Added a post-init `ReadPos` re-sync step ("Phase 0'") to
  `InitializeServo()` that re-reads the SCS0009 actual position after
  the boot-init `WriteHeadAngles` interpolation completes and
  overwrites `pitch_motion_.current_deg` / `yaw_motion_.current_deg`
  with the actual physical position. This eliminates the firmware-side
  / SCS0009-actual mismatch that the #138 safe-fallback intentionally
  leaves behind on the PMIC long-press OFF / ON boot path, where
  Phase 0's `WriteHeadAngles(0, 45, ...)` is a no-op of effect because
  `current_deg` was seeded equal to the target. Without Phase 0',
  `move_head(0, 45)` immediately after such a boot returned
  `pitch_motion_started: 0` (firmware sees `current_deg == target`, no
  interpolation starts), and `get_head_angles` returned the actual
  position (e.g. 38°) — a contradictory observation hard to attribute
  correctly without firmware-internals knowledge. Phase 0 is also now
  distance-aware: its duration is computed from the actual
  `current_deg → BOOT_INIT_*_DEG` delta at a new
  `BOOT_INIT_TARGET_DEG_PER_SEC = 15 °/s` cap, floored at
  `BOOT_INIT_MOVE_MS = 3000 ms` to keep the SCS0009 wake-up latency
  window covered. New `BOOT_INIT_TARGET_DEG_PER_SEC` constant is
  additive; existing `BOOT_INIT_YAW_DEG=0` / `BOOT_INIT_PITCH_DEG=45`
  semantics preserved. Closes
  [#141](https://github.com/kisaragi-mochi/stackchan-mcp/issues/141).

- Refactored `ServoDelegatedMotionDriver` (opt-in via
  `CONFIG_STACKCHAN_SERVO_DELEGATED_MOTION=y`) so that bus dispatch
  and `ReadMove` polling happen per-axis under a short-hold
  `scs_bus_mutex_`, removing the bundled two-axis critical section.
  This eliminates the necessary side of the residual hang trigger
  documented in PR #146 (two-axis simultaneous dispatch combined with
  pitch end-stop proximity or cumulative load). Internal `AxisServo`
  private nested class introduced; public `MotionDriver` interface
  unchanged. `HostInterpolationMotionDriver` (default Kconfig path)
  is byte-equivalent. (#152 Phase 2)

- Added [`smooth_ui_toolkit`](https://github.com/Forairaaaaa/smooth_ui_toolkit)
  v2.12.0 (MIT, Copyright (c) 2023 Forairaaaaa) as a git-submodule
  ESP-IDF component dependency under
  `firmware/components/smooth_ui_toolkit/`, wired into the main
  component via `PRIV_REQUIRES`. No source-level consumer yet; this
  stages the dependency for the upcoming motion-subsystem migration
  tracked in
  [#152](https://github.com/kisaragi-mochi/stackchan-mcp/issues/152)
  (Phase 1). Contributors building from source must run
  `git submodule update --init --recursive` after pulling.

- Added a `MotionDriver` abstraction for StackChan servo motion and an
  opt-in `CONFIG_STACKCHAN_SERVO_DELEGATED_MOTION` path that delegates
  move timing to the SCS0009 via single-shot `WritePos(..., time, 0)`
  commands plus `ReadMove()` polling, while keeping the existing
  host-interpolation path as the default fallback (default `n`). The
  MCP tool surface is unchanged. Real-device verification on
  M5Stack CoreS3 + SCS0009 ×2 shows the delegated path substantially
  mitigates the bus-hang surface historically tracked under
  [#100](https://github.com/kisaragi-mochi/stackchan-mcp/issues/100):
  single-axis large-angle reversals, two-axis moves with mid-range
  pitch from a clean state, and pitch-only large-angle reversals
  (including end-stop proximity) all complete cleanly. A residual hang
  trigger requiring two-axis simultaneous dispatch combined with either
  pitch end-stop proximity or cumulative session load remains;
  mitigations are split to
  [#147](https://github.com/kisaragi-mochi/stackchan-mcp/issues/147) /
  [#148](https://github.com/kisaragi-mochi/stackchan-mcp/issues/148) /
  [#149](https://github.com/kisaragi-mochi/stackchan-mcp/issues/149).
  A related boot-init `current_deg` mismatch corner case after PMIC
  OFF/ON is tracked under
  [#150](https://github.com/kisaragi-mochi/stackchan-mcp/issues/150).
  Default flip is deferred to a subsequent release after these
  mitigations land. The `position_unknown` sentinel detects and reports
  any residual trip on the firmware side; recovery still requires
  PMIC OFF/ON. Refs
  [#143](https://github.com/kisaragi-mochi/stackchan-mcp/issues/143).

## [firmware-v1.5.0] - 2026-05-16

### Firmware

- Added a boot-time snap-suppress hold to `InitializeServo()` to
  mitigate the [#121](https://github.com/kisaragi-mochi/stackchan-mcp/issues/121)
  Problem 1 "downward drop on power-on" symptom. Immediately after the
  existing pre-init `ReadPos` diagnostic, the firmware now issues a
  `WritePos(id, current_pos, time=0, speed=0)` per servo, which the
  SCS0009 treats as a new target equal to its current position and uses
  to truncate any in-progress "snap-to-last-target" motion. Background:
  the SCS0009 retains its commanded set-point across power cycles
  (Hypothesis 1 in #121, confirmed by the firmware-v1.4.1 clean-install
  reproduction in which `Boot pre-init ReadPos` still matched the
  pre-power-off pose exactly after a full NVS reset on the ESP32 side,
  demonstrating the set-point lives in the servo itself). When `VM_EN`
  asserts at hardware power-on the servo restores torque and snaps
  toward that retained target before any firmware-side speed limiting
  can apply, audible as a mechanical end-stop impact when the previous
  session ended near `pitch=0°`. Efficacy is observable in the serial
  log via new `Boot snap-suppress yaw/pitch hold(pos=...): r=...`
  lines; if `ReadPos` already captured an end-stop position the hold is
  a no-op for that boot and a deeper fix (e.g. firmware-controlled
  `VM_EN` sequencing through the PY32 IO-expander) would be required,
  tracked separately. The pitch hold is additionally gated on the
  `ReadPos` raw value falling inside the same `SAFE_PITCH_MIN..
  SAFE_PITCH_MAX` range as every other pitch servo-write boundary in
  the firmware: out-of-range reads (e.g. the head was hand-pushed past
  an end-stop pre-boot, or the previous session's set-point fell
  outside the safe range) skip the hold and let the subsequent
  interpolating boot-init climb to `(yaw=0°, pitch=45°)` drive the
  head back into the safe range through the existing speed-limited
  path, instead of pinning the servo against an out-of-range raw
  position. Refs
  [#121](https://github.com/kisaragi-mochi/stackchan-mcp/issues/121)
  Problem 1.

- Extended the boot-time snap-suppress hold added for #121 Problem 1
  (PR #137) so that it actually fires on the PMIC long-press OFF / ON
  path, by retrying the pre-hold `ReadPos` long enough to absorb the
  SCS0009 `~200 ms` startup latency after `VM_EN` HIGH. Each `ReadPos`
  in `InitializeServo()` is now attempted up to 5 times at 50 ms
  intervals (250 ms total budget per axis), well above the observed
  wake-up latency window. The `Boot pre-init ReadPos` diagnostic line
  now includes the attempt count taken
  (`yaw_raw=N (attempts=K) pitch_raw=N (attempts=K)`). If all retries
  still fail (e.g. a genuine SCS0009 bus hang per #100), the firmware
  seeds `pitch_motion_.current_deg` with `BOOT_INIT_PITCH_DEG` (45°)
  instead of leaving the struct-default `current_deg=0`, so the
  subsequent boot-init `WriteHeadAngles(0, 45, 4000)` interpolation
  becomes a near-no-op rather than walking `WritePos` calls upward
  from `pos=620` (the lower mechanical end-stop) through
  end-stop-adjacent positions. The `BOOT_INIT_YAW_DEG` /
  `BOOT_INIT_PITCH_DEG` / `BOOT_INIT_MOVE_MS` constants are promoted
  from local block scope to class-level `static constexpr` so the
  safe-fallback branch can reference them. Closes
  [#138](https://github.com/kisaragi-mochi/stackchan-mcp/issues/138).
  Refs
  [#121](https://github.com/kisaragi-mochi/stackchan-mcp/issues/121)
  Problem 1.


- Fixed a missing trailing comma in
  `firmware/main/boards/freenove-esp32s3-display-2.8-lcd/config.json`
  that caused `release.py` to fail to parse the file and silently skip
  the `sdkconfig_append` entries for the
  `freenove-esp32s3-display-2.8-lcd` board variant. The variant builds
  now pick up `CONFIG_LANGUAGE_EN_US=y`,
  `CONFIG_SR_WN_WN9S_HIESP=y`, and `CONFIG_SR_WN_WN9_HIESP=y` as
  intended, and the spurious `[ERROR] Failed to parse ...` line is no
  longer printed during any `release.py` invocation. The default
  `release.py stackchan` build, which only targets the `stackchan`
  board, is unaffected. Closes
  [#113](https://github.com/kisaragi-mochi/stackchan-mcp/issues/113).

- `release.py` now masks `CONFIG_DEFAULT_WEBSOCKET_TOKEN` in its
  summary stdout so build logs are safe to paste into Issues / PRs
  without leaking a personal token. The token is still applied to
  the build itself; this change is purely build-log hygiene. Closes
  [#131](https://github.com/kisaragi-mochi/stackchan-mcp/issues/131).

## [0.7.0] - 2026-05-14

### Gateway

- `listen()` now accepts optional visual/motion feedback arguments:
  `motion="face-only"` shows the `thinking` avatar during capture and
  restores `idle` at the end, while `motion="look-up"` preserves yaw,
  tilts pitch to `look_up_pitch` (validated to 5..85 degrees), shows
  `thinking`, and holds the pose on success so the caller's response
  can continue from the attentive posture. The default
  `motion="none"` preserves the existing behavior. Refs #96.

- `move_head` MCP tool now constrains `pitch` to `5..85` — the
  M5Stack-recommended operating range. Both the `inputSchema`
  (`minimum: 5`, `maximum: 85` for `pitch`; `minimum: -90`, `maximum: 90`
  for `yaw`) and the gateway `call_tool` handler enforce the bound as
  belt-and-suspenders. The tool description now references
  `set_head_angles` for callers that genuinely need the wider firmware
  hard clamp (`0..88`). This also refuses `move_head(yaw=0, pitch=0)`
  and other below-`5°` pitch requests at the MCP boundary, so an
  LLM-driven agent cannot trigger the SCS0009 servo bus hang state
  tracked in
  [#100](https://github.com/kisaragi-mochi/stackchan-mcp/issues/100)
  from a default pose-reset call. See README "Y-axis (pitch) safe
  range — two-tier guard" for the gateway-side restrictive vs
  firmware-side permissive policy contrast, and the comment thread on
  [#99](https://github.com/kisaragi-mochi/stackchan-mcp/issues/99) /
  [#100](https://github.com/kisaragi-mochi/stackchan-mcp/issues/100)
  for the on-device reproduction (2026-05-14). Closes
  [#109](https://github.com/kisaragi-mochi/stackchan-mcp/issues/109).


## [firmware-v1.4.1] - 2026-05-14

### Firmware

- Fixed user-configured WebSocket gateway URLs (e.g.
  `ws://192.168.x.y:8765`) being silently overwritten on every boot by
  the upstream xiaozhi OTA-config response. `Ota::CheckVersion()` still
  runs (firmware-version / activation / server-time / MQTT paths are
  unchanged), but the `websocket` section of the response is no longer
  written back into NVS by default. A new Kconfig option
  `CONFIG_DISABLE_OTA_WEBSOCKET_CONFIG` (default `y`) gates this
  behavior; setting it to `n` restores the original
  xiaozhi-esp32 NVS overwrite path. The misleading comment in
  `WebsocketProtocol::OpenAudioChannelInternal()` that claimed the
  OTA-config path was already disabled has been corrected to reflect
  the actual gating. Closes
  [#110](https://github.com/kisaragi-mochi/stackchan-mcp/issues/110).

- The firmware now actively positions the head at a fall-safe neutral
  pose (`yaw=0°`, `pitch=45°`) at the end of `InitializeServo()`, before
  any MCP command can arrive. Previously the head retained whatever
  angle it was left at on power-down, which could include end-stop
  positions (e.g. `pitch=0°`) that triggered the SCS0009 bus hang
  documented in
  [#100](https://github.com/kisaragi-mochi/stackchan-mcp/issues/100)
  on the first user-driven motion. The new boot-time positioning uses
  the existing interpolating `WriteHeadAngles` path with a 1-second
  move duration plus a 100 ms settle delay, mirroring the `goHome()`
  pattern in `m5stack/StackChan` and the timing established in
  `mongonta0716/stackchan-arduino`. Existing pitch guards (`0..88`
  hard clamp / `5..85` recommended range) continue to apply
  unchanged. Implements
  [#99](https://github.com/kisaragi-mochi/stackchan-mcp/issues/99)
  Option C and the boot-init aspect of
  [#100](https://github.com/kisaragi-mochi/stackchan-mcp/issues/100)
  direction E. Refs
  [#115](https://github.com/kisaragi-mochi/stackchan-mcp/issues/115).

- Improved `get_head_angles` MCP-tool diagnostics so that transient
  `ReadPos` failures can be distinguished from a genuine SCS0009 bus
  hang. The handler now retries `ReadPos` up to three times (50 ms
  inter-attempt delay) per servo ID while holding `scs_bus_mutex_`
  across the whole sequence. The success-path JSON output
  (`{"yaw":N,"pitch":N}`) is unchanged; on persistent failure the tool
  now returns
  `{"yaw":null,"pitch":null,"error":"ReadPos failed ...","servo_ok":bool,"yaw_attempts":N,"pitch_attempts":N}`
  instead of the previous sentinel `{"yaw":-144,"pitch":-194}` (the
  `-1` return from `ReadPos` run through the same
  `(pos-zero) * 5 / 16` degree-conversion math as a valid raw position,
  which was indistinguishable from a hang at the MCP layer and
  contributed to the hang judgments recorded in
  [#1](https://github.com/kisaragi-mochi/stackchan-mcp/issues/1) /
  [#100](https://github.com/kisaragi-mochi/stackchan-mcp/issues/100) /
  [#118](https://github.com/kisaragi-mochi/stackchan-mcp/issues/118)).
  The serial-log line is also expanded to include `servo_ok`, raw
  `ReadPos` values, and attempt counts. As a further investigation
  aid, `InitializeServo()` now logs pre- and post-init `ReadPos` raw
  values and tick timestamps around the boot-init `WriteHeadAngles`
  call, making the "unintended downward drop on power-on" investigation
  ([#121](https://github.com/kisaragi-mochi/stackchan-mcp/issues/121))
  data-driven via the serial log. Refs
  [#123](https://github.com/kisaragi-mochi/stackchan-mcp/issues/123).

- The boot-time `WriteHeadAngles` interpolated move added in #115 /
  PR #117 now runs over 4 seconds instead of 1, dropping the
  effective angular speed for the post-power-on climb to the
  fall-safe neutral pose from approximately 45°/s to approximately
  11°/s. On-device feedback identified the original 1-second
  duration as startling ("ブルンっ" / audible servo stress) on the
  CoreS3 + SCS0009 hardware. The move is otherwise unchanged — same
  target (`yaw=0°`, `pitch=45°`), same path through
  `WriteHeadAngles` / the `servo_motion` task, same 100 ms
  post-settle vTaskDelay margin (so total boot-init now takes about
  4.1 seconds instead of 1.1 seconds before the first MCP command
  can arrive). Refs
  [#121](https://github.com/kisaragi-mochi/stackchan-mcp/issues/121)
  Problem 2 (climb speed); the separate "unintended downward drop on
  power-on" (#121 Problem 1 / hypotheses 1–3) remains under
  investigation and is unaffected by this change.

## [0.6.0] - 2026-05-12

### Added

- Phase 4 STT — gateway-side `listen(duration_ms?, engine?, language?,
  model?)` MCP tool. The gateway puts the device firmware into
  listening mode over the existing WebSocket, buffers the Opus frames
  the device streams up during the capture window, then decodes and
  transcribes them through a registered STT engine. The default
  engine is **faster-whisper** (local, MIT-licensed, runs on CPU);
  the **OpenAI Whisper API** is available as an alternative for
  setups without local compute. Install with
  `pip install stackchan-mcp[stt-faster-whisper]` (or `[stt-openai]`)
  — the `[stt]` base extra pulls in `opuslib` for inbound frame
  decoding. The framework is engine-agnostic (`stt.STTEngine` ABC +
  `stt.EngineRegistry`, symmetric to the existing `tts` package), so
  additional engines can be added in follow-up PRs without touching
  the orchestration pipeline. Configure faster-whisper with
  `STACKCHAN_FASTER_WHISPER_MODEL` (default `base`), `_DEVICE`
  (default `cpu`), and `_COMPUTE_TYPE` (default `int8`); the OpenAI
  engine reads `OPENAI_API_KEY` plus the optional
  `STACKCHAN_OPENAI_WHISPER_MODEL` (default `whisper-1`). Requires a
  paired firmware update — see the Firmware section below. Refs #91.

### Firmware

> The firmware changes below were released through the dedicated firmware
> release stream as `firmware-v1.0.0` (2026-05-10), `firmware-v1.1.0`
> (2026-05-10), `firmware-v1.2.0` (2026-05-11), and `firmware-v1.3.0`
> (paired with this gateway release — contains the server-driven
> listening trigger that the new `listen()` MCP tool depends on).
> Prebuilt binaries (`merged-binary.bin` / `xiaozhi.bin` /
> `v*_stackchan.zip`) for each tag are attached to the corresponding
> GitHub release:
> https://github.com/kisaragi-mochi/stackchan-mcp/releases.
> PyPI users running pre-v1.3.0 firmware can still upgrade to
> `stackchan-mcp` 0.6.0 — only the new `listen()` MCP tool requires the
> paired firmware update; the existing `say()` and other tools continue
> to work against older firmware.

- **Server-driven listening trigger** (paired with the new
  `listen()` MCP tool above, Issue #91). The firmware's
  `Application::OnIncomingJson` handler now accepts inbound
  `{"type":"listen","state":"start"|"stop"}` messages from the
  gateway and dispatches them to `Application::StartListening` /
  `StopListening`. The wire format mirrors the existing device→gateway
  `Protocol::SendStartListening` notification in the reverse
  direction; the upstream 78/xiaozhi-esp32 protocol has no inbound
  listen type today, so this extension is additive and does not
  collide with anything upstream. The `mode` field is parsed on
  `state="start"` but currently ignored — `HandleStartListeningEvent`
  unconditionally enters `kListeningModeManualStop`, which is also
  the right behaviour for gateway-driven capture (the gateway
  controls the stop boundary explicitly). Threading `auto` /
  `realtime` mode through is a follow-up. Refs #91.
- **TTS lip-sync (state-driven)**: drive avatar mouth animation while
  the gateway is speaking. The firmware now reacts to the
  `tts.start` / `tts.stop` JSON notifications introduced in #75 (Issue
  #70 PR2) and cycles the mouth shape through `closed → half → open →
  half` on a fixed 150 ms cadence for the lifetime of each utterance,
  snapping back to `closed` at stop. Autonomous blink is paused while
  active (same Phase 2 trade-off as the existing `set_mouth_sequence`
  task: a blink ending would otherwise restore the full-face image
  and overwrite the mouth overlay) and restored at stop based on
  `blink_desired_` so a `set_blink` issued mid-playback is honoured.
  Coexists with user-issued `set_mouth` / `set_mouth_sequence` calls
  by yielding the current frame when `mouth_seq_active_` is true; the
  user-issued sequence wins until it completes, then lip-sync resumes
  on the next tick. Wired through a new no-op `Board::OnTtsStart` /
  `OnTtsStop` hook so non-stackchan boards are unaffected. The (B)
  audio-envelope-driven follow-up proposed in the issue will be
  tracked separately. Closes #76. Refs #70, #75.
- **Default servo driver switched to MIT FeetechScs** (Phase A of the
  GPL → MIT firmware migration tracked in #79). The opt-in MIT driver
  added in #82 is now the build default for the canonical build path
  (`firmware/scripts/release.py stackchan`), which now appends
  `CONFIG_STACKCHAN_SERVO_FEETECH=y` to the per-board `sdkconfig` so
  the selection is enforced regardless of any pre-existing
  `firmware/sdkconfig` left in the workspace. Builds produced this way
  exclude the GPL-3.0 SCServo_lib sources from the linked binary —
  i.e. the firmware binary is MIT-licensed end-to-end. Equivalence
  with SCSCL was validated on M5Stack CoreS3 + SCS0009 x2 in #82.

  **Migration note for users with an existing `firmware/sdkconfig`:**
  ESP-IDF persists Kconfig choices into `firmware/sdkconfig`, and a
  Kconfig `default` change does not retroactively rewrite that file.
  This release works around that by enforcing the choice at the
  `release.py` layer (`sdkconfig_append`); rebuilding via
  `release.py stackchan` produces an MIT default binary even on a
  workspace that previously selected SCSCL. If you build by directly
  invoking `idf.py` instead and have an existing `sdkconfig`, you may
  need to run `idf.py menuconfig` (or delete `firmware/sdkconfig`) to
  pick up the new default.

  **Opting back into the GPL fallback:** the GPL-3.0 SCServo_lib
  sources remain in-tree. To build against them, add
  `CONFIG_STACKCHAN_SERVO_SCSCL=y` to `firmware/sdkconfig.defaults.local`
  (which `release.py` merges in *after* `sdkconfig_append`, so it wins
  over the FEETECH default).

  Phase B (removal of the SCServo_lib sources, fully MIT-only
  firmware) is gated on a multi-week observation period in #79 closing
  without regressions. Please open an issue referencing #79 if you
  observe any regression after rebuilding so the migration can be held
  or rolled back. Refs #79.
- `firmware/scripts/release.py` no longer **skips** the build when
  `releases/v{PROJECT_VER}_{board}.zip` already exists. `PROJECT_VER`
  is pinned to the upstream xiaozhi-esp32 firmware version
  (currently `2.2.6`) and is not bumped per stackchan-mcp change, so
  the previous skip behaviour silently let an old artifact survive a
  rebuild invocation — including across license-sensitive
  configuration changes such as the FEETECH/SCSCL servo driver swap
  above. Existing `releases/v2.2.6_<board>.zip` files are now
  automatically replaced by a fresh build (`zip_bin` already unlinks
  before writing). Manual `rm -rf firmware/releases/v2.2.6_*.zip`
  before invoking `release.py` is no longer required. Refs #79.
- Add opt-in MIT-licensed servo driver alternative
  (`firmware/components/feetech_scs/`, vendored from
  [necobit/feetech_scs_esp_idf](https://github.com/necobit/feetech_scs_esp_idf)
  at commit `38a91984`). Build with Kconfig
  `CONFIG_STACKCHAN_SERVO_FEETECH=y` to exclude the GPL-3.0 SCServo_lib
  sources and produce a fully MIT-licensed firmware binary. (Promoted
  to default in the entry above.) Refs #79.
- **Hardware safety**: clamp `set_head_angles` pitch parameter to a
  hardware-safe sub-range (`0..+30°`) to prevent driving the SCS0009 servo
  into its mechanical end-stop. M5Stack docs explicitly warn that operating
  the Y-axis outside the recommended range may cause servo stall and
  permanent damage; on the CoreS3 + SCS0009 hardware this firmware targets,
  the mechanical end-stop sits at approximately `pitch=-1°` (validated on
  a real unit during #79). The MCP property declaration keeps the
  `-30..+30°` numerical range for backward compatibility, but the handler
  silently raises sub-zero requests with an `ESP_LOGW` warning. README
  gains a new "Hardware safety notes" section. Refs #80.


## [0.5.0] - 2026-05-10

### Added

- Phase 4 TTS — gateway-side `say(text, voice?, speaker_id?,
  reference_audio?)` MCP tool. The gateway synthesises speech via a
  registered TTS engine, encodes the result to Opus (16 kHz mono,
  60 ms frames), and pushes the frames to the device over the existing
  WebSocket binary channel. **No firmware changes are required**: the
  device's WebSocket protocol already accepts Opus payloads as binary
  frames. The default engine is **VOICEVOX**, which runs as a separate
  HTTP service (the official `voicevox/voicevox_engine` Docker image is
  the recommended setup), so VOICEVOX's LGPL-3.0 license stays scoped
  to the engine process and does not affect the gateway. Install with
  `pip install stackchan-mcp[tts]` (adds `httpx` and `opuslib`); the
  `[tts-voicevox]` extra is provided as an intent-declaring alias.
  Configure with `STACKCHAN_VOICEVOX_URL` (default
  `http://127.0.0.1:50021`) and `STACKCHAN_VOICEVOX_DEFAULT_SPEAKER`
  (default `3`, Zundamon normal). The framework is engine-agnostic
  (`tts.TTSEngine` ABC + `tts.EngineRegistry`), so additional engines —
  e.g. Irodori-TTS for zero-shot voice cloning — can be added in
  follow-up PRs without touching the orchestration pipeline. Refs #70.
- New MCP tools to drive the 12× WS2812C RGB LEDs on the StackChan
  base: `set_led(index, r, g, b)`, `set_all_leds(r, g, b)`,
  `set_leds(colors)` (batch, single I2C burst for animations), and
  `clear_leds()`. The strip is wired to the PY32L020 IO expander on
  expander pin 13 — not an ESP32 GPIO — so the firmware extends the
  existing `Py32IoExpander` helper with `SetDriveMode`, `SetLedCount`,
  `SetLedColor` (RGB888 → RGB565 packing), `SetLedData` (burst write),
  and `RefreshLeds` (RMW preserves the count nibble alongside the
  bit-6 latch trigger), matching the M5 BSP's
  `PY32IOExpander_Class.cpp`. `InitializeIOExpander` configures pin 13
  as push-pull output with pull-up, sets the LED count to 12, waits
  the M5-prescribed 200 ms before the first refresh, then clears the
  strip. The on-device tools (`self.led.set_color`, `self.led.set_all`,
  `self.led.set_many`, `self.led.clear`) all latch implicitly so each
  call is WYSIWYG; the gateway re-packs the Python `colors` list as a
  JSON string for `set_many` since the device-side MCP property layer
  has only scalar types. `set_many` validates every entry (including
  a `cJSON_IsNumber` guard so non-number elements like `"255"` or
  `null` no longer silently coerce to 0) before any I2C write, so
  malformed input cannot leave the strip in a partially-mutated
  state. All four tools no-op cleanly with an `available=false`
  reply when the PY32 init failed, so a flaky expander does not
  cascade into errors.


## [0.4.0] - 2026-05-09

### Firmware

- Fixed: WebSocket auto-reconnect now triggers on any post-handshake
  server- or network-initiated disconnect — gateway crashes, TLS-layer
  resets, and gateway configurations that tear the WebSocket session
  down after the handshake. Previously the firmware logged the
  disconnect, returned to `idle`, and stayed there until a hard reset
  or user interaction; the reconnect path introduced in PR #35 was
  effectively suppressed for these cases. Real-device tracing (CoreS3,
  TLS-terminated gateway) showed that the original global atomic
  `auto_reconnect_enabled_` flag was being cleared by an *unrelated*
  user-initiated path (`HandleToggleChatEvent → CloseAudioChannel`,
  reachable via a brief tap on the FT6336 LCD touch panel while the
  device was in `listening`) running on the main task between handshake
  completion and the `OnDisconnected` lambda firing on the WS task —
  silently disarming the reconnect even when the underlying close was
  not user-initiated. The fix replaces the global atomic flag with a
  per-socket `shared_ptr<std::atomic<bool>>` (`notify_disconnect`)
  whose lifetime is tied to the websocket itself: each candidate in
  `OpenAudioChannelInternal()` creates its own token, `ParseServerHello`
  flips it to `true` the moment the server hello arrives (before
  setting the wait bit, so a near-simultaneous close still observes an
  armed flag), and any path that intentionally tears down *that
  specific* socket (`CloseAudioChannel`, the destructive prologue of
  `OpenAudioChannelInternal`, or the destructor) flips it back to
  `false` synchronously before invoking `websocket_.reset()`. The
  lambda's early-return guard short-circuits if and only if the
  firmware itself wanted the close, while every server- or
  network-initiated disconnect falls through to `ScheduleReconnect()`.
  A separate `intentional_close_` atomic re-checks intent on the main
  task right before the deferred reconnect job runs, so a reconnect
  enqueued via `Application::Schedule()` before `CloseAudioChannel()`
  ran cannot reopen the channel against the user's intent (the
  `esp_timer_stop()` call alone cannot cancel work the timer has
  already re-posted). The `esp_timer_create` and `esp_timer_start_once`
  return values are now inspected and logged on failure, and
  `esp_timer_stop()` warnings other than `ESP_ERR_INVALID_STATE` are
  surfaced. ([#61])

[#61]: https://github.com/kisaragi-mochi/stackchan-mcp/issues/61

### Added

- New `set_mouth_sequence` MCP tool: queue a list of
  `{shape, duration_ms}` steps and play it on the device locally so a
  TTS-driven caller can ship one MCP call per utterance instead of N
  back-to-back `set_mouth` calls (which suffer per-step WebSocket RTT
  jitter). The gateway exposes a proper array schema with `shape`
  constrained to `closed | half | open | e | u` and `duration_ms` to
  10..10000 ms; sequences are 1..256 steps. Because the ESP32 MCP
  Property type system only supports string/integer/boolean, the
  gateway serialises `steps` to a JSON string under `steps_json` and
  the firmware decodes it via cJSON; this is an internal wire detail
  hidden from MCP clients. Validation is atomic — if any step is
  malformed the whole call is rejected and nothing is queued (no
  half-played sequences). Calling `set_mouth`, `set_avatar`, or
  `set_mouth_sequence` again interrupts the in-flight sequence and
  also clears any pending-but-not-yet-started sequence, so a
  `set_mouth("closed")` issued in the brief window between
  `set_mouth_sequence` returning and the playback task waking up
  still wins. Each preempt also bumps a generation token that the
  playback task re-checks before every frame draw, eliminating the
  small race where a stale mouth frame could otherwise be drawn
  after a newer command had already returned to the caller. A
  separate `cancel_mouth_sequence` tool is intentionally not added —
  `set_mouth("closed")` doubles as the cancellation path, keeping
  the MCP surface minimal. Autonomous blink is paused during
  playback because the blink state machine ends by restoring the
  last full-face image, which would otherwise overwrite the active
  mouth overlay; blink is resumed when the sequence finishes (or is
  interrupted) by reading the user's most recent `set_blink` intent
  rather than a snapshot taken at sequence start, so a `set_blink`
  call issued mid-sequence is honoured (such a call returns `ok`
  with `deferred: true` and applies the moment the sequence ends).
  Note: like `set_mouth`, the final mouth shape can also be replaced
  by the resting face once an autonomous blink fires after the
  sequence — this is the same Phase 2 trade-off (the blink state
  machine ends by repainting the full face). Callers that need a
  non-closed final shape to persist visually should disable blink
  with `set_blink(false)` before the sequence; a follow-up to make
  blink composable with mouth overlays is tracked separately. The final shape is held after the sequence finishes
  so callers can compose with future expression-style use cases;
  append a `{"shape": "closed", "duration_ms": ...}` step if you want
  the mouth to close at the end. Designed to compose with a future
  TTS pipeline (caller pre-computes shapes from phonemes / aeneas
  alignment / mora timing and ships the whole sequence in one call).
  Requires a firmware update. ([#5])
- The on-device WiFi configuration UI now also exposes a **Fallback
  Gateway URL** field and a **Gateway Token** field on the **Advanced**
  tab, alongside the existing WebSocket Gateway URL field. The values
  are persisted to the `websocket` NVS namespace as
  `websocket.fallback_url` and `websocket.token` — the same keys the
  firmware connection logic reads on the next boot. End users running a
  pre-built firmware can now configure the full primary + fallback +
  bearer-token gateway profile from `http://192.168.4.1` without
  rebuilding from source. Token handling is hardened against the
  unauthenticated WiFi config AP: the token value is never returned by
  the configuration GET endpoint (only an "is set" boolean), is
  rendered as a password input, and is redacted from the per-submit
  save log. Submitting the form with the token field left blank keeps
  the existing token; typing a new value updates it; ❌ writes an empty
  string to NVS so the firmware falls back to the build-time
  `CONFIG_DEFAULT_WEBSOCKET_TOKEN` on the next boot — which disables
  auth on stock builds where no Kconfig default is set, but reverts to
  the bundled default on builds that ship one. ([#43])

[#5]: https://github.com/kisaragi-mochi/stackchan-mcp/issues/5
[#43]: https://github.com/kisaragi-mochi/stackchan-mcp/issues/43


## [0.3.0] - 2026-05-08

### Added

- `stackchan-mcp` CLI now supports `--help` / `-h` and `--version` /
  `-V` flags. `--help` prints usage and the supported environment
  variables (`STACKCHAN_TOKEN`, `VISION_URL`, `VISION_HOST`,
  `VISION_TOKEN`, `HOST`, `WS_PORT`, `CAPTURE_PORT`) plus pointers to
  the in-tree READMEs, and exits without binding any ports.
  `--version` prints the installed package version. End users running
  `pipx install stackchan-mcp` can now confirm the install and check
  basic usage without starting a server. ([#52], [#53])
- `stackchan-mcp --check` runs a non-destructive preflight and exits
  without entering the stdio MCP loop. It loads `.env`, reports
  configuration with secrets redacted (`STACKCHAN_TOKEN`, `VISION_URL`
  derived from `VISION_HOST` when not set explicitly, `VISION_TOKEN`),
  probes the WebSocket and capture ports (`HOST:WS_PORT`,
  `HOST:CAPTURE_PORT`) via a non-blocking `bind()`, and best-effort
  reports the holding process via `lsof` when a port is in use. Exit
  status is `0` if ready, non-zero with an issue count when at least
  one blocking problem is detected. Live device connectivity probing
  is intentionally out of scope. ([#54])

### Changed

- `stackchan_mcp.__version__` is now resolved from installed package
  metadata (`importlib.metadata.version("stackchan-mcp")`) instead of
  a hard-coded literal, so the value tracks `gateway/pyproject.toml`
  automatically across releases.

[#52]: https://github.com/kisaragi-mochi/stackchan-mcp/issues/52
[#53]: https://github.com/kisaragi-mochi/stackchan-mcp/issues/53
[#54]: https://github.com/kisaragi-mochi/stackchan-mcp/issues/54


## [0.2.0] - 2026-05-08

### Added

- `set_avatar` now accepts `"off"` as a face value. When called with
  `"off"`, the avatar layer is hidden and autonomous blinking is
  disabled so the underlying xiaozhi-esp32 screens (WiFi config UI,
  OTA, settings) become visible on the LCD without erasing NVS.
  Calling `set_avatar` with any other face brings the avatar back and
  restores the previous blink state automatically. ([#3])
- The on-device WiFi configuration UI now exposes a **WebSocket
  Gateway URL** field on the **Advanced** tab. The value is persisted
  to the `websocket` NVS namespace (`websocket.url`), which is the
  same key the firmware connection logic reads on the next boot. End
  users running a pre-built firmware can now point a fresh device at
  their stackchan-mcp gateway from `http://192.168.4.1` without
  rebuilding from source. The upstream `78/esp-wifi-connect` managed
  component is kept in `firmware/components/78__esp-wifi-connect/` as
  a project-level component override so the patch is explicit and
  versioned in this repository. ([#25])

[#3]: https://github.com/kisaragi-mochi/stackchan-mcp/issues/3
[#25]: https://github.com/kisaragi-mochi/stackchan-mcp/issues/25


## [0.1.0] - 2026-05-07

Initial PyPI release of the gateway. End users can now install the MCP
server without cloning the monorepo:

```bash
pipx install stackchan-mcp
# or
uv tool install stackchan-mcp
```

### Added

- Publish the gateway to PyPI as `stackchan-mcp`. A single
  `stackchan-mcp` console script starts the gateway. ([#11], [#46])
- Tag-driven publish workflow (`.github/workflows/publish.yml`) using
  PyPI Trusted Publishing. The workflow refuses to publish unless the
  tag commit is on `origin/main`, the tag has a `v` prefix and matches
  `gateway/pyproject.toml` after PEP 440 normalization, the version is
  not a PEP 440 local version, and `uv run ruff check .` plus
  `uv run pytest` succeed inside `gateway/`. ([#46])
- `workflow_dispatch` dry-run support for `publish.yml` so maintainers
  can verify lint, test, and build without cutting a tag; the publish
  job is gated on `push` so manual runs cannot release. ([#47])
- Bundle the MIT `LICENSE` in both the published wheel and sdist via
  `license-files = ["LICENSE"]` (PEP 639). ([#46])

### Changed

- Split the gateway entry point into `stackchan_mcp.cli:main` so that
  `import stackchan_mcp` is side-effect-free (no `load_dotenv()` or
  `logging.basicConfig()` at import time). `python -m stackchan_mcp`
  continues to work through a thin re-export in `__main__.py`. ([#46])

### Fixed

- Pin `astral-sh/setup-uv` to a full `vX.Y.Z` tag (`v8.1.0`) in the
  publish workflow. Starting with v8 the upstream ships immutable
  releases only and does not maintain a moving `@v8` major-version
  alias, so the previous floating pin no longer resolved. ([#47])


[Unreleased]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.21.0...HEAD
[0.21.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.20.0...v0.21.0
[0.20.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.19.0...v0.20.0
[firmware-v1.18.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.17.0...firmware-v1.18.0
[0.19.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.18.0...v0.19.0
[0.18.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.17.0...v0.18.0
[firmware-v1.17.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.16.0...firmware-v1.17.0
[0.17.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.16.0...v0.17.0
[firmware-v1.16.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.15.0...firmware-v1.16.0
[0.16.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.15.0...v0.16.0
[firmware-v1.15.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.14.0...firmware-v1.15.0
[0.15.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.14.0...v0.15.0
[firmware-v1.14.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.13.1...firmware-v1.14.0
[firmware-v1.13.1]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.13.0...firmware-v1.13.1
[0.14.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.12.0...v0.13.0
[firmware-v1.13.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.12.0...firmware-v1.13.0
[0.12.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.11.0...v0.12.0
[firmware-v1.12.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.11.0...firmware-v1.12.0
[0.11.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.10.0...v0.11.0
[firmware-v1.11.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.10.0...firmware-v1.11.0
[0.10.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.9.1...v0.10.0
[firmware-v1.10.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.9.0...firmware-v1.10.0
[0.9.1]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.8.0...v0.9.0
[firmware-v1.9.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.8.0...firmware-v1.9.0
[firmware-v1.8.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.7.0...firmware-v1.8.0
[0.8.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.7.0...v0.8.0
[firmware-v1.7.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.6.0...firmware-v1.7.0
[firmware-v1.6.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.5.0...firmware-v1.6.0
[firmware-v1.5.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.4.1...firmware-v1.5.0
[0.7.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.6.0...v0.7.0
[firmware-v1.4.1]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.3.0...firmware-v1.4.1
[0.6.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/v0.5.0...v0.6.0
[firmware-v1.3.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.2.0...firmware-v1.3.0
[firmware-v1.2.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.1.0...firmware-v1.2.0
[firmware-v1.1.0]: https://github.com/kisaragi-mochi/stackchan-mcp/compare/firmware-v1.0.0...firmware-v1.1.0
[firmware-v1.0.0]: https://github.com/kisaragi-mochi/stackchan-mcp/releases/tag/firmware-v1.0.0
[0.5.0]: https://github.com/kisaragi-mochi/stackchan-mcp/releases/tag/v0.5.0
[0.4.0]: https://github.com/kisaragi-mochi/stackchan-mcp/releases/tag/v0.4.0
[0.3.0]: https://github.com/kisaragi-mochi/stackchan-mcp/releases/tag/v0.3.0
[0.2.0]: https://github.com/kisaragi-mochi/stackchan-mcp/releases/tag/v0.2.0
[0.1.0]: https://github.com/kisaragi-mochi/stackchan-mcp/releases/tag/v0.1.0

[#11]: https://github.com/kisaragi-mochi/stackchan-mcp/issues/11
[#46]: https://github.com/kisaragi-mochi/stackchan-mcp/pull/46
[#47]: https://github.com/kisaragi-mochi/stackchan-mcp/pull/47
