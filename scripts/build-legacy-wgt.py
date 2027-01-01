"""Build the unsigned private Tizen 3.0 test widget from the inspected fixture."""

import argparse
import hashlib
import io
from pathlib import Path, PureWindowsPath
import re
import stat
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile


ROOT = Path(__file__).resolve().parents[1]
BASE_SIZE = 1_844_058
BASE_SHA256 = "3d436691ab2e4b585b73fb1cae1da1ef6053f870e2181460a1d8d84f937c92a7"
BASE_VERSION = "0.9.2"
TEST_VERSION = "0.9.4"
OUTPUT = ROOT / "dist" / f"MoonlightNaCl-{TEST_VERSION}-tizen3-unsigned.wgt"
FRONTEND = {
    f"static/js/{name}.js"
    for name in ("platform", "messages", "common", "index", "navigation", "utils", "controllers")
}
NATIVE_HASHES = {
    "pnacl/Release/moonlight-chrome-arm.nexe":
        "57bec09f634ada2bff514762dec5a55a3f79b2c349591b607882046d09c3c254",
    "pnacl/Release/moonlight-chrome.nmf":
        "0ede848865c5b8e2804b67f14de5f8286cd9bd7ade683957bf7ff53d0e38868b",
}
REQUIRED = {"config.xml", "index.html", "icon.png"} | FRONTEND | NATIVE_HASHES.keys()
WIDGET = "{http://www.w3.org/ns/widgets}"
TIZEN = "{http://tizen.org/ns/widgets}"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_archive(archive):
    """Validate paths and types before materializing any archive contents."""
    entries = {}
    files = {}
    for entry in archive.infolist():
        name = entry.filename
        parts = name.removesuffix("/").split("/")
        if entry.orig_filename != name or any(
            not re.fullmatch(r"[A-Za-z0-9_.-]+", part)
            or part.endswith(".")
            or PureWindowsPath(part).is_reserved()
            for part in parts
        ):
            raise ValueError(f"Unsafe ZIP path: {name!r}")
        kind = stat.S_IFMT(entry.external_attr >> 16)
        directory = entry.is_dir()
        if kind not in (0, stat.S_IFDIR if directory else stat.S_IFREG):
            raise ValueError(f"Unsupported ZIP entry type: {name!r}")
        if entry.flag_bits & 1:
            raise ValueError(f"Encrypted ZIP entry: {name!r}")
        key = "/".join(parts).lower()
        if key in entries:
            raise ValueError(f"Duplicate ZIP entry: {name!r}")
        entries[key] = directory
        if not directory:
            files[name] = entry

    for key in entries:
        parts = key.split("/")
        if any(entries.get("/".join(parts[:n])) is False for n in range(1, len(parts))):
            raise ValueError(f"ZIP entry descends from a file: {key!r}")

    bad_entry = archive.testzip()
    if bad_entry is not None:
        raise ValueError(f"ZIP integrity check failed: {bad_entry!r}")
    return {name: archive.read(entry) for name, entry in files.items()}


def check_payload(files, version):
    missing = REQUIRED - files.keys()
    if missing:
        raise ValueError(f"Missing required files: {', '.join(sorted(missing))}")
    for name, expected in NATIVE_HASHES.items():
        if digest(files[name]) != expected:
            raise ValueError(f"Unexpected native payload hash: {name}")

    widget = ET.fromstring(files["config.xml"])
    app = widget.find(TIZEN + "application")
    profile = widget.find(TIZEN + "profile")
    content = widget.find(WIDGET + "content")
    if (
        widget.tag != WIDGET + "widget"
        or widget.get("version") != version
        or app is None
        or app.get("id") != "ChqHQExU28.MoonlightNaCl"
        or app.get("package") != "ChqHQExU28"
        or app.get("required_version") != "3.0"
        or profile is None
        or profile.get("name") != "tv-samsung"
        or content is None
        or content.get("src") != "index.html"
    ):
        raise ValueError(f"Unexpected widget manifest for version {version}")


def excluded(name):
    return (
        name.rsplit("/", 1)[-1].lower() == ".ds_store"
        or re.fullmatch(r"(?:author-signature|signature[0-9]+)\.xml", name, re.IGNORECASE)
        is not None
    )


def build(base):
    with base.open("rb") as fixture:
        base_data = fixture.read(BASE_SIZE + 1)
    if len(base_data) != BASE_SIZE:
        raise ValueError(f"Expected the inspected {BASE_SIZE}-byte MoonlightNaCl.wgt")
    base_hash = digest(base_data)
    if base_hash != BASE_SHA256:
        raise ValueError(f"Expected the inspected MoonlightNaCl.wgt (SHA-256 {BASE_SHA256}); got {base_hash}")
    with zipfile.ZipFile(io.BytesIO(base_data)) as archive:
        original = read_archive(archive)
    check_payload(original, BASE_VERSION)
    payload = {name: data for name, data in original.items() if not excluded(name)}
    old_version = f'version="{BASE_VERSION}"'.encode("ascii")
    new_version = f'version="{TEST_VERSION}"'.encode("ascii")
    if payload["config.xml"].count(old_version) != 1:
        raise ValueError("Cannot locate the widget version attribute")
    payload["config.xml"] = payload["config.xml"].replace(old_version, new_version, 1)
    payload["index.html"] = (ROOT / "index.html").read_bytes().replace(b"\r\n", b"\n")

    with tempfile.TemporaryDirectory(prefix="moonlight-tizen3-") as temporary:
        staging = Path(temporary)
        for name, data in payload.items():
            path = staging / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

        subprocess.run(
            ["node", str(ROOT / "scripts" / "build-frontend.mjs"), str(staging)],
            cwd=ROOT,
            check=True,
        )
        staged = {
            path.relative_to(staging).as_posix(): path.read_bytes()
            for path in staging.rglob("*")
            if path.is_file()
        }
        if staged.keys() != payload.keys() or any(
            staged[name] != data for name, data in payload.items() if name not in FRONTEND
        ):
            raise ValueError("Frontend build unexpectedly modified the fixture layout or untouched files")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".tizen3-", dir=OUTPUT.parent) as temporary:
        candidate = Path(temporary) / OUTPUT.name
        with zipfile.ZipFile(candidate, "w") as archive:
            for name, data in sorted(staged.items()):
                entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o644) << 16
                archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

        with zipfile.ZipFile(candidate) as archive:
            packaged = read_archive(archive)
        check_payload(packaged, TEST_VERSION)
        if packaged != staged:
            raise ValueError("Packaged widget differs from verified staging contents")
        output_hash = digest(candidate.read_bytes())
        candidate.replace(OUTPUT)
    return output_hash


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base_wgt", type=Path, help="the exact supplied MoonlightNaCl.wgt")
    args = parser.parse_args()
    try:
        output_hash = build(args.base_wgt)
    except (OSError, ValueError, ET.ParseError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Build failed: {error}\n")
    print(f"{output_hash}  {OUTPUT}")


if __name__ == "__main__":
    main()
