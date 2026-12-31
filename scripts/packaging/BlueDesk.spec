# -*- mode: python ; coding: utf-8 -*-
import sys
import sysconfig
import tomllib
from importlib.metadata import distributions
from pathlib import Path

root = Path(SPECPATH).resolve().parents[1]
version = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
mac = sys.platform == "darwin"
icon = str(root / "assets" / ("BlueDesk.icns" if mac else "BlueDesk.ico"))

resources = root / "scripts/packaging"
data = [(str(root / "LICENSE"), "licenses/BlueDesk"),
        (str(resources / "licenses"), "licenses/Qt")]
if mac:
    data.append((str(resources / "zh-Hans.lproj"), "zh-Hans.lproj"))

# Ship the license files supplied by the runtime dependency wheels.
for dist in distributions():
    name = dist.name.lower().replace("_", "-")
    if name in {"bleak", "pyinstaller", "pycaw", "comtypes", "psutil", "typing-extensions"} or name.startswith(("pyobjc-", "winrt-")):
        for file in dist.files or ():
            if ".dist-info" in str(file) and file.name.lower().startswith(("license", "copying")):
                data.append((str(file.locate()), f"licenses/{name}"))

python_license = Path(sysconfig.get_path("stdlib")) / "LICENSE.txt"
if not python_license.exists():
    python_license = Path(sys.base_prefix) / "LICENSE.txt"
if python_license.exists():
    data.append((str(python_license), "licenses/Python"))

a = Analysis(
    [str(root / "scripts/packaging/launcher.py")],
    pathex=[str(root / "src")],
    datas=data,
    # WinRT 4.2 supplies its own hook for dynamic namespace tables.
    excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True, name="BlueDesk", icon=icon, console=False, upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="BlueDesk", upx=False)
if mac:
    # The Qt 6.12 wheel targets macOS 14.4. Homebrew's Python can target a newer OS.
    target = sysconfig.get_config_var("MACOSX_DEPLOYMENT_TARGET") or "0"
    minimum = max((14, 4), tuple(map(int, (target + ".0").split(".")[:2])))
    app = BUNDLE(
        coll, name="BlueDesk.app", icon=icon, version=version,
        bundle_identifier="io.github.pilotmiku.BlueDesk",
        info_plist={
            "CFBundleVersion": version,
            "CFBundleDevelopmentRegion": "en",
            "LSMinimumSystemVersion": ".".join(map(str, minimum)),
            "NSBluetoothAlwaysUsageDescription":
                "BlueDesk uses Bluetooth to discover nearby devices and connect to the devices you select.",
            "NSAppleEventsUsageDescription":
                "BlueDesk uses Apple events for media playback controls when you request them.",
        },
    )
