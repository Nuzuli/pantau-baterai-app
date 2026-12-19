"""PantauBaterai — aplikasi Android (Kivy) v0.1.0.

Pantau baterai secara jujur: persen, status cas, suhu bila
tersedia, riwayat catatan lokal, penurunan persen per jam, panduan
kalibrasi manual, dan pengingat cas 20-80%.

PENTING (kejujuran produk): aplikasi ini TIDAK memperbaiki baterai
aus dan TIDAK mengembalikan kapasitas baterai yang sudah menurun.
Kalibrasi hanya merapikan perkiraan persen yang ditampilkan HP.
Baterai yang sudah aus hanya sembuh dengan diganti.

100% lokal/offline: tanpa izin INTERNET, tanpa akun. Riwayat hanya
tersimpan di HP ini.

Pelajaran Kivy yang dipatuhi:
- background_down StringProperty: isi "" saja.
- Tombol background_normal="".
- State tidak di self.x/self.y/self.center.
- Tanpa emoji/glyph eksotis (kotak kosong di HP kelas bawah).
- Tanpa canvas.before di RelativeLayout; tombol utama di luar
  area scroll.
"""

import json
import os
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

TEAL = (0.0, 0.55, 0.50, 1)
GREEN = (0.13, 0.55, 0.25, 1)
AMBER = (0.72, 0.45, 0.08, 1)
RED = (0.78, 0.12, 0.10, 1)
ROW_GREY = (0.17, 0.17, 0.19, 1)
TEXT_WHITE = (1, 1, 1, 1)
TEXT_DIM = (0.72, 0.72, 0.76, 1)

MAX_RECORDS = 500

GUIDE_TEXT = (
    "Panduan kalibrasi manual (jujur):\n\n"
    "1. Pakai HP sampai baterai sekitar 5%.\n"
    "2. Cas sampai 100% tanpa dipakai bermain; biarkan tercolok "
    "30 menit lagi setelah 100%.\n"
    "3. Cabut, lalu pakai seperti biasa.\n\n"
    "Yang terjadi: perkiraan persen di layar jadi lebih akurat.\n"
    "Yang TIDAK terjadi: kapasitas baterai aus tidak kembali. "
    "Kalau HP hanya tahan 2-3 jam padahal dulu seharian, itu tanda "
    "baterai aus dan solusinya ganti baterai, bukan aplikasi.\n\n"
    "Kebiasaan yang membantu baterai awet:\n"
    "- Cas di kisaran 20-80% untuk pemakaian harian.\n"
    "- Hindari HP kepanasan saat dicas (jangan main game berat "
    "sambil cas).\n"
    "- Pakai charger dan kabel yang layak.\n"
    "- Turunkan kecerahan dan aktifkan penghemat baterai bila perlu."
)


def _btn(text, color=TEAL, height="52dp", font_size="16sp"):
    return Button(
        text=text, font_size=font_size, bold=True, color=TEXT_WHITE,
        background_normal="", background_down="", background_color=color,
        size_hint_y=None, height=height,
    )


def _wrap_label(text="", font_size="16sp", color=TEXT_WHITE, bold=False,
                halign="left"):
    label = Label(text=text, font_size=font_size, color=color, bold=bold,
                  size_hint_y=None, halign=halign, valign="top")
    label.bind(
        width=lambda _i, w: setattr(label, "text_size", (max(w - 16, 10), None)),
        texture_size=lambda _i, s: setattr(label, "height", s[1] + 12),
    )
    return label


def read_battery():
    """Baca baterai via plyer; kembalikan dict atau None bila gagal.

    plyer battery.status: {'percentage': float, 'isCharging': bool}.
    Suhu tidak disediakan plyer; coba BatteryManager Android lewat
    pyjnius bila tersedia, gagal aman ke None.
    """
    info = {"percent": None, "charging": None, "temperature": None}
    try:
        from plyer import battery
        status = battery.status or {}
        pct = status.get("percentage")
        if pct is not None:
            info["percent"] = max(0.0, min(100.0, float(pct)))
        if status.get("isCharging") is not None:
            info["charging"] = bool(status["isCharging"])
    except Exception:
        pass
    try:
        from jnius import autoclass
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        intent_filter = autoclass("android.content.IntentFilter")
        intent = activity.registerReceiver(
            None, intent_filter("android.intent.action.BATTERY_CHANGED"))
        if intent is not None:
            temp_tenths = intent.getIntExtra("temperature", -1)
            if temp_tenths and temp_tenths > 0:
                info["temperature"] = temp_tenths / 10.0
            if info["percent"] is None:
                level = intent.getIntExtra("level", -1)
                scale = intent.getIntExtra("scale", -1)
                if level >= 0 and scale > 0:
                    info["percent"] = level * 100.0 / scale
    except Exception:
        pass
    if info["percent"] is None:
        return None
    return info


def drain_per_hour(records):
    """Penurunan persen/jam dari catatan pertama ke terakhir
    (hanya segmen tidak dicas). None bila data belum cukup."""
    usable = [r for r in records if not r.get("charging")]
    if len(usable) < 2:
        return None
    first, last = usable[0], usable[-1]
    try:
        t0 = datetime.fromisoformat(first["time"])
        t1 = datetime.fromisoformat(last["time"])
    except (KeyError, ValueError):
        return None
    hours = (t1 - t0).total_seconds() / 3600.0
    if hours < 0.25:
        return None
    drop = first["percent"] - last["percent"]
    if drop < 0:
        return None
    return drop / hours


def reminder_text(percent, charging):
    if percent is None:
        return "Pengingat 20-80%: persen baterai belum terbaca."
    if charging and percent >= 80:
        return ("Sudah %d%% dan masih dicas. Untuk awet, cabut di "
                "sekitar 80%%." % round(percent))
    if not charging and percent <= 20:
        return ("Baterai %d%%. Waktunya cas, jangan tunggu sampai "
                "habis." % round(percent))
    return "Di zona aman 20-80%. Lanjutkan seperti biasa."


class PantauBateraiApp(App):
    title = "PantauBaterai"

    def _data_path(self):
        env = os.environ.get("PANTAUBATERAI_DATA_PATH")
        if env:
            return env
        return os.path.join(self.user_data_dir, "pantaubaterai.json")

    def build(self):
        self.records = []
        self.current = None
        self._clear_armed = False
        self._load_data()

        root = BoxLayout(orientation="vertical", padding=10, spacing=8)
        title = Label(text="PantauBaterai", font_size="26sp", bold=True,
                      color=TEXT_WHITE, size_hint_y=None, height="40dp")
        root.add_widget(title)
        subtitle = Label(
            text="Pantau baterai jujur, tanpa janji sulap",
            font_size="14sp", color=TEXT_DIM,
            size_hint_y=None, height="24dp")
        root.add_widget(subtitle)

        tab_bar = BoxLayout(orientation="horizontal", spacing=6,
                            size_hint_y=None, height="48dp")
        self.tab_buttons = {}
        for key, text in (("baterai", "Baterai"), ("riwayat", "Riwayat"),
                          ("panduan", "Panduan")):
            btn = _btn(text, color=ROW_GREY, height="48dp")
            btn.bind(on_release=lambda _b, k=key: self._show_tab(k))
            self.tab_buttons[key] = btn
            tab_bar.add_widget(btn)
        root.add_widget(tab_bar)

        self.panels = {}

        # --- Tab Baterai ---
        panel = BoxLayout(orientation="vertical", spacing=8)
        self.percent_label = Label(
            text="--%", font_size="64sp", bold=True, color=TEXT_WHITE,
            size_hint_y=None, height="90dp")
        panel.add_widget(self.percent_label)
        self.status_label = _wrap_label("Membaca baterai...",
                                        halign="center")
        panel.add_widget(self.status_label)
        self.reminder_label = _wrap_label("", color=TEXT_DIM,
                                          halign="center")
        panel.add_widget(self.reminder_label)
        self.refresh_button = _btn("Perbarui")
        self.refresh_button.bind(
            on_release=lambda _b: self._on_refresh())
        panel.add_widget(self.refresh_button)
        self.record_button = _btn("Catat Sekarang", color=GREEN)
        self.record_button.bind(
            on_release=lambda _b: self._on_record())
        panel.add_widget(self.record_button)
        self.action_status = _wrap_label("", color=TEXT_DIM,
                                         halign="center")
        panel.add_widget(self.action_status)
        panel.add_widget(Label())  # pengisi
        self.panels["baterai"] = panel

        # --- Tab Riwayat ---
        panel = BoxLayout(orientation="vertical", spacing=8)
        self.drain_label = _wrap_label("", bold=True)
        panel.add_widget(self.drain_label)
        self.history_scroll = ScrollView()
        self.history_label = _wrap_label("")
        self.history_scroll.add_widget(self.history_label)
        panel.add_widget(self.history_scroll)
        self.clear_button = _btn("Hapus Riwayat", color=RED)
        self.clear_button.bind(
            on_release=lambda _b: self._on_clear_history())
        panel.add_widget(self.clear_button)
        self.panels["riwayat"] = panel

        # --- Tab Panduan ---
        panel = BoxLayout(orientation="vertical", spacing=8)
        scroll = ScrollView()
        scroll.add_widget(_wrap_label(GUIDE_TEXT))
        panel.add_widget(scroll)
        self.panels["panduan"] = panel

        self.panel_holder = BoxLayout(orientation="vertical")
        root.add_widget(self.panel_holder)
        self._show_tab("baterai")
        self._refresh_history()
        Clock.schedule_once(lambda _dt: self._on_refresh(), 0.2)
        return root

    # --- data ---
    def _load_data(self):
        try:
            with open(self._data_path(), encoding="utf-8") as handle:
                data = json.load(handle)
            records = data.get("records", [])
            if isinstance(records, list):
                self.records = [r for r in records
                                if isinstance(r, dict)
                                and "percent" in r and "time" in r]
        except Exception:
            self.records = []

    def _save_data(self):
        try:
            path = self._data_path()
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            with open(path, "w", encoding="utf-8") as handle:
                json.dump({"records": self.records[-MAX_RECORDS:]},
                          handle)
            return True
        except Exception:
            return False

    # --- UI ---
    def _show_tab(self, key):
        self.panel_holder.clear_widgets()
        self.panel_holder.add_widget(self.panels[key])
        for name, btn in self.tab_buttons.items():
            btn.background_color = TEAL if name == key else ROW_GREY
        self.current_tab = key

    def _on_refresh(self, info=None):
        if info is None:
            info = read_battery()
        self.current = info
        if info is None:
            self.percent_label.text = "--%"
            self.status_label.text = (
                "Baterai tidak bisa dibaca di perangkat ini. "
                "Coba tombol Perbarui lagi.")
            self.reminder_label.text = reminder_text(None, None)
            return False
        pct = info["percent"]
        self.percent_label.text = "%d%%" % round(pct)
        self.percent_label.color = (
            RED if pct <= 20 else AMBER if pct <= 35 else GREEN)
        parts = ["Sedang dicas" if info.get("charging")
                 else "Tidak dicas"]
        if info.get("temperature") is not None:
            parts.append("suhu %.1f C" % info["temperature"])
        else:
            parts.append("suhu tidak tersedia")
        self.status_label.text = " | ".join(parts)
        self.reminder_label.text = reminder_text(
            pct, info.get("charging"))
        return True

    def _on_record(self, info=None, when=None):
        if info is None:
            info = self.current or read_battery()
        if info is None:
            self.action_status.text = (
                "Tidak bisa mencatat: baterai belum terbaca.")
            return False
        record = {
            "time": (when or datetime.now()).isoformat(timespec="seconds"),
            "percent": round(float(info["percent"]), 1),
            "charging": bool(info.get("charging")),
            "temperature": info.get("temperature"),
        }
        self.records.append(record)
        self.records = self.records[-MAX_RECORDS:]
        saved = self._save_data()
        self._refresh_history()
        self.action_status.text = (
            "Tercatat: %d%% pukul %s." % (
                round(record["percent"]),
                record["time"][11:16]))
        if not saved:
            self.action_status.text += " (gagal menyimpan ke berkas)"
        return True

    def _refresh_history(self):
        rate = drain_per_hour(self.records)
        if rate is None:
            self.drain_label.text = (
                "Penurunan per jam: belum cukup data. Catat persen "
                "sekarang, lalu catat lagi beberapa jam kemudian "
                "tanpa dicas di antaranya.")
        else:
            self.drain_label.text = (
                "Penurunan rata-rata: %.1f%% per jam "
                "(perkiraan kasar dari catatanmu)." % rate)
        if not self.records:
            self.history_label.text = "Belum ada catatan."
            return
        lines = []
        for record in reversed(self.records[-60:]):
            stamp = record["time"].replace("T", " ")[:16]
            cas = "dicas" if record.get("charging") else "tidak dicas"
            temp = record.get("temperature")
            temp_text = (" | %.1f C" % temp) if temp is not None else ""
            bar = "#" * max(1, int(record["percent"] / 5))
            lines.append("%s  %3d%%  %s%s\n%s" % (
                stamp, round(record["percent"]), cas, temp_text, bar))
        self.history_label.text = "\n".join(lines)

    def _on_clear_history(self):
        if not self.records:
            return False
        if not self._clear_armed:
            self._clear_armed = True
            self.clear_button.text = "Ketuk lagi untuk menghapus"
            return False
        self._clear_armed = False
        self.clear_button.text = "Hapus Riwayat"
        self.records = []
        self._save_data()
        self._refresh_history()
        return True


if __name__ == "__main__":
    Window.clearcolor = (0.05, 0.05, 0.07, 1)
    PantauBateraiApp().run()
