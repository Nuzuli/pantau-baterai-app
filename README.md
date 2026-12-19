# PantauBaterai

Aplikasi Android (Kivy) untuk memantau baterai secara jujur:
persen, status cas, suhu bila tersedia, riwayat catatan lokal,
perkiraan penurunan persen per jam, panduan kalibrasi manual, dan
pengingat cas 20-80%.

**Jujur soal kalibrasi:** aplikasi ini tidak memperbaiki baterai
aus dan tidak mengembalikan kapasitas yang sudah menurun.
Kalibrasi hanya merapikan perkiraan persen yang ditampilkan HP.
Baterai aus solusinya diganti.

100% lokal/offline: tanpa izin INTERNET, tanpa akun. Riwayat hanya
tersimpan di HP.

## Fitur

- Tab **Baterai**: persen besar berwarna (merah <=20%, kuning
  <=35%, hijau di atasnya), status dicas/tidak, suhu bila perangkat
  menyediakannya, pengingat zona 20-80%, tombol Perbarui dan
  Catat Sekarang.
- Tab **Riwayat**: daftar catatan (waktu, persen, status cas, suhu,
  batang persen) dan perkiraan penurunan persen per jam dari
  catatan tanpa dicas. Hapus riwayat dengan konfirmasi dua ketuk.
- Tab **Panduan**: langkah kalibrasi manual dan kebiasaan yang
  membantu baterai awet, tanpa janji sulap.

## Build

APK dibangun GitHub Actions (`.github/workflows/build-apk.yml`,
Buildozer, arm64-v8a + armeabi-v7a) dan diterbitkan sebagai GitHub
Release. Uji asap headless wajib sebelum rilis:

```
xvfb-run -a python tests/smoke_ui.py
```

Paket: `org.nuzuli.pantaubaterai`, versi 0.1.0, lisensi MIT.
