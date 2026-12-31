"""BLE scanning service built on Bleak.

Bleak provides a single API over CoreBluetooth (macOS) and WinRT (Windows).
Classic discovery is handled by the platform adapters because neither OS
offers a portable public classic-inquiry API to Python.
"""
from __future__ import annotations

import asyncio
import sys
from itertools import islice
from typing import Optional

from PySide6.QtCore import QObject, Signal

from .classifier import explain_device
from .i18n import tr
from .models import DeviceInfo, Transport
from .async_runner import AsyncRunner
from .security import MAX_NAME_CHARS, RateLimiter

try:
    from bleak import BleakScanner
    BLEAK_AVAILABLE = True
    BLEAK_IMPORT_ERROR = ""
except Exception as exc:  # pragma: no cover - depends on host
    BleakScanner = None  # type: ignore[assignment]
    BLEAK_AVAILABLE = False
    BLEAK_IMPORT_ERROR = str(exc)

# PyObjC/CoreBluetooth must be imported on the Qt main thread. If Bleak imports
# the CoreBluetooth backend lazily inside the asyncio worker thread, importing
# PyObjC while AppKit is running can deadlock on macOS. Preloading it here is
# safe because this module is imported by the UI thread before scanning starts.
if sys.platform == "darwin" and BLEAK_AVAILABLE:
    try:  # pragma: no cover - platform specific
        import objc  # noqa: F401
        from bleak.backends.corebluetooth import client as _cb_client  # noqa: F401
        from bleak.backends.corebluetooth import scanner as _cb_scanner  # noqa: F401
    except Exception:
        pass


def scan_error_message(error: Exception) -> str:
    text = str(error)
    lower = text.lower()
    if any(word in lower for word in ("not authorized", "denied", "permission")):
        if sys.platform == "darwin":
            hint = tr(
                "请在系统设置 > 隐私与安全性 > 蓝牙中允许启动 BlueDesk 的应用",
                "allow access for BlueDesk or its launcher in System Settings → Privacy & Security → Bluetooth",
            )
        else:
            hint = tr("请检查系统蓝牙访问权限后重新扫描", "check Bluetooth permissions and scan again")
        return tr("蓝牙权限未授权，%s。详情：%s", "Bluetooth access denied. Please %s. %s") % (hint, text)
    if any(word in lower for word in ("turned off", "powered off")):
        return tr("系统蓝牙已关闭，请开启蓝牙后重新扫描。详情：", "Bluetooth is off. Turn it on and scan again. ") + text
    return tr("BLE 扫描失败：", "BLE scan failed. ") + text


class ScanService(QObject):
    device_found = Signal(object)
    scanning_changed = Signal(bool, str)
    error = Signal(str)

    def __init__(self, runner: AsyncRunner, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self.runner = runner
        self._active = False
        self._scanner = None
        self._stop_event: Optional[asyncio.Event] = None
        self._stop_requested = False
        self._advertisement_rate = RateLimiter(2)
        self._total_rate = RateLimiter(100, max_keys=1)
        self._error_rate = RateLimiter(1, max_keys=1)

    @property
    def active(self) -> bool:
        return self._active

    def start(self) -> None:
        if self._active:
            return
        if not BLEAK_AVAILABLE:
            self.error.emit(
                tr("Bleak 不可用：%s", "Bleak is unavailable (%s)") % (BLEAK_IMPORT_ERROR or tr("未安装", "not installed")),
            )
            self.scanning_changed.emit(False, tr("BLE 依赖不可用", "BLE unavailable"))
            return
        self._active = True
        self._stop_requested = False
        self.scanning_changed.emit(True, tr("正在扫描 BLE 设备…", "Scanning for BLE devices…"))
        try:
            self.runner.submit(self._scan())
        except Exception as exc:
            self._active = False
            self.error.emit(tr("无法启动 BLE 扫描：%s", "Could not start a BLE scan. %s") % exc)
            self.scanning_changed.emit(False, tr("扫描启动失败", "Could not start scan"))

    def stop(self) -> None:
        if not self._active or self._stop_requested:
            return
        self._stop_requested = True
        if self._stop_event is not None:
            self.runner.call_soon_threadsafe(self._stop_event.set)
        self.scanning_changed.emit(True, tr("正在停止扫描…", "Stopping scan…"))

    async def _scan(self) -> None:
        self._stop_event = asyncio.Event()
        scanner = None
        message = tr("扫描已停止", "Scan stopped")
        try:
            if self._stop_requested:
                return
            scanner = BleakScanner(detection_callback=self._on_detection)
            self._scanner = scanner
            await scanner.start()
            while not self._stop_event.is_set():
                await asyncio.sleep(0.25)
        except Exception as exc:
            message = tr("扫描失败，请查看底部错误提示", "Scan failed. See status bar.")
            self.error.emit(scan_error_message(exc))
        finally:
            try:
                if scanner is not None:
                    await asyncio.wait_for(scanner.stop(), timeout=3.0)
            except (Exception, asyncio.CancelledError) as exc:
                # CoreBluetooth occasionally misses the isScanning KVO update.
                # Release the underlying scan directly and continue.
                self.error.emit(
                    tr("停止 BLE 扫描失败，已尝试释放扫描器：%s", "Could not stop the BLE scan. Attempted to release the scanner. %s") % exc,
                )
                try:
                    central = scanner._backend._manager.central_manager  # type: ignore[attr-defined]
                    central.stopScan()
                except Exception:
                    pass
            self._active = False
            self._scanner = None
            self._stop_event = None
            self._stop_requested = False
            self.scanning_changed.emit(False, message)

    def _on_detection(self, device, advertisement_data=None) -> None:
        try:
            address = getattr(device, "address", "") or ""
            if not address or len(address) > 128:
                return
            if not self._total_rate.allow("scan") or not self._advertisement_rate.allow(address):
                return
            adv = advertisement_data
            local_name = getattr(adv, "local_name", "") or ""
            name = (local_name or getattr(device, "name", "") or "")[:MAX_NAME_CHARS]
            rssi = getattr(adv, "rssi", None)
            if rssi is None:
                rssi = getattr(device, "rssi", None)
            service_uuids = [str(u)[:128] for u in (getattr(adv, "service_uuids", None) or [])[:64]]
            manufacturer = {
                int(key): bytes(value[:512])
                for key, value in islice((getattr(adv, "manufacturer_data", None) or {}).items(), 16)
            }
            service_data = {
                str(key)[:128]: bytes(value[:512])
                for key, value in islice((getattr(adv, "service_data", None) or {}).items(), 16)
            }
            appearance = getattr(adv, "appearance", None)
            tx_power = getattr(adv, "tx_power", None)
            classification = explain_device(
                name=name,
                ble_appearance=appearance,
                service_uuids=service_uuids,
                manufacturer_data=manufacturer,
                platform=sys.platform,
            )
            info = DeviceInfo(
                address=address,
                name=name,
                device_type=classification.device_type,
                transport=Transport.BLE,
                rssi=rssi,
                tx_power=tx_power,
                paired=False,
                connected=False,
                ble_appearance=appearance,
                service_uuids=service_uuids,
                manufacturer_data=manufacturer,
                service_data=service_data,
                platform=sys.platform,
                source="bleak",
                confidence=classification.confidence,
                classification_source=classification.source,
                classification_reason=classification.reason,
                metadata={"advertisement": True},
            )
            self.device_found.emit(info)
        except Exception as exc:
            if self._error_rate.allow("parse"):
                self.error.emit(tr("解析 BLE 广播失败：%s", "Could not read a BLE advertisement. %s") % str(exc)[:512])
