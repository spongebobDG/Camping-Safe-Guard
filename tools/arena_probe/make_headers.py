"""저장소의 모델 파일을 arena_probe.ino 가 읽는 헤더로 변환한다."""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "src" / "esp32_ino"


def write(name, blob):
    body = ",".join(str(b) for b in blob)
    (HERE / f"{name}.h").write_text(
        f"alignas(16) const unsigned char {name}[] = {{{body}}};\n"
        f"const unsigned int {name}_len = {len(blob)};\n", encoding="utf-8")
    print(f"{name}.h  {len(blob):,} bytes")


text = (SRC / "esp32_v4_ai" / "camping_guard_model_v2.h").read_text(encoding="utf-8")
body = text[text.index("{") + 1:text.index("}")]
write("cnn_model", bytes(int(h, 16) for h in re.findall(r"0x([0-9a-fA-F]+)", body)))
write("lstm_model", (SRC / "camping_guard_model_v2.tflite").read_bytes())
