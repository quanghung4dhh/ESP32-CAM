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

// Size the SENSOR captures. QVGA is the fastest (VGA RGB565 only gave ~2 fps).
constexpr framesize_t CAPTURE_FRAME_SIZE = FRAMESIZE_QVGA;

// Size that is JPEG-encoded and sent to the browser. The sensor window
// (camera_manager.cpp) and the resampler (image_processor.cpp) both use
// these values, so change them here only.
constexpr uint16_t OUTPUT_WIDTH = 320;
constexpr uint16_t OUTPUT_HEIGHT = 240;

// Frames discarded after init so auto exposure / white balance can settle
constexpr int WARMUP_FRAMES = 3;


// ================= Wi-Fi =================

// Wi-Fi transmit power. 15 dBm gave the best results in testing
// (8.5 dBm was too weak, default 19.5 dBm was worse).
constexpr wifi_power_t WIFI_TX_POWER = WIFI_POWER_15dBm;

// How long initWiFi() waits for the connection
constexpr unsigned long WIFI_CONNECT_TIMEOUT_MS = 20000;

// ================= HTTP SERVERS =================

// Control panel ("/" and "/control")
constexpr uint16_t CONTROL_PORT = 80;
constexpr uint16_t CONTROL_CTRL_PORT = 32768;

// Video stream ("/stream")
constexpr uint16_t STREAM_PORT = 81;
constexpr uint16_t STREAM_CTRL_PORT = 32769;

// ================= DEBUG =================

// One statistics line is printed on Serial every N streamed frames
constexpr uint32_t STATS_INTERVAL_FRAMES = 30;

#endif
