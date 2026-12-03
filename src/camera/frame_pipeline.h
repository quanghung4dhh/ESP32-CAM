
#ifndef FRAME_PIPELINE_H
#define FRAME_PIPELINE_H

#include <Arduino.h>

// Capture native JPEG -> copy JPEG data into an independent buffer.
namespace FramePipeline {

enum class Status {
  Ok,
  InvalidArgument,
  CaptureFailed,
  BufferAllocationFailed,  // Buffer allocation failed
};

struct Timings {
  uint32_t captureUs;
  uint32_t copyUs;
};

// Capture one native JPEG frame.
// On Status::Ok, caller owns *jpgBuf and must free() it.
Status captureJpeg(
    uint8_t** jpgBuf,
    size_t* jpgLen,
    Timings* timings);

}  // namespace FramePipeline

#endif
