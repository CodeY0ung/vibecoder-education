"""AI Hub 데이터 도구(tests/interview/aihub)가 데이터 없이도 맞게 도는지 가짜 파일로 본다."""
import array
import json
import math
import wave

from tests.interview.aihub import load, make_cases, voice


def _label(path, occupation, question, answer, summary, audio=""):
    path.write_text(json.dumps({
        "version": "1.0",
        "dataSet": {
            "info": {"occupation": occupation, "experience": "New"},
            "question": {"raw": {"text": question, "wordCount": 3}},
            "answer": {"raw": {"text": answer, "wordCount": 10}, "summary": {"text": summary, "wordCount": 5}},
        },
        "rawDataInfo": {"answer": {"audioPath": audio, "duration": 12000}},
    }, ensure_ascii=False), encoding="utf-8")


def _wav(path, parts, rate=16000):
    """parts: (초, 소리 남?) 목록. 소리는 150Hz 사인파."""
    pcm = array.array("h")
    t = 0
    for seconds, on in parts:
        for _ in range(int(seconds * rate)):
            pcm.append(int(8000 * math.sin(2 * math.pi * 150 * t / rate)) if on else 0)
            t += 1
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())


ANSWER = "음 그러니까 저는 팀 프로젝트에서 로그인 기능을 맡았고 토큰 만료를 삼십 분으로 정해서 보안을 지켰습니다 그리고"


def test_reads_only_the_chosen_occupation(tmp_path):
    _label(tmp_path / "a.json", "ICT", "맡은 일은?", ANSWER, "로그인을 맡음. 토큰 만료.")
    _label(tmp_path / "b.json", "Design", "디자인은?", ANSWER, "디자인.")
    (tmp_path / "broken.json").write_text("{", encoding="utf-8")
    found = load.records(tmp_path)
    assert [r.occupation for r in found] == ["ICT"]
    assert found[0].summary.startswith("로그인을 맡음")


def test_cases_pair_own_point_with_another_answers_point(tmp_path):
    for n in range(4):
        _label(tmp_path / f"{n}.json", "ICT", f"질문 {n}", ANSWER + str(n), f"요점 {n}. 둘째 문장.")
    made = make_cases.build(load.records(tmp_path), count=4)
    real = [c for c in made if c["kind"] == "real"]
    other = [c for c in made if c["kind"] == "other"]
    assert len(real) == len(other) == 4
    assert all(c["expected"] == "used" and c["label"].startswith("요점") and "둘째" not in c["label"] for c in real)
    for case in other:
        own = next(r for r in real if r["answer"] == case["answer"])
        assert case["label"] != own["label"] and case["expected"] == "notUsed"


def test_voice_finds_audio_and_measures_like_the_browser(tmp_path):
    _wav(tmp_path / "ans.wav", [(4, True), (3, False), (4, True), (1, False)])
    _label(tmp_path / "a.json", "ICT", "질문", "가" * 40, "요점", audio="/Mock/ICT/ans.wav")
    found = load.records(tmp_path, audio=True)
    assert found and found[0].audio == tmp_path / "ans.wav"
    samples, rate = voice.read_wav(found[0].audio)
    got = voice.measure(samples, rate, 40)
    assert 270 <= got["rate"] <= 330  # 40글자 / 약 8초 말함
    assert got["pauses"] == 1  # 가운데 3초 멈춤만, 끝의 침묵은 세지 않음
    assert got["spread"] is not None and got["spread"] < 0.5  # 같은 음높이라 억양 폭이 거의 없다


def test_missing_folder_says_where_to_put_data(tmp_path):
    try:
        load.data_dir(str(tmp_path / "없음"))
    except SystemExit as stop:
        assert "AI Hub" in str(stop)
    else:
        raise AssertionError("폴더가 없으면 멈춰야 한다")


def test_habits_counts_without_printing_answers(tmp_path):
    from tests.interview.aihub import habits

    texts = ["음 저는 그걸 안 했습니다.", "그러니까 아마 될 것 같습니다."]
    assert habits.per100([" " + t + " " for t in texts], " 음 ") == 50.0
    assert habits.per100(texts, "것 같습니다") == 50.0
    assert habits.restates("로그인 토큰 만료는 어떻게 하나요?", "로그인 토큰 만료는 삼십 분입니다.")
    assert not habits.restates("로그인 토큰 만료는 어떻게 하나요?", "세션을 썼습니다.")
