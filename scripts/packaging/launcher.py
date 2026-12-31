"""Use absolute imports so the frozen executable can resolve the package."""
import sys

from bluedesk.app import main


def check_backends() -> None:
    # Test the frozen adapters without starting a scan or opening a connection.
    if sys.platform == "darwin":
        from bleak.backends.corebluetooth import client, scanner  # noqa: F401
        from IOBluetooth import IOBluetoothDevice  # noqa: F401
    else:
        from bleak.backends.winrt import client, scanner  # noqa: F401
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume  # noqa: F401


if __name__ == "__main__":
    if sys.argv[1:] == ["--check-backends"]:
        check_backends()
    else:
        raise SystemExit(main())
