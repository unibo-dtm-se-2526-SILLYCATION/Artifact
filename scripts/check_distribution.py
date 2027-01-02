"""Build and validate both distributions with the Python that runs Poetry."""

import base64
import csv
import hashlib
import io
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path
from time import monotonic

from poetry.core.factory import Factory

from distribution_smoke import smoke

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = Factory().create_poetry(ROOT).package
CONFIG = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["poetry"]
STEM = f"sillycation-{PACKAGE.version}"
INFO = f"{STEM}.dist-info/"
WHEEL = f"{STEM}-py3-none-any.whl"
SOURCE = f"{STEM}.tar.gz"
ASSETS = {"style.css", "holiday.svg", "mascot.svg"}
SENSITIVE = re.compile(
    rb"-----BEGIN [^-]*PRIVATE KEY-----|SQLite format 3\x00|"
    rb"eyJ[\w-]+\.[\w-]+\.[\w-]+|(?:gh[pousr]_|github_pat_)[\w]{20,}|"
    rb"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}|"
    rb"""(?i:(?:password|secret|token|api_key)\s*[:=]\s*['"][^'"]{8,}['"])"""
)


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def manifest() -> dict[str, bytes]:
    tracked = (
        subprocess.check_output(
            ["git", "ls-files", "-z", "--", "sillycation"], cwd=ROOT, timeout=30
        )
        .decode()
        .split("\0")
    )
    files = {}
    for name in filter(None, tracked):
        path = ROOT / name
        asset = name in {f"sillycation/adapters/ui/assets/{a}" for a in ASSETS}
        module = all(
            p.isidentifier() for p in Path(name).with_suffix("").parts
        ) and name.endswith(".py")
        require(
            (module or asset) and not path.is_symlink(), "Unexpected package source"
        )
        files[name] = path.read_bytes()
    required = {
        "sillycation/" + name
        for name in (
            "__init__.py",
            "__main__.py",
            "domain/trip.py",
            "application/ports/repositories.py",
            "adapters/api/__main__.py",
            "adapters/api/authentication.py",
            "adapters/ui/__main__.py",
            "adapters/persistence/tables.py",
        )
    }
    required.update(f"sillycation/adapters/ui/assets/{asset}" for asset in ASSETS)
    require(required <= files.keys(), "Missing required source or UI asset")
    return files


def metadata(data: bytes) -> None:
    msg = BytesParser().parsebytes(data)
    expected = {
        "Name": "sillycation",
        "Version": CONFIG["version"],
        "Summary": CONFIG["description"],
        "Author": ", ".join(CONFIG["authors"]),
        "License": "Apache-2.0",
        "License-File": "LICENSE",
        "Requires-Python": str(PACKAGE.python_constraint),
        "Description-Content-Type": "text/markdown",
    }
    for key, value in expected.items():
        require(msg.get_all(key) == [value], f"Invalid {key}")
    require(
        CONFIG["license"] == msg["License"]
        and "License :: OSI Approved :: Apache Software License"
        in msg.get_all("Classifier", []),
        "License mismatch",
    )
    require(
        sorted(msg.get_all("Requires-Dist", []))
        == sorted(d.to_pep_508() for d in PACKAGE.requires),
        "Runtime requirements differ",
    )
    body = msg.get_payload(decode=True)
    require(
        isinstance(body, bytes)
        and body.strip() == (ROOT / "README.md").read_bytes().strip(),
        "README differs",
    )


def record(files: dict[str, bytes]) -> None:
    index = INFO + "RECORD"
    expected = {index: ("", "")}
    for name, data in files.items():
        if name != index:
            digest = (
                base64.urlsafe_b64encode(hashlib.sha256(data).digest())
                .decode()
                .rstrip("=")
            )
            expected[name] = ("sha256=" + digest, str(len(data)))
    rows = list(csv.reader(io.StringIO(files[index].decode())))
    require(
        len(rows) == len(expected) and {n: (h, s) for n, h, s in rows} == expected,
        "Invalid wheel RECORD",
    )


def inspect(path: Path, source: dict[str, bytes]) -> dict[str, bytes]:
    """Accept only exact source paths and format-specific metadata before extraction."""
    wheel = path.name == WHEEL
    expected = dict(source)
    if wheel:
        expected[INFO + "licenses/LICENSE"] = (ROOT / "LICENSE").read_bytes()
        extra = {INFO + k for k in ("METADATA", "WHEEL", "RECORD")}
    else:
        require(path.name == SOURCE, "Unexpected archive name")
        for n in ("LICENSE", "README.md", "pyproject.toml"):
            expected[n] = (ROOT / n).read_bytes()
        extra = {"PKG-INFO"}
    allowed = expected.keys() | extra
    files: dict[str, bytes] = {}

    def add(name: str, data: bytes) -> None:
        require(
            name in allowed and name not in files,
            "Unexpected or duplicate archive path",
        )
        require(
            not SENSITIVE.search(data) and os.fsencode(ROOT) not in data,
            "Possible sensitive content or local path",
        )
        require(name in extra or expected[name] == data, "Source content mismatch")
        files[name] = data

    if wheel:
        with zipfile.ZipFile(path) as z:
            for entry in z.infolist():
                require(
                    stat.S_IFMT(entry.external_attr >> 16) in (0, stat.S_IFREG)
                    and entry.file_size < 10_000_000,
                    "Unsafe ZIP member",
                )
                add(entry.filename, z.read(entry))
    else:
        with tarfile.open(path, "r:gz") as tar:
            for member in tar:
                require(
                    member.isfile()
                    and member.name.startswith(STEM + "/")
                    and member.size < 10_000_000,
                    "Unsafe tar member",
                )
                stream = tar.extractfile(member)
                if stream is None:
                    raise ValueError("Unreadable member")
                add(member.name.removeprefix(STEM + "/"), stream.read())
    require(files.keys() == allowed, "Incomplete package")
    metadata(files[INFO + "METADATA" if wheel else "PKG-INFO"])
    if wheel:
        record(files)
        require(
            BytesParser().parsebytes(files[INFO + "WHEEL"]).get_all("Tag")
            == ["py3-none-any"],
            "Unexpected Python tag",
        )
    print(path.name, len(files), "files verified")
    return files


def command(cwd: Path, *args: str | Path, timeout: int = 300) -> None:
    subprocess.run(
        args,
        cwd=cwd,
        check=True,
        timeout=timeout,
        env={**os.environ, "POETRY_VIRTUALENVS_CREATE": "false"},
    )


def install(folder: Path, wheel: Path) -> None:
    folder.mkdir()
    command(folder, sys.executable, "-I", "-m", "venv", "env")
    python = folder / "env/bin/python"
    command(
        folder,
        python,
        "-I",
        "-m",
        "pip",
        "--isolated",
        "install",
        "--disable-pip-version-check",
        "-q",
        wheel,
        timeout=480,
    )
    command(folder, python, "-I", "-m", "pip", "check")
    smoke(folder, python, CONFIG["version"], ASSETS)


def main(output: Path) -> None:
    started = monotonic()
    require(not output.exists(), "Choose a new output directory")
    source = manifest()
    with tempfile.TemporaryDirectory(prefix="silly-distribution-") as tmp:
        work = Path(tmp).resolve()
        require(not work.is_relative_to(ROOT), "Temporary directory inside checkout")
        dist = work / "dist"
        command(ROOT, sys.executable, "-m", "poetry", "build", "-o", dist)
        require(
            {p.name for p in dist.iterdir()} == {WHEEL, SOURCE},
            "Expected one wheel and one sdist",
        )
        original = inspect(dist / WHEEL, source)
        archive = inspect(dist / SOURCE, source)
        require(
            archive["PKG-INFO"] == original[INFO + "METADATA"], "sdist metadata differs"
        )
        extracted = work / "source"
        for name, data in archive.items():
            dest = extracted / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        rebuilt = work / "rebuilt"
        command(
            extracted,
            sys.executable,
            "-m",
            "poetry",
            "build",
            "-f",
            "wheel",
            "-o",
            rebuilt,
        )
        require(
            inspect(rebuilt / WHEEL, source) == original,
            "Rebuilt wheel contents differ",
        )
        print(
            "Byte-identical wheel:",
            (dist / WHEEL).read_bytes() == (rebuilt / WHEEL).read_bytes(),
        )
        install(work / "direct", dist / WHEEL)
        install(work / "roundtrip", rebuilt / WHEEL)
        lines = []
        for name in (WHEEL, SOURCE):
            data = (dist / name).read_bytes()
            line = f"{hashlib.sha256(data).hexdigest()}  {name}\n"
            lines.append(line)
            print(len(data), "bytes", line.strip())
        (dist / "SHA256SUMS").write_text("".join(lines))
        shutil.copytree(dist, output)
    print(f"Distribution checks passed in {monotonic() - started:.1f}s")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
