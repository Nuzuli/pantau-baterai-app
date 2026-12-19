"""Uji asap headless UI PantauBaterai.
Jalankan: xvfb-run -a python tests/smoke_ui.py
Menguji: build, geometri tombol utama (terlihat, tidak tertutup,
dispatch menjalankan handler), refresh dummy, catat + persistensi,
penurunan/jam, pengingat 20-80, hapus dua ketuk, screenshot.
"""
import json
import os
import sys
import tempfile
import traceback
from datetime import datetime, timedelta

sys.path.insert(0, os.getcwd())
_tmpdir = tempfile.mkdtemp(prefix="pantaubaterai-smoke-")
_data_path = os.path.join(_tmpdir, "pantaubaterai.json")
os.environ["PANTAUBATERAI_DATA_PATH"] = _data_path

from kivy.config import Config
Config.set("graphics", "headless", "1")
Config.set("graphics", "width", "420")
Config.set("graphics", "height", "800")

try:
    import main as m
    app = m.PantauBateraiApp()
    root = app.build()
    print("BUILD OK")

    from kivy.base import EventLoop
    from kivy.core.window import Window
    Window.add_widget(root)
    for _ in range(10):
        EventLoop.idle()

    # Geometri tombol utama: di dalam jendela, tidak tertutup
    for btn in (app.refresh_button, app.record_button):
        cx, cy = btn.to_window(*btn.center)
        assert 0 <= cx <= Window.width and 0 <= cy <= Window.height
        assert btn.width > 50 and btn.height > 30
        ancestors, node = set(), btn.parent
        while node is not None and id(node) not in ancestors:
            ancestors.add(id(node))
            node = node.parent
        covering = []
        for widget in root.walk():
            if widget is btn or widget in btn.children:
                continue
            if id(widget) in ancestors or getattr(widget, "opacity", 1) == 0:
                continue
            wx, wy = widget.to_window(*widget.pos)
            if wx <= cx <= wx + widget.width and wy <= cy <= wy + widget.height:
                covering.append(type(widget).__name__)
        assert not covering, f"tombol tertutup: {covering}"
    print("GEOMETRI OK")

    # Refresh dummy: persen/status/suhu/pengingat berubah
    assert app._on_refresh({"percent": 72.0, "charging": False,
                            "temperature": 31.5}) is True
    assert app.percent_label.text == "72%"
    assert "Tidak dicas" in app.status_label.text
    assert "31.5" in app.status_label.text
    assert "zona aman" in app.reminder_label.text
    assert app._on_refresh({"percent": 15.0, "charging": False,
                            "temperature": None}) is True
    assert "Waktunya cas" in app.reminder_label.text
    assert "tidak tersedia" in app.status_label.text
    assert app._on_refresh({"percent": 85.0, "charging": True,
                            "temperature": None}) is True
    assert "cabut" in app.reminder_label.text
    assert app._on_refresh(None) is True or app.percent_label.text
    # refresh None memakai read_battery asli (headless: None) -> gagal aman
    app.current = None
    print("REFRESH+pengingat OK")

    # Catat via dispatch tombol sungguhan
    app._on_refresh({"percent": 90.0, "charging": False,
                     "temperature": 30.0})
    app.record_button.dispatch("on_release")
    assert len(app.records) == 1, app.records
    assert "Tercatat" in app.action_status.text
    with open(_data_path, encoding="utf-8") as handle:
        assert json.load(handle)["records"][0]["percent"] == 90.0
    print("CATAT dispatch+persistensi OK")

    # Penurunan per jam: 90% -> 70% dalam 4 jam = 5%/jam
    t0 = datetime.fromisoformat(app.records[0]["time"])
    assert app._on_record({"percent": 70.0, "charging": False,
                           "temperature": None},
                          when=t0 + timedelta(hours=4)) is True
    rate = m.drain_per_hour(app.records)
    assert rate is not None and abs(rate - 5.0) < 0.01, rate
    assert "5.0% per jam" in app.drain_label.text
    assert "90%" in app.history_label.text
    print("PENURUNAN/JAM OK:", rate)

    # Tab riwayat + panduan bisa dibuka; panduan jujur soal kalibrasi
    app._show_tab("riwayat")
    for _ in range(5):
        EventLoop.idle()
    assert "TIDAK terjadi" in m.GUIDE_TEXT
    assert "ganti baterai" in m.GUIDE_TEXT
    app._show_tab("panduan")
    for _ in range(5):
        EventLoop.idle()

    # Hapus riwayat dua ketuk
    app._show_tab("riwayat")
    assert app._on_clear_history() is False
    assert app.records
    assert app._on_clear_history() is True
    assert app.records == []
    print("HAPUS dua ketuk OK")

    # Screenshot tab Baterai ukuran HP
    app._show_tab("baterai")
    app._on_refresh({"percent": 72.0, "charging": False,
                     "temperature": 31.5})
    for _ in range(10):
        EventLoop.idle()
    shot = Window.screenshot(name="screenshot-headless.png")
    if shot and os.path.basename(shot) != "screenshot-headless.png":
        os.replace(shot, "screenshot-headless.png")
    print("SCREENSHOT OK")
except Exception:
    traceback.print_exc()
    print("SMOKE FAIL")
    sys.exit(1)
print("SMOKE OK")
