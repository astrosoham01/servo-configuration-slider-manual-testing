# 🦾 Servo Configuration & Slider Manual Testing

A desktop GUI tool for manually controlling and calibrating individual servos on a **6-DOF robotic arm** via serial communication. Built for safe, real-time testing before deploying automated control.

---

## Why This Exists

When working with a multi-servo robotic arm, **each servo has different safe rotation limits**. Sending wrong angles can strip gears or damage hardware. This tool provides a visual slider interface to:

- Move each servo independently and observe its behavior in real time.
- Enforce per-servo angle limits so you never accidentally exceed safe bounds.
- Quickly find each servo's working range and ideal home position.
- Log all serial communication for debugging.

---

## What's Included

| File | Description |
|---|---|
| `servo_slider.py` | Python GUI (Tkinter) — slider control panel with serial connection |
| `ServoInitilize.ino` | Arduino firmware — receives serial commands and drives servos via PCA9685 |

---

## Hardware Setup

```
Arduino Uno/Nano
  ├── A4 (SDA) ──► PCA9685 SDA
  ├── A5 (SCL) ──► PCA9685 SCL
  └── USB ────────► PC (serial)

PCA9685 Servo Driver
  ├── Channel 0 → Base
  ├── Channel 1 → Shoulder
  ├── Channel 2 → Elbow
  ├── Channel 3 → Wrist Pitch
  ├── Channel 4 → Wrist Roll
  └── Channel 5 → Gripper
```

---

## Servo Configuration

| # | Joint | Min | Max | Home |
|---|-------|-----|-----|------|
| S1 | Base | 0° | 180° | 90° |
| S2 | Shoulder | 45° | 135° | 90° |
| S3 | Elbow | 30° | 150° | 90° |
| S4 | Wrist Pitch | 0° | 180° | 90° |
| S5 | Wrist Roll | 0° | 165° | 0° |
| S6 | Gripper | 80° | 140° | 140° |

> Limits are enforced on **both** the Python GUI side and the Arduino firmware side for safety.

---

## Getting Started

### 1. Flash the Arduino

1. Open `ServoInitilize.ino` in the Arduino IDE.
2. Install the **Adafruit PWM Servo Driver Library** (`Adafruit_PWMServoDriver`).
3. Upload to your Arduino board.

### 2. Run the Python GUI

```bash
pip install pyserial
python servo_slider.py
```

### 3. Connect & Control

1. Select the correct COM port from the dropdown.
2. Click **Connect**.
3. Drag sliders to move individual servos in real time.

---

## Serial Protocol

Commands are sent as plain text over serial at **9600 baud**:

```
<servo_number>,<angle>\n
```

- `servo_number`: 1–6
- `angle`: in degrees (clamped to per-servo limits)

**Examples:**
```
1,90    → Move Base to 90°
6,80    → Close Gripper to 80°
3,120   → Move Elbow to 120°
```

---

## GUI Features

- **Per-servo sliders** with enforced min/max ranges
- **Home All** — return every servo to its configured home position
- **Center All** — move every servo to the midpoint of its range
- **Print Angles** — dump current angles to the serial log
- **Serial Log** — live TX/RX monitor for debugging
- **Debounced sending** — prevents flooding the serial bus during fast slider drags

---

## Requirements

- **Python 3.7+**
- **pyserial** (`pip install pyserial`)
- **Arduino** with PCA9685 servo driver
- **Adafruit PWM Servo Driver Library** (Arduino)

---

## License

MIT
