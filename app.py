"""
app.py — Flask web service for the Tuya voice-control panel.

Serves the Persian voice UI (public/index.html) and exposes a tiny JSON API
that the page calls. Speech-to-text happens in the BROWSER (free, fa-IR), so
this server stays light enough for a weak Raspberry Pi.

Run (dev):   python3 app.py
Run (prod):  gunicorn -w 1 -b 0.0.0.0:3000 app:app   (or the systemd unit)
"""
import os

from flask import Flask, jsonify, request, send_from_directory

from lib import tuya

ROOT = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(ROOT, "public")
PORT = int(os.environ.get("PORT", "3000"))

app = Flask(__name__, static_folder=None)


@app.get("/")
def index():
    return send_from_directory(PUBLIC, "index.html")


@app.get("/devices")
def devices():
    """Device list for the UI (no secrets)."""
    return jsonify({"devices": tuya.public_registry()})


@app.post("/control")
def control():
    """Body: {deviceId, switches:[{number, action:'on'|'off'}, ...]}."""
    data = request.get_json(silent=True) or {}
    device_id = data.get("deviceId")
    switches = data.get("switches")

    if not device_id or not isinstance(switches, list) or not switches:
        return jsonify({"success": False, "msg": "درخواست نامعتبر"}), 400

    results, all_ok = [], True
    for sw in switches:
        number = sw.get("number")
        action = str(sw.get("action", "")).lower()
        if number is None or action not in ("on", "off"):
            all_ok = False
            results.append({"number": number, "success": False, "msg": "پارامتر نامعتبر"})
            continue
        ok, msg = tuya.set_switch(device_id, int(number), action == "on")
        all_ok = all_ok and ok
        results.append({"number": number, "success": ok, "msg": msg})

    status = 200 if all_ok else 502
    return jsonify({"success": all_ok, "results": results}), status


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/scan")
def scan():
    """Re-discover device LAN IPs (handy after a router/IP change)."""
    found = tuya.scan_lan()
    return jsonify({"found": list(found.keys())})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
