import tkinter as tk
from tkinter import messagebox, Toplevel, Label, Frame, Button, Entry, Text, Scrollbar
import calendar
from datetime import datetime, date
import json
import os
import threading
import time as time_module
import pygame

REMINDER_FILE = "reminders.json"
RINGTONE_FILE = "reminder.mp3"  # Make sure this file is in the same folder

if os.path.exists(REMINDER_FILE):
    with open(REMINDER_FILE, 'r') as f:
        reminders = json.load(f)
else:
    reminders = {}

def save_reminders():
    with open(REMINDER_FILE, 'w') as f:
        json.dump(reminders, f, indent=4)

class CalendarApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🌺 Calendar Reminder App")
        self.root.geometry("850x520")
        self.root.configure(bg="#ffe4e1")

        pygame.init()
        pygame.mixer.init()

        self.current_year = datetime.now().year
        self.current_month = datetime.now().month
        self.selected_day = None
        self.triggered_today = set()
        self.alarm_stop_event = threading.Event()
        self.snooze_active = False
        self.alarm_playing = False

        self.create_header()
        self.create_calendar()
        self.create_reminder_panel()
        self.draw_calendar()
        self.start_alarm_checker()

    def create_header(self):
        header_frame = tk.Frame(self.root, bg="#ffb6c1")
        header_frame.pack(pady=10)
        self.header_label = tk.Label(header_frame, text="", font=("Helvetica", 18, "bold"), bg="#ffb6c1")
        self.header_label.pack()
        nav_frame = tk.Frame(self.root, bg="#ffe4e1")
        nav_frame.pack()
        Button(nav_frame, text="⏪ Prev", width=10, bg="#ff69b4", fg="white", command=self.prev_month).grid(row=0, column=0, padx=5)
        Button(nav_frame, text="Next ⏩", width=10, bg="#ff69b4", fg="white", command=self.next_month).grid(row=0, column=1, padx=5)
        Button(nav_frame, text="📋 View All", width=15, bg="#fce5cd", command=self.show_month_reminders).grid(row=0, column=2, padx=5)

    def create_calendar(self):
        self.calendar_frame = tk.Frame(self.root, bg="#ffe4e1")
        self.calendar_frame.pack(pady=10, side=tk.LEFT, padx=10)

    def create_reminder_panel(self):
        self.reminder_frame = tk.Frame(self.root, bg="#fff0f5", padx=10, pady=10, relief="groove", bd=2)
        self.reminder_frame.pack(side=tk.RIGHT, padx=10, pady=10, fill="y")
        Label(self.reminder_frame, text="📌 Reminder Panel", font=("Helvetica", 14, "bold"), bg="#fff0f5").pack(pady=5)
        self.selected_date_label = Label(self.reminder_frame, text="Select a date", font=("Helvetica", 12), bg="#fff0f5")
        self.selected_date_label.pack(pady=5)
        Label(self.reminder_frame, text="Time (hh:mm AM/PM)", bg="#fff0f5").pack()
        self.time_entry = Entry(self.reminder_frame)
        self.time_entry.pack(pady=3)
        Label(self.reminder_frame, text="Reminder Text", bg="#fff0f5").pack()
        self.reminder_text = Text(self.reminder_frame, height=5, width=25, wrap="word")
        self.reminder_text.pack(pady=5)
        btn_frame = Frame(self.reminder_frame, bg="#fff0f5")
        btn_frame.pack(pady=5)
        Button(btn_frame, text="💾 Save", width=8, bg="#ff69b4", fg="white", command=self.save_reminder).grid(row=0, column=0, padx=5)
        Button(btn_frame, text="❌ Delete", width=8, bg="#f4cccc", command=self.delete_reminder).grid(row=0, column=1, padx=5)

    def draw_calendar(self):
        for widget in self.calendar_frame.winfo_children():
            widget.destroy()
        self.header_label.config(text=f"{calendar.month_name[self.current_month]} {self.current_year}")
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        for i, day in enumerate(days):
            tk.Label(self.calendar_frame, text=day, font=("Helvetica", 10, "bold"), bg="#ffe4e1").grid(row=0, column=i)
        month_cal = calendar.monthcalendar(self.current_year, self.current_month)
        today = date.today()
        for row_idx, week in enumerate(month_cal, start=1):
            for col_idx, day in enumerate(week):
                if day != 0:
                    btn = Button(
                        self.calendar_frame,
                        text=str(day),
                        width=4,
                        height=2,
                        relief="groove",
                        font=("Helvetica", 10),
                        command=lambda d=day: self.select_day(d)
                    )
                    if self.has_reminder(self.current_year, self.current_month, day):
                        btn.config(bg="#d1e7dd")
                    if (self.current_year == today.year and self.current_month == today.month and day == today.day):
                        btn.config(bg="#add8e6")
                    if col_idx == 6:
                        btn.config(fg="red")
                    btn.grid(row=row_idx, column=col_idx, padx=2, pady=2)

    def select_day(self, day):
        self.selected_day = day
        key = self.get_date_key(day)
        self.selected_date_label.config(text=f"Selected: {key}")
        self.reminder_text.delete("1.0", tk.END)
        self.time_entry.delete(0, tk.END)
        if key in reminders:
            self.reminder_text.insert(tk.END, reminders[key]["text"])
            self.time_entry.insert(0, reminders[key]["time"])

    def save_reminder(self):
        if self.selected_day:
            key = self.get_date_key(self.selected_day)
            text = self.reminder_text.get("1.0", tk.END).strip()
            time_input = self.time_entry.get().strip()
            try:
                datetime.strptime(time_input, "%I:%M %p")
            except ValueError:
                self.show_custom_popup("Invalid Time", "Enter time as '10:30 AM' or '03:15 PM'", "error")
                return
            if text:
                reminders[key] = {"time": time_input, "text": text}
                save_reminders()
                self.draw_calendar()
                self.show_custom_popup("Saved", f"Reminder saved for {key} at {time_input}", "info")
            else:
                self.show_custom_popup("Empty Reminder", "Please enter reminder text.", "warning")
        else:
            self.show_custom_popup("No Date", "Please select a date first.", "warning")

    def delete_reminder(self):
        if self.selected_day:
            key = self.get_date_key(self.selected_day)
            if key in reminders:
                reminders.pop(key)
                save_reminders()
                self.reminder_text.delete("1.0", tk.END)
                self.time_entry.delete(0, tk.END)
                self.draw_calendar()
                self.show_custom_popup("Deleted", f"Reminder deleted for {key}", "info")
        else:
            self.show_custom_popup("No Date", "Please select a date to delete reminder.", "warning")

    def show_month_reminders(self):
        msgs = []
        for key in sorted(reminders):
            y, m, d = map(int, key.split("-"))
            if y == self.current_year and m == self.current_month:
                msgs.append(f"{d:02} @ {reminders[key]['time']} - {reminders[key]['text']}")
        self.show_custom_popup("Monthly Reminders", "\n".join(msgs) if msgs else "No reminders for this month.", "info")

    def show_custom_popup(self, title, message, type_="info"):
        popup = Toplevel(self.root)
        popup.title(title)
        popup.geometry("320x200")
        popup.configure(bg="#fff0f5")
        popup.grab_set()

        icon_color = {"info": "#2196f3", "warning": "#ffc107", "error": "#f44336"}.get(type_, "#4caf50")
        Label(popup, text=title, bg=icon_color, fg="white", font=("Helvetica", 14, "bold"), pady=5).pack(fill="x")

        text_frame = Frame(popup, bg="#fff0f5")
        text_frame.pack(expand=True, fill="both", padx=10, pady=5)

        scroll = Scrollbar(text_frame)
        scroll.pack(side="right", fill="y")

        text = Text(text_frame, yscrollcommand=scroll.set, wrap="word", height=5, font=("Helvetica", 10), bg="#fff0f5", relief="flat")
        text.insert("1.0", message)
        text.config(state="disabled")
        text.pack(expand=True, fill="both")
        scroll.config(command=text.yview)

        Button(popup, text="OK", bg="#ff69b4", fg="white", command=popup.destroy).pack(pady=10)

    def get_date_key(self, day):
        return f"{self.current_year}-{self.current_month:02}-{day:02}"

    def has_reminder(self, year, month, day):
        return f"{year}-{month:02}-{day:02}" in reminders

    def prev_month(self):
        if self.current_month == 1:
            self.current_month = 12
            self.current_year -= 1
        else:
            self.current_month -= 1
        self.draw_calendar()

    def next_month(self):
        if self.current_month == 12:
            self.current_month = 1
            self.current_year += 1
        else:
            self.current_month += 1
        self.draw_calendar()

    def start_alarm_checker(self):
        def check_loop():
            while True:
                now = datetime.now()
                key = now.strftime("%Y-%m-%d")
                if key in reminders:
                    reminder_time_str = reminders[key]["time"].upper()
                    try:
                        reminder_time_obj = datetime.strptime(f"{key} {reminder_time_str}", "%Y-%m-%d %I:%M %p")
                    except Exception as e:
                        print(f"Invalid reminder time format for {key}: {reminder_time_str}")
                        time_module.sleep(5)
                        continue

                    delta = (now - reminder_time_obj).total_seconds()
                    if 0 <= delta < 60:
                        unique_key = key + reminder_time_str
                        if unique_key not in self.triggered_today:
                            print(f"[Alarm Trigger] Time matched for {key} {reminder_time_str} (delta={delta}s)")
                            self.triggered_today.add(unique_key)
                            self.alarm_playing = True
                            self.alarm_stop_event.clear()
                            self.snooze_active = False
                            self.play_alarm(reminders[key]["text"])
                time_module.sleep(5)
        threading.Thread(target=check_loop, daemon=True).start()

    def play_alarm(self, reminder_text):
        def alarm_thread():
            try:
                pygame.mixer.music.load(RINGTONE_FILE)
                pygame.mixer.music.play(-1)
            except Exception as e:
                print("Alarm Error:", e)
                self.alarm_playing = False
                return

            def stop_alarm():
                self.alarm_stop_event.set()
                dlg.destroy()

            def snooze_alarm():
                self.alarm_stop_event.set()
                dlg.destroy()
                # Run snooze wait in a separate thread to avoid blocking GUI
                def snooze_wait():
                    print("[Snooze] Snoozing for 10 minutes...")
                    time_module.sleep(600)
                    if not self.alarm_playing:
                        self.alarm_playing = True
                        self.alarm_stop_event.clear()
                        self.play_alarm(reminder_text)
                threading.Thread(target=snooze_wait, daemon=True).start()

            dlg = Toplevel(self.root)
            dlg.title("⏰ Alarm")
            dlg.geometry("320x180")
            dlg.configure(bg="#fff0f5")
            dlg.grab_set()

            Label(dlg, text="🔔 Reminder", font=("Helvetica", 14, "bold"), fg="#d63384", bg="#fff0f5").pack(pady=5)
            Label(dlg, text=reminder_text, wraplength=280, font=("Helvetica", 11), bg="#fff0f5").pack(pady=10)

            btn_frame = Frame(dlg, bg="#fff0f5")
            btn_frame.pack(pady=10)
            Button(btn_frame, text="🛑 Stop", width=10, bg="#f08080", command=stop_alarm).pack(side="left", padx=10)
            Button(btn_frame, text="😴 Snooze 10 min", width=15, bg="#90ee90", command=snooze_alarm).pack(side="right", padx=10)

            dlg.wait_window()
            pygame.mixer.music.stop()
            self.alarm_playing = False

        threading.Thread(target=alarm_thread, daemon=True).start()

if __name__ == "__main__":
    root = tk.Tk()
    app = CalendarApp(root)
    root.mainloop()
