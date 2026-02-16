"""
6-DOF Robotic Arm — Servo Slider Control Panel
================================================
Sends commands over serial to an Arduino running ServoInitilize.ino.
Protocol: "<servo_number>,<angle>\n"  (servo 1-6, angle in degrees)

Requirements:
    pip install pyserial
"""

import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import threading
import time

# ── Per-servo configuration (must match Arduino arrays) ────────────────────
SERVOS = [
    {"id": 1, "name": "Base",         "min": 0,   "max": 180, "home": 90},
    {"id": 2, "name": "Shoulder",     "min": 45,  "max": 135, "home": 90},
    {"id": 3, "name": "Elbow",        "min": 30,  "max": 150, "home": 90},
    {"id": 4, "name": "Wrist Pitch",  "min": 0,   "max": 180, "home": 90},
    {"id": 5, "name": "Wrist Roll",   "min": 0,   "max": 165, "home": 0},
    {"id": 6, "name": "Gripper",      "min": 80,  "max": 140, "home": 140},
]

BAUD_RATE = 9600
SEND_DELAY_MS = 50  # debounce delay


class ServoSliderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("6-DOF Servo Control")
        self.root.configure(bg="white")
        self.root.resizable(True, True)
        self.root.minsize(600, 560)

        self.serial_conn = None
        self.slider_vars = []
        self.angle_labels = []
        self._pending_sends = {}
        self.connected = False

        self._build_ui()
        self._refresh_ports()

    def _build_ui(self):
        BG = "white"
        FG = "#222222"
        LIGHT_GRAY = "#f5f5f5"
        BORDER = "#dddddd"

        # ── Title ──
        title_frame = tk.Frame(self.root, bg=BG)
        title_frame.pack(fill="x", padx=16, pady=(12, 4))
        tk.Label(title_frame, text="6-DOF Servo Control Panel", bg=BG, fg=FG,
                 font=("Segoe UI", 16, "bold")).pack(side="left")

        # ── Connection Bar ──
        conn_frame = tk.Frame(self.root, bg=LIGHT_GRAY, bd=1, relief="solid",
                              highlightbackground=BORDER, highlightthickness=1)
        conn_frame.pack(fill="x", padx=16, pady=(8, 10))

        inner_conn = tk.Frame(conn_frame, bg=LIGHT_GRAY)
        inner_conn.pack(fill="x", padx=10, pady=8)

        tk.Label(inner_conn, text="Port:", bg=LIGHT_GRAY, fg=FG,
                 font=("Segoe UI", 10)).pack(side="left")

        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(inner_conn, textvariable=self.port_var,
                                        width=14, state="readonly")
        self.port_combo.pack(side="left", padx=(4, 6))

        tk.Button(inner_conn, text="Refresh", command=self._refresh_ports,
                  bg="white", fg=FG, font=("Segoe UI", 9), relief="solid", bd=1,
                  padx=8, cursor="hand2").pack(side="left", padx=(0, 6))

        self.connect_btn = tk.Button(inner_conn, text="Connect", command=self._toggle_connection,
                                      bg="#2196F3", fg="white", font=("Segoe UI", 9, "bold"),
                                      relief="flat", padx=12, cursor="hand2")
        self.connect_btn.pack(side="left", padx=(0, 10))

        self.status_dot = tk.Label(inner_conn, text="●", bg=LIGHT_GRAY, fg="#cc0000",
                                    font=("Segoe UI", 12))
        self.status_dot.pack(side="left")
        self.status_text = tk.Label(inner_conn, text="Disconnected", bg=LIGHT_GRAY, fg="#666",
                                     font=("Segoe UI", 9))
        self.status_text.pack(side="left", padx=(2, 0))

        # ── Servo Sliders ──
        sliders_frame = tk.Frame(self.root, bg=BG)
        sliders_frame.pack(fill="both", expand=True, padx=16, pady=(0, 6))

        # Header row
        header = tk.Frame(sliders_frame, bg=BG)
        header.pack(fill="x", pady=(0, 4))
        tk.Label(header, text="Servo", bg=BG, fg="#888", font=("Segoe UI", 8),
                 width=14, anchor="w").pack(side="left")
        tk.Label(header, text="Control", bg=BG, fg="#888", font=("Segoe UI", 8)).pack(
            side="left", fill="x", expand=True)
        tk.Label(header, text="Angle", bg=BG, fg="#888", font=("Segoe UI", 8),
                 width=8, anchor="e").pack(side="right")

        tk.Frame(sliders_frame, bg=BORDER, height=1).pack(fill="x", pady=(0, 6))

        for i, servo in enumerate(SERVOS):
            row = tk.Frame(sliders_frame, bg=BG)
            row.pack(fill="x", pady=5)

            # Servo name + range
            name_frame = tk.Frame(row, bg=BG, width=120)
            name_frame.pack(side="left", fill="y")
            name_frame.pack_propagate(False)

            tk.Label(name_frame, text=f"S{servo['id']}  {servo['name']}",
                     bg=BG, fg=FG, font=("Segoe UI", 10, "bold"),
                     anchor="w").pack(anchor="w")
            tk.Label(name_frame, text=f"{servo['min']}° – {servo['max']}°",
                     bg=BG, fg="#999", font=("Segoe UI", 8),
                     anchor="w").pack(anchor="w")

            # Slider
            var = tk.IntVar(value=servo["home"])
            self.slider_vars.append(var)

            slider = tk.Scale(row, from_=servo["min"], to=servo["max"],
                              orient="horizontal", variable=var,
                              bg=BG, fg=FG, troughcolor="#e0e0e0",
                              highlightthickness=0, sliderrelief="flat",
                              activebackground="#2196F3",
                              font=("Segoe UI", 8), showvalue=False, bd=0,
                              command=lambda val, idx=i: self._on_slider_change(idx, val))
            slider.pack(side="left", fill="x", expand=True, padx=(10, 10))

            # Angle display
            angle_lbl = tk.Label(row, text=f"{servo['home']}°",
                                  bg=LIGHT_GRAY, fg=FG,
                                  font=("Consolas", 13, "bold"),
                                  width=6, anchor="center", relief="flat",
                                  padx=4, pady=2)
            angle_lbl.pack(side="right")
            self.angle_labels.append(angle_lbl)

            # Separator line
            if i < len(SERVOS) - 1:
                tk.Frame(sliders_frame, bg="#eeeeee", height=1).pack(fill="x", pady=(6, 0))

        # ── Buttons ──
        btn_frame = tk.Frame(self.root, bg=BG)
        btn_frame.pack(fill="x", padx=16, pady=(6, 6))

        btn_style = {"bg": LIGHT_GRAY, "fg": FG, "font": ("Segoe UI", 9),
                     "relief": "solid", "bd": 1, "padx": 12, "pady": 4, "cursor": "hand2"}

        tk.Button(btn_frame, text="Home All", command=self._go_home, **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(btn_frame, text="Center All", command=self._center_all, **btn_style).pack(side="left", padx=(0, 6))
        tk.Button(btn_frame, text="Print Angles", command=self._print_angles, **btn_style).pack(side="left")

        # ── Log ──
        log_frame = tk.Frame(self.root, bg=BG)
        log_frame.pack(fill="x", padx=16, pady=(4, 12))

        tk.Label(log_frame, text="Serial Log", bg=BG, fg="#999",
                 font=("Segoe UI", 8)).pack(anchor="w")
        self.log_text = tk.Text(log_frame, height=5, bg=LIGHT_GRAY, fg="#333",
                                 font=("Consolas", 9), relief="solid", bd=1,
                                 state="disabled", wrap="word")
        self.log_text.pack(fill="x")

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Serial ─────────────────────────────────────────────────────────
    def _refresh_ports(self):
        ports = serial.tools.list_ports.comports()
        port_names = [p.device for p in ports]
        self.port_combo["values"] = port_names
        if port_names:
            self.port_combo.current(0)
        self._log(f"Ports found: {', '.join(port_names) if port_names else 'none'}")

    def _toggle_connection(self):
        if self.connected:
            self._disconnect()
        else:
            self._connect()

    def _connect(self):
        port = self.port_var.get()
        if not port:
            messagebox.showwarning("No Port", "Select a COM port first.")
            return
        try:
            self.serial_conn = serial.Serial(port, BAUD_RATE, timeout=1)
            time.sleep(2)
            self.connected = True
            self.connect_btn.config(text="Disconnect", bg="#f44336")
            self.status_dot.config(fg="#4CAF50")
            self.status_text.config(text=f"Connected ({port})")
            self._log(f"Connected to {port} @ {BAUD_RATE} baud")
            self._reader_thread = threading.Thread(target=self._read_serial, daemon=True)
            self._reader_thread.start()
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))
            self._log(f"ERROR: {e}")

    def _disconnect(self):
        self.connected = False
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
        self.serial_conn = None
        self.connect_btn.config(text="Connect", bg="#2196F3")
        self.status_dot.config(fg="#cc0000")
        self.status_text.config(text="Disconnected")
        self._log("Disconnected")

    def _send_command(self, servo_id, angle):
        if not self.connected or not self.serial_conn:
            return
        cmd = f"{servo_id},{angle}\n"
        try:
            self.serial_conn.write(cmd.encode())
            self._log(f"TX > {cmd.strip()}")
        except Exception as e:
            self._log(f"Send error: {e}")
            self._disconnect()

    def _read_serial(self):
        while self.connected and self.serial_conn and self.serial_conn.is_open:
            try:
                if self.serial_conn.in_waiting > 0:
                    line = self.serial_conn.readline().decode("utf-8", errors="replace").strip()
                    if line:
                        self.root.after(0, self._log, f"RX < {line}")
            except Exception:
                break
            time.sleep(0.05)

    # ── Slider Events ──────────────────────────────────────────────────
    def _on_slider_change(self, idx, value):
        angle = int(float(value))
        servo = SERVOS[idx]
        self.angle_labels[idx].config(text=f"{angle}°")

        if idx in self._pending_sends:
            self.root.after_cancel(self._pending_sends[idx])
        self._pending_sends[idx] = self.root.after(
            SEND_DELAY_MS, lambda: self._send_command(servo["id"], angle))

    # ── Actions ────────────────────────────────────────────────────────
    def _go_home(self):
        for i, servo in enumerate(SERVOS):
            self.slider_vars[i].set(servo["home"])
            self.angle_labels[i].config(text=f"{servo['home']}°")
            self._send_command(servo["id"], servo["home"])
            time.sleep(0.1)
        self._log("All servos -> Home")

    def _center_all(self):
        for i, servo in enumerate(SERVOS):
            mid = (servo["min"] + servo["max"]) // 2
            self.slider_vars[i].set(mid)
            self.angle_labels[i].config(text=f"{mid}°")
            self._send_command(servo["id"], mid)
            time.sleep(0.1)
        self._log("All servos -> Center")

    def _print_angles(self):
        self._log("--- Current Angles ---")
        for i, servo in enumerate(SERVOS):
            angle = self.slider_vars[i].get()
            self._log(f"  S{servo['id']} {servo['name']:>12s}: {angle}°  [{servo['min']}-{servo['max']}°]")

    def _log(self, msg):
        self.log_text.config(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def _on_close(self):
        self._disconnect()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ServoSliderApp(root)
    root.mainloop()
