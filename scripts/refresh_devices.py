"""
scripts/refresh_devices.py — (re)build devices.json from your LINKED Tuya account.

Prerequisite (one-time, done on the Tuya IoT website with your phone):
  1. Create a Cloud project at iot.tuya.com.
  2. Cloud > Devices > "Link Tuya App Account" > scan the QR with the office
     SmartLife/Tuya app. Now every office device belongs to the project.

Credentials are read from (first found wins):
  - environment: TUYA_ACCESS_KEY / TUYA_SECRET_KEY / TUYA_REGION / TUYA_DEVICE_ID
  - ./tinytuya.json   or   ~/tinytuya.json   (the file `tinytuya wizard` writes)

What it does:
  - pulls the full device list (id, name, local_key) from the cloud,
  - derives the switch list (switch_1, switch_2, …) per device,
  - scans the LAN to fill in each device's local IP,
  - PRESERVES any Persian names (fa_name) you already set in devices.json,
  - writes devices.json.

Run:  python3 scripts/refresh_devices.py
"""
import json
import os
import sys

import tinytuya

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEVICES_FILE = os.path.join(ROOT, "devices.json")
ENV_FILE = os.path.join(ROOT, ".env")

SKIP_SWITCH_CODES = {"switch_backlight", "switch_inching"}


def load_env_file():
    """Load KEY=VALUE lines from the project .env into os.environ.

    Ensures `python3 scripts/refresh_devices.py` uses the project's credentials
    even when run directly (without run.sh). Existing env vars are NOT overwritten,
    and the .env always wins over the ~/tinytuya.json fallback.
    """
    if not os.path.exists(ENV_FILE):
        return
    with open(ENV_FILE, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and value and key not in os.environ:
                os.environ[key] = value


def load_credentials():
    region = os.environ.get("TUYA_REGION")
    key = os.environ.get("TUYA_ACCESS_KEY")
    secret = os.environ.get("TUYA_SECRET_KEY")
    dev = os.environ.get("TUYA_DEVICE_ID")
    if key and secret and region:
        return region, key, secret, dev
    for path in (os.path.join(ROOT, "tinytuya.json"),
                 os.path.expanduser("~/tinytuya.json")):
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                cfg = json.load(fh)
            return (cfg.get("apiRegion"), cfg.get("apiKey"),
                    cfg.get("apiSecret"), cfg.get("apiDeviceID"))
    raise SystemExit(
        "No Tuya credentials found. Set TUYA_ACCESS_KEY/TUYA_SECRET_KEY/TUYA_REGION "
        "or run `python3 -m tinytuya wizard` to create tinytuya.json."
    )


def load_existing_fa_names():
    """Map id -> (device fa_name, {switch number -> fa_name}) to keep user labels."""
    if not os.path.exists(DEVICES_FILE):
        return {}
    with open(DEVICES_FILE, encoding="utf-8") as fh:
        data = json.load(fh)
    out = {}
    for d in data.get("devices", []):
        out[d["id"]] = (
            d.get("fa_name"),
            {s["number"]: s.get("fa_name") for s in d.get("switches", [])},
        )
    return out


def switches_from_status(status):
    """Build [{number, code, fa_name}] from a device's status code list."""
    out = []
    for item in status or []:
        code = item.get("code", "")
        if code.startswith("switch_") and code not in SKIP_SWITCH_CODES:
            tail = code.split("_", 1)[1]
            if tail.isdigit():
                out.append({"number": int(tail), "code": code})
    out.sort(key=lambda s: s["number"])
    # single-gang switches sometimes use bare "switch"
    if not out:
        for item in status or []:
            if item.get("code") == "switch":
                out.append({"number": 1, "code": "switch"})
    return out


def main():
    load_env_file()
    region, key, secret, dev = load_credentials()
    print(f"Connecting to Tuya cloud (region={region})…")
    cloud = tinytuya.Cloud(apiRegion=region, apiKey=key, apiSecret=secret, apiDeviceID=dev)

    devices = cloud.getdevices(verbose=False)
    if not isinstance(devices, list):
        raise SystemExit(f"Cloud error: {devices}")
    print(f"Found {len(devices)} device(s) in the account.")

    print("Scanning LAN for device IPs (a few seconds)…")
    try:
        scan = tinytuya.deviceScan(False, 6) or {}
    except OSError as exc:
        print(f"  (LAN scan skipped: {exc} — IPs can be filled later on the device network)")
        scan = {}
    ip_by_id = {}
    for info in scan.values():
        gwid = info.get("gwId") or info.get("id")
        if gwid:
            ip_by_id[gwid] = {"ip": info.get("ip"), "version": str(info.get("version") or "3.3")}

    kept = load_existing_fa_names()
    out_devices = []
    for d in devices:
        did = d.get("id")
        status = cloud.getstatus(did)
        status_list = status.get("result") if isinstance(status, dict) else status
        switches = switches_from_status(status_list)

        prev_dev_fa, prev_sw_fa = kept.get(did, (None, {}))
        for s in switches:
            s["fa_name"] = prev_sw_fa.get(s["number"]) or f"سوئیچ {s['number']}"

        lan = ip_by_id.get(did, {})
        out_devices.append({
            "id": did,
            "name": d.get("name"),
            "fa_name": prev_dev_fa or d.get("name"),
            "key": d.get("key"),
            "ip": lan.get("ip"),
            "version": lan.get("version", "3.3"),
            "switches": switches,
        })

    dry_run = "--dry-run" in sys.argv or "-n" in sys.argv
    if dry_run:
        print("\n--dry-run: NOT writing devices.json. Found:")
        for d in out_devices:
            sw = ", ".join(str(s["number"]) for s in d["switches"]) or "—"
            print(f"  • {d['name']}  id={d['id']}  ip={d['ip'] or '?'}  switches=[{sw}]")
        print(f"\n{len(out_devices)} device(s). Re-run without --dry-run to save.")
        return

    payload = {
        "_comment": "Auto-generated by scripts/refresh_devices.py. Edit 'fa_name' fields to set the Persian words you SAY for voice control; they survive re-runs.",
        "devices": out_devices,
    }
    with open(DEVICES_FILE, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    print(f"Wrote {len(out_devices)} device(s) -> {DEVICES_FILE}")
    no_ip = [d["name"] for d in out_devices if not d["ip"]]
    if no_ip:
        print("⚠ No LAN IP found for:", ", ".join(no_ip),
              "\n  (run on the same network as the devices, or set 'ip' manually).")


if __name__ == "__main__":
    main()
