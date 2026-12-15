"""AI Hub 면접 답변 음성으로 화상 면접 코칭 기준값을 잰다. 자동 테스트가 아니다. 윤성혜 담당

    cd backend
    python -m tests.interview.aihub.voice --count 300

frontend/components/interview/coach.ts와 같은 방식(0.1초마다 약 43ms 창, 말하는 중 기준 RMS 0.012,
자기상관 음높이 70~400Hz)으로 답변마다 말 빠르기·크기·억양 폭·긴 멈춤을 재고 분포를 보여 준다.
녹음 장비가 브라우저 마이크와 달라서 목소리 크기는 참고만 한다. 말 빠르기와 억양 폭이 주로 쓸 값이다.
결과 숫자는 backend/data/aihub/voice.json(커밋 제외)에 쓴다. 추가 라이브러리 없이 돈다.
"""
import argparse
import array
import json
import math
import statistics
import wave
from pathlib import Path

from tests.interview.aihub.load import OUT_DIR, data_dir, records

TICK = 0.1
WINDOW = 2048 / 48000
SPEAKING_RMS = 0.012
LONG_PAUSE = 2.0
PITCH_RATE = 8000  # 음높이는 이 표본율로 줄여서 찾는다


def read_wav(path: Path) -> tuple[list[float], int]:
    with wave.open(str(path), "rb") as w:
        width, channels, rate = w.getsampwidth(), w.getnchannels(), w.getframerate()
        frames = w.readframes(w.getnframes())
    if width != 2:
        raise ValueError(f"16비트 wav만 읽습니다: {path.name}")
    pcm = array.array("h", frames)
    if channels > 1:
        pcm = pcm[::channels]
    return [v / 32768 for v in pcm], rate


def pitch(buf: list[float], rate: int) -> float | None:
    step = max(1, rate // PITCH_RATE)
    small = [sum(buf[i:i + step]) / step for i in range(0, len(buf) - step + 1, step)]
    sr = rate / step
    low, high = int(sr / 400), int(sr / 70)
    energy = sum(v * v for v in small)
    best, lag = 0.0, -1
    for l in range(max(1, low), min(high, len(small) - 1) + 1):
        s = sum(small[i] * small[i + l] for i in range(len(small) - l))
        if s > best:
            best, lag = s, l
    return sr / lag if lag > 0 and energy and best / energy > 0.4 else None


def measure(samples: list[float], rate: int, letters: int) -> dict:
    tick, window = int(rate * TICK), int(rate * WINDOW)
    speaking, rms_sum, pitches, pauses = 0, 0.0, [], 0
    spoke, quiet = False, 0.0
    for start in range(0, len(samples) - window, tick):
        buf = samples[start:start + window]
        rms = math.sqrt(sum(v * v for v in buf) / len(buf))
        if rms > SPEAKING_RMS:
            if spoke and quiet > LONG_PAUSE:
                pauses += 1  # 말하다가 길게 멈춘 뒤 다시 말함 (끝의 침묵은 세지 않음)
            spoke, quiet = True, 0.0
            speaking += 1
            rms_sum += rms
            hz = pitch(buf, rate)
            if hz:
                pitches.append(12 * math.log2(hz / 100))
        elif spoke:
            quiet += TICK
    seconds = speaking * TICK
    return {
        "rate": round(letters / seconds * 60) if seconds > 3 else None,
        "loud": round(rms_sum / speaking, 4) if speaking else None,
        "spread": round(statistics.pstdev(pitches), 2) if len(pitches) >= 5 else None,
        "pauses": pauses,
        "pausesPerMin": round(pauses / seconds * 60, 2) if seconds > 3 else None,
    }


def spread_of(values: list[float]) -> dict:
    values = sorted(v for v in values if v is not None)
    if not values:
        return {}
    at = lambda p: values[min(len(values) - 1, int(len(values) * p))]
    return {"n": len(values), "p10": at(0.1), "p25": at(0.25), "p50": at(0.5), "p75": at(0.75), "p90": at(0.9)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir")
    parser.add_argument("--occupation", default="ICT")
    parser.add_argument("--count", type=int, default=300, help="잴 답변 음성 수")
    args = parser.parse_args()
    found = records(data_dir(args.dir), args.occupation, limit=args.count, audio=True)
    if not found:
        raise SystemExit("답변 음성(wav)을 찾지 못했습니다. 라벨과 음성을 같은 폴더 아래에 풀어 주세요.")
    rows = []
    for n, record in enumerate(found, 1):
        try:
            samples, rate = read_wav(record.audio)
        except (OSError, ValueError, wave.Error) as error:
            print(f"건너뜀: {error}")
            continue
        rows.append(measure(samples, rate, len("".join(record.answer.split()))))
        if n % 50 == 0:
            print(f"{n}/{len(found)}")
    result = {key: spread_of([r[key] for r in rows]) for key in ("rate", "loud", "spread", "pausesPerMin")}
    rate = result["rate"]
    if rate:
        result["제안"] = {"RATE.slow": round(rate["p10"], -1), "RATE.fast": round(rate["p90"], -1),
                         "FLAT_SEMITONES": result["spread"].get("p10")}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "voice.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
