"""저장소에 있는 LSTM / 1D-CNN 모델의 크기·구조를 확인하고, 학습 CSV를 두 모델에 재생해 그림으로 저장한다.

    pip install ai-edge-litert numpy pandas matplotlib
    python tools/inspect_models.py

주의: 재생에 쓰는 CSV는 학습에 사용한 데이터다. 여기서 나오는 값은 일반화 성능이 아니다.
"""
import re
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from ai_edge_litert.interpreter import Interpreter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "esp32_ino"
CSV = SRC / "master_training_data_with_labels.csv"
OUT = ROOT / "docs" / "images" / "model-replay.png"

# esp32_v4_ai.ino 의 정규화 상수와 입력 길이
MEAN, STD, STEPS = 2027.71, 1535.26, 60


def read_header(path):
    """펌웨어에 넣는 C 배열(.h)을 bytes 로 되돌린다."""
    text = path.read_text(encoding="utf-8")
    body = text[text.index("{") + 1:text.index("}")]
    return bytes(int(h, 16) for h in re.findall(r"0x([0-9a-fA-F]+)", body))


def describe(name, blob):
    it = Interpreter(model_content=blob)
    ops = [op["op_name"] for op in it._get_ops_details()]
    print(f"[{name}] {len(blob):,} bytes | input {it.get_input_details()[0]['shape'].tolist()} "
          f"| ops {len(ops)} | tensors {len(it.get_tensor_details()):,}")
    print("   ", dict(Counter(ops).most_common(6)))


def replay(blob, x, segment):
    it = Interpreter(model_content=blob)
    it.allocate_tensors()
    i, o = it.get_input_details()[0]["index"], it.get_output_details()[0]["index"]
    out = np.full(len(x), np.nan)
    for k in range(STEPS - 1, len(x)):
        if segment[k] != segment[k - STEPS + 1]:
            continue  # 서로 다른 로그가 섞이는 창은 건너뛴다
        it.set_tensor(i, x[k - STEPS + 1:k + 1].astype("f4").reshape(1, STEPS, 1))
        it.invoke()
        out[k] = it.get_tensor(o)[0, 0]
    return out


def main():
    lstm = (SRC / "camping_guard_model_v2.tflite").read_bytes()
    cnn = read_header(SRC / "esp32_v4_ai" / "camping_guard_model_v2.h")
    describe("LSTM", lstm)
    describe("1D-CNN", cnn)
    print(f"size ratio: {len(lstm) / len(cnn):.2f}x, -{(1 - len(cnn) / len(lstm)) * 100:.1f}%")

    df = pd.read_csv(CSV)
    print(f"CSV rows {len(df):,} | gas_raw mean {df.gas_raw.mean():.2f}, std {df.gas_raw.std():.2f}")
    dt = df.time.diff().fillna(600).to_numpy()
    segment = np.cumsum((dt < 0) | (dt > 5000))
    x = (df.gas_raw.to_numpy() - MEAN) / STD
    y = df.label.to_numpy()
    p_cnn, p_lstm = replay(cnn, x, segment), replay(lstm, x, segment)
    ok = np.isfinite(p_cnn)
    for name, p in (("LSTM", p_lstm), ("1D-CNN", p_cnn)):
        print(f"[{name}] label과의 평균 절대 오차 {np.abs(p[ok] - y[ok]).mean():.3f} (학습 데이터 재생, n={ok.sum():,})")

    installed = {f.name for f in font_manager.fontManager.ttflist}
    korean = [f for f in ("Malgun Gothic", "AppleGothic", "NanumGothic", "Noto Sans CJK KR", "Noto Sans CJK JP")
              if f in installed]
    plt.rcParams["font.family"] = korean[:1] or ["sans-serif"]
    plt.rcParams["axes.unicode_minus"] = False
    ink, sub, grid = "#191919", "#666666", "#e6e6e6"
    fig, (a, b) = plt.subplots(2, 1, figsize=(11, 6.2), sharex=True, dpi=150,
                               gridspec_kw={"height_ratios": [1, 1.15], "hspace": 0.16})
    a.plot(df.gas_raw, color=ink, lw=1.6)
    a.set_ylabel("MQ-9 원시값 (ADC)", color=sub)
    a.set_ylim(0, 4900)
    a.set_yticks([0, 1000, 2000, 3000, 4000], ["0", "1,000", "2,000", "3,000", "4,000"])
    names = ["평상시 로그", "노이즈 추가본", "가스 노출 로그", "노이즈 추가본", "합성 상승 구간"]
    for s, name in enumerate(names):
        idx = np.where(segment == s)[0]
        a.text(idx.mean(), 4560, name, ha="center", va="center", fontsize=9.5, color=sub)
        if s:
            for ax in (a, b):
                ax.axvline(idx[0], color="#c9c9c9", lw=1, zorder=0)
    b.plot(y, color="#8a8a8a", lw=4, alpha=.45, label="학습 라벨", solid_capstyle="round")
    b.plot(p_lstm, color="#f47230", lw=2, label="LSTM (174.2 KB)")
    b.plot(p_cnn, color="#257de0", lw=2, label="1D-CNN (18.8 KB)")
    b.set_ylabel("위험 확률", color=sub)
    b.set_ylim(-.05, 1.08)
    b.set_xlabel("샘플 번호", color=sub)
    b.legend(loc="upper left", bbox_to_anchor=(0.01, .88), frameon=False, fontsize=9.5, labelcolor=ink)
    for ax in (a, b):
        ax.grid(axis="y", color=grid, lw=1)
        ax.set_axisbelow(True)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#c9c9c9")
        ax.tick_params(colors=sub, length=0, labelsize=9.5)
        ax.margins(x=.005)
    a.set_title("학습 데이터를 두 모델에 재생한 결과", loc="left", fontsize=13, fontweight="bold", color=ink, pad=10)
    fig.savefig(OUT, bbox_inches="tight", facecolor="white")
    print("saved", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
