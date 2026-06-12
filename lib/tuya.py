"""
lib/tuya.py — Local-LAN Tuya control + device registry.

Single source of truth used by BOTH the web app (app.py) and the Telegram
bot (bot/telegram.py). Talks to devices directly on the local network via
tinytuya — no cloud, no internet required at control time.

The registry lives in devices.json (regenerate it from your linked Tuya
account with scripts/refresh_devices.py).
"""
import json
import os
import threading

import tinytuya

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEVICES_FILE = os.path.join(ROOT, "devices.json")

# tinytuya device objects are not thread-safe; serialize access.
_lock = threading.Lock()
# Cache of LAN scan results: device_id -> {"ip": ..., "version": ...}
_scan_cache = {}


def load_registry():
    """Read devices.json and return the list of device dicts."""
    with open(DEVICES_FILE, "r", encoding="utf-8") as fh:
        return json.load(fh).get("devices", [])


def public_registry():
    """Device list safe to expose to the browser — no local_key / ip leaked."""
    out = []
    for d in load_registry():
        out.append({
            "id": d["id"],
            "name": d.get("name"),
            "fa_name": d.get("fa_name") or d.get("name"),
            "switches": [
                {"number": s["number"], "fa_name": s.get("fa_name", f"سوئیچ {s['number']}")}
                for s in d.get("switches", [])
            ],
        })
    return out


def find_device(registry, device_id):
    for d in registry:
        if d["id"] == device_id:
            return d
    return None


def scan_lan(timeout=6):
    """Discover device LAN IPs via UDP broadcast. Fills the IP cache.

    Returns {device_id: {"ip", "version"}}. Devices report only their WAN IP
    to the cloud, so the LAN IP must be discovered here (Pi must be on the
    same network as the devices).
    """
    global _scan_cache
    try:
        found = tinytuya.deviceScan(False, timeout) or {}
    except OSError:
        # scan UDP port busy / no network — keep whatever we already cached
        return _scan_cache
    cache = {}
    for info in found.values():
        gwid = info.get("gwId") or info.get("id")
        if gwid:
            cache[gwid] = {"ip": info.get("ip"), "version": info.get("version")}
    _scan_cache = cache
    return cache


def _resolve_ip(device):
    """Best-effort LAN IP for a device: explicit ip, else scan cache, else scan."""
    if device.get("ip"):
        return device["ip"], device.get("version", "3.3")
    hit = _scan_cache.get(device["id"])
    if not hit:
        scan_lan()
        hit = _scan_cache.get(device["id"])
    if hit:
        return hit["ip"], str(hit.get("version") or device.get("version", "3.3"))
    return None, device.get("version", "3.3")


def set_switch(device_id, number, on):
    """Turn one switch on/off via the local network.

    Returns (success: bool, message: str).
    """
    registry = load_registry()
    device = find_device(registry, device_id)
    if not device:
        return False, f"دستگاه پیدا نشد: {device_id}"

    ip, version = _resolve_ip(device)
    if not ip:
        return False, "آی‌پی دستگاه در شبکه پیدا نشد (آیا روی همان شبکه هستید؟)"

    with _lock:
        try:
            d = tinytuya.OutletDevice(device["id"], ip, device["key"])
            d.set_version(float(version))
            d.set_socketTimeout(5)
            # DPS index for switch_N is N on these multi-gang switches.
            res = d.set_value(number, bool(on))
            if isinstance(res, dict) and res.get("Error"):
                return False, str(res.get("Error"))
            return True, "ok"
        except Exception as exc:  # noqa: BLE001 - surface any local error to caller
            return False, f"خطای کنترل محلی: {exc}"


def set_all(device_id, on):
    """Turn every switch of a device on/off. Returns (success, message)."""
    device = find_device(load_registry(), device_id)
    if not device:
        return False, f"دستگاه پیدا نشد: {device_id}"
    last_msg = "ok"
    ok_any = False
    for s in device.get("switches", []):
        ok, msg = set_switch(device_id, s["number"], on)
        ok_any = ok_any or ok
        if not ok:
            last_msg = msg
    return ok_any, last_msg
