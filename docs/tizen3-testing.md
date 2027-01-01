# Tizen 3.0 private test and release checklist

## Build record

| Input | Recorded value |
| --- | --- |
| Source base | `samsung_nacl` at `1174dd5de0ae18e0b3799b67d630e2cce2f17980` |
| Public release tag | `0.0.1` at `790e70816a6de1708db9079108d523de5dff7222` |
| Original WGT | 1,844,058 bytes, SHA-256 `3d436691ab2e4b585b73fb1cae1da1ef6053f870e2181460a1d8d84f937c92a7` |
| ARM executable | SHA-256 `57bec09f634ada2bff514762dec5a55a3f79b2c349591b607882046d09c3c254` |
| ARM manifest | SHA-256 `0ede848865c5b8e2804b67f14de5f8286cd9bd7ade683957bf7ff53d0e38868b` |
| Private test identity | `ChqHQExU28.MoonlightNaCl`, `0.9.4`, `tv-samsung`, required Tizen `3.0` |

The supplied WGT matches the [upstream release asset](https://github.com/OneLiberty/moonlight-tizen-nacl/releases/tag/0.0.1)
by size and SHA-256. Its frontend, widget manifest and ARM manifest match the
tag except for a comment and whitespace in `common.js`. Its widget version is
`0.9.2`. The later branch base matches the HTML, native manifest, platform
script, vendor JS and mDNS scripts. The branch replaces several block-scoped
declarations and classes, removes the `NvHTTP` constructor default and adds a
gamepad-list guard. Arrow functions, templates and other unsupported syntax
remain in that revision. The branch sets its source widget version to `0.0.1`.
The binary's exact source and build provenance is still unverified.

Use the commands in the [README](../README.md). The packer accepts the original
WGT by exact SHA-256, stages it locally, replaces the app HTML and seven frontend scripts, removes
old signatures and Finder metadata, then changes the manifest version. Checks
cover classic script order and ES5 parseability (including vendor and mDNS
scripts), ZIP integrity, widget identity, both native hashes, and byte
preservation of all other entries. Repeated builds with the same tools and
inputs should produce the same checksum. ZIP compression can differ across zlib
versions. Record the SHA-256 printed by the packer and the source commit from
`git rev-parse HEAD` alongside test results.

The automated startup tests use jsdom, a simulated IndexedDB and NaCl RPC
responses. They cover UI handlers and selected failure cases. Use the TV tests
below to verify the actual plugin and browser.

## Install and test on the TV

Samsung lists Chromium M47 for 2017 models with Tizen 3.0. In Apps2Samsung,
confirm the actual TV model and OS. The reported firmware is
`T-KTMAKUC-1410.1,BT-S`.
[Samsung web engine specifications](https://developer.samsung.com/smarttv/develop/specifications/web-engine-specifications.html)

1. Enable TV Developer Mode and connect Apps2Samsung over the LAN. Select
   the private WGT using the GUI's custom WGT/TPK flow and the established
   device certificate. Enable **Overwrite existing version** and leave
   **Uninstall installed version first** off. If the installer proposes
   removal, decline until you have agreed to lose settings and re-pair.
   Apps2Samsung v3.3.3 signs the local input and handles older-Tizen device
   authorization before installation.
   [Apps2Samsung v3.3.3 installer source](https://github.com/Apps2Samsung/Apps2Samsung/blob/v3.3.3/Apps2Samsung.Core/Install/PackageInstaller.cs#L209-L247)
2. Launch the app and open **Debug** in Apps2Samsung. Run the following in the
   TV inspector. Expect `complete`, two `function` entries, `4`, and an
   empty error. Wait for the Hosts view, which requires storage,
   certificate creation or retrieval, and native HTTP initialization.

   ```javascript
   (function () {
     var plugin = document.getElementById('nacl_module');
     return JSON.stringify({
       ready: document.readyState,
       attachListeners: typeof window.attachListeners,
       moduleDidLoad: typeof window.moduleDidLoad,
       naclReady: plugin && plugin.readyState,
       naclError: plugin && plugin.lastError
     });
   }());
   ```

3. Check each of the deployed scripts with the TV parser. This reads scripts
   from the installed widget and compiles them without executing them.

   ```javascript
   Array.prototype.forEach.call(document.querySelectorAll('script[src]'), function (tag) {
     var path = tag.getAttribute('src');
     var request = new XMLHttpRequest();
     request.open('GET', path, true);
     request.onload = function () {
       if ((request.status !== 0 && request.status !== 200) || !request.responseText) {
         console.error('READ FAIL', path, request.status);
         return;
       }
       try {
         new Function(request.responseText);
         console.log('PARSE PASS', path);
       } catch (error) {
         console.error('PARSE FAIL', path, error.message);
       }
     };
     request.onerror = function () { console.error('READ FAIL', path); };
     request.send();
   });
   ```

4. Open **Add Host** with remote D-pad/Enter and independently with a USB
   mouse. Check Cancel and Return, then enter the Sunshine PC's LAN address
   with a USB keyboard and choose Continue. Confirm the reported host is
   reachable, pair with the TV-generated PIN and keep the default Sunshine
   certificates. Leave the inspector and streaming services on the LAN.
5. Relaunch, confirm the host and settings persisted, open the app list,
   and start Desktop or Steam at 720p60, H.264, 10 Mbps, stereo, HDR off.
   Record playback duration, stutter, dropped frames, audio, graceful exit
   and a second launch. Try 1080p60 after a stable run.
6. Connect a DualShock 4 over USB after launch, then try Bluetooth if the TV
   supports it. Check D-pad, face buttons, sticks, triggers, start/back and
   reconnect in the menu and game. Report a direct-to-PC Steam Input test
   separately. Test another Tizen version if available.

An initialization message that mentions storage, certificate creation or HTTP
points to the failing startup stage. For native load failures, capture the
embed's status and error first. If you share inspector output, remove host
addresses, identifiers, PINs, certificates, keys and tokens.

| Gate | Status |
| --- | --- |
| Frontend syntax and mocked startup/interaction | PASS |
| Private archive and native payload checks | PASS |
| TV clean install and frontend startup | PASS on private 0.9.3 and 0.9.4 (user reported) |
| TV parser diagnostics and input coverage | NOT TESTED |
| Sunshine PIN pairing and first stream | PASS on private 0.9.3 and 0.9.4 (user reported) |
| Pairing persistence, stream exit and playback stability | NOT TESTED |
| DualShock 4 forwarding and newer Tizen regression | NOT TESTED |
| Match TV display on launch | PASS on private 0.9.4. Sunshine logs confirmed a 1920×1080 capture at 60 fps. |
| Match TV display on resume | NOT TESTED separately on hardware |

## Match TV display acceptance

The [0.9.4 release notes](releases/0.9.4.md) record the tested versions and host
log results.

1. Upgrade to private `0.9.4` and record the target shown when selecting
   **Match TV display**. Compare it with the TV's expected resolution.
2. Enable Sunshine's automatic Windows display resolution configuration
   following the [README](../README.md#match-the-tv-display). Start with no
   other clients streaming. Launch Desktop or a game and verify the captured
   Windows display switches to the same mode shown on the TV. Check that
   circles and text retain their proportions and the stream fills the TV.
3. Disconnect, confirm the original 32:9 mode returns if configured to
   revert on disconnect, then resume the existing app. Verify that Sunshine
   reapplies the TV mode. Select a fixed preset and confirm it still streams.

## Public release gate

- Record PASS / FAIL / NOT TESTED for each hardware path with the exact
  unsigned build checksum and sanitized evidence.
- Preserve the GPL-3.0 license and upstream notices. Audit the vendored
  Moonlight common code, ENet, Opus, h264bitstream, jQuery, MDL, mDNS code,
  font files, CA bundle, Samsung Pepper SDK and prebuilt curl, OpenSSL and
  zlib libraries. Confirm redistribution rights and corresponding source
  for exactly the SDK and native artifacts the build uses.
- Keep the supplied WGT and its ARM executable private. Build a public
  binary from pinned, redistributable inputs with matching source and
  documented build steps. Publish source only if binary provenance or
  redistribution remains unresolved.
- Review the final diff and get approval before pushing to the existing fork
  or publishing. The Docker publishing workflow now requires manual dispatch.
  For an approved release, record the source revision and SHA-256, include
  signing instructions and release notes with tested models and limitations,
  and label an approved early release experimental if hardware gates remain open.
