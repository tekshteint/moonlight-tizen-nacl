# Moonlight for older Samsung TVs

Community fork of Moonlight Tizen NaCl. I wanted the app to work on my older
Samsung TV and my 32:9 monitor to stop showing up as a 32:9 stream on it.

## What changed in 0.9.4

- **The TV menus work.** The old browser could load the native plugin but
  couldn't parse several UI scripts. The build now compiles those scripts to ES5.
- **Match TV display.** Pick it once in the resolution menu. Moonlight detects
  the TV's display size and asks Sunshine to use it when starting or resuming a
  stream. Fixed resolution presets are still available.

## Install and pair

1. Enable Developer Mode in the TV's **Apps** screen. Enter `12345` to open
   Developer Mode, enter the installer's PC address, and restart the TV.
2. In [Apps2Samsung](https://github.com/Apps2Samsung/Apps2Samsung), install
   `MoonlightNaCl-0.9.4-tizen3-sdk-signed.wgt` as a custom WGT. Apps2Samsung signs
   it for the TV. For an upgrade, use the same Samsung certificate, enable
   **Overwrite existing version**, and leave **Uninstall installed version first**
   off.
3. Open **Add Host** on the TV and enter the Sunshine PC's LAN address. When
   Moonlight displays a PIN, open [Sunshine on the PC](https://github.com/SunshineStream/Sunshine),
   select **PIN**, and enter the code. The TV's old “GFE dialog” wording refers
   to this step.

## Make the stream fit the TV

1. In Sunshine, go to **Configuration → Audio/Video → Advanced display device
   options**.
2. Set **Device configuration** to **Verify that the display is enabled**.
   Set **Resolution** to **Use resolution provided by the client (default)**.
   Enable **Config revert on disconnect** if you want the PC back at its usual
   resolution when you disconnect. Save and apply.
3. On the TV, choose **Match TV display** in the resolution menu before
   starting a stream. The button shows the target, for example **TV 1920×1080**.

Sunshine switches the Windows display when the stream starts, provided that
display offers the requested mode. On my setup the desktop went from
**5120×1440** to **1920×1080 at 60 fps** for the stream.

If you still get the ultrawide desktop, check **Device configuration** first.
Sunshine defaults it to disabled. If it's enabled and the mode still won't
switch, check which resolutions Windows offers for the display Sunshine
captures. Sunshine can also capture a separate 16:9 display or virtual display.
If the TV reports an unexpected size, select a fixed preset.
[Sunshine display settings for the tested version](https://docs.lizardbyte.dev/projects/sunshine/v2026.914.233613/md_docs_2configuration.html#dd_configuration_option)

## Tested setup

| Component | Tested version or configuration |
| --- | --- |
| Moonlight Tizen NaCl fork | **0.9.4**, private WGT |
| Samsung TV | Firmware `T-KTMAKUC-1410.1,BT-S`, Tizen 3.0 target |
| Apps2Samsung for Windows | **3.3.3** |
| Sunshine for Windows | **2026.914.233613** |
| Windows host | **Windows 11 Pro**, build **26200** |
| Host display and stream | **5120×1440** desktop, **1920×1080 at 60 fps** during streaming |

Clean install, PIN pairing, first stream, and automatic host resolution
switching worked on this setup. Other TV models, 4K, and DualShock 4 forwarding
still need testing. See the [0.9.4 release notes](docs/releases/0.9.4.md) for the
package checksum and test details.

## Build it locally

Use the Node version in `.node-version` and Python 3.9 or newer. Put the
original upstream `MoonlightNaCl.wgt` in `tv_streaming`. The packer checks its
SHA-256, replaces the frontend, and keeps the original ARM NaCl payload.

```powershell
npm ci --ignore-scripts
npm test
python scripts/test-legacy-wgt.py
python scripts/build-legacy-wgt.py .\tv_streaming\MoonlightNaCl.wgt
```

The unsigned package lands in `dist/`. Use `npm run build:frontend` for just
the browser files. The [Dockerfile](Dockerfile) builds the native code from
source and uses the same frontend build before packaging. The
[hardware checklist](docs/tizen3-testing.md) has the fixture and release gates.
The [ARM build notes](docs/native-build.md) cover rebuilding the native module
and packaging it locally without the upstream WGT.

## Credits

Thanks to [OneLiberty](https://github.com/OneLiberty/moonlight-tizen-nacl) for the
Samsung port, the [Moonlight developers](https://github.com/moonlight-stream/moonlight-chrome)
for the Chrome client, [pablojrl123](https://github.com/pablojrl123/moonlight-tizen-docker)
for the Docker build work, [Phazeee](https://github.com/MrPhaze62) for upstream
testing, and [henry2fa](https://github.com/henryfa2) for the upstream community.
See [LICENSE](LICENSE).
