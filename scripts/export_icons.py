"""Render the app icon using Qt alone, including a multi-resolution Windows ICO."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QBuffer, QIODevice, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from bluedesk.ui.icons import make_app_icon


def png(image: QImage, size: int) -> bytes:
    scaled = image.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    buffer = QBuffer()
    buffer.open(QIODevice.WriteOnly)
    if not scaled.save(buffer, "PNG"):
        raise OSError(f"Could not render {size}px icon")
    return bytes(buffer.data())


def windows_icon(image: QImage) -> bytes:
    # Each directory entry addresses one PNG. ICO encodes 256 pixels as zero.
    sizes = (16, 32, 48, 64, 128, 256)
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = len(header) + 16 * len(sizes)
    entries, images = [], []
    for size in sizes:
        data = png(image, size)
        dimension = size % 256
        entries.append(struct.pack("<BBBBHHII", dimension, dimension, 0, 0, 1, 32, len(data), offset))
        images.append(data)
        offset += len(data)
    return header + b"".join(entries + images)


def main() -> int:
    app = QApplication.instance() or QApplication([])
    assets = Path(__file__).resolve().parents[1] / "assets"
    assets.mkdir(exist_ok=True)
    image = make_app_icon(1024).toImage()
    (assets / "BlueDesk.png").write_bytes(png(image, 1024))
    (assets / "BlueDesk.ico").write_bytes(windows_icon(image))
    if shutil.which("iconutil"):
        with tempfile.TemporaryDirectory(prefix="bluedesk-icon-") as temp:
            iconset = Path(temp) / "BlueDesk.iconset"
            iconset.mkdir()
            for size in (16, 32, 128, 256, 512):
                for factor, suffix in ((1, ""), (2, "@2x")):
                    path = iconset / f"icon_{size}x{size}{suffix}.png"
                    path.write_bytes(png(image, size * factor))
            subprocess.run(["iconutil", "-c", "icns", str(iconset),
                            "-o", str(assets / "BlueDesk.icns")], check=True)
    print("Icons written to", assets)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
