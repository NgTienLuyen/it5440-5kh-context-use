"""Chấm lại một tệp nhật ký JSONL từ phản hồi gốc (`raw`) bằng bộ phân tích hiện tại.

    python rescore.py <logs/dev/run/model.jsonl> <ra.jsonl>

Giữ điểm cũ ở các trường *_orig, ghi điểm mới vào `parsed`, `correct`, `parse_ok`; in số bản ghi đổi kết quả.
Chỉ áp dụng cho bản ghi có `answer` (tác vụ dự đoán đầu ra).
"""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))
from it5440.run.parser import extract_answer, grade_output  # noqa: E402


def main(src, dst):
    changed = gained = lost = total = 0
    with open(src, encoding="utf-8") as f, open(dst, "w", encoding="utf-8") as g:
        for line in f:
            r = json.loads(line)
            if "answer" in r and r.get("task") == "output":
                parsed, ok = extract_answer(r.get("raw") or "")
                correct = grade_output(parsed, r["answer"])
                r["parsed_orig"], r["correct_orig"], r["parse_ok_orig"] = r.get("parsed"), r.get("correct"), r.get("parse_ok")
                r["parsed"], r["correct"], r["parse_ok"] = parsed, correct, ok
                total += 1
                if correct != bool(r["correct_orig"]):
                    changed += 1
                    gained += int(correct)
                    lost += int(not correct)
            g.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{total} bản ghi đầu ra; đổi kết quả: {changed} (đúng thêm {gained}, mất {lost})")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
