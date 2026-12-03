
#include "frame_pipeline.h"

#include <Arduino.h>
#include <stdlib.h>
#include <string.h>

#include "esp_camera.h"

FramePipeline::Status FramePipeline::captureJpeg(
    uint8_t** jpgBuf,
    size_t* jpgLen,
    Timings* timings) {
  // 1. Validate output pointers.
  if (jpgBuf == nullptr ||
      jpgLen == nullptr ||
      timings == nullptr) {
    return Status::InvalidArgument;
  }

  *jpgBuf = nullptr;
  *jpgLen = 0;

  timings->captureUs = 0;
  timings->copyUs = 0;

  // 2. Capture native JPEG frame.
  uint32_t t0 = micros();

  camera_fb_t* fb = esp_camera_fb_get();

  if (fb == nullptr) {
    Serial.println("Camera capture failed");
    timings->captureUs = micros() - t0;
    return Status::CaptureFailed;
  }

  uint32_t t1 = micros();
  timings->captureUs = t1 - t0;

  // 3. Validate framebuffer.
  if (fb->buf == nullptr ||
      fb->len == 0 ||
      fb->format != PIXFORMAT_JPEG) {
    Serial.println("Invalid JPEG camera frame");
    esp_camera_fb_return(fb);
    return Status::CaptureFailed;
  }

  // 4. Allocate an independent buffer.
  // The caller owns this buffer and must release it using free().
  uint8_t* output = (uint8_t*)malloc(fb->len);

  if (output == nullptr) {
    Serial.println("JPEG buffer allocation failed");
    esp_camera_fb_return(fb);
    return Status::BufferAllocationFailed;
  }

  // 5. Copy JPEG data before returning the camera framebuffer.
  memcpy(output, fb->buf, fb->len);

  *jpgBuf = output;
  *jpgLen = fb->len;

  // 6. Return framebuffer to camera driver.
  esp_camera_fb_return(fb);
  fb = nullptr;

  timings->copyUs = micros() - t1;

  return Status::Ok;
}
