"""Render the raster icons kept in the repository from ``assets/logo.svg``.

Run after changing the logo: ``python packaging/render_icons.py``. The macOS
icon is separate, vector artwork in ``packaging/macos/UDM.icon``.
"""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QGuiApplication, QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = {
    ROOT / "logo.png": 1024,
    **{
        ROOT / "extension" / "icons" / f"icon-{size}.png": size
        for size in (16, 32, 48, 128)
    },
}


def render(source, destination, size):
    """Write ``source`` as a transparent square PNG of ``size`` pixels."""
    image = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(str(source)).render(painter, QRectF(0, 0, size, size))
    painter.end()
    if not image.save(str(destination), "PNG"):
        raise OSError(f"Could not write {destination}")


def main():
    """Render every raster icon."""
    application = QGuiApplication([])
    for destination, size in OUTPUTS.items():
        render(ROOT / "assets" / "logo.svg", destination, size)
        print(f"{destination.relative_to(ROOT)} ({size}px)")
    del application


if __name__ == "__main__":
    main()
