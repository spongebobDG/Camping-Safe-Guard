// LSTM / 1D-CNN 모델이 ESP32에서 요구하는 텐서 메모리(arena)를 비교하는 확인용 스케치.
// 준비: python make_headers.py  (저장소의 모델 파일로 cnn_model.h, lstm_model.h 생성)
// 보드 패키지 esp32 2.0.17, TensorFlowLite_ESP32 1.0.0 기준. 시리얼 115200.
#include <TensorFlowLite_ESP32.h>
#include "tensorflow/lite/micro/all_ops_resolver.h"
#include "tensorflow/lite/micro/micro_error_reporter.h"
#include "tensorflow/lite/micro/micro_interpreter.h"
#include "cnn_model.h"
#include "lstm_model.h"

static tflite::MicroErrorReporter reporter;
static tflite::AllOpsResolver resolver;

void probe(const char* name, const unsigned char* model, unsigned len, size_t arenaSize) {
  uint8_t* arena = (uint8_t*)heap_caps_aligned_alloc(16, arenaSize, MALLOC_CAP_8BIT);
  if (!arena) {
    Serial.printf("PROBE %s arena=%u heap allocation failed\n", name, arenaSize);
    return;
  }
  auto* it = new tflite::MicroInterpreter(tflite::GetModel(model), resolver, arena, arenaSize,
                                          &reporter, nullptr, nullptr);
  if (it->AllocateTensors() != kTfLiteOk) {
    Serial.printf("PROBE %s model=%u arena=%u AllocateTensors=FAIL\n", name, len, arenaSize);
  } else {
    for (int i = 0; i < 60; i++) it->input(0)->data.f[i] = -0.95f + i * 0.04f;  // 완만한 상승 입력
    TfLiteStatus status = it->Invoke();
    Serial.printf("PROBE %s model=%u arena=%u AllocateTensors=OK used=%u Invoke=%s out=%.6f\n", name, len,
                  arenaSize, it->arena_used_bytes(), status == kTfLiteOk ? "OK" : "FAIL",
                  it->output(0)->data.f[0]);
  }
  delete it;
  heap_caps_free(arena);
}

void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.printf("PROBE free heap=%u largest block=%u\n", ESP.getFreeHeap(),
                heap_caps_get_largest_free_block(MALLOC_CAP_8BIT));
  probe("CNN", cnn_model, cnn_model_len, 16 * 1024);    // 펌웨어의 kArenaSize
  probe("LSTM", lstm_model, lstm_model_len, 16 * 1024);
  probe("LSTM", lstm_model, lstm_model_len, 48 * 1024);
  probe("LSTM", lstm_model, lstm_model_len, 106 * 1024);  // 한 번에 잡을 수 있는 힙의 거의 전부
  Serial.println("PROBE done");
}

void loop() { delay(1000); }
