"""Run directly with Poetry's Python, outside the application pytest suite."""

import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from check_distribution import (
    INFO,
    SOURCE,
    STEM,
    WHEEL,
    inspect,
    manifest,
    metadata,
    record,
)


class RejectionTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.wheel = self.folder / WHEEL
        self.source = manifest()

    def test_unexpected_paths(self) -> None:
        for path in (
            "../escape",
            "/absolute",
            "sillycation/.env",
            "sillycation/db.sqlite",
            "backup/id_rsa",
            "sillycation/__pycache__/x.pyc",
        ):
            with self.subTest(path=path):
                with zipfile.ZipFile(self.wheel, "w") as archive:
                    archive.writestr(path, b"sample")
                with self.assertRaisesRegex(ValueError, "Unexpected or duplicate"):
                    inspect(self.wheel, self.source)

    def test_symlink(self) -> None:
        path = self.folder / SOURCE
        with tarfile.open(path, "w:gz") as archive:
            link = tarfile.TarInfo(STEM + "/README.md")
            link.type = tarfile.SYMTYPE
            link.linkname = "../../outside"
            archive.addfile(link)
        with self.assertRaisesRegex(ValueError, "Unsafe tar"):
            inspect(path, self.source)

    def test_secret_inside_allowed_file(self) -> None:
        key = "sillycation/__init__.py"
        self.source[key] = b"-----BEGIN PRIVATE KEY-----"
        with zipfile.ZipFile(self.wheel, "w") as archive:
            archive.writestr(key, self.source[key])
        with self.assertRaisesRegex(ValueError, "sensitive"):
            inspect(self.wheel, self.source)

    def test_missing_asset(self) -> None:
        with zipfile.ZipFile(self.wheel, "w") as archive:
            for path, data in self.source.items():
                if not path.endswith("mascot.svg"):
                    archive.writestr(path, data)
            for field in ("WHEEL", "METADATA", "RECORD"):
                archive.writestr(INFO + field, b"")
            archive.write(
                Path(__file__).resolve().parents[1] / "LICENSE",
                INFO + "licenses/LICENSE",
            )
        with self.assertRaisesRegex(ValueError, "Incomplete package"):
            inspect(self.wheel, self.source)

    def test_altered_module(self) -> None:
        with zipfile.ZipFile(self.wheel, "w") as archive:
            archive.writestr("sillycation/__init__.py", b"altered")
        with self.assertRaisesRegex(ValueError, "Source content"):
            inspect(self.wheel, self.source)

    def test_bad_record(self) -> None:
        name = INFO + "RECORD"
        with self.assertRaisesRegex(ValueError, "Invalid wheel RECORD"):
            record({"x": b"a", name: f"x,sha256=invalid,1\n{name},,\n".encode()})

    def test_wrong_version(self) -> None:
        with self.assertRaisesRegex(ValueError, "Invalid Version"):
            metadata(b"Name: sillycation\nVersion: 999.0.0\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
