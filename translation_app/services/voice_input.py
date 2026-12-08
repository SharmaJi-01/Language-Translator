"""Windows voice input integration."""

from __future__ import annotations

import ctypes
import sys


def open_windows_voice_typing() -> None:
    """Open Windows Voice Typing (Win+H) for the focused text field."""
    if sys.platform != "win32":
        raise RuntimeError("Windows Voice Typing is only available on Windows.")

    user32 = ctypes.windll.user32
    key_up = 0x0002
    vk_lwin = 0x5B
    vk_h = 0x48
    user32.keybd_event(vk_lwin, 0, 0, 0)
    user32.keybd_event(vk_h, 0, 0, 0)
    user32.keybd_event(vk_h, 0, key_up, 0)
    user32.keybd_event(vk_lwin, 0, key_up, 0)
