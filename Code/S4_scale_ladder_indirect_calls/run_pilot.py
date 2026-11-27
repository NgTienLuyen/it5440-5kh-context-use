#!/usr/bin/env python3
"""
Pilot M4 runner - talks to a local Ollama server. Python >= 3.8, standard library only.

    python3 run_pilot.py check                     # ~5 min: Ollama, models, hardware, data, speed, schedule
    python3 run_pilot.py run --hours 4.5           # full plan in priority order (plan.json)
    python3 run_pilot.py run --max-items 1 --tag smoke --core-only   # quick end-to-end test
    python3 run_pilot.py run --resume outputs/full_YYYYMMDD_HHMM --hours 2   # continue after a stop
    python3 summarize.py outputs/full_YYYYMMDD_HHMM                          # report + zip to send back

Each query is appended to <run>/results.jsonl immediately (crash/Ctrl-C safe). Items are run
item-major (all conditions of an item before the next item), so paired comparisons are always
complete inside a phase, whatever time is left.
"""
import argparse, json, os, platform, re, shutil, subprocess, sys, threading, time
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "outputs")
RUNNER_VERSION = "m4-run-1"
SPEED_PROBE = [("A", 59, "C0"), ("A", 59, "C1@0.5")]       # item 59 is outside the core item range
DEFAULT_OUT_TOKENS = 450
LOCK = threading.Lock()


# ------------------------------------------------------------------ io
def load_jsonl(path):
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        pass            # a line cut by a hard power-off
    return rows


def append_jsonl(path, row):
    with LOCK:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())


class Log:
    def __init__(self, path=None):
        self.path = path

    def __call__(self, *msg):
        line = time.strftime("%H:%M:%S ") + " ".join(str(m) for m in msg)
        print(line, flush=True)
        if self.path:
            with LOCK:
                with open(self.path, "a", encoding="utf-8") as fh:
                    fh.write(line + "\n")


def load_data():
    prompts = {}
    for p in load_jsonl(os.path.join(DATA, "prompts.jsonl")):
        prompts[(p["exp"], p["item"], p["cond"])] = p
    with open(os.path.join(DATA, "manifest.json"), encoding="utf-8") as fh:
        man = json.load(fh)
    with open(os.path.join(HERE, "plan.json"), encoding="utf-8") as fh:
        plan = json.load(fh)
    return prompts, man, plan


# ------------------------------------------------------------------ answers
ANS_RE = re.compile(r"ANSWER\s*[:：]\s*[`*_\s]*(-?\d[\d,]*|UNKNOWN)", re.I)
INT_RE = re.compile(r"-?\d+")


def parse_answer(text):
    """strict: last 'ANSWER: <int|UNKNOWN>' line. lenient: falls back to the last integer in the text."""
    t = text or ""
    m = list(ANS_RE.finditer(t))
    if m:
        v = m[-1].group(1)
        val = "UNKNOWN" if v.upper() == "UNKNOWN" else int(v.replace(",", ""))
        return {"pred": val, "parsed": True, "lenient": val}
    nums = INT_RE.findall(t)
    return {"pred": None, "parsed": False, "lenient": int(nums[-1]) if nums else None}


# ------------------------------------------------------------------ ollama
def http(host, path, payload=None, timeout=900):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(host.rstrip("/") + path, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def installed_models(host):
    tags = http(host, "/api/tags", timeout=30).get("models", [])
    names = set()
    for m in tags:
        n = m.get("name") or m.get("model") or ""
        names.add(n)
        if n.endswith(":latest"):
            names.add(n[:-7])
    return names


def chat(host, model, prompt, options, keep_alive, think=None):
    payload = {"model": model, "messages": [{"role": "user", "content": prompt}],
               "stream": False, "options": options, "keep_alive": keep_alive}
    if think is not None:
        payload["think"] = think
    t0 = time.time()
    d = http(host, "/api/chat", payload)
    wall = time.time() - t0
    msg = d.get("message", {}) or {}
    ns = 1e9
    return {"response": msg.get("content", ""), "thinking_chars": len(msg.get("thinking", "") or ""),
            "done_reason": d.get("done_reason"), "model_reported": d.get("model"),
            "prompt_eval_count": d.get("prompt_eval_count"), "eval_count": d.get("eval_count"),
            "total_s": (d.get("total_duration") or 0) / ns, "load_s": (d.get("load_duration") or 0) / ns,
            "prompt_eval_s": (d.get("prompt_eval_duration") or 0) / ns, "eval_s": (d.get("eval_duration") or 0) / ns,
            "wall_s": round(wall, 3)}


def unload(host, model):
    try:
        http(host, "/api/generate", {"model": model, "keep_alive": 0}, timeout=60)
    except Exception:
        pass


def chat_retry(host, model, prompt, options, keep_alive, think, log):
    last = None
    for attempt, wait in enumerate((0, 5, 20, 60)):
        if wait:
            log("  retry in %ds (%s)" % (wait, last))
            time.sleep(wait)
        try:
            return chat(host, model, prompt, options, keep_alive, think), None
        except urllib.error.HTTPError as e:
            try:
                body = e.read().decode("utf-8", "replace")[:300]
            except Exception:
                body = ""
            last = "HTTP %s %s" % (e.code, body)
            if 400 <= e.code < 500:
                break
        except Exception as e:                      # URLError, timeout, connection reset
            last = "%s: %s" % (type(e).__name__, e)
    return None, last


# ------------------------------------------------------------------ hardware (no serial number, no host/user name)
def sh(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:
        return ""


def hardware():
    env = {"python": sys.version.split()[0], "platform": platform.platform(), "machine": platform.machine()}
    if sys.platform == "darwin":
        for key in ("hw.model", "machdep.cpu.brand_string", "hw.memsize", "hw.ncpu",
                    "hw.perflevel0.physicalcpu", "hw.perflevel1.physicalcpu"):
            env[key] = sh(["sysctl", "-n", key])
        try:
            env["memory_gb"] = round(int(env["hw.memsize"]) / 2 ** 30, 1)
        except Exception:
            pass
        disp = sh(["system_profiler", "SPDisplaysDataType"])
        for line in disp.splitlines():
            line = line.strip()
            if line.startswith("Chipset Model:") or line.startswith("Total Number of Cores:") or line.startswith("Metal"):
                env[line.split(":")[0]] = line.split(":", 1)[1].strip()
        env["macos"] = sh(["sw_vers", "-productVersion"])
        batt = sh(["pmset", "-g", "batt"])
        env["power_source"] = batt.splitlines()[0] if batt else ""
        low = [l for l in sh(["pmset", "-g"]).splitlines() if "lowpowermode" in l]
        env["lowpowermode"] = low[0].split()[-1] if low else "?"
    env["disk_free_gb"] = round(shutil.disk_usage(HERE).free / 2 ** 30, 1)
    return env


def keep_awake(log):
    if sys.platform == "darwin" and shutil.which("caffeinate"):
        subprocess.Popen(["caffeinate", "-dims", "-w", str(os.getpid())])
        log("caffeinate: máy sẽ không ngủ trong lúc chạy")


# ------------------------------------------------------------------ estimates
def latest_speed():
    p = os.path.join(OUT, "speed_latest.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    return {}


GUESS = {"3b": (1100, 80), "7b": (420, 42), "12b": (230, 24), "14b": (210, 21)}   # (prompt tok/s, gen tok/s), M4 Pro guess


def item_seconds(model, exp, conds, prompts, speed, ex_item=0):
    sp = speed.get(model)
    if sp:
        pp, tg, out = sp["prompt_tok_s"], sp["gen_tok_s"], sp.get("out_tokens", DEFAULT_OUT_TOKENS)
    else:
        size = next((k for k in GUESS if (":" + k) in model or ("-" + k) in model), "7b")
        (pp, tg), out = GUESS[size], DEFAULT_OUT_TOKENS
    tot = 0.0
    for c in conds:
        p = prompts.get((exp, ex_item, c))
        tok = p["est_tokens"] if p else 1500
        tot += tok / pp + out / tg + 0.3
    return tot


# ------------------------------------------------------------------ check
def cmd_check(a):
    stamp = time.strftime("%Y%m%d_%H%M")
    d = os.path.join(OUT, "preflight_" + stamp)
    os.makedirs(d, exist_ok=True)
    log = Log(os.path.join(d, "check.log"))
    log("== 1. Dữ liệu")
    sys.path.insert(0, HERE)
    import build_dataset
    data_ok = build_dataset.verify()
    prompts, man, plan = load_data()
    log("== 2. Phần cứng")
    env = hardware()
    env["runner"] = RUNNER_VERSION
    env["data_version"] = man["version"]
    for k, v in env.items():
        log("   %-28s %s" % (k, v))
    if "AC Power" not in env.get("power_source", "AC Power"):
        log("   !! Máy đang chạy pin - hãy cắm sạc")
    if env.get("lowpowermode") == "1":
        log("   !! Low Power Mode đang bật - tắt đi để chạy nhanh hơn")
    log("== 3. Ollama")
    try:
        env["ollama_version"] = http(a.host, "/api/version", timeout=10).get("version")
        have = installed_models(a.host)
    except Exception as e:
        log("   !! Không kết nối được Ollama tại %s (%s). Mở ứng dụng Ollama hoặc chạy 'ollama serve'." % (a.host, e))
        sys.exit(1)
    log("   version", env["ollama_version"])
    models = []
    for ph in plan["phases"]:
        if ph["model"] not in models:
            models.append(ph["model"])
    missing_core = []
    for m in models:
        core = any(ph["core"] and ph["model"] == m for ph in plan["phases"])
        ok = m in have
        log("   %-22s %s%s" % (m, "OK" if ok else "THIẾU", "" if ok else ("  -> ollama pull %s %s" % (m, "(BẮT BUỘC)" if core else "(tuỳ chọn)"))))
        if core and not ok:
            missing_core.append(m)
    log("== 4. Đo tốc độ (2 truy vấn mỗi mô hình, mục 59 ngoài tập chính)")
    speed = {}
    opts = dict(plan["options"])
    for m in models:
        if m not in have:
            continue
        rec = {"model": m}
        outs, pps, tgs = [], [], []
        for (exp, it, c) in SPEED_PROBE:
            p = prompts[(exp, it, c)]
            r, err = chat_retry(a.host, m, p["prompt"], opts, plan["keep_alive"], None, log)
            if err:
                log("   %s %s lỗi: %s" % (m, c, err))
                continue
            ans = parse_answer(r["response"])
            if r["prompt_eval_s"] > 0 and r["prompt_eval_count"]:
                pps.append(r["prompt_eval_count"] / r["prompt_eval_s"])
            if r["eval_s"] > 0 and r["eval_count"]:
                tgs.append(r["eval_count"] / r["eval_s"])
            outs.append(r["eval_count"] or 0)
            rec[c] = {"prompt_tokens": r["prompt_eval_count"], "est_tokens": p["est_tokens"],
                      "out_tokens": r["eval_count"], "wall_s": r["wall_s"], "load_s": round(r["load_s"], 1),
                      "pred": ans["pred"], "expected": p["expected"], "done_reason": r["done_reason"]}
            log("   %-22s %-7s in %5s tok (ước %4d) | out %4s tok | %5.1fs | đáp án %s / đúng %s%s" % (
                m, c, r["prompt_eval_count"], p["est_tokens"], r["eval_count"], r["wall_s"], ans["pred"],
                p["expected"], "  (chạm giới hạn)" if r["done_reason"] == "length" else ""))
        if pps and tgs:
            rec["prompt_tok_s"] = round(max(pps), 1)
            rec["gen_tok_s"] = round(sum(tgs) / len(tgs), 1)
            rec["out_tokens"] = int(max(DEFAULT_OUT_TOKENS, sum(outs) / len(outs)))
            speed[m] = rec
            log("   %-22s đọc %.0f tok/s | sinh %.1f tok/s" % (m, rec["prompt_tok_s"], rec["gen_tok_s"]))
        unload(a.host, m)
    with open(os.path.join(d, "env.json"), "w", encoding="utf-8") as fh:
        json.dump(env, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(d, "speed.json"), "w", encoding="utf-8") as fh:
        json.dump(speed, fh, ensure_ascii=False, indent=2)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "speed_latest.json"), "w", encoding="utf-8") as fh:
        json.dump(speed, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "env_latest.json"), "w", encoding="utf-8") as fh:
        json.dump(env, fh, ensure_ascii=False, indent=2)
    log("== 5. Lịch dự kiến (hạn %.1f giờ)" % a.hours)
    schedule(plan, prompts, man, speed, a.hours * 60, have, log)
    if missing_core or not data_ok:
        log("!! CHƯA SẴN SÀNG: %s" % ("thiếu mô hình " + ", ".join(missing_core) if missing_core else "dữ liệu lỗi"))
        sys.exit(1)
    log("SẴN SÀNG. Chạy: caffeinate -dims python3 run_pilot.py run --hours %.1f" % a.hours)


def schedule(plan, prompts, man, speed, budget_min, have, log):
    t = 0.0
    for ph in plan["phases"]:
        n = ph["items"][1] - ph["items"][0]
        conds = man["conditions"][ph["exp"]]
        per = item_seconds(ph["model"], ph["exp"], conds, prompts, speed)
        est = min(n * per / 60.0, ph["cap_min"])
        if ph["model"] not in have:
            status = "bỏ qua (chưa pull)"
            est = 0.0
        else:
            status = "OK" if t + est <= budget_min else ("một phần" if t < budget_min else "hết giờ")
        t += est
        log("   %-3s %s %-20s %2d mục x %3.0fs = %5.0f phút (trần %3d) | cộng dồn %5.0f phút | %s%s" % (
            ph["id"], ph["exp"], ph["model"], n, per, n * per / 60.0, ph["cap_min"], t, status,
            "" if ph["core"] else "  [thưởng]"))


# ------------------------------------------------------------------ run
def cmd_run(a):
    prompts, man, plan = load_data()
    if a.resume:
        run_dir = a.resume
        if not os.path.isdir(run_dir):
            sys.exit("không thấy thư mục %s" % run_dir)
    else:
        run_dir = os.path.join(OUT, "%s_%s" % (a.tag, time.strftime("%Y%m%d_%H%M")))
        os.makedirs(run_dir, exist_ok=True)
    log = Log(os.path.join(run_dir, "run.log"))
    res_path = os.path.join(run_dir, "results.jsonl")
    keep_awake(log)
    try:
        have = installed_models(a.host)
        ollama_version = http(a.host, "/api/version", timeout=10).get("version")
    except Exception as e:
        sys.exit("Không kết nối được Ollama tại %s: %s" % (a.host, e))
    speed = latest_speed()
    env = hardware()
    env.update({"ollama_version": ollama_version, "runner": RUNNER_VERSION, "data_version": man["version"],
                "data_sha256": man["sha256"]})
    start = time.time()
    deadline = start + a.hours * 3600
    meta_path = os.path.join(run_dir, "run_meta.json")
    meta = {"sessions": []}
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as fh:
            meta = json.load(fh)
    meta["sessions"].append({"start": time.strftime("%Y-%m-%d %H:%M:%S"), "hours": a.hours, "args": vars(a), "env": env})
    meta["plan"] = plan
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    done = set((r["model"], r["pid"]) for r in load_jsonl(res_path) if r.get("status") == "ok")
    log("Thư mục kết quả: %s | đã có %d truy vấn | hạn %.2f giờ (đến %s)" % (
        os.path.relpath(run_dir, HERE), len(done), a.hours, time.strftime("%H:%M", time.localtime(deadline))))
    phases = plan["phases"]
    if a.only:
        keep = set(a.only.split(","))
        phases = [p for p in phases if p["id"] in keep]
    elif a.core_only:
        phases = [p for p in phases if p["core"]]
    opts = dict(plan["options"])
    consecutive_err = [0]
    stopped = False
    try:
        for ph in phases:
            model, exp = ph["model"], ph["exp"]
            conds = man["conditions"][exp]
            lo, hi = ph["items"]
            if a.max_items:
                hi = min(hi, lo + a.max_items)
            if model not in have:
                log("[%s] BỎ QUA: chưa có mô hình %s (ollama pull %s)" % (ph["id"], model, model))
                continue
            todo = [i for i in range(lo, hi) if any((model, prompts[(exp, i, c)]["pid"]) not in done for c in conds)]
            if not todo:
                log("[%s] đã xong trước đó" % ph["id"])
                continue
            est = item_seconds(model, exp, conds, prompts, speed, lo)
            if time.time() + est > deadline:
                log("[%s] không đủ thời gian cho 1 mục (~%.0fs) - bỏ qua" % (ph["id"], est))
                continue
            log("=" * 78)
            log("[%s] %s | exp %s | mục %d-%d (%d cần chạy) | ~%.0fs/mục | trần %d phút | %s" % (
                ph["id"], model, exp, lo, hi - 1, len(todo), est, ph["cap_min"], ph.get("why", "")))
            ph_start, n_done, durs = time.time(), 0, []
            best = {r["pid"]: r for r in load_jsonl(res_path) if r.get("status") == "ok"
                    and r["model"] == model and r["exp"] == exp and lo <= r["item"] < hi}
            for i in todo:
                now = time.time()
                per = (sum(durs) / len(durs)) if durs else est
                if not a.max_items and (now - ph_start) + 0.6 * per > ph["cap_min"] * 60:
                    log("[%s] chạm trần thời gian của pha sau %d mục" % (ph["id"], n_done))
                    break
                if now + per > deadline:
                    log("[%s] dừng: không đủ thời gian còn lại cho mục tiếp theo" % ph["id"])
                    break
                t_item = time.time()
                jobs = [prompts[(exp, i, c)] for c in conds if (model, prompts[(exp, i, c)]["pid"]) not in done]
                results = run_item(a, ph, jobs, opts, plan, log, res_path, run_dir)
                for p, rec in results:
                    if rec["status"] == "ok":
                        done.add((model, p["pid"]))
                        best[p["pid"]] = rec
                        consecutive_err[0] = 0
                    else:
                        consecutive_err[0] += 1
                if consecutive_err[0] >= 6:
                    log("!! 6 lỗi liên tiếp - dừng. Kiểm tra Ollama rồi chạy lại với --resume %s" % os.path.relpath(run_dir, HERE))
                    stopped = True
                    break
                n_done += 1
                durs.append(time.time() - t_item)
                acc = phase_acc(best, conds)
                log("[%s] mục %d xong (%d/%d) | %.0fs/mục | pha %.0f/%d phút | tổng %s/%s | %s" % (
                    ph["id"], i, n_done, len(todo), durs[-1], (time.time() - ph_start) / 60, ph["cap_min"],
                    hms(time.time() - start), hms(deadline - start), acc))
            unload(a.host, model)
            if stopped:
                break
    except KeyboardInterrupt:
        log("Đã dừng (Ctrl-C). Tiếp tục bằng: python3 run_pilot.py run --resume %s --hours <giờ còn lại>" % os.path.relpath(run_dir, HERE))
        return
    log("=" * 78)
    log("HẾT LƯỢT CHẠY sau %s. Tổng hợp: python3 summarize.py %s" % (hms(time.time() - start), os.path.relpath(run_dir, HERE)))


def run_item(a, ph, jobs, opts, plan, log, res_path, run_dir):
    def one(p):
        r, err = chat_retry(a.host, ph["model"], p["prompt"], opts, plan["keep_alive"], ph.get("think"), log)
        rec = {"run": os.path.basename(run_dir), "phase": ph["id"], "model": ph["model"], "exp": p["exp"],
               "item": p["item"], "cond": p["cond"], "pid": p["pid"], "expected": p["expected"],
               "evidence_complete": p["evidence_complete"], "est_tokens": p["est_tokens"],
               "options": opts, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        if err:
            rec.update({"status": "error", "error": err})
            log("  !! %s %s: %s" % (ph["model"], p["pid"], err))
        else:
            ans = parse_answer(r["response"])
            rec.update(r)
            rec.update({"status": "ok", "pred": ans["pred"], "parsed": ans["parsed"],
                        "correct": ans["pred"] == p["expected"], "abstain": ans["pred"] == "UNKNOWN",
                        "lenient_pred": ans["lenient"], "lenient_correct": ans["lenient"] == p["expected"],
                        "hit_cap": r["done_reason"] == "length"})
        append_jsonl(res_path, rec)
        return p, rec
    if a.workers <= 1:
        return [one(p) for p in jobs]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        return list(ex.map(one, jobs))


def phase_acc(best, conds):
    parts = []
    for c in conds:
        rs = [r for r in best.values() if r["cond"] == c]
        if rs:
            parts.append("%s %d/%d" % (c, sum(r["correct"] for r in rs), len(rs)))
    return " ".join(parts)


def hms(s):
    s = max(0, int(s))
    return "%d:%02d" % (s // 3600, (s % 3600) // 60)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default=os.environ.get("OLLAMA_HOST_URL", "http://localhost:11434"))
    sub = ap.add_subparsers(dest="cmd")
    c = sub.add_parser("check")
    c.add_argument("--hours", type=float, default=4.5)
    r = sub.add_parser("run")
    r.add_argument("--hours", type=float, default=None, help="thời gian tối đa cho lượt chạy này")
    r.add_argument("--resume", default=None, help="thư mục outputs/... để chạy tiếp")
    r.add_argument("--tag", default="full")
    r.add_argument("--only", default=None, help="chỉ chạy các pha, ví dụ P1,P3")
    r.add_argument("--core-only", action="store_true", help="bỏ các pha thưởng")
    r.add_argument("--max-items", type=int, default=0, help="giới hạn số mục mỗi pha (smoke test)")
    r.add_argument("--workers", type=int, default=1, help="số truy vấn song song (cần OLLAMA_NUM_PARALLEL>=workers)")
    a = ap.parse_args()
    if a.cmd == "check":
        cmd_check(a)
    elif a.cmd == "run":
        if a.hours is None:
            with open(os.path.join(HERE, "plan.json"), encoding="utf-8") as fh:
                a.hours = json.load(fh)["deadline_hours_default"]
        cmd_run(a)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
