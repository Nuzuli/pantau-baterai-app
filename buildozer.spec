[app]

# Nama aplikasi yang tampil di HP
title = PantauBaterai

# Nama paket (unik, huruf kecil, tanpa spasi)
package.name = pantaubaterai

# Domain paket (kebalikan nama pemilik) -> org.nuzuli.pantaubaterai
package.domain = org.nuzuli

# Folder sumber kode (folder ini sendiri)
source.dir = .

# Ekstensi file yang ikut dibundel
source.include_exts = py,png,jpg,kv,atlas

# File yang dikecualikan dari bundel
source.exclude_dirs = tests, .git, .github, venv, .venv

# Versi aplikasi
version = 0.1.0

# Ikon aplikasi
icon.filename = icon.png

# Kebutuhan Python — pustaka standar + kivy + plyer (baca status
# baterai). TIDAK ada certifi: 100% lokal/offline, tidak meminta
# izin INTERNET.
requirements = python3,kivy,plyer

# Orientasi layar: tegak (portrait)
orientation = portrait

# Mode layar penuh: tidak
fullscreen = 0

# --- Pengaturan Android ---
# PENTING: semua token android.* WAJIB di seksi [app] ini.
# Buildozer hanya membaca token dari seksi 'app' (terverifikasi dari
# kode sumber buildozer 1.6.0: getdefault('app', 'android.xxx')).
# Di seksi terpisah [app:android] token-token ini DIABAIKAN total:
# accept_sdk_license jadi False (sdkmanager berhenti di prompt lisensi
# saat build di GitHub Actions) dan izin tidak terbaca.

# Izin Android: TIDAK ADA. Membaca status baterai tidak butuh izin
# khusus, dan aplikasi ini tidak meminta INTERNET.
android.permissions =

# API level
android.api = 33
android.minapi = 21
android.ndk_api = 21

# Terima lisensi SDK secara otomatis (perlu untuk build di GitHub Actions)
android.accept_sdk_license = True

# Jangan perbarui SDK saat build. Buildozer 1.6.0 selalu mengejar
# build-tools versi TERBARU dari daftar sdkmanager — saat ini
# 38.0.0rc1, versi uji coba yang tidak bisa dipasang dari kanal
# stabil, jadi build mati di "Aidl not found". SDK disiapkan duluan
# oleh workflow dengan build-tools stabil, token ini mencegah
# Buildozer menimpanya dengan versi uji coba.
android.skip_update = True

# Kunci python-for-android ke rilis stabil v2024.01.21 (Python 3.11,
# Kivy 2.3.0). Tanpa kunci ini Buildozer mengambil cabang master
# terbaru (Python 3.14) yang pip internalnya rusak dan membuat build
# gagal di tahap install modul.
p4a.branch = v2024.01.21

# Format artefak untuk build RELEASE: aab (Android App Bundle).
# Play Store hanya menerima AAB, bukan APK. Token ini hanya berlaku
# untuk perintah "buildozer android release" — build debug harian
# tetap menghasilkan APK.
android.release_artifact = aab

# Arsitektur target: DUA-DUANYA. Pelajaran dari uji install
# 2026-12-06: Galaxy A02s ber-SoC 64-bit tetapi firmware Android-nya
# 32-bit, jadi APK arm64-v8a murni ditolak ("aplikasi tidak
# kompatibel"). armeabi-v7a wajib ada untuk HP kelas ini, arm64-v8a
# untuk HP 64-bit murni (mis. Pixel 7+).
android.archs = arm64-v8a, armeabi-v7a

[buildozer]

# Tingkat log: 2 = detail (membantu saat build bermasalah)
log_level = 2

warn_on_root = 1
