import tkinter as tk
import threading
import time
import ctypes

try:
    from pycaw.pycaw import AudioUtilities, IAudioMeterInformation
    PYCAW_AVAILABLE = True
except ImportError:
    PYCAW_AVAILABLE = False

try:
    import sounddevice as sd
    import numpy as np
    SD_AVAILABLE = True
except ImportError:
    SD_AVAILABLE = False

try:
    from PIL import Image, ImageDraw
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

try:
    import pystray
    PYSTRAY_AVAILABLE = True
except ImportError:
    PYSTRAY_AVAILABLE = False


def generate_silent_tone(freq=440, duration=0.2, volume=0.01, sample_rate=44100):
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    return (np.sin(2 * np.pi * freq * t) * volume).astype(np.float32)

def play_keepalive_sound():
    try:
        if SD_AVAILABLE:
            sd.play(generate_silent_tone(), 44100)
            sd.wait()
    except Exception:
        pass

def is_audio_playing(threshold=0.001):
    if not PYCAW_AVAILABLE:
        return False
    try:
        for session in AudioUtilities.GetAllSessions():
            if session.Process and session._ctl:
                meter = session._ctl.QueryInterface(IAudioMeterInformation)
                if meter.GetPeakValue() > threshold:
                    return True
    except Exception:
        pass
    return False

def create_tray_icon():
    if not PIL_AVAILABLE:
        return None
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([8, 8, 56, 56], fill="#00E5FF", outline="#FFFFFF", width=2)
    d.arc([18, 14, 46, 42], 200, 340, fill="#0D1B2A", width=4)
    d.rectangle([14, 34, 22, 46], fill="#0D1B2A")
    d.rectangle([42, 34, 50, 46], fill="#0D1B2A")
    return img


DARK   = "#0D1B2A"
CARD   = "#122436"
ACCENT = "#00E5FF"
TEXT   = "#E0F7FA"
MUTED  = "#546E7A"
NAVY   = "#1E3A4F"
PAD    = 24


class HeadsetKeepAlive:
    def __init__(self):
        self.interval_minutes = 2
        self.running = True
        self.enabled = True
        self.wake_event = threading.Event()

        self.root = tk.Tk()
        self.root.title("Headset KeepAlive")
        self.root.resizable(False, False)
        self.root.configure(bg=DARK)
        self.root.protocol("WM_DELETE_WINDOW", self.hide_window)

        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("headset.keepalive")
        except Exception:
            pass

        self._build_ui()

        if PYSTRAY_AVAILABLE and PIL_AVAILABLE:
            self._build_tray()

        # Start hidden in tray
        self.root.withdraw()

        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

    def _build_ui(self):
        r = self.root

        # Header
        hdr = tk.Frame(r, bg=DARK)
        hdr.pack(fill="x", padx=PAD, pady=(24, 0))
        tk.Label(hdr, text="🎧", font=("Segoe UI Emoji", 28),
                 bg=DARK, fg=ACCENT).pack(side="left")
        tf = tk.Frame(hdr, bg=DARK)
        tf.pack(side="left", padx=(10, 0))
        tk.Label(tf, text="Headset KeepAlive",
                 font=("Trebuchet MS", 15, "bold"), bg=DARK, fg=TEXT).pack(anchor="w")
        tk.Label(tf, text="Xbox Wireless · Anti-sleep",
                 font=("Trebuchet MS", 8), bg=DARK, fg=MUTED).pack(anchor="w")

        # Status card - fixed height
        sc = tk.Frame(r, bg=CARD, highlightthickness=1,
                      highlightbackground=NAVY, height=72)
        sc.pack(fill="x", padx=PAD, pady=(16, 0))
        sc.pack_propagate(False)
        self.keepalive_label = tk.Label(sc, text="Sin keepalives aún",
                                        font=("Trebuchet MS", 10), bg=CARD, fg=MUTED)
        self.keepalive_label.place(relx=0.5, rely=0.5, anchor="center")

        # Interval card
        cc = tk.Frame(r, bg=CARD, highlightthickness=1, highlightbackground=NAVY)
        cc.pack(fill="x", padx=PAD, pady=(14, 0))
        ci = tk.Frame(cc, bg=CARD)
        ci.pack(padx=20, pady=16, fill="x")

        tk.Label(ci, text="SOUND INTERVAL",
                 font=("Trebuchet MS", 7, "bold"), bg=CARD, fg=MUTED).pack()

        ir = tk.Frame(ci, bg=CARD)
        ir.pack(pady=(10, 0))

        tk.Button(ir, text="－", font=("Trebuchet MS", 13, "bold"),
                  bg=NAVY, fg=ACCENT, bd=0, relief="flat",
                  activebackground=ACCENT, activeforeground=DARK,
                  cursor="hand2", width=3,
                  command=self._decrement).grid(row=0, column=0, padx=(0, 6), sticky="ns")

        vcmd = (self.root.register(self._validate_number), '%P')
        self.number_var = tk.StringVar(value=str(self.interval_minutes))
        entry = tk.Entry(ir, textvariable=self.number_var,
                         font=("Courier New", 22, "bold"),
                         bg=DARK, fg=ACCENT, insertbackground=ACCENT,
                         bd=0, relief="flat", width=3, justify="center",
                         validate="key", validatecommand=vcmd)
        entry.grid(row=0, column=1)
        entry.bind("<FocusOut>", self._on_entry_change)
        entry.bind("<Return>",   self._on_entry_change)

        tk.Label(ir, text="min", font=("Trebuchet MS", 11),
                 bg=CARD, fg=MUTED).grid(row=0, column=2, padx=(8, 8))

        tk.Button(ir, text="＋", font=("Trebuchet MS", 13, "bold"),
                  bg=NAVY, fg=ACCENT, bd=0, relief="flat",
                  activebackground=ACCENT, activeforeground=DARK,
                  cursor="hand2", width=3,
                  command=self._increment).grid(row=0, column=3, padx=(6, 0), sticky="ns")

        pr = tk.Frame(ci, bg=CARD)
        pr.pack(pady=(12, 0))
        for val, label in [(1, "1 min"), (2, "2 min"), (5, "5 min"), (10, "10 min")]:
            tk.Button(pr, text=label, font=("Trebuchet MS", 7, "bold"),
                      bg=NAVY, fg=TEXT, bd=0, relief="flat",
                      activebackground=ACCENT, activeforeground=DARK,
                      cursor="hand2", padx=10, pady=6,
                      command=lambda v=val: self._set_interval(v)
                      ).pack(side="left", padx=(0, 6))

        # Action buttons
        self.toggle_btn = tk.Button(r, text="⏸  PAUSE",
                                    font=("Trebuchet MS", 10, "bold"),
                                    bg=ACCENT, fg=DARK, bd=0, relief="flat",
                                    activebackground="#00BCD4", activeforeground=DARK,
                                    cursor="hand2", pady=12,
                                    command=self._toggle_enabled)
        self.toggle_btn.pack(fill="x", padx=PAD, pady=(16, 0))

        tk.Button(r, text="⟳  Check now",
                  font=("Trebuchet MS", 9),
                  bg=NAVY, fg=TEXT, bd=0, relief="flat",
                  activebackground="#263D50", activeforeground=ACCENT,
                  cursor="hand2", pady=10,
                  command=self._check_now).pack(fill="x", padx=PAD, pady=(8, 0))

        tk.Button(r, text="↓  Minimize to tray",
                  font=("Trebuchet MS", 9),
                  bg=NAVY, fg=TEXT, bd=0, relief="flat",
                  activebackground="#263D50", activeforeground=ACCENT,
                  cursor="hand2", pady=10,
                  command=self.hide_window).pack(fill="x", padx=PAD, pady=(8, 0))

        # Footer spacer - guarantees bottom padding regardless of OS
        tk.Frame(r, bg=DARK, height=32).pack(fill="x")

        r.update_idletasks()
        r.geometry(f"380x{r.winfo_reqheight()}")

    def _build_tray(self):
        menu = pystray.Menu(
            pystray.MenuItem("Open", self._show_window, default=True),
            pystray.MenuItem("Activate / Pause", self._toggle_enabled),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Exit", self._quit),
        )
        self.tray = pystray.Icon(
            "headset_keepalive", create_tray_icon(), "Headset KeepAlive", menu)
        threading.Thread(target=self.tray.run, daemon=True).start()

    def _do_check(self):
        if not is_audio_playing():
            play_keepalive_sound()
            ts = time.strftime("%H:%M:%S")
            self.root.after(0, lambda: self.keepalive_label.config(
                text=f"Last keepalive at {ts}", fg=TEXT))
        else:
            ts = time.strftime("%H:%M:%S")
            self.root.after(0, lambda: self.keepalive_label.config(
                text=f"Audio active at {ts} - no keepalive", fg=MUTED))

    def _monitor_loop(self):
        while self.running:
            if self.enabled:
                self._do_check()
            self.wake_event.wait(timeout=self.interval_minutes * 60)
            self.wake_event.clear()

    def _check_now(self):
        self.wake_event.set()

    def _validate_number(self, val):
        if val == "": return True
        try: return 1 <= int(val) <= 60
        except ValueError: return False

    def _on_entry_change(self, event=None):
        try:
            self._set_interval(max(1, min(60, int(self.number_var.get()))))
        except ValueError:
            self.number_var.set(str(self.interval_minutes))

    def _increment(self): self._set_interval(min(60, self.interval_minutes + 1))
    def _decrement(self): self._set_interval(max(1, self.interval_minutes - 1))

    def _set_interval(self, val):
        self.interval_minutes = int(val)
        self.number_var.set(str(self.interval_minutes))
        self.wake_event.set()

    def _toggle_enabled(self):
        self.enabled = not self.enabled
        if self.enabled:
            self.toggle_btn.config(text="⏸  PAUSE", bg=ACCENT, fg=DARK)
            self.wake_event.set()
        else:
            self.toggle_btn.config(text="▶  RESUME", bg=NAVY, fg=TEXT)

    def hide_window(self): self.root.withdraw()

    def _show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _quit(self):
        self.running = False
        self.wake_event.set()
        try: self.tray.stop()
        except: pass
        self.root.destroy()

    def run(self): self.root.mainloop()


if __name__ == "__main__":
    app = HeadsetKeepAlive()
    app.run()
