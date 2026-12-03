#include "camera_settings.h"

#include <Preferences.h>
#include <stdlib.h>
#include <string.h>

#include "app_config.h"
#include "esp_camera.h"

namespace {

// Resolutions offered to the user (name used in the HTTP API -> sensor size).
struct Resolution {
  const char* name;
  framesize_t size;
};

const Resolution RESOLUTIONS[] = {
    {"qvga", FRAMESIZE_QVGA},  // 320x240
    {"cif", FRAMESIZE_CIF},    // 352x288
    {"vga", FRAMESIZE_VGA},    // 640x480
    {"svga", FRAMESIZE_SVGA},  // 800x600
    {"xga", FRAMESIZE_XGA},    // 1024x768
    {"hd", FRAMESIZE_HD},      // 1280x720
    {"sxga", FRAMESIZE_SXGA},  // 1280x1024
    {"uxga", FRAMESIZE_UXGA},  // 1600x1200
};

const char* const SAVED_NAMES[] = {"framesize", "brightness", "contrast"};

const char* PREFS_NAMESPACE = "camset";

// Largest size the frame buffers were allocated for in initCamera().
framesize_t maxFrameSize() {
  return psramFound() ? CAMERA_MAX_FRAME_SIZE : FRAMESIZE_QVGA;
}

const char* resolutionName(int size) {
  for (const auto& r : RESOLUTIONS) {
    if ((int)r.size == size) return r.name;
  }
  return "other";
}

// Name of the largest listed resolution the buffers can hold.
const char* maxResolutionName() {
  const char* best = RESOLUTIONS[0].name;
  for (const auto& r : RESOLUTIONS) {
    if (r.size <= maxFrameSize()) best = r.name;
  }
  return best;
}

bool parseRange(const char* text, long minV, long maxV, int* out) {
  char* end = nullptr;
  long v = strtol(text, &end, 10);

  if (end == text || *end != '\0' || v < minV || v > maxV) return false;

  *out = (int)v;
  return true;
}

// Apply to the sensor only (no saving). Returns true on success.
bool applyToSensor(sensor_t* s, const char* name, const char* value) {
  int n = 0;

  if (strcmp(name, "brightness") == 0) {
    return s->set_brightness && parseRange(value, -3, 3, &n) &&
           s->set_brightness(s, n) == 0;
  }

  if (strcmp(name, "contrast") == 0) {
    return s->set_contrast && parseRange(value, -3, 3, &n) &&
           s->set_contrast(s, n) == 0;
  }

  if (strcmp(name, "framesize") == 0) {
    for (const auto& r : RESOLUTIONS) {
      if (strcmp(r.name, value) == 0) {
        return r.size <= maxFrameSize() && s->set_framesize &&
               s->set_framesize(s, r.size) == 0;
      }
    }
  }

  return false;
}

}  // namespace

bool applyCameraSetting(const char* name, const char* value) {
  if (name == nullptr || value == nullptr) return false;

  sensor_t* s = esp_camera_sensor_get();
  if (s == nullptr || !applyToSensor(s, name, value)) return false;

  Preferences prefs;
  if (prefs.begin(PREFS_NAMESPACE, false)) {
    prefs.putString(name, value);
    prefs.end();
  }

  Serial.printf("Camera setting %s = %s\n", name, value);
  return true;
}

void loadCameraSettings() {
  sensor_t* s = esp_camera_sensor_get();
  if (s == nullptr) return;

  // Default size first; a saved value (if any) overrides it below.
  framesize_t startSize = CAPTURE_FRAME_SIZE <= maxFrameSize()
                              ? CAPTURE_FRAME_SIZE
                              : maxFrameSize();
  s->set_framesize(s, startSize);

  Preferences prefs;
  if (!prefs.begin(PREFS_NAMESPACE, false)) return;

  for (const char* name : SAVED_NAMES) {
    String saved = prefs.getString(name, "");

    if (saved.length() > 0 && !applyToSensor(s, name, saved.c_str())) {
      Serial.printf("Ignoring invalid saved setting %s=%s\n", name,
                    saved.c_str());
    }
  }

  prefs.end();
}

size_t cameraSettingsJson(char* out, size_t outSize) {
  sensor_t* s = esp_camera_sensor_get();

  if (s == nullptr || out == nullptr || outSize == 0) {
    if (out != nullptr && outSize > 0) out[0] = '\0';
    return 0;
  }

  int len = snprintf(
      out,
      outSize,
      "{\"brightness\":%d,\"contrast\":%d,"
      "\"framesize\":\"%s\",\"max_framesize\":\"%s\"}",
      (int)s->status.brightness,
      (int)s->status.contrast,
      resolutionName(s->status.framesize),
      maxResolutionName());

  if (len < 0 || (size_t)len >= outSize) {
    out[0] = '\0';
    return 0;
  }

  return (size_t)len;
}
