"""Native package metadata checks run on any operating system."""
from __future__ import annotations

from pathlib import Path
import runpy
import struct

import pytest


# Match the spec file. The packaging script is outside the installed bluedesk package.
minimum_macos = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/package.py"))["minimum_macos"]
INTEL = 0x01000007
ARM = 0x0100000C


def binary(cpu: int, target: int, *, legacy: bool = False) -> bytes:
    # Give the SDK a different version so using the wrong field fails the test.
    if legacy:
        command = struct.pack("<4I", 0x24, 16, target, 0x1B0000)
    else:
        command = struct.pack("<6I", 0x32, 24, 1, target, 0x1B0000, 0)
    return struct.pack("<8I", 0xFEEDFACF, cpu, 0, 6, 1, len(command), 0, 0) + command


def test_macos_minimum_covers_frameworks_and_native_extensions(tmp_path):
    (tmp_path / "BlueDesk").write_bytes(binary(ARM, 0x0E0400))
    (tmp_path / "libpython.dylib").write_bytes(binary(ARM, 0x0A0F00, legacy=True))
    (tmp_path / "QtCore.abi3.so").write_bytes(binary(ARM, 0x1A0000))
    (tmp_path / "LICENSE").write_text("Test data", encoding="utf-8")
    assert minimum_macos(tmp_path, "arm64") == "26.0"

    framework = tmp_path / "QtCore.framework" / "Versions" / "A"
    framework.mkdir(parents=True)
    (framework / "QtCore").write_bytes(binary(ARM, 0x1A0102))
    assert minimum_macos(tmp_path, "arm64") == "26.1.2"


@pytest.mark.parametrize("magic,layout", [(0xCAFEBABE, ">5I"), (0xCAFEBABF, ">IIQQII")])
def test_universal_dependency_uses_the_requested_slice(tmp_path, magic, layout):
    intel = binary(INTEL, 0x0A0F07, legacy=True)
    arm = binary(ARM, 0x0E0400)
    offset = 8 + 2 * struct.calcsize(layout)
    extra = [0] if layout == ">IIQQII" else []
    contents = (
        struct.pack(">II", magic, 2)
        + struct.pack(layout, INTEL, 0, offset, len(intel), 0, *extra)
        + struct.pack(layout, ARM, 0, offset + len(intel), len(arm), 0, *extra)
        + intel + arm
    )
    (tmp_path / "libssl.dylib").write_bytes(contents)
    assert minimum_macos(tmp_path, "x86_64") == "10.15.7"
    assert minimum_macos(tmp_path, "arm64") == "14.4"


def test_macos_minimum_refuses_missing_or_truncated_dependencies(tmp_path):
    with pytest.raises(RuntimeError, match="No Mach-O"):
        minimum_macos(tmp_path, "arm64")
    dylib = tmp_path / "libffi.dylib"
    dylib.write_bytes(binary(INTEL, 0x0A0F00))
    with pytest.raises(RuntimeError, match="libffi.dylib"):
        minimum_macos(tmp_path, "arm64")
    dylib.write_bytes(binary(ARM, 0x0E0400)[:-1])
    with pytest.raises(RuntimeError, match="Truncated"):
        minimum_macos(tmp_path, "arm64")
