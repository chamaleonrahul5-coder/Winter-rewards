"""
Winter Rewards Control Panel — runs ANY bot command remotely.
Run: python app.py
"""

import json, os
from flask import Flask, render_template, request, jsonify, redirect, session
import requests

app = Flask(__name__)
app.secret_key = os.environ.get("PANEL_SECRET", "change-this-secret-key")

PANEL_USER = os.environ.get("PANEL_USER", "admin")
PANEL_PASS = os.environ.get("PANEL_PASS", "changeme")

BOTS_FILE = os.path.join(os.path.dirname(__file__), "bots.json")


def load_bots():
    if not os.path.exists(BOTS_FILE):
        return []
    with open(BOTS_FILE, encoding="utf-8") as f:
        return json.load(f)


def get_bot(name):
    return next((b for b in load_bots() if b["name"] == name), None)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if (request.form.get("username") == PANEL_USER and
                request.form.get("password") == PANEL_PASS):
            session["logged_in"] = True
            return redirect("/")
        return render_template("login.html", error="Invalid credentials")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.before_request
def require_login():
    if request.endpoint in ("login", "static"):
        return
    if not session.get("logged_in"):
        return redirect("/login")


@app.route("/")
def dashboard():
    bots = load_bots()
    results = []
    for b in bots:
        try:
            r = requests.get(
                f"{b['url']}/api/status",
                headers={"X-API-Key": b["key"]}, timeout=5)
            r.raise_for_status()
            results.append({"name": b["name"], "online": True, "data": r.json()})
        except Exception:
            results.append({"name": b["name"], "online": False, "data": None})
    return render_template("dashboard.html", bots=results)


@app.route("/api/bot/<name>/commands")
def bot_commands(name):
    b = get_bot(name)
    if not b: return jsonify({"error": "not found"}), 404
    try:
        r = requests.get(f"{b['url']}/api/commands",
                         headers={"X-API-Key": b["key"]}, timeout=5)
        return jsonify(r.json())
    except Exception as ex:
        return jsonify({"error": str(ex)}), 500


@app.route("/api/bot/<name>/execute", methods=["POST"])
def bot_execute(name):
    b = get_bot(name)
    if not b: return jsonify({"error": "not found"}), 404
    try:
        r = requests.post(f"{b['url']}/api/execute",
                          headers={"X-API-Key": b["key"]},
                          json=request.json, timeout=15)
        return jsonify(r.json())
    except Exception as ex:
        return jsonify({"error": str(ex)}), 500


@app.route("/api/bot/<name>/workers")
def bot_workers(name):
    b = get_bot(name)
    if not b: return jsonify({"error": "not found"}), 404
    try:
        r = requests.get(f"{b['url']}/api/workers",
                         headers={"X-API-Key": b["key"]}, timeout=5)
        return jsonify(r.json())
    except Exception as ex:
        return jsonify({"error": str(ex)}), 500


@app.route("/api/bot/<name>/leaderboard")
def bot_leaderboard(name):
    b = get_bot(name)
    if not b: return jsonify({"error": "not found"}), 404
    guild_id = request.args.get("guild_id", "")
    try:
        params = {"guild_id": guild_id} if guild_id else {}
        r = requests.get(f"{b['url']}/api/leaderboard",
                         headers={"X-API-Key": b["key"]}, params=params, timeout=5)
        return jsonify(r.json())
    except Exception as ex:
        return jsonify({"error": str(ex)}), 500


@app.route("/api/bot/<name>/dmall", methods=["POST"])
def bot_dmall(name):
    b = get_bot(name)
    if not b: return jsonify({"error": "not found"}), 404
    guild_id = request.json.get("guild_id") if request.is_json else None
    try:
        r = requests.post(f"{b['url']}/api/dmall",
                          headers={"X-API-Key": b["key"]},
                          json={"guild_id": guild_id}, timeout=10)
        return jsonify(r.json())
    except Exception as ex:
        return jsonify({"error": str(ex)}), 500


@app.route("/api/bot/<name>/workerdmall", methods=["POST"])
def bot_workerdmall(name):
    b = get_bot(name)
    if not b: return jsonify({"error": "not found"}), 404
    try:
        r = requests.post(f"{b['url']}/api/workerdmall",
                          headers={"X-API-Key": b["key"]}, timeout=10)
        return jsonify(r.json())
    except Exception as ex:
        return jsonify({"error": str(ex)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
