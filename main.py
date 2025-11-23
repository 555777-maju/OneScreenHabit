# ONE-SCREEN HABIT — ANDROID / KIVY PREMIUM (FULL-COLOR + NOTEBOOK)
# Partner in Crime © Commander

import json
import os
import calendar
from datetime import date

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.utils import get_color_from_hex
from kivy.graphics import Color, RoundedRectangle, Rectangle


DATA_FILE = "habits.json"
MAX_HABITS = 12

MONTH_NAMES_ID = {
    1: "Januari",
    2: "Februari",
    3: "Maret",
    4: "April",
    5: "Mei",
    6: "Juni",
    7: "Juli",
    8: "Agustus",
    9: "September",
    10: "Oktober",
    11: "November",
    12: "Desember",
}

# ========= WARNA THEME =========
COLOR_BG_MAIN = get_color_from_hex("#ECEFF1")   # background app
COLOR_HEADER = get_color_from_hex("#1E88E5")    # biru header
COLOR_HEADER_TEXT = get_color_from_hex("#FFFFFF")

COLOR_CARD = get_color_from_hex("#FFFFFF")      # kartu habit
COLOR_CARD_BORDER = get_color_from_hex("#CFD8DC")

COLOR_DAY_OFF = get_color_from_hex("#CFD8DC")  # hari belum done
COLOR_DAY_ON = get_color_from_hex("#43A047")   # hijau done
COLOR_DAY_TEXT = get_color_from_hex("#263238")
COLOR_DAY_TEXT_ON = get_color_from_hex("#FFFFFF")

COLOR_TODAY_BORDER = get_color_from_hex("#FFB300")  # oranye highlight hari ini

COLOR_RESET = get_color_from_hex("#E53935")
COLOR_ADD = get_color_from_hex("#43A047")


class Habit:
    def __init__(self, name, logs=None):
        # logs: date_key -> bool ATAU {"done": bool, "note": str}
        self.name = name
        self.logs = logs or {}

    def to_dict(self):
        return {"name": self.name, "logs": self.logs}

    @classmethod
    def from_dict(cls, data):
        name = (data.get("name") or "").strip()
        logs = data.get("logs", {})
        if not isinstance(logs, dict):
            logs = {}
        return cls(name=name, logs=logs)


class DayToggle(ToggleButton):
    """Tombol hari dengan warna premium + double-tap → catatan."""

    def __init__(self, **kwargs):
        self.is_today = kwargs.pop("is_today", False)
        super().__init__(**kwargs)

        self.background_normal = ""  # pakai background_color saja
        self.font_size = 14
        self.color = COLOR_DAY_TEXT
        self.markup = False
        self.border_radius = 10

        # canvas custom (rounded rectangle + border jika today)
        with self.canvas.before:
            self._bg_color_instr = Color(rgba=COLOR_DAY_OFF)
            self._bg_rect = RoundedRectangle(radius=[(self.border_radius, self.border_radius,
                                                     self.border_radius, self.border_radius)])
            if self.is_today:
                self._border_color_instr = Color(rgba=COLOR_TODAY_BORDER)
                self._border_rect = RoundedRectangle(
                    radius=[(self.border_radius, self.border_radius,
                             self.border_radius, self.border_radius)]
                )
            else:
                self._border_color_instr = None
                self._border_rect = None

        self.bind(pos=self._update_rect, size=self._update_rect)
        self._apply_state_visual(initial=True)

    def _update_rect(self, *args):
        # background
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

        # border hanya untuk hari ini
        if self._border_rect is not None:
            # sedikit lebih besar dari bg
            pad = 1.5
            self._border_rect.pos = (self.x - pad, self.y - pad)
            self._border_rect.size = (self.width + 2 * pad, self.height + 2 * pad)

    def _apply_state_visual(self, initial=False):
        # pilih warna berdasarkan state
        if self.state == "down":
            self._bg_color_instr.rgba = COLOR_DAY_ON
            self.color = COLOR_DAY_TEXT_ON
        else:
            self._bg_color_instr.rgba = COLOR_DAY_OFF
            self.color = COLOR_DAY_TEXT

        # border hari ini tetap oranye
        if self.is_today and self._border_color_instr is not None:
            self._border_color_instr.rgba = COLOR_TODAY_BORDER

    def on_state(self, instance, value):
        self._apply_state_visual()

    def on_touch_down(self, touch):
        # Deteksi double-tap
        if self.collide_point(*touch.pos) and getattr(touch, "is_double_tap", False):
            app = App.get_running_app()
            if hasattr(app, "open_note_popup"):
                app.open_note_popup(self)
            return True
        return super().on_touch_down(touch)


class HabitApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.habits = []
        today = date.today()
        self.current_year = today.year
        self.current_month = today.month
        self.today_date = today
        self.month_label = None
        self.habit_container = None

    # ========================================
    #               LOAD / SAVE
    # ========================================
    def load_data(self):
        if not os.path.exists(DATA_FILE):
            self.habits = []
            return
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
        except Exception:
            self.habits = []
            return

        self.habits = []
        for h in raw.get("habits", []):
            habit = Habit.from_dict(h)
            if habit.name:
                self.habits.append(habit)

    def save_data(self):
        data = {"habits": [h.to_dict() for h in self.habits]}
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    # ========================================
    #            WAKTU / TANGGAL
    # ========================================
    def month_info(self):
        year = self.current_year
        month = self.current_month
        month_name = MONTH_NAMES_ID.get(month, str(month))
        _, days_in_month = calendar.monthrange(year, month)
        return year, month, month_name, days_in_month

    # ========================================
    #                BUILD UI
    # ========================================
    def build(self):
        self.title = "ONE-SCREEN HABIT — Partner in Crime © Commander"
        self.load_data()

        root = BoxLayout(orientation="vertical")

        # background global
        with root.canvas.before:
            Color(rgba=COLOR_BG_MAIN)
            self._root_bg_rect = Rectangle(size=root.size, pos=root.pos)
        root.bind(size=self._update_root_rect, pos=self._update_root_rect)

        # ---------------- HEADER ----------------
        header = BoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=56,
            padding=[8, 8, 8, 8],
            spacing=8,
        )
        with header.canvas.before:
            Color(rgba=COLOR_HEADER)
            self._header_bg_rect = Rectangle(size=header.size, pos=header.pos)
        header.bind(size=self._update_header_rect, pos=self._update_header_rect)

        btn_prev = Button(text="<", size_hint_x=None, width=48, background_normal="", background_color=COLOR_HEADER)
        btn_prev.color = COLOR_HEADER_TEXT
        btn_prev.bind(on_release=self.prev_month)

        btn_next = Button(text=">", size_hint_x=None, width=48, background_normal="", background_color=COLOR_HEADER)
        btn_next.color = COLOR_HEADER_TEXT
        btn_next.bind(on_release=self.next_month)

        year, month, month_name, _ = self.month_info()
        self.month_label = Label(
            text=f"{month_name} {year}",
            halign="center",
            valign="middle",
            color=COLOR_HEADER_TEXT,
            font_size=18,
        )
        self.month_label.bind(size=self._update_month_label)

        btn_add = Button(text="+", size_hint_x=None, width=60, background_normal="", background_color=COLOR_ADD)
        btn_add.color = COLOR_HEADER_TEXT
        btn_add.bind(on_release=self.open_add_habit_popup)

        btn_reset = Button(text="Reset", size_hint_x=None, width=80, background_normal="", background_color=COLOR_RESET)
        btn_reset.color = COLOR_HEADER_TEXT
        btn_reset.bind(on_release=self.reset_current_month)

        header.add_widget(btn_prev)
        header.add_widget(self.month_label)
        header.add_widget(btn_next)
        header.add_widget(btn_add)
        header.add_widget(btn_reset)

        # ---------------- BODY ----------------
        scroll = ScrollView(size_hint=(1, 1))
        self.habit_container = GridLayout(
            cols=1,
            size_hint_y=None,
            padding=[8, 8, 8, 8],
            spacing=8,
        )
        self.habit_container.bind(minimum_height=self.habit_container.setter("height"))
        scroll.add_widget(self.habit_container)

        root.add_widget(header)
        root.add_widget(scroll)

        self.refresh_habits_view()
        return root

    def _update_root_rect(self, instance, value):
        self._root_bg_rect.size = instance.size
        self._root_bg_rect.pos = instance.pos

    def _update_header_rect(self, instance, value):
        self._header_bg_rect.size = instance.size
        self._header_bg_rect.pos = instance.pos

    def _update_month_label(self, instance, value):
        instance.text_size = value

    # ========================================
    #        GANTI BULAN (NAVIGATION)
    # ========================================
    def prev_month(self, instance):
        if self.current_month == 1:
            self.current_month = 12
            self.current_year -= 1
        else:
            self.current_month -= 1
        self.update_month_header()
        self.refresh_habits_view()

    def next_month(self, instance):
        if self.current_month == 12:
            self.current_month = 1
            self.current_year += 1
        else:
            self.current_month += 1
        self.update_month_header()
        self.refresh_habits_view()

    def update_month_header(self):
        year, month, month_name, _ = self.month_info()
        self.month_label.text = f"{month_name} {year}"

    # ========================================
    #      RENDER HABIT SATU PER SATU
    # ========================================
    def refresh_habits_view(self):
        self.habit_container.clear_widgets()
        year, month, _, days_in_month = self.month_info()

        if not self.habits:
            info = Label(
                text="[i] Belum ada habit.\nTekan tombol + untuk menambah.",
                halign="center",
                valign="middle",
                color=COLOR_DAY_TEXT,
            )
            info.bind(size=lambda inst, val: setattr(inst, "text_size", val))
            self.habit_container.add_widget(info)
            return

        # kartu habit
        for habit in self.habits:
            row = BoxLayout(orientation="horizontal", size_hint_y=None, height=72, spacing=8, padding=[8, 8, 8, 8])

            # card background
            with row.canvas.before:
                Color(rgba=COLOR_CARD)
                bg_rect = RoundedRectangle(
                    radius=[(16, 16, 16, 16)],
                    pos=row.pos,
                    size=row.size,
                )
                Color(rgba=COLOR_CARD_BORDER)
                border_rect = RoundedRectangle(
                    radius=[(16, 16, 16, 16)],
                    pos=(row.x - 1, row.y - 1),
                    size=(row.width + 2, row.height + 2),
                )

            def update_row_rect(instance, val, bg=bg_rect, br=border_rect):
                bg.pos = instance.pos
                bg.size = instance.size
                br.pos = (instance.x - 1, instance.y - 1)
                br.size = (instance.width + 2, instance.height + 2)

            row.bind(pos=update_row_rect, size=update_row_rect)

            # KIRI (nama habit)
            name_btn = Button(
                text=habit.name,
                size_hint_x=None,
                width=170,
                background_normal="",
                background_color=[0, 0, 0, 0],
                color=COLOR_DAY_TEXT,
                halign="left",
                valign="middle",
            )
            name_btn.text_size = (160, None)
            name_btn.habit_ref = habit
            name_btn.bind(on_release=self.open_rename_habit_popup)

            # TENGAH (hari-hari)
            day_scroll = ScrollView(size_hint=(1, 1), do_scroll_x=True, do_scroll_y=False)
            day_grid = GridLayout(
                cols=days_in_month,
                size_hint_y=1,
                size_hint_x=None,
                spacing=4,
            )
            day_grid.bind(minimum_width=day_grid.setter("width"))

            for day in range(1, days_in_month + 1):
                date_key = f"{year:04d}-{month:02d}-{day:02d}"
                raw = habit.logs.get(date_key, False)
                if isinstance(raw, dict):
                    current = bool(raw.get("done", False))
                else:
                    current = bool(raw)

                # cek apakah ini hari ini
                is_today = (
                    year == self.today_date.year
                    and month == self.today_date.month
                    and day == self.today_date.day
                )

                btn = DayToggle(
                    text=str(day),
                    size_hint=(None, 1),
                    width=42,
                    state="down" if current else "normal",
                    is_today=is_today,
                )
                btn.habit_ref = habit
                btn.date_key = date_key
                btn.bind(on_release=self.toggle_day_state)
                day_grid.add_widget(btn)

            day_scroll.add_widget(day_grid)

            # KANAN (hapus habit)
            del_btn = Button(
                text="X",
                size_hint_x=None,
                width=40,
                background_normal="",
                background_color=[0, 0, 0, 0],
                color=get_color_from_hex("#D32F2F"),
                font_size=18,
            )
            del_btn.habit_ref = habit
            del_btn.bind(on_release=self.delete_habit_confirm)

            row.add_widget(name_btn)
            row.add_widget(day_scroll)
            row.add_widget(del_btn)

            self.habit_container.add_widget(row)

    # ========================================
    #            TOGGLE HARI
    # ========================================
    def toggle_day_state(self, btn):
        habit = btn.habit_ref
        date_key = btn.date_key
        old = habit.logs.get(date_key, False)

        if isinstance(old, dict):
            note = old.get("note", "")
        else:
            note = ""

        done = (btn.state == "down")

        if note:
            habit.logs[date_key] = {"done": done, "note": note}
        else:
            habit.logs[date_key] = done

        self.save_data()

    # ========================================
    #      POPUP TAMBAH / EDIT / HAPUS
    # ========================================
    def open_add_habit_popup(self, instance):
        if len(self.habits) >= MAX_HABITS:
            self.show_message("Batas habit tercapai.\nHapus dulu jika ingin menambah.")
            return

        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        ti = TextInput(hint_text="Nama habit baru", multiline=False)

        btn_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=40, spacing=10)
        btn_ok = Button(text="Simpan", background_normal="", background_color=COLOR_ADD, color=COLOR_HEADER_TEXT)
        btn_cancel = Button(text="Batal", background_normal="", background_color=COLOR_RESET, color=COLOR_HEADER_TEXT)
        btn_row.add_widget(btn_ok)
        btn_row.add_widget(btn_cancel)

        content.add_widget(ti)
        content.add_widget(btn_row)

        popup = Popup(title="Tambah Habit", content=content, size_hint=(0.9, 0.4))

        def on_save(instance_btn):
            name = ti.text.strip()
            if not name:
                self.show_message("Nama habit tidak boleh kosong.")
                return
            for h in self.habits:
                if h.name.lower() == name.lower():
                    self.show_message("Nama habit sudah ada.")
                    return
            self.habits.append(Habit(name=name))
            self.save_data()
            self.refresh_habits_view()
            popup.dismiss()

        btn_ok.bind(on_release=on_save)
        btn_cancel.bind(on_release=lambda inst: popup.dismiss())
        popup.open()

    def open_rename_habit_popup(self, btn):
        habit = btn.habit_ref

        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        ti = TextInput(text=habit.name, multiline=False)

        btn_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=40, spacing=10)
        btn_ok = Button(text="Simpan", background_normal="", background_color=COLOR_ADD, color=COLOR_HEADER_TEXT)
        btn_cancel = Button(text="Batal", background_normal="", background_color=COLOR_RESET, color=COLOR_HEADER_TEXT)
        btn_row.add_widget(btn_ok)
        btn_row.add_widget(btn_cancel)

        content.add_widget(ti)
        content.add_widget(btn_row)

        popup = Popup(title="Ganti Nama Habit", content=content, size_hint=(0.9, 0.4))

        def on_save(instance_btn):
            new_name = ti.text.strip()
            if not new_name:
                self.show_message("Nama habit tidak boleh kosong.")
                return
            for h in self.habits:
                if h is habit:
                    continue
                if h.name.lower() == new_name.lower():
                    self.show_message("Nama habit sudah dipakai.")
                    return
            habit.name = new_name
            self.save_data()
            self.refresh_habits_view()
            popup.dismiss()

        btn_ok.bind(on_release=on_save)
        btn_cancel.bind(on_release=lambda inst: popup.dismiss())
        popup.open()

    def delete_habit_confirm(self, btn):
        habit = btn.habit_ref

        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        lbl = Label(
            text=f"Hapus habit ini?\n[b]{habit.name}[/b]",
            markup=True,
            halign="center",
            valign="middle",
            color=COLOR_DAY_TEXT,
        )
        lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))

        btn_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=40, spacing=10)
        btn_yes = Button(text="YA", background_normal="", background_color=COLOR_RESET, color=COLOR_HEADER_TEXT)
        btn_no = Button(text="TIDAK", background_normal="", background_color=COLOR_ADD, color=COLOR_HEADER_TEXT)
        btn_row.add_widget(btn_yes)
        btn_row.add_widget(btn_no)

        content.add_widget(lbl)
        content.add_widget(btn_row)

        popup = Popup(title="Konfirmasi", content=content, size_hint=(0.9, 0.4))

        def on_yes(instance_btn):
            if habit in self.habits:
                self.habits.remove(habit)
                self.save_data()
                self.refresh_habits_view()
            popup.dismiss()

        btn_yes.bind(on_release=on_yes)
        btn_no.bind(on_release=lambda inst: popup.dismiss())
        popup.open()

    # ========================================
    #          POPUP CATATAN (NOTEBOOK)
    # ========================================
    def open_note_popup(self, btn):
        habit = btn.habit_ref
        date_key = btn.date_key
        raw = habit.logs.get(date_key, False)

        if isinstance(raw, dict):
            done = bool(raw.get("done", False))
            note_text = raw.get("note", "")
        else:
            done = bool(raw)
            note_text = ""

        content = BoxLayout(orientation="vertical", padding=10, spacing=10)

        lbl_title = Label(
            text=f"Catatan untuk:\n[b]{habit.name}[/b]\nTanggal: {date_key}",
            markup=True,
            halign="center",
            valign="middle",
            size_hint_y=None,
            height=80,
            color=COLOR_DAY_TEXT,
        )
        lbl_title.bind(size=lambda inst, val: setattr(inst, "text_size", val))

        ti = TextInput(text=note_text, multiline=True, size_hint_y=1)

        btn_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=40, spacing=10)
        btn_save = Button(text="Simpan", background_normal="", background_color=COLOR_ADD, color=COLOR_HEADER_TEXT)
        btn_cancel = Button(text="Tutup", background_normal="", background_color=COLOR_RESET, color=COLOR_HEADER_TEXT)
        btn_row.add_widget(btn_save)
        btn_row.add_widget(btn_cancel)

        content.add_widget(lbl_title)
        content.add_widget(ti)
        content.add_widget(btn_row)

        popup = Popup(title="Notebook / Catatan Harian", content=content, size_hint=(0.95, 0.8))

        def on_save(instance_btn):
            text = ti.text.strip()
            if text:
                habit.logs[date_key] = {"done": done, "note": text}
            else:
                if done:
                    habit.logs[date_key] = True
                elif date_key in habit.logs:
                    del habit.logs[date_key]
            self.save_data()
            popup.dismiss()

        btn_save.bind(on_release=on_save)
        btn_cancel.bind(on_release=lambda inst: popup.dismiss())
        popup.open()

    # ========================================
    #               RESET BULAN
    # ========================================
    def reset_current_month(self, instance):
        if not self.habits:
            self.show_message("Belum ada habit.")
            return

        year, month, month_name, _ = self.month_info()
        prefix = f"{year:04d}-{month:02d}-"

        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        lbl = Label(
            text=f"Reset semua checklist bulan:\n[b]{month_name} {year}[/b]?",
            markup=True,
            halign="center",
            valign="middle",
            color=COLOR_DAY_TEXT,
        )
        lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))

        btn_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=40, spacing=10)
        btn_yes = Button(text="RESET", background_normal="", background_color=COLOR_RESET, color=COLOR_HEADER_TEXT)
        btn_no = Button(text="BATAL", background_normal="", background_color=COLOR_ADD, color=COLOR_HEADER_TEXT)
        btn_row.add_widget(btn_yes)
        btn_row.add_widget(btn_no)

        content.add_widget(lbl)
        content.add_widget(btn_row)

        popup = Popup(title="Reset Bulan Ini", content=content, size_hint=(0.9, 0.4))

        def on_yes(instance_btn):
            for habit in self.habits:
                keys = [k for k in list(habit.logs.keys()) if k.startswith(prefix)]
                for k in keys:
                    del habit.logs[k]
            self.save_data()
            self.refresh_habits_view()
            popup.dismiss()

        btn_yes.bind(on_release=on_yes)
        btn_no.bind(on_release=lambda inst: popup.dismiss())
        popup.open()

    # ========================================
    #              POPUP INFO
    # ========================================
    def show_message(self, text):
        content = BoxLayout(orientation="vertical", padding=10, spacing=10)
        lbl = Label(text=text, halign="center", valign="middle", color=COLOR_DAY_TEXT)
        lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
        btn = Button(text="OK", size_hint_y=None, height=40,
                     background_normal="", background_color=COLOR_ADD, color=COLOR_HEADER_TEXT)
        content.add_widget(lbl)
        content.add_widget(btn)

        popup = Popup(title="Info", content=content, size_hint=(0.9, 0.4))
        btn.bind(on_release=lambda inst: popup.dismiss())
        popup.open()


if __name__ == "__main__":
    HabitApp().run()