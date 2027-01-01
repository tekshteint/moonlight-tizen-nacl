"""Offline checks for private WGT ZIP validation without the user fixture."""

import io
from pathlib import Path
import runpy
import stat
import tempfile
import unittest
from unittest.mock import patch
import zipfile


PACKER = runpy.run_path(str(Path(__file__).with_name("build-legacy-wgt.py")))


def make_zip(names, mode=stat.S_IFREG | 0o644):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name in names:
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = mode << 16
            archive.writestr(entry, b"content")
    return data.getvalue()


class LegacyWgtTests(unittest.TestCase):
    def read_archive(self, data):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            return PACKER["read_archive"](archive)

    def test_reads_ordinary_files(self):
        self.assertEqual(
            self.read_archive(make_zip(["index.html", "static/js/index.js"])),
            {"index.html": b"content", "static/js/index.js": b"content"},
        )

    def test_rejects_unsafe_layouts(self):
        for names in (
            ["../index.html"], ["/index.html"], ["C:/index.html"], ["aux.txt"],
            ["path/a", "path/A"], ["file", "file/child"],
        ):
            with self.subTest(names=names), self.assertRaises(ValueError):
                self.read_archive(make_zip(names))
        with self.assertRaises(ValueError):
            self.read_archive(make_zip(["path/file"]).replace(b"path/file", b"path\\file"))
        with self.assertRaises(ValueError):
            self.read_archive(make_zip(["index.html", "other.html"]).replace(b"other.html", b"index.html"))

    def test_rejects_symlinks_and_corruption(self):
        with self.assertRaises(ValueError):
            self.read_archive(make_zip(["link"], mode=stat.S_IFLNK | 0o777))
        with self.assertRaisesRegex(ValueError, "ZIP integrity check failed"):
            self.read_archive(make_zip(["index.html"]).replace(b"content", b"corrupt"))

    def test_build_overlays_frontend_and_preserves_other_payload(self):
        build = PACKER["build"]
        globals_ = build.__globals__
        digest = PACKER["digest"]
        native_hashes = {
            name: digest(name.encode("ascii"))
            for name in PACKER["NATIVE_HASHES"]
        }
        manifest = (
            b'<widget xmlns="http://www.w3.org/ns/widgets" '
            b'xmlns:tizen="http://tizen.org/ns/widgets" version="0.9.2">'
            b'<tizen:application id="ChqHQExU28.MoonlightNaCl" package="ChqHQExU28" required_version="3.0"/>'
            b'<tizen:profile name="tv-samsung"/><content src="index.html"/></widget>'
        )
        files = {name: b"original script" for name in PACKER["FRONTEND"]}
        files.update({name: name.encode("ascii") for name in native_hashes})
        files.update({
            "config.xml": manifest,
            "index.html": b"original markup",
            "icon.png": b"icon",
            "static/js/vendor.js": b"vendor",
            "author-signature.xml": b"stale",
            "signature1.xml": b"stale",
        })

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_markup = b"updated markup"
            (root / "index.html").write_bytes(source_markup)
            fixture = root / "input.wgt"
            with zipfile.ZipFile(fixture, "w") as archive:
                for name, data in files.items():
                    archive.writestr(name, data)
            fixture_data = fixture.read_bytes()
            output = root / "dist" / "test.wgt"
            values = {
                "ROOT": root,
                "OUTPUT": output,
                "BASE_SIZE": len(fixture_data),
                "BASE_SHA256": digest(fixture_data),
                "NATIVE_HASHES": native_hashes,
            }

            def frontend_build(args, **kwargs):
                staging = Path(args[-1])
                self.assertEqual((staging / "index.html").read_bytes(), source_markup)
                (staging / "static/js/index.js").write_bytes(b"transformed script")

            with patch.dict(globals_, values), patch.object(
                globals_["subprocess"], "run", side_effect=frontend_build
            ):
                output_hash = build(fixture)

            self.assertEqual(output_hash, digest(output.read_bytes()))
            with zipfile.ZipFile(output) as archive:
                built = PACKER["read_archive"](archive)
            self.assertEqual(built["index.html"], source_markup)
            self.assertEqual(built["static/js/index.js"], b"transformed script")
            self.assertEqual(built["static/js/vendor.js"], files["static/js/vendor.js"])
            self.assertEqual(built["config.xml"], manifest.replace(b'version="0.9.2"', b'version="0.9.4"'))
            self.assertNotIn("author-signature.xml", built)
            self.assertNotIn("signature1.xml", built)
            for name in native_hashes:
                self.assertEqual(built[name], files[name])


if __name__ == "__main__":
    unittest.main()
