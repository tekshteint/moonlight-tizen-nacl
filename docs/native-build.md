# ARM NaCl source build

The app's ARM module is built with Samsung's Pepper SDK. The upstream
[Dockerfile](../Dockerfile) uses Pepper 63, compiles the project's C and C++
sources to a PNaCl executable, and translates that executable to ARM. Samsung
lists Pepper 47 for 2017 televisions, so a freshly translated Pepper 63
module needs a separate hardware test.
[Samsung Pepper API versions](https://developer.samsung.com/smarttv/develop/api-references/pepper-api-references/overview.html)

## Rebuild the native module

The local build used a clean export of `v0.9.4`, Ubuntu 22.04 under WSL 1,
GNU Make 4.3, Python 2.7.18, and the Samsung SDK's Clang 3.7.0. Get Pepper 63
from the Samsung URL in the Dockerfile. The downloaded SDK ZIP had SHA-256
`e9ac8535e04d133e64790fbaa3a0be81902dd1e61bfcacff5afff642a0c90e69`.
[Samsung SDK download](https://developer.samsung.com/smarttv/develop/extension-libraries/nacl/download.html)

From a clean source directory in Linux, put Python 2 first on `PATH` as
`python` and point `NACL_SDK_ROOT` to the extracted `pepper_63` directory.
On Ubuntu 22.04 the build used the `python2.7-minimal`,
`libpython2.7-minimal`, and `libpython2.7-stdlib` packages at
`2.7.18-13ubuntu1.5`, extracted into a temporary prefix.

```sh
export NACL_SDK_ROOT=/path/to/pepper_63
make -j2
"$NACL_SDK_ROOT/toolchain/linux_pnacl/bin/pnacl-translate" -arch arm \
  pnacl/Release/moonlight-chrome.pexe -o moonlight-chrome-arm.nexe
readelf -h -S moonlight-chrome-arm.nexe
```

Two builds produced the same PNaCl file, SHA-256
`dafdf7e43c120165450ed78161765f4937dd17b367d1f419c50fbb319ddf47cc`.
The translated files had identical executable code and differed in build ID
and symbol/string tables. The ARM file used in the WGT is an ELF32 ARM EABI5
executable with a NaCl ABI note and SHA-256
`37224574cac38bc202e591eabac61bb821d955c5a6e16888f7528b0c12659657`.

## Package an unsigned build locally

After building the ARM executable, run these from the repository root with the
Node version in `.node-version` and Python 3.9 or later.

```powershell
npm ci --ignore-scripts
python scripts/build-source-wgt.py path/to/moonlight-chrome-arm.nexe
```

This writes `dist/MoonlightNaCl-0.9.4-tizen3-source-unsigned.wgt` and a SHA-256
file. The inputs are the checkout's HTML, manifest, compiled frontend, and
the ARM file passed on the command line. Apps2Samsung can sign the result for
a selected TV. Two runs using the same ARM input yielded the same WGT SHA-256
`359c001ace03ad607f344cf41a773584d8ecfaf1d51eac120dd18fcbd04a62d9`.
The ZIP, manifest, native bytes, and ES5 scripts passed offline checks.

## Hardware smoke test

The user installed `MoonlightNaCl-0.9.4-tizen3-sdk-signed.wgt` on one Tizen
3.0 TV and confirmed it worked. The signed input had SHA-256
`16633540f030031f7f05e322f4b8b3f1fb43e35c6b78abf97ae6e5bbcfaaa514`.
Apps2Samsung 3.3.3 created the package using Tizen SDK Public signing and
the legacy distributor certificate that matches the original upstream WGT.
Both signatures and the payload were verified offline. The installation
method and whether it preserved the SDK signature were not independently
recorded. The other TVs have not been tested with this build.

## Public binary release gates

- The app source is at `v0.9.4`, commit
  `91eb10548873a7d4732ac0d883c2f7bcf4712b28`. The stock Makefile also links
  prebuilt curl, zlib, and OpenSSL archives. All four match the library blobs
  imported in the 2017 [Moonlight Chrome Webports update](https://github.com/moonlight-stream/moonlight-chrome/commit/fb5988ffec9ea8637daeea1a59e564690aef9d20).
  Version constants in the archive object files identify curl **7.44.0**,
  zlib **1.2.11**, and OpenSSL **1.0.2k**. The exact Webports revision and
  configure flags for those archives remain unverified.
- OpenSSL 1.0.2k uses the older OpenSSL/SSLeay terms and the project licenses
  contain no OpenSSL linking exception. Rebuild with a license-compatible TLS stack and
  verify pairing, certificate pinning, and streaming on the target, or establish
  that redistribution of the existing combination is permitted.
  [OpenSSL license terms](https://openssl-library.org/source/license/index.html)
- Pepper 63 includes Chromium BSD license text and a third-party `NOTICE`.
  Confirm which terms cover the Samsung Pepper runtime objects actually linked
  into the ARM module and include the applicable notices and corresponding
  source for all bundled components.
  Only the output widget belongs in a downloadable binary release. Keep the
  SDK, TV-specific signatures, certificates, and private fixture out of it.
