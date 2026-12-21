#!/usr/bin/env python3
"""Bot Cuanku - worker tugas Instagram PR.SOCIAL, gratis tanpa lisensi.

Kode original. Memakai Worker API resmi PR.SOCIAL untuk mengambil order,
lalu melakukan follow lewat sesi Instagram milik pengguna sendiri.
"""
import json
import os
import random
import sys
import time
import urllib.parse
import urllib.request

BASE = "https://api.pr.social/api/v1"
CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def load_config():
    if not os.path.exists(CONFIG):
        print("config.json belum ada. Salin config.example.json jadi config.json lalu isi.")
        sys.exit(1)
    with open(CONFIG) as f:
        return json.load(f)


def api(cfg, path, params=None):
    params = dict(params or {})
    params["api_token"] = cfg["api_token"]
    url = f"{BASE}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "BotCuanku/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())


def ig_follow(cfg, user_id):
    """Follow akun Instagram memakai cookie sesi pengguna sendiri."""
    cookie = cfg["instagram_cookie"]
    csrf = ""
    for part in cookie.split(";"):
        part = part.strip()
        if part.startswith("csrftoken="):
            csrf = part.split("=", 1)[1]
    url = f"https://www.instagram.com/web/friendships/{user_id}/follow/"
    req = urllib.request.Request(url, data=b"", method="POST")
    req.add_header("Cookie", cookie)
    req.add_header("X-CSRFToken", csrf)
    req.add_header("X-Instagram-AJAX", "1")
    req.add_header("X-Requested-With", "XMLHttpRequest")
    req.add_header("Referer", "https://www.instagram.com/")
    req.add_header("User-Agent", "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.status, resp.read().decode(errors="replace")[:200]


def ig_user_id(cfg, username):
    """Ambil ID numerik akun Instagram dari username, pakai cookie sendiri."""
    url = f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}"
    req = urllib.request.Request(url)
    req.add_header("Cookie", cfg["instagram_cookie"])
    req.add_header("X-IG-App-ID", "936619743392459")
    req.add_header("User-Agent", "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36")
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read())
    return data["data"]["user"]["id"]


def dashboard(done, paid_note, started):
    mins = int((time.time() - started) // 60)
    print(f"\r🤖 Cuanku | selesai sesi ini: {done} | runtime {mins} mnt | {paid_note}   ", end="", flush=True)


def main():
    cfg = load_config()
    username = cfg["username"]
    max_per_hour = int(cfg.get("max_per_hour", 25))
    pause_after = int(cfg.get("pause_after", 20))
    done = 0
    started = time.time()
    print("🤖 Bot Cuanku jalan. Gratis, tanpa lisensi. Ctrl+C untuk berhenti.")
    while True:
        try:
            order = api(cfg, "/getOrder", {"account_identity": username, "service_id": 1})
        except Exception as e:
            print(f"\n⚠️ Gagal ambil order: {e}, coba lagi 60 detik")
            time.sleep(60)
            continue
        if not order or order.get("error") or not order.get("id"):
            dashboard(done, "order kosong, menunggu...", started)
            time.sleep(30)
            continue
        order = order.get("response", order)
        target_url = order.get("url", "")
        username = target_url.rstrip("/").split("/")[-1] if target_url else "?"
        target_id = ig_user_id(cfg, username)
        print(f"\n🎯 Order {order['id']}: follow @{username} rate ${order.get('price', '?')}")
        try:
            status, _ = ig_follow(cfg, target_id)
            print(f"   Instagram: HTTP {status}")
        except Exception as e:
            print(f"   ⚠️ Follow gagal: {e}")
            api(cfg, "/ignore", {"account_identity": username, "order_id": order["id"]})
            time.sleep(10)
            continue
        time.sleep(random.uniform(3, 7))
        try:
            result = api(cfg, "/check", {"account_identity": username, "order_id": order["id"]})
            print(f"   Konfirmasi PR.SOCIAL: {result}")
        except Exception as e:
            print(f"   ⚠️ Konfirmasi gagal: {e}")
        done += 1
        dashboard(done, "on_check menunggu verifikasi", started)
        if done % pause_after == 0:
            wait = random.randint(7 * 60, 14 * 60)
            print(f"\n⏸️ Jeda {wait // 60} menit setelah {done} tugas")
            time.sleep(wait)
        elif done >= max_per_hour:
            print("\n⏸️ Batas per jam tercapai, jeda 60 menit")
            time.sleep(3600)
            done = 0
        else:
            time.sleep(random.uniform(5, 15))


if __name__ == "__main__":
    try:
        cfg = load_config()
        if cfg.get("mode") == "manual":
            import manual
            manual.main()
        else:
            main()
    except KeyboardInterrupt:
        print("\n👋 Bot berhenti.")
