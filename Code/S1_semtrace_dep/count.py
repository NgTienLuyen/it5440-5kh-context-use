"""Đếm nhanh kết quả một tệp log: python count.py logs/dev/<run_name>/<tag>.jsonl
Hiển thị theo (tác vụ, điều kiện, vị trí): số truy vấn, số đúng, tỷ lệ, số bản ghi bị cắt (hết max_out), thời gian trung bình."""
import collections
import json
import sys

path = sys.argv[1]
agg = collections.defaultdict(lambda: [0, 0, 0, 0.0])
for line in open(path, encoding="utf-8"):
    r = json.loads(line)
    key = (r["task_name"], r["cond"], "" if r.get("pos") is None else r["pos"])
    a = agg[key]
    a[0] += 1
    a[1] += bool(r["correct"])
    a[2] += bool(r.get("truncated"))
    a[3] += r.get("latency_s") or 0.0
print(f"{'tác vụ':<12}{'đk':<6}{'vị trí':<8}{'n':>4}{'đúng':>6}{'tỷ lệ':>8}{'bị cắt':>8}{'giây/tq':>9}")
tot = [0, 0, 0, 0.0]
for key in sorted(agg, key=str):
    n, c, t, s = agg[key]
    print(f"{key[0]:<12}{key[1]:<6}{str(key[2]):<8}{n:>4}{c:>6}{c / n:>8.0%}{t:>8}{s / n:>9.0f}")
    for i, v in enumerate((n, c, t, s)):
        tot[i] += v
print(f"Tổng: {tot[0]} truy vấn, đúng {tot[1]}, bị cắt {tot[2]}, tổng thời gian {tot[3] / 3600:.2f} giờ")
