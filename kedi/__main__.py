import os
import sys

if sys.platform.startswith("linux"):
    # Wayland pencerelerin kendini ekranda konumlandırmasına izin vermez; XWayland ile çalış.
    os.environ.setdefault("QT_QPA_PLATFORM", "xcb")

from .uygulama import main  # noqa: E402

main()
