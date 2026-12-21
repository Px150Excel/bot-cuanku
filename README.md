# Bot Cuanku 🤖💰

Bot worker tugas Instagram PR.SOCIAL. **Gratis, tanpa lisensi, tanpa durasi.**
Kode original, bukan salinan bot berbayar mana pun.

## Dua mode
- `"mode": "manual"` — tugas manual situs seperti di browser: buka halaman
  tugas PR.SOCIAL, sortir terbaru, pilih rate terbesar, Follow+Like,
  lewati komentar, jeda 7–14 menit tiap 20 Follow, 50 Follow lalu jeda
  60–70 menit, Like tidak dihitung target, tanpa DM.
  Butuh Playwright: `pip install playwright && playwright install chromium`
  Login mode manual **cookie saja**: isi `pr_cookie` dan `instagram_cookie`, tanpa API key, tanpa password.
- `"mode": "api"` — worker API key, batas 25/jam dan 75/hari.

## Cara kerja mode API
1. Mengambil order Follow dari Worker API resmi PR.SOCIAL.
2. Melakukan follow memakai cookie sesi Instagram milikmu sendiri.
3. Mengonfirmasi order ke PR.SOCIAL (status `on_check`, dibayar setelah verifikasi).
4. Jeda acak 7–14 menit tiap 20 tugas, batas 25/jam (aturan warmup API).

## Persiapan
1. Ambil API key di PR.SOCIAL (menu Worker API), akun Instagram harus sudah
   terhubung ke API dan terkonfirmasi. Isi `username` dengan username Instagram yang terhubung ke API.
2. Salin cookie Instagram dari browser (sessionid, csrftoken, ds_user_id).
   Jangan bagikan cookie ini ke siapa pun.
3. `cp config.example.json config.json` lalu isi semua kolomnya.

## Menjalankan (Termux / Linux)
```bash
pkg install python -y   # Termux saja
python bot.py
```
Tidak ada dependensi tambahan, hanya Python standar.

## Catatan jujur
- Penghasilan API dibekukan 24–48 jam sebelum bisa ditarik.
- Follow dibayar hanya setelah lolos verifikasi PR.SOCIAL.
- Pakai akun cadangan, bukan akun utama. Risiko pembatasan Instagram tetap ada.
