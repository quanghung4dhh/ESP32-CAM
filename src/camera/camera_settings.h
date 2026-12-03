#ifndef CAMERA_SETTINGS_H
#define CAMERA_SETTINGS_H

#include <Arduino.h>

// Change one camera setting at runtime and remember it across reboots.
//   name  = "brightness" | "contrast"   value = "-3" .. "3"
//   name  = "framesize"                 value = "qvga" | "cif" | "vga" | "svga" | "xga" | "hd" |
//                                 "sxga" | "uxga"
// Returns false when the name or value is not accepted.
bool applyCameraSetting(const char* name, const char* value);

// Call once right after esp_camera_init(): sets the default frame size and
// re-applies the settings saved in flash (NVS).
void loadCameraSettings();

// Write the current settings as JSON into `out`. Returns the length.
// {"brightness":0,"contrast":0,"framesize":"qvga","max_framesize":"svga"}
size_t cameraSettingsJson(char* out, size_t outSize);

#endif
