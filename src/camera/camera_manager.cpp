#include "camera_manager.h"

#include <Arduino.h>

#include "../config/camera_pins.h"
#include "app_config.h"
#include "camera_settings.h"
#include "esp_camera.h"

// ================= CAMERA INITIALIZATION =================

bool initCamera() {
  camera_config_t config = {};

  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;

  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;

  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;

  config.pin_sccb_sda = SIOD_GPIO_NUM;
  config.pin_sccb_scl = SIOC_GPIO_NUM;

  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;

  config.xclk_freq_hz = 20000000;

  // Use native JPEG output from OV3660.
  config.pixel_format = PIXFORMAT_JPEG;

  // Allocate the buffers for the largest size the user may select later
  // (loadCameraSettings() then switches to the default / saved size).
  // Fall back to QVGA when PSRAM is unavailable.
  config.frame_size = psramFound()
                          ? CAMERA_MAX_FRAME_SIZE
                          : FRAMESIZE_QVGA;

  // Native JPEG quality: 0-63, lower means better quality.
  config.jpeg_quality = CAMERA_JPEG_QUALITY;

  if (psramFound()) {
    config.fb_location = CAMERA_FB_IN_PSRAM;
    config.fb_count = 2;
    config.grab_mode = CAMERA_GRAB_LATEST;
  } else {
    config.fb_location = CAMERA_FB_IN_DRAM;
    config.fb_count = 1;
    config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  }

  esp_err_t err = esp_camera_init(&config);

  if (err != ESP_OK) {
    Serial.printf("Camera initialization failed: 0x%x\n", err);
    return false;
  }

  // Identify the connected camera sensor.
  sensor_t* sensor = esp_camera_sensor_get();

  if (sensor == nullptr) {
    Serial.println("Failed to get camera sensor information!");
    esp_camera_deinit();
    return false;
  }

  Serial.printf(
      "Detected camera sensor PID: 0x%04X\n",
      sensor->id.PID);

  if (sensor->id.PID == 0x3660) {
    Serial.println("OV3660 sensor detected!");
  } else if (sensor->id.PID == 0x2145) {
    Serial.println("GC2145 sensor detected!");
  } else {
    Serial.println("Warning: Unknown camera sensor!");
  }

  // Default frame size + settings saved from the dashboard.
  loadCameraSettings();

  // Discard the first frames so exposure and white balance can settle.
  for (int i = 0; i < WARMUP_FRAMES; i++) {
    camera_fb_t* warm = esp_camera_fb_get();

    if (warm) {
      if (i == 0) {
        Serial.printf(
            "Camera frame: %ux%u, format=%d, size=%u bytes\n",
            warm->width,
            warm->height,
            warm->format,
            (unsigned int)warm->len);

        Serial.printf(
            "PSRAM available: %u bytes\n",
            (unsigned int)ESP.getFreePsram());
      }

      esp_camera_fb_return(warm);
    } else {
      Serial.println("Warning: Failed to capture warmup frame!");
    }

    delay(50);
  }

  Serial.println("Camera initialized successfully!");
  return true;
}
