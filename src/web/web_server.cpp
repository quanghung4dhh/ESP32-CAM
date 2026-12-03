
#include "web_server.h"

#include <Arduino.h>
#include <lwip/sockets.h>
#include <stdlib.h>
#include <string.h>

#include "app_config.h"
#include "camera/camera_settings.h"
#include "camera/frame_pipeline.h"
#include "esp_http_server.h"
#include "index_html.h"
#include "stream_stats.h"

// ================= CONTROL SERVER =================

// GET /  ->  control panel page
static esp_err_t indexHandler(httpd_req_t* req) {
  httpd_resp_set_type(req, "text/html");

  return httpd_resp_send(
      req,
      INDEX_HTML,
      HTTPD_RESP_USE_STRLEN);
}

// GET /control?var=brightness&val=1  ->  change one camera setting
static esp_err_t controlHandler(httpd_req_t* req) {
  char query[64];
  char var[24];
  char val[16];

  if (httpd_req_get_url_query_str(req, query, sizeof(query)) != ESP_OK ||
      httpd_query_key_value(query, "var", var, sizeof(var)) != ESP_OK ||
      httpd_query_key_value(query, "val", val, sizeof(val)) != ESP_OK) {
    return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST,
                               "var and val are required");
  }

  if (!applyCameraSetting(var, val)) {
    return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST,
                               "invalid setting or value");
  }

  return httpd_resp_send(req, "OK", HTTPD_RESP_USE_STRLEN);
}

// GET /status  ->  current camera settings as JSON
static esp_err_t statusHandler(httpd_req_t* req) {
  char json[160];
  size_t len = cameraSettingsJson(json, sizeof(json));

  if (len == 0) {
    return httpd_resp_send_err(req, HTTPD_500_INTERNAL_SERVER_ERROR,
                               "camera not ready");
  }

  httpd_resp_set_type(req, "application/json");
  httpd_resp_set_hdr(req, "Cache-Control", "no-cache");
  return httpd_resp_send(req, json, len);
}

// ================= STREAM SERVER =================

// Send the multipart boundary, JPEG header and JPEG data.
// Takes ownership of jpgBuf and always frees it before returning.
static esp_err_t sendFrame(
    httpd_req_t* req,
    uint8_t* jpgBuf,
    size_t jpgLen) {
  if (jpgBuf == nullptr || jpgLen == 0) {
    free(jpgBuf);
    return ESP_ERR_INVALID_ARG;
  }

  char head[128];

  int headLen = snprintf(
      head,
      sizeof(head),
      "\r\n--frame\r\n"
      "Content-Type: image/jpeg\r\n"
      "Content-Length: %u\r\n\r\n",
      (unsigned int)jpgLen);

  if (headLen < 0 || (size_t)headLen >= sizeof(head)) {
    free(jpgBuf);
    return ESP_FAIL;
  }

  // Send boundary + header + JPEG as ONE chunk. Two separate chunks mean
  // 6 tiny socket writes per frame (chunk size line, data and CRLF each go
  // out as their own TCP segment), which can make the receiver's delayed
  // ACK stall the stream.
  if (jpgLen > SIZE_MAX - (size_t)headLen) {
    free(jpgBuf);
    return ESP_ERR_INVALID_SIZE;
  }

  const size_t packetLen = (size_t)headLen + jpgLen;
  uint8_t* packet = (uint8_t*)malloc(packetLen);

  if (packet == nullptr) {
    free(jpgBuf);
    return ESP_ERR_NO_MEM;
  }

  memcpy(packet, head, headLen);
  memcpy(packet + headLen, jpgBuf, jpgLen);
  free(jpgBuf);

  esp_err_t res = httpd_resp_send_chunk(req, (const char*)packet, packetLen);
  free(packet);

  return res;
}

// GET /stream  ->  endless multipart/x-mixed-replace (MJPEG) response
static esp_err_t streamHandler(httpd_req_t* req) {
  esp_err_t res = ESP_OK;

  httpd_resp_set_type(
      req,
      "multipart/x-mixed-replace;boundary=frame");

  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");
  httpd_resp_set_hdr(req, "Cache-Control", "no-cache");

  int sock = httpd_req_to_sockfd(req);
  int one = 1;
  setsockopt(sock, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));

  // Timing statistics (printed every STATS_INTERVAL_FRAMES frames)
  StreamStats stats;

  while (true) {
    // 1. Capture one native JPEG frame and copy it into an independent buffer.
    uint8_t* jpgBuf = nullptr;
    size_t jpgLen = 0;
    FramePipeline::Timings timings;

    if (FramePipeline::captureJpeg(&jpgBuf, &jpgLen, &timings) !=
        FramePipeline::Status::Ok) {
      res = ESP_FAIL;
      break;
    }

    uint32_t t2 = micros();
    uint32_t thisJpgLen = (uint32_t)jpgLen;

    // 5. Send the frame
    res = sendFrame(req, jpgBuf, jpgLen);

    if (res == ESP_ERR_NO_MEM) {
      Serial.println("Stream response failed: insufficient memory");
      res = ESP_FAIL;
      break;
    }

    if (res != ESP_OK) {
      Serial.println("Stream client disconnected");
      break;
    }

    // 6. Statistics
    uint32_t t3 = micros();

    stats.record(
        timings.captureUs,
        timings.copyUs,
        t3 - t2,
        thisJpgLen);
  }

  return res;
}

// ================= START =================

void startCameraServer() {
  // Server 1: Control Panel
  httpd_config_t controlConfig = HTTPD_DEFAULT_CONFIG();

  controlConfig.server_port = CONTROL_PORT;
  controlConfig.ctrl_port = CONTROL_CTRL_PORT;
  controlConfig.max_uri_handlers = 4;
  controlConfig.lru_purge_enable = true;  // free stale sockets automatically

  httpd_handle_t controlServer = nullptr;

  Serial.println("[DEBUG] Starting control server...");
  esp_err_t controlErr = httpd_start(&controlServer, &controlConfig);

  Serial.printf("[DEBUG] Control server result: 0x%x\n", controlErr);

  if (controlErr == ESP_OK) {
    const httpd_uri_t controlUris[] = {
        {.uri = "/",
         .method = HTTP_GET,
         .handler = indexHandler,
         .user_ctx = nullptr},
        {.uri = "/control",
         .method = HTTP_GET,
         .handler = controlHandler,
         .user_ctx = nullptr},
        {.uri = "/status",
         .method = HTTP_GET,
         .handler = statusHandler,
         .user_ctx = nullptr},
    };

    for (const auto& uri : controlUris) {
      if (httpd_register_uri_handler(controlServer, &uri) != ESP_OK) {
        Serial.printf("Failed to register URI %s!\n", uri.uri);
        httpd_stop(controlServer);
        return;
      }
    }

    Serial.printf("Control Panel server started on port %u!\n",
                  (unsigned int)CONTROL_PORT);
  } else {
    Serial.println("Failed to start Control Panel server!");
    return;
  }

  // Server 2: Video stream
  httpd_config_t streamConfig = HTTPD_DEFAULT_CONFIG();

  streamConfig.server_port = STREAM_PORT;
  streamConfig.ctrl_port = STREAM_CTRL_PORT;
  streamConfig.max_uri_handlers = 4;
  streamConfig.lru_purge_enable = true;  // free stale sockets automatically

  httpd_handle_t streamServer = nullptr;

  Serial.println("[DEBUG] Starting stream server...");
  esp_err_t streamErr = httpd_start(&streamServer, &streamConfig);

  Serial.printf("[DEBUG] Stream server result: 0x%x\n", streamErr);

  if (streamErr == ESP_OK) {
    httpd_uri_t streamUri = {
        .uri = "/stream",
        .method = HTTP_GET,
        .handler = streamHandler,
        .user_ctx = nullptr};

    if (httpd_register_uri_handler(streamServer, &streamUri) != ESP_OK) {
      Serial.println("Failed to register stream URI!");

      httpd_stop(streamServer);
      httpd_stop(controlServer);

      Serial.println("Both servers stopped.");
      return;
    }

    Serial.printf("Camera stream server started on port %u!\n",
                  (unsigned int)STREAM_PORT);
  } else {
    Serial.println("Failed to start camera stream server!");

    // Stop control server to avoid partial initialization.
    httpd_stop(controlServer);
    Serial.println("Control server stopped.");
  }
}