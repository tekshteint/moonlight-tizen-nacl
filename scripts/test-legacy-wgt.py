"""Offline checks for private WGT ZIP validation without the user fixture."""

import io
from pathlib import Path
import runpy
import stat
import unittest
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


if __name__ == "__main__":
    unittest.main()
