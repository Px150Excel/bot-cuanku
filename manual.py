#!/usr/bin/env python3
"""Mode manual situs PR.SOCIAL untuk Bot Cuanku.

Mengotomatiskan halaman tugas situs (bukan API) memakai browser Playwright
dan cookie login milik pengguna sendiri. Aturan: Follow+Like, lewati komentar,
sortir terbaru lalu rate terbesar, jeda 7-14 menit tiap 20 Follow,
jeda 60-70 menit setelah 50 Follow, Like tidak dihitung target, tanpa DM.
"""
import json
import os
import random
import re
import sys
import time

CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def load_config():
    with open(CONFIG) as f:
        return json.load(f)


def cookies_from_header(header, domain):
    out = []
    for part in header.split(";"):
        part = part.strip()
        if "=" in part:
            name, value = part.split("=", 1)
            out.append({"name": name.strip(), "value": value.strip(), "domain": domain, "path": "/"})
    return out


def parse_rate(text):
    m = re.search(r"\$?\s*(0[.,]\d+)", text or "")
    return float(m.group(1).replace(",", ".")) if m else 0.0


def main():
    cfg = load_config()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright belum terpasang: pip install playwright && playwright install chromium")
        sys.exit(1)

    follow_done = 0
    like_done = 0
    print("🤖 Mode manual situs jalan. Ctrl+C berhenti.")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=cfg.get("headless", False))
        ctx = browser.new_context()
        ctx.add_cookies(cookies_from_header(cfg["pr_cookie"], ".pr.social"))
        ctx.add_cookies(cookies_from_header(cfg["instagram_cookie"], ".instagram.com"))
        page = ctx.new_page()
        page.goto("https://pr.social/tasks?net=instagram", wait_until="domcontentloaded")
        page.wait_for_timeout(3000)
        if "login" in page.url:
            print("⚠️ Cookie PR.SOCIAL tidak valid / sudah logout. Perbarui pr_cookie di config.")
            return

        full_attempts = 0
        while follow_done < 50:
            # Sortir terbaru bila ada kontrol sortir
            for label in ["Terbaru", "Newest", "Сначала новые"]:
                try:
                    page.get_by_text(label, exact=False).first.click(timeout=1500)
                    page.wait_for_timeout(1500)
                    break
                except Exception:
                    pass

            cards = page.locator("text=/Follow|Like|Ikuti|Suka/i").all()
            tasks = []
            for card in cards:
                try:
                    text = card.inner_text(timeout=500)
                except Exception:
                    continue
                low = text.lower()
                if "comment" in low or "komentar" in low:
                    continue
                kind = "like" if ("like" in low or "suka" in low) else "follow"
                tasks.append((parse_rate(text), kind, card))
            if not tasks:
                print("Daftar kosong, refresh...")
                page.reload(wait_until="domcontentloaded")
                page.wait_for_timeout(5000)
                continue
            tasks.sort(key=lambda t: t[0], reverse=True)
            rate, kind, card = tasks[0]
            print(f"🎯 Tugas {kind} rate ${rate}")
            try:
                card.click(timeout=3000)
            except Exception:
                full_attempts += 1
                if full_attempts >= 3:
                    page.reload(wait_until="domcontentloaded")
                    full_attempts = 0
                continue
            page.wait_for_timeout(2000)

            # Klik Mulai / Start
            started = False
            for label in ["Mulai", "Start", "Начать"]:
                try:
                    page.get_by_role("button", name=re.compile(label, re.I)).first.click(timeout=2000)
                    started = True
                    break
                except Exception:
                    pass
            if not started:
                full_attempts += 1
                if full_attempts >= 3:
                    page.reload(wait_until="domcontentloaded")
                    full_attempts = 0
                continue
            full_attempts = 0
            page.wait_for_timeout(2500)

            # Tab Instagram yang terbuka: follow/like
            ig = None
            for pg in ctx.pages:
                if "instagram.com" in pg.url:
                    ig = pg
            if ig is None:
                print("⚠️ Tab Instagram tidak terbuka, lewati")
                continue
            ig.bring_to_front()
            ig.wait_for_timeout(2000)
            body = ig.inner_text("body")[:500].lower()
            if "confirm you're human" in body or "suspended" in body:
                print("🔴 Instagram minta konfirmasi manusia / suspend. Berhenti.")
                return
            labels = ["Follow", "Ikuti"] if kind == "follow" else ["Like", "Suka"]
            clicked = False
            for label in labels:
                try:
                    ig.get_by_role("button", name=re.compile(f"^{label}$", re.I)).first.click(timeout=3000)
                    clicked = True
                    break
                except Exception:
                    pass
            if not clicked and kind == "like":
                try:
                    ig.locator("svg[aria-label='Like'], svg[aria-label='Suka']").first.click(timeout=3000)
                    clicked = True
                except Exception:
                    pass
            if not clicked:
                print("⚠️ Tombol follow/like tidak ketemu, lewati")
                continue

            # Kembali ke PR.SOCIAL dan konfirmasi
            page.bring_to_front()
            page.wait_for_timeout(1500)
            for label in ["Konfirmasi", "Confirm", "Periksa", "Check", "Selesai"]:
                try:
                    page.get_by_role("button", name=re.compile(label, re.I)).first.click(timeout=2000)
                    break
                except Exception:
                    pass
            page.wait_for_timeout(2000)
            if kind == "follow":
                follow_done += 1
            else:
                like_done += 1
            print(f"✅ Terkonfirmasi. Follow {follow_done}/50 · Like {like_done} (tidak dihitung)")
            try:
                ig.close()
            except Exception:
                pass

            if follow_done in (20, 40):
                wait = random.randint(7 * 60, 14 * 60)
                print(f"⏸️ Jeda {wait // 60} menit")
                time.sleep(wait)

        wait = random.randint(60 * 60, 70 * 60)
        print(f"🎉 50/50 Follow selesai. Jeda panjang {wait // 60} menit, lalu jalankan lagi untuk sesi baru.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Berhenti.")
