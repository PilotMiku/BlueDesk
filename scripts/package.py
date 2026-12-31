"""Build and verify a native BlueDesk distribution on the target operating system.

Install requirements-build.txt in an isolated Python 3.14 environment, then run
python scripts/package.py. The release ZIP and checksum go in dist/release/.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import platform
import plistlib
import shutil
import struct
import subprocess
import sys
import tempfile
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
MAC = sys.platform == "darwin"


# The app is built for one CPU at a time. Universal dependencies can declare
# different deployment targets in their Intel and Apple silicon slices.
MACOS_CPUS = {"x86_64": 0x01000007, "arm64": 0x0100000C}
MH_MAGIC_64 = bytes.fromhex("cffaedfe")
FAT_ARCH = {bytes.fromhex("cafebabe"): ">5I", bytes.fromhex("cafebabf"): ">IIQQII"}


def macho_minimum(data: bytes, cpu: int) -> tuple[int, int, int]:
    """Read the macOS deployment target from one 64-bit Mach-O slice."""
    if layout := FAT_ARCH.get(data[:4]):
        count, = struct.unpack_from(">I", data, 4)
        for index in range(count):
            entry = struct.unpack_from(layout, data, 8 + index * struct.calcsize(layout))
            if entry[0] == cpu:
                offset, size = entry[2:4]
                if offset + size > len(data):
                    raise ValueError("Truncated universal binary")
                data = data[offset:offset + size]
                break
        else:
            raise ValueError("Missing CPU slice")

    if data[:4] != MH_MAGIC_64 or struct.unpack_from("<I", data, 4)[0] != cpu:
        raise ValueError("Unexpected Mach-O architecture")
    count, command_bytes = struct.unpack_from("<II", data, 16)
    pos = 32  # sizeof(mach_header_64)
    end = pos + command_bytes
    if end > len(data):
        raise ValueError("Truncated Mach-O load commands")
    for _ in range(count):
        command, length = struct.unpack_from("<II", data, pos)
        if length < 8 or pos + length > end:
            raise ValueError("Invalid Mach-O load command")
        if command == 0x32 and length >= 24:  # LC_BUILD_VERSION
            target, version = struct.unpack_from("<II", data, pos + 8)
            if target == 1:  # PLATFORM_MACOS
                return version >> 16, version >> 8 & 255, version & 255
        if command == 0x24 and length >= 16:  # LC_VERSION_MIN_MACOSX
            version, = struct.unpack_from("<I", data, pos + 8)
            return version >> 16, version >> 8 & 255, version & 255
        pos += length
    raise ValueError("No macOS deployment target")


def minimum_macos(folder: Path, arch: str) -> str:
    """Find the strictest requirement, including extensionless framework binaries."""
    cpu = MACOS_CPUS[arch]
    versions = []
    for path in folder.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        with path.open("rb") as stream:
            magic = stream.read(4)
            if magic != MH_MAGIC_64 and magic not in FAT_ARCH:
                continue
            try:
                versions.append(macho_minimum(magic + stream.read(), cpu))
            except (ValueError, struct.error) as error:
                raise RuntimeError(f"Invalid {arch} binary {path}: {error}") from error
    if not versions:
        raise RuntimeError(f"No Mach-O files in {folder}")
    major, minor, patch = max(versions)
    return f"{major}.{minor}" + (f".{patch}" if patch else "")


def run(*args: str | Path, **kwargs) -> None:
    subprocess.run(args, check=True, **kwargs)


def smoke_test(app: Path, temp: Path) -> None:
    if MAC:
        run("codesign", "--verify", "--deep", "--strict", "--all-architectures", app)
        required = minimum_macos(app, platform.machine().lower())
        manifest = plistlib.loads((app / "Contents/Info.plist").read_bytes())
        if manifest.get("LSMinimumSystemVersion") != required:
            raise RuntimeError(f"Info.plist does not match native binaries requiring macOS {required}")
        print(f"Verified minimum system version macOS {required}")
        exe = app / "Contents/MacOS/BlueDesk"
    else:
        exe = app / "BlueDesk.exe"

    # Exercise the built executable outside the source checkout and venv.
    env = {k: v for k, v in os.environ.items() if k not in {"PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"}}
    env.update(BLUEDESK_DATA_DIR=str(temp / "settings"), QT_QPA_PLATFORM="offscreen")
    run(exe, "--check-backends", cwd=temp, env=env, timeout=60)
    for language, theme in (("en", "light"), ("zh", "dark")):
        screenshot = temp / f"demo-{language}.png"
        run(exe, "--demo", "--language", language, "--appearance", theme,
            "--screenshot", screenshot, cwd=temp, env=env, timeout=60)
        with screenshot.open("rb") as image:
            if image.read(8) != b"\x89PNG\r\n\x1a\n" or screenshot.stat().st_size < 4096:
                raise RuntimeError("The demo window did not produce a valid screenshot")


def main() -> None:
    if sys.platform not in {"darwin", "win32"}:
        raise SystemExit("Run this on macOS or Windows.")
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    if os.getenv("GITHUB_REF_TYPE") == "tag" and os.environ.get("GITHUB_REF_NAME") != f"v{version}":
        raise SystemExit("The Git tag must match the project version.")
    sys.path.insert(0, str(ROOT / "src"))
    from bluedesk import __version__
    if version != __version__:
        raise SystemExit("The version in pyproject.toml differs from bluedesk.__version__.")

    arch = {"amd64": "x64", "x86_64": "x86_64" if MAC else "x64"}.get(
        platform.machine().lower(), platform.machine().lower()
    )
    system = "macOS" if MAC else "Windows"
    name = f"BlueDesk-{version}-{system}-{arch}"
    out = ROOT / "dist/release"
    out.mkdir(parents=True, exist_ok=True)
    # Each build starts empty. Never copy an existing application or its data into a release.
    with tempfile.TemporaryDirectory(prefix="bluedesk-build-") as tmp:
        work = Path(tmp)
        run(sys.executable, "-m", "PyInstaller", "--log-level", "WARN",
            "--distpath", work / "product", "--workpath", work / "work",
            ROOT / "scripts/packaging/BlueDesk.spec", cwd=ROOT)
        folder = "BlueDesk.app" if MAC else "BlueDesk"
        app = work / "product" / folder
        archive = work / (name + ".zip")
        if MAC:
            # Preserve framework symlinks and executable permissions.
            run("ditto", "-c", "-k", "--norsrc", "--noextattr", "--keepParent", app, archive)
        else:
            shutil.make_archive(str(work / name), "zip", root_dir=app.parent, base_dir=folder)
        with zipfile.ZipFile(archive) as bundle:
            for entry in bundle.namelist():
                if not entry.startswith(folder + "/") or Path(entry).name in {
                    "settings.json", "bluedeck.jsonl", ".DS_Store", ".env"
                }:
                    raise RuntimeError(f"Unexpected archive entry: {entry}")
            if bundle.testzip() is not None:
                raise RuntimeError("ZIP verification failed.")
            if not MAC:
                bundle.extractall(work / "verified")
        if MAC:
            run("ditto", "-x", "-k", archive, work / "verified")
        smoke_test(work / "verified" / folder, work)

        with archive.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        shutil.copyfile(archive, out / archive.name)
        (out / "SHA256SUMS.txt").write_text(f"{digest}  {archive.name}\n", encoding="ascii", newline="\n")
        print(f"Verified {out / archive.name}\nSHA-256 {digest}")


if __name__ == "__main__":
    main()
