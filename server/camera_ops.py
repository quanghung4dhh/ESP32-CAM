"""Operations on the running system: snapshot, motion on/off, status.

Used by the web routes and by the Telegram commands.
"""

import time
from datetime import datetime

import requests

import runtime
from event_store import add_event, cleanup_events
from runtime import detector, log, notifier, pipeline_lock, state, store
from settings import ESP_CONTROL_URL, EVENT_DIR

# smallest first (same names as the firmware)
RESOLUTIONS = ("qvga", "cif", "vga", "svga", "xga", "hd", "sxga", "uxga")


def set_motion_enabled(enabled: bool) -> bool:
    """Enable or disable motion detection at runtime."""
    enabled = bool(enabled)

    with pipeline_lock:
        if state["motion_enabled"] == enabled:
            return True

        state["motion_enabled"] = enabled

        # Reset detection state when changing the mode.
        state["motion_now"] = False
        state["motion_frames"] = 0
        detector.reset()

    log(
        f"[motion] Detection {'enabled' if enabled else 'disabled'}"
    )
    return True


def capture_snapshot():
    """Save the latest fresh camera frame and return its path."""
    frame = store.latest()
    age = time.time() - store.timestamp if store.timestamp else None

    if frame is None or age is None or age > 5:
        return None

    now = datetime.now()
    filename = f"snapshot_{now.strftime('%Y%m%d_%H%M%S_%f')}.jpg"
    path = EVENT_DIR / filename
    tmp = EVENT_DIR / (filename + ".tmp")

    try:
        tmp.write_bytes(frame)
        tmp.replace(path)
    except OSError as exc:
        log(f"[snapshot] Save failed: {type(exc).__name__}")
        return None

    add_event(filename, now, None, "manual")
    cleanup_events()

    log(f"[snapshot] {filename}")
    return path


def get_system_status():
    """Return a snapshot of the current system status."""
    age = time.time() - store.timestamp if store.timestamp else None

    with pipeline_lock:
        motion_enabled = state["motion_enabled"]
        motion_now = state["motion_now"]
        frames = state["frames"]

    return {
        "camera_online": age is not None and age < 5,
        "stream_connected": bool(
            getattr(runtime.stream_client, "connected", False)
        ),
        "motion_enabled": motion_enabled,
        "motion_now": motion_now,
        "frames": frames,
        "notify": notifier.describe(),
    }


# ------------------------------------------------------- camera settings


def _esp_url(path):
    """Address of an endpoint of the ESP32 control server (port 80)."""
    if not ESP_CONTROL_URL:
        raise ConnectionError("ESP_STREAM_URL / ESP_CONTROL_URL is not set")

    return ESP_CONTROL_URL.rsplit("/", 1)[0] + "/" + path


def get_camera_settings():
    """Current dashboard settings: sensitivity (server) + camera (ESP32)."""
    result = {"sensitivity": detector.sensitivity, "camera_reachable": False}

    try:
        resp = requests.get(_esp_url("status"), timeout=3)
        resp.raise_for_status()
        data = resp.json()

        result.update(
            camera_reachable=True,
            brightness=data["brightness"],
            contrast=data["contrast"],
            resolution=data["framesize"],
            max_resolution=data["max_framesize"],
        )
    except (requests.RequestException, ConnectionError, ValueError, KeyError):
        pass  # camera offline: the dashboard disables its controls

    return result


def update_setting(name, value):
    """Change one setting. Raises ValueError (bad input) or ConnectionError."""
    if name == "sensitivity":
        level = _parse_int(value, 1, 10)

        with pipeline_lock:
            detector.set_sensitivity(level)

        log(f"[settings] motion sensitivity = {level}")
        return

    if name in ("brightness", "contrast"):
        var, val = name, str(_parse_int(value, -3, 3))
    elif name == "resolution":
        if value not in RESOLUTIONS:
            raise ValueError(f"resolution must be one of {', '.join(RESOLUTIONS)}")

        var, val = "framesize", value
    else:
        raise ValueError(f"unknown setting: {name}")

    try:
        resp = requests.get(
            _esp_url("control"), params={"var": var, "val": val}, timeout=3
        )
    except requests.RequestException as exc:
        raise ConnectionError(f"camera unreachable: {type(exc).__name__}") from exc

    if resp.status_code == 400:
        raise ValueError("the camera rejected this value")

    if not resp.ok:
        raise ConnectionError(f"camera error: HTTP {resp.status_code}")

    log(f"[settings] {name} = {value}")


def _parse_int(value, low, high):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError("value must be a whole number") from None

    if not low <= number <= high:
        raise ValueError(f"value must be between {low} and {high}")

    return number
