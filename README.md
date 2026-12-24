# Camping Safe Guard

텐트 안에서 잠든 사람에게 일산화탄소(CO) 위험을 알리는 임베디드 시스템입니다. 본체가 가스를 감지해 ESP32에서 위험도를 판단하고, 인터넷이나 공유기 없이 목걸이형 단말로 바로 보내 진동과 소리로 깨웁니다.

> A CO early-warning prototype: an ESP32 sensor unit runs a 1D-CNN on-device and alerts an ESP32-C3 wearable over ESP-NOW, with no Wi-Fi network required. First-author poster at KCC 2026.

<p align="center"><img src="docs/images/prototype.jpg" alt="3D 프린팅한 본체와 원형 웨어러블 단말 시제품" width="100%"></p>

<p align="center">실제 시제품. 왼쪽은 MQ-9 가스 센서와 OLED가 달린 본체, 오른쪽은 부저와 버튼이 달린 웨어러블 단말입니다.</p>

| 구분 | 내용 |
|---|---|
| 기간 | 2025.09–2025.12 캡스톤, 2026.04–2026.06 펌웨어·케이스 개선과 논문 작성 |
| 구성 | 4인 팀, **팀장** |
| 담당 | 시스템 설계, 모델 경량화, ESP32 펌웨어, ESP-NOW 통신, 회로와 3D 프린팅 케이스 제작 |
| 성과 | 한국컴퓨터종합학술대회(KCC 2026) 논문 심사 통과, 포스터 발표, **제1저자** |
| 기술 | C++(Arduino), ESP32, ESP32-C3, TensorFlow Lite Micro, ESP-NOW, MQ-9, OLED |

논문: 「제한된 엣지 환경에서의 일산화탄소 조기 경보를 위한 경량 1D-CNN 기반 웨어러블 시스템 설계」 (멘토·지도교수 포함 6인 공저)

## 시연

<p align="center"><img src="docs/images/demo.gif" alt="가스를 넣자 본체 화면의 수치가 오르고 주의 경보에서 위험 경보로 바뀌는 시연" width="760"></p>

본체를 투명 상자에 넣고 빨대로 가스를 흘려보내며 세 번 시험했습니다. 화면의 상태 표시는 영상 속 경보음과 OLED 표시에 맞춰 붙였습니다. 소리가 있는 전체 영상은 [demo.mp4](docs/media/demo.mp4) (42초)에서 볼 수 있습니다.

| 시험 | 주의 경보 | 위험 경보 | 400PPM 규칙과 비교 |
|---|---:|---:|---|
| 1 (위 화면) | 59PPM | 162PPM | 400PPM을 넘기 약 6초 전에 AI가 먼저 격상 |
| 2 | 71PPM | 416PPM | 규칙과 같은 시점 |
| 3 | 60PPM | 743PPM | 규칙과 같은 시점 |

- 본체는 **2.1초마다** 새 값을 보냈고, 웨어러블은 본체 화면이 바뀐 뒤 **0.1초 안에** 울렸습니다.
- PPM은 경보가 바뀐 순간 화면에 표시된 MQ-9 환산값입니다. 기준 측정기로 확인한 CO 농도가 아닙니다.

## 핵심 결과

| 문제 | 해결 | 결과 |
|---|---|---|
| LSTM 모델이 ESP32의 텐서 메모리에 올라가지 않음 | 60스텝 입력은 유지하고 1D-CNN으로 교체 | 모델 **174.2KB → 18.8KB**, 텐서 메모리 5.2KB로 동작 |
| 센서 잡음에 AI가 반응하고, AI가 틀리면 위험을 놓칠 수 있음 | 저농도에서는 AI를 무시하고 고농도에서는 규칙이 우선 | 400PPM 이상은 AI 결과와 무관하게 위험 경보 |
| 단말이 절전 중이면 경보를 늦게 받음 | 주기적 딥슬립에서 상시 수신으로 변경 | 최대 60초이던 대기 구간을 없애고, 본체 화면 갱신 후 0.1초 안에 경보 |

수치의 출처와 측정 조건은 [검증 상태](#검증-상태)에 정리했습니다.

## 왜 만들었나

<img src="docs/images/concept-ai-generated.jpg" alt="겨울 텐트에서 본체가 CO를 감지해 목걸이 단말로 경보를 보내는 컨셉 그림" width="185" align="right">

겨울 캠핑에서는 텐트 안 난방기구 때문에 CO가 쌓일 수 있습니다. CO는 색과 냄새가 없어 잠든 상태에서는 알아채기 어렵습니다. 그래서 다음 세 가지를 설계 기준으로 잡았습니다.

- **통신망이 없어도 동작할 것.** 캠핑장에서는 Wi-Fi를 기대할 수 없어 본체와 단말을 ESP-NOW로 직접 연결했습니다.
- **자는 사람이 알아챌 것.** 몸에 지니는 단말이 진동과 소리로 함께 알립니다.
- **판단을 기기 안에서 끝낼 것.** 서버 없이 ESP32에서 추론까지 처리합니다.

오른쪽 그림은 생성형 AI로 만든 컨셉 이미지입니다. 실제 제작물은 위 사진과 아래 설계 화면입니다.

<br clear="both">

## 동작 방식

```mermaid
flowchart LR
    subgraph MAIN["본체 · ESP32"]
        S["MQ-9<br/>가스 센서"] --> P["PPM 환산"]
        D["DHT11<br/>온습도"] --> L
        S --> W["최근 60개 원시값<br/>정규화"]
        W --> AI["1D-CNN<br/>위험 확률"]
        P --> R{"하이브리드 판단"}
        AI --> R
        R --> L["OLED 표시<br/>본체 부저"]
    end
    subgraph WEAR["웨어러블 · ESP32-C3"]
        RX["수신"] --> A["진동 · 부저 · LED"]
    end
    R -- "ESP-NOW<br/>약 2초 주기" --> RX
```

AI 확률과 PPM 규칙을 함께 써서 최종 상태를 정합니다.

| CO 농도 | 판단 | 이유 |
|---|---|---|
| 15PPM 이하 | 항상 정상 | 센서 잡음에 AI가 반응하는 오경보 차단 |
| 15–50PPM | AI 확률 0.5 초과면 주의, 0.8 초과면 위험 | 농도가 낮아도 가파르게 오르면 미리 경고 |
| 50–400PPM | 최소 주의, AI 확률 0.8 초과면 위험 | AI가 놓쳐도 주의 경보는 보장 |
| 400PPM 이상 | 항상 위험 | AI와 무관한 마지막 안전장치 |

## 문제 해결 기록

1. **[LSTM을 1D-CNN으로 바꾼 이유](docs/case-studies/lstm-to-1dcnn.md)**: 모델 파일이 컸던 원인을 구조에서 찾고, 두 모델의 메모리 요구량을 비교했습니다.
2. **[웨어러블 경보 지연 줄이기](docs/case-studies/wearable-alert-latency.md)**: 배터리를 아끼는 딥슬립과 빠른 경보 사이의 선택을 펌웨어 다섯 버전으로 정리했습니다.

<p align="center"><img src="docs/images/model-replay.png" alt="학습 데이터를 LSTM과 1D-CNN에 재생해 위험 확률을 비교한 그래프" width="100%"></p>

<p align="center">1D-CNN은 크기를 약 9분의 1로 줄이고도 농도 상승을 따라갑니다. 학습에 쓴 데이터를 다시 넣은 결과이므로 일반화 성능은 아닙니다.</p>

## 하드웨어

웨어러블 케이스는 부품을 층으로 쌓은 v1, 한 통으로 줄인 v2, 부품 고정 턱을 넣은 원형 v3 순서로 다시 설계했습니다.

| 본체 | 웨어러블 v1 | 웨어러블 v2 | 웨어러블 v3 |
|:---:|:---:|:---:|:---:|
| <img src="docs/images/cad-main-body.png" alt="본체 케이스 설계" width="200"> | <img src="docs/images/cad-wearable-v1.png" alt="웨어러블 v1 조립 설계" width="200"> | <img src="docs/images/cad-wearable-v2-body.png" alt="웨어러블 v2 몸체 설계" width="200"> | <img src="docs/images/cad-wearable-v3-body.png" alt="웨어러블 v3 원형 몸체 설계" width="200"> |
| 벌집 모양 통풍구 | 4개 층을 쌓는 구조 | 36 × 43mm 한 통 구조 | 시연에 쓴 원형 케이스 |

핀 연결, 부품별 설계 화면, 케이스 파일, 전력 계산은 [하드웨어 문서](docs/hardware.md)에 있습니다.

## 빌드

기준 펌웨어는 아래 두 개입니다. 나머지 `.ino`는 개발 과정의 이전 버전입니다.

| 장치 | 기준 펌웨어 | 보드 | 프로그램 메모리 | 전역 변수 |
|---|---|---|---:|---:|
| 본체 | [`esp32_v4_ai`](src/esp32_ino/esp32_v4_ai/esp32_v4_ai.ino) | ESP32 Dev Module | 1,034,625B (78%) | 67,028B (20%) |
| 웨어러블 | [`esp32-c3_v5`](src/esp32_ino/esp32-c3_v5/esp32-c3_v5.ino) | ESP32C3 Dev Module | 713,440B (54%) | 37,748B (11%) |

1. Arduino IDE의 보드 매니저에서 **esp32 2.0.17**을 설치합니다. 두 펌웨어의 ESP-NOW 콜백은 2.x 형식입니다.
2. 본체용 라이브러리를 설치합니다: `TensorFlowLite_ESP32` 1.0.0, `MQUnifiedsensor` 3.0.5, `DHT sensor library` 1.4.7, `Adafruit SSD1306` 2.5.18, `Adafruit GFX Library` 2.0.1
3. 본체 코드의 `broadcastAddress`를 사용할 웨어러블의 MAC 주소로 바꿉니다.
4. 두 보드에 각각 업로드합니다. 본체는 센서 예열 60초가 지난 뒤부터 측정값을 보냅니다.

## 검증 상태

| 항목 | 결과 | 확인 방법 |
|---|---|---|
| 모델 크기 | 174,248B → 18,812B (89.2% 감소) | 저장소의 모델 파일, [`inspect_models.py`](tools/inspect_models.py)로 재현 |
| 텐서 메모리 | 1D-CNN 5,184B 사용, LSTM은 106KB를 줘도 할당 실패 | 논문에 적은 할당 오류를 ESP32 에뮬레이터(QEMU)에서 재현, [`arena_probe`](tools/arena_probe/arena_probe.ino) |
| 펌웨어 빌드 | 본체와 웨어러블 모두 성공 | esp32 2.0.17, 위 라이브러리 버전 |
| 경보 전달 | 전송 주기 2.1초, 본체 화면 갱신 후 0.1초 안에 경보음 | [시연 영상](docs/media/demo.mp4)의 화면과 소리로 측정 (연속 4회) |
| 조기 경보, 실기기 | 시험 3회 중 1회에서 400PPM 규칙보다 약 6초 먼저 위험 경보 | 시연 영상 |
| 조기 경보, 시뮬레이션 | 약 150PPM에서 위험 경보, 400PPM 도달보다 약 8.5초 빠름 | 논문의 합성 데이터 기반 HIL, 급성 누출 시나리오 |
| 논문의 모델 크기 | 174KB → 약 10KB | 논문 보고값. 저장소의 펌웨어에 들어 있는 모델은 18.8KB |

아직 확인하지 못한 것은 다음과 같습니다.

- 기준 CO 측정기와 비교한 센서 정확도, 실제 CO 환경에서의 경보 성능
- 학습에 쓰지 않은 데이터로 평가한 모델 성능
- 실기기에서 잰 추론 시간, 웨어러블 배터리 사용 시간
- 통신이 끊겼을 때의 알림. 지금은 30초 동안 신호가 없으면 웨어러블이 경보 없이 절전에 들어가므로, 연결 끊김을 알리는 경보가 필요합니다.

## 저장소 구조

```text
Camping-Safe-Guard/
├── src/esp32_ino/        # 펌웨어 버전별 코드, 모델, 학습 CSV (기준 폴더)
├── src/firmware/         # 초기 업로드본. 펌웨어는 src/esp32_ino를 기준으로 봅니다
├── src/mobile-app/       # 초기 BLE 화면 시제품
├── hardware/3d-models/   # 케이스 STL
├── tools/                # 모델 크기와 메모리 확인 도구
└── docs/                 # 하드웨어 문서, 문제 해결 기록, 사진, 시연 영상
```

## 안전 고지

교육·연구용 시제품입니다. 인증된 일산화탄소 경보기나 환기를 대신할 수 없습니다.

---

전체 포트폴리오: [ROS 2 Robot Systems Software Portfolio](https://github.com/spongebobDG/robotics-software-portfolio)
