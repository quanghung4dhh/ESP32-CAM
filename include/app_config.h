// Tất cả thông số có thể chỉnh của firmware nằm ở đây.
// Muốn thay đổi hành vi: sửa giá trị trong file này, không sửa trong module.

#ifndef APP_CONFIG_H
#define APP_CONFIG_H

#include <Arduino.h>
#include <WiFi.h>

#include "esp_camera.h"

// ================= IMAGE =================

// Native camera JPEG quality: 0-63.
// Lower value means higher image quality.
constexpr int CAMERA_JPEG_QUALITY = 12;

// Frame size used at boot (until the user picks another one in the dashboard;
// the choice is then saved in flash). QVGA is the fastest.
constexpr framesize_t CAPTURE_FRAME_SIZE = FRAMESIZE_QVGA;

// Largest frame size the user may select at runtime. The camera frame buffers
// are allocated for this size at init and cannot grow later, so keep it as
// small as you need. Without PSRAM only QVGA is available.
constexpr framesize_t CAMERA_MAX_FRAME_SIZE = FRAMESIZE_SVGA;

// Frames discarded after init so auto exposure / white balance can settle
constexpr int WARMUP_FRAMES = 3;

// ================= Wi-Fi =================

// Wi-Fi transmit power. 15 dBm gave the best results in testing
// (8.5 dBm was too weak, default 19.5 dBm was worse).
constexpr wifi_power_t WIFI_TX_POWER = WIFI_POWER_15dBm;

// How long initWiFi() waits for the connection
constexpr unsigned long WIFI_CONNECT_TIMEOUT_MS = 20000;

// ================= HTTP SERVERS =================

// Control panel ("/")
constexpr uint16_t CONTROL_PORT = 80;
constexpr uint16_t CONTROL_CTRL_PORT = 32768;

// Video stream ("/stream")
constexpr uint16_t STREAM_PORT = 81;
constexpr uint16_t STREAM_CTRL_PORT = 32769;

// ================= DEBUG =================

// One statistics line is printed on Serial every N streamed frames
constexpr uint32_t STATS_INTERVAL_FRAMES = 30;

#endif
