import ctypes
import os
import subprocess

import psutil
import requests

from assistant.core import confirm

OPEN_SETTINGS_PAGE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "open_settings_page",
        "description": "Open a specific Windows Settings page.",
        "parameters": {
            "type": "object",
            "properties": {
                "page": {
                    "type": "string",
                    "description": (
                        "One of: display, sound, bluetooth, wifi, network, battery, "
                        "storage, apps, updates, personalization, privacy, accounts."
                    ),
                }
            },
            "required": ["page"],
        },
    },
}

EMPTY_RECYCLE_BIN_SCHEMA = {
    "type": "function",
    "function": {
        "name": "empty_recycle_bin",
        "description": "Permanently empty the Recycle Bin. Requires user confirmation.",
        "parameters": {"type": "object", "properties": {}},
    },
}

GET_IP_INFO_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_ip_info",
        "description": "Get the PC's public IP address and approximate location.",
        "parameters": {"type": "object", "properties": {}},
    },
}

_SETTINGS_PAGES = {
    "display": "ms-settings:display",
    "sound": "ms-settings:sound",
    "bluetooth": "ms-settings:bluetooth",
    "wifi": "ms-settings:network-wifi",
    "network": "ms-settings:network",
    "battery": "ms-settings:batterysaver",
    "storage": "ms-settings:storagesense",
    "apps": "ms-settings:appsfeatures",
    "updates": "ms-settings:windowsupdate",
    "personalization": "ms-settings:personalization",
    "privacy": "ms-settings:privacy",
    "accounts": "ms-settings:yourinfo",
}

GET_SYSTEM_STATUS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_system_status",
        "description": "Get the PC's current battery level, CPU usage, RAM usage, and disk space.",
        "parameters": {"type": "object", "properties": {}},
    },
}

SET_VOLUME_SCHEMA = {
    "type": "function",
    "function": {
        "name": "set_volume",
        "description": "Set the system output volume to a specific level.",
        "parameters": {
            "type": "object",
            "properties": {
                "level": {"type": "integer", "description": "Volume level from 0 (mute) to 100 (max)."}
            },
            "required": ["level"],
        },
    },
}

LOCK_PC_SCHEMA = {
    "type": "function",
    "function": {
        "name": "lock_pc",
        "description": "Lock the PC screen immediately.",
        "parameters": {"type": "object", "properties": {}},
    },
}

SHUTDOWN_PC_SCHEMA = {
    "type": "function",
    "function": {
        "name": "shutdown_pc",
        "description": "Shut down the PC. Requires user confirmation before it actually happens.",
        "parameters": {"type": "object", "properties": {}},
    },
}

RESTART_PC_SCHEMA = {
    "type": "function",
    "function": {
        "name": "restart_pc",
        "description": "Restart the PC. Requires user confirmation before it actually happens.",
        "parameters": {"type": "object", "properties": {}},
    },
}

MEDIA_CONTROL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "media_control",
        "description": "Control currently playing media (music/video) on the PC.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["play_pause", "next", "previous", "volume_up", "volume_down", "mute"],
                }
            },
            "required": ["action"],
        },
    },
}

CLOSE_APP_SCHEMA = {
    "type": "function",
    "function": {
        "name": "close_app",
        "description": "Close a running application by process/app name. Requires user confirmation.",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "App or process name, e.g. 'notepad' or 'chrome'."}
            },
            "required": ["name"],
        },
    },
}


def get_system_status() -> str:
    battery = psutil.sensors_battery()
    if battery:
        battery_str = f"{battery.percent}% ({'charging' if battery.power_plugged else 'on battery'})"
    else:
        battery_str = "no battery detected"

    cpu = psutil.cpu_percent(interval=0.5)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("C:\\")

    return (
        f"Battery: {battery_str}\n"
        f"CPU usage: {cpu}%\n"
        f"RAM usage: {mem.percent}% ({mem.used // (1024**3)}GB / {mem.total // (1024**3)}GB)\n"
        f"Disk (C:): {disk.percent}% used, {disk.free // (1024**3)}GB free"
    )


def set_volume(level: int) -> str:
    level = max(0, min(100, int(level)))
    try:
        from comtypes import CLSCTX_ALL
        from ctypes import cast, POINTER
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        volume.SetMasterVolumeLevelScalar(level / 100.0, None)
        return f"Volume set to {level}%."
    except Exception as exc:
        return f"Couldn't change volume: {exc}"


def lock_pc() -> str:
    ctypes.windll.user32.LockWorkStation()
    return "Locking the PC."


def shutdown_pc() -> str:
    def _do():
        subprocess.Popen(["shutdown", "/s", "/t", "5"])
        return "Shutting down in 5 seconds."

    return confirm.request("Are you sure you want to shut down the PC?", _do)


def restart_pc() -> str:
    def _do():
        subprocess.Popen(["shutdown", "/r", "/t", "5"])
        return "Restarting in 5 seconds."

    return confirm.request("Are you sure you want to restart the PC?", _do)


def media_control(action: str) -> str:
    try:
        import keyboard
    except ImportError:
        return "Media control isn't available (keyboard package missing)."

    key_map = {
        "play_pause": "play/pause media",
        "next": "next track",
        "previous": "previous track",
        "volume_up": "volume up",
        "volume_down": "volume down",
        "mute": "volume mute",
    }
    key = key_map.get(action)
    if not key:
        return f"Unknown media action '{action}'."
    keyboard.send(key)
    return f"Sent media command: {action}."


def close_app(name: str) -> str:
    def _do():
        closed = set()
        for proc in psutil.process_iter(["pid", "name"]):
            proc_name = proc.info.get("name") or ""
            if name.lower() in proc_name.lower():
                try:
                    proc.terminate()
                    closed.add(proc_name)
                except Exception:
                    pass
        if not closed:
            return f"No running process matching '{name}' found."
        return f"Closed: {', '.join(closed)}"

    return confirm.request(f"Are you sure you want to close '{name}'?", _do)


def open_settings_page(page: str) -> str:
    uri = _SETTINGS_PAGES.get(page.strip().lower())
    if uri is None:
        return f"Unknown settings page '{page}'. Try one of: {', '.join(_SETTINGS_PAGES)}."
    try:
        os.startfile(uri)
        return f"Opening {page} settings."
    except OSError as exc:
        return f"Couldn't open settings: {exc}"


def empty_recycle_bin() -> str:
    def _do():
        try:
            ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x00000001 | 0x00000002)
            return "Recycle Bin emptied."
        except Exception as exc:
            return f"Couldn't empty Recycle Bin: {exc}"

    return confirm.request("Are you sure you want to permanently empty the Recycle Bin?", _do)


def get_ip_info() -> str:
    try:
        geo = requests.get("https://get.geojs.io/v1/ip/geo.json", timeout=10).json()
        ip = geo.get("ip", "unknown")
        city = geo.get("city", "")
        country = geo.get("country", "")
        return f"Public IP: {ip} — approximate location: {city}, {country}".strip()
    except Exception as exc:
        return f"Couldn't fetch IP info: {exc}"
