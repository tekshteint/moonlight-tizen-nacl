"""Package a source-built ARM NaCl module with this checkout's frontend."""

import argparse
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile


ROOT = Path(__file__).resolve().parents[1]
NATIVE_PATH = "pnacl/Release/moonlight-chrome-arm.nexe"
MANIFEST_PATH = "pnacl/Release/moonlight-chrome.nmf"
WIDGET = "{http://www.w3.org/ns/widgets}"
TIZEN = "{http://tizen.org/ns/widgets}"


def build(native_path):
    native = native_path.read_bytes()
    # ELF32, little-endian, executable, EM_ARM. A Linux ELF alone does not establish NaCl compatibility.
    if (
        len(native) < 52
        or native[:7] != b"\x7fELF\x01\x01\x01"
        or native[16:20] != b"\x02\x00\x28\x00"
    ):
        raise ValueError("Expected a 32-bit little-endian ARM executable")

    config = (ROOT / "config.xml").read_bytes()
    widget = ET.fromstring(config)
    app = widget.find(TIZEN + "application")
    content = widget.find(WIDGET + "content")
    icon = widget.find(WIDGET + "icon")
    profile = widget.find(TIZEN + "profile")
    if (
        widget.tag != WIDGET + "widget"
        or app is None
        or app.get("required_version") != "3.0"
        or content is None
        or content.get("src") != "index.html"
        or icon is None
        or icon.get("src") != "icon.png"
        or profile is None
        or profile.get("name") != "tv-samsung"
    ):
        raise ValueError("Unexpected Tizen TV widget manifest")
    version = widget.get("version", "")
    if not all(part.isascii() and part.isdecimal() for part in version.split(".")) or version.count(".") != 2:
        raise ValueError("Expected a three-part numeric widget version")

    manifest = (ROOT / "moonlight-chrome.nmf").read_bytes()
    if json.loads(manifest) != {"program": {"arm": {"url": Path(NATIVE_PATH).name}}}:
        raise ValueError("Native manifest must target the packaged ARM executable")

    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    output = dist / f"MoonlightNaCl-{version}-tizen3-source-unsigned.wgt"
    with tempfile.TemporaryDirectory(prefix="moonlight-source-", dir=dist) as temporary:
        temporary = Path(temporary)
        staging = temporary / "frontend"
        subprocess.run(
            ["node", "scripts/build-frontend.mjs", "--source", str(staging)],
            cwd=ROOT,
            check=True,
        )
        payload = {
            path.relative_to(staging).as_posix(): path.read_bytes()
            for path in staging.rglob("*")
            if path.is_file()
        }
        payload.update({
            "config.xml": config,
            "icon.png": (ROOT / "icons/icon128.png").read_bytes(),
            MANIFEST_PATH: manifest,
            NATIVE_PATH: native,
        })
        candidate = temporary / output.name
        with zipfile.ZipFile(candidate, "w") as archive:
            for name, data in sorted(payload.items()):
                entry = zipfile.ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with zipfile.ZipFile(candidate) as archive:
            if archive.testzip() is not None or {name: archive.read(name) for name in archive.namelist()} != payload:
                raise ValueError("Widget ZIP does not match the verified staging input")
        checksum = hashlib.sha256(candidate.read_bytes()).hexdigest()
        candidate.replace(output)
    output.with_suffix(".wgt.sha256").write_text(f"{checksum}  {output.name}\n", encoding="ascii")
    print(f"{hashlib.sha256(native).hexdigest()}  {NATIVE_PATH}")
    print(f"{checksum}  {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native", type=Path, help="ARM .nexe generated from the source build")
    args = parser.parse_args()
    try:
        build(args.native)
    except (OSError, ValueError, ET.ParseError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Build failed: {error}\n")


if __name__ == "__main__":
    main()
