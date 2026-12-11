"""Deliver test shortcuts across the application's render frames."""
import time


def quit_chord(window, xdo, sleep=time.sleep):
    """Send one focused Ctrl+Q chord; always release keys owned by this probe."""
    xdo("windowactivate", "--sync", window)

    def focused():
        if xdo("getwindowfocus") != window:
            raise RuntimeError("keyboard quit target lost focus")

    focused()
    pressed = []
    try:
        for key in ("Control_L", "q"):
            focused()
            # Record before dispatch so a failed xdotool invocation still gets
            # a matching release if it delivered the key before reporting error.
            pressed.append(key)
            xdo("keydown", key)
            # OBV renders at 30 Hz and sleeps for 50 ms when idle. Keep the
            # modifier and key down across several frames instead of sending
            # the entire chord at xdotool's default 12 ms cadence.
            sleep(0.15)
    finally:
        for key in reversed(pressed):
            xdo("keyup", key, check=False)
