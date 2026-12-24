# 하드웨어

[← README](../README.md)

<img src="images/prototype.jpg" alt="본체와 웨어러블 시제품" width="100%">

## 핀 연결

### 본체 (ESP32)

| 부품 | 핀 | 역할 |
|---|---|---|
| MQ-9 | GPIO 34 (ADC) | CO 감지 |
| DHT11 | GPIO 4 | 온습도 |
| SSD1306 OLED 128×64 | I2C, 주소 0x3C | 농도와 상태 표시 |
| 부저 | GPIO 25 | 위험 상태일 때 2kHz 경보 |

### 웨어러블 (ESP32-C3)

| 부품 | 핀 | 역할 |
|---|---|---|
| 부저 | GPIO 7 | 소리 경보 |
| 진동 모터 | GPIO 10 | 진동 경보 |
| LED | GPIO 8 | 수신 확인, 경보 |
| 버튼 | GPIO 3 | 절전 상태에서 깨우기 |

## 전송 데이터

본체와 웨어러블은 같은 구조체를 ESP-NOW로 주고받습니다.

```cpp
typedef struct struct_message {
    float temp;    // 온도 (°C)
    float humid;   // 습도 (%)
    int   gas;     // CO 농도 (PPM)
    int   status;  // 0 정상, 1 주의, 2 위험
} struct_message;
```

## 케이스

| 대상 | 버전 | 파일 | 크기 (mm) |
|---|---|---|---|
| 본체 | v1 | [몸체](../hardware/3d-models/esp32_v1/esp32_v1_1.stl) · [상판](../hardware/3d-models/esp32_v1/esp32_v1_2F_1.stl) · [하판](../hardware/3d-models/esp32_v1/esp32_v1_-1F_1.stl) | 몸체 91 × 94 × 52 |
| 웨어러블 | v1 | [1층](../hardware/3d-models/esp32-c3_v1/esp32-c3_1F.stl) · [2층](../hardware/3d-models/esp32-c3_v1/esp32-c3_2F.stl) · [3층](../hardware/3d-models/esp32-c3_v1/esp32-c3_3F.stl) · [4층](../hardware/3d-models/esp32-c3_v1/esp32-3_4F.stl) | 36 × 48, 4개 층 |
| 웨어러블 | v2 | [몸체](../hardware/3d-models/esp32-c3_v2/esp32-c3_1F_v2.stl) · [상판](../hardware/3d-models/esp32-c3_v2/esp32-c3_2F_v2.stl) · [USB-C 부품](../hardware/3d-models/esp32-c3_v2/esep32-c3_ctype.stl) | 몸체 36 × 43 × 32 |
| 웨어러블 | v3 | 설계 화면만 있음 (아래) | - |

크기는 나사 고정부를 포함한 STL의 외곽 치수입니다.

### 본체

옆면은 벌집 모양으로 뚫어 공기가 통하고, 상판에는 MQ-9 구멍과 OLED 창이 있습니다.

| 몸체 | 상판 |
|:---:|:---:|
| <img src="images/cad-main-body.png" alt="몸체 설계" width="260"> | <img src="images/cad-main-lid.png" alt="상판 설계" width="260"> |

### 웨어러블 v1

부품을 층마다 나눠 넣고 나사로 쌓는 구조입니다.

| 조립 | 4층 (상판) | 3층 |
|:---:|:---:|:---:|
| <img src="images/cad-wearable-v1.png" alt="조립 설계" width="260"> | <img src="images/cad-wearable-v1-lid.png" alt="4층 (상판) 설계" width="260"> | <img src="images/cad-wearable-v1-upper.png" alt="3층 설계" width="260"> |

| 2층 | 1층 (바닥) |
|:---:|:---:|
| <img src="images/cad-wearable-v1-lower.png" alt="2층 설계" width="260"> | <img src="images/cad-wearable-v1-base.png" alt="1층 (바닥) 설계" width="260"> |

### 웨어러블 v2

층을 없애고 한 통에 담았습니다. 안에 넣는 받침은 따로 만들었습니다.

| 몸체 | 상판 |
|:---:|:---:|
| <img src="images/cad-wearable-v2-body.png" alt="몸체 설계" width="260"> | <img src="images/cad-wearable-v2-lid.png" alt="상판 설계" width="260"> |

| 받침 1 | 받침 2 |
|:---:|:---:|
| <img src="images/cad-wearable-v2-tray-a.png" alt="받침 1 설계" width="260"> | <img src="images/cad-wearable-v2-tray-b.png" alt="받침 2 설계" width="260"> |

### 웨어러블 v3

시연에 쓴 원형 케이스입니다. 바닥에 부품 위치를 잡는 턱을 세워 별도 받침이 필요 없습니다.

| 몸체 | 상판 |
|:---:|:---:|
| <img src="images/cad-wearable-v3-body.png" alt="몸체 설계" width="260"> | <img src="images/cad-wearable-v3-lid.png" alt="상판 설계" width="260"> |

## 전력 계산

설계 단계에서 부품별 소비 전류로 계산한 이론값입니다. 18650 두 개를 병렬로 연결하고(3.7V, 6,000mAh) 승압 효율을 85%로 가정했습니다.

| 본체 구성 | 평균 전류 (5V) | 피크 전류 | 예상 시간 |
|---|---:|---:|---:|
| 모터 포함 | 381mA | 1,312mA | 9.9시간 |
| 모터 제외 | 281mA | 512mA | 13.4시간 |

모터는 초기에 검토한 텐트 지퍼 자동 개방 기능용이며, 최종 시제품에는 들어 있지 않습니다. 원본 자료는 [`docs`](.) 폴더의 PDF와 엑셀 파일입니다. 이 자료는 DHT22를 기준으로 했고, 최종 펌웨어는 DHT11을 씁니다.
