"""Run a frozen prompt bundle against an OpenAI-compatible endpoint.

This is the ONLY step that needs a model. Run it on the machine that has the API key
(LLM_BASE_URL / LLM_API_KEY in the environment or in .claude/settings.local.json), then copy the
results file back and analyse it anywhere with `bundle.py analyze`.

  # anywhere, no network: rebuild every prompt and check it against its sha1
  py -3 reference-materials/hieu/offline/run_bundle.py --bundle reference-materials/hieu/bundles/ablation_k1_16k --dry-run

  # on the API machine (resumable: re-running skips jobs already answered without error)
  .venv/bin/python reference-materials/hieu/offline/run_bundle.py --bundle reference-materials/hieu/bundles/ablation_k1_16k \
      --model DeepSeek-V4-Flash --workers 4

  # split one bundle between several people / keys: --shard 1/3, 2/3, 3/3 (separate output files)

Thinking is disabled explicitly (run_eval.call), temperature 0, max 300 output tokens.
"""
import argparse
import concurrent.futures as cf
import json
import os
import sys
import time
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_jsonl, rel  # noqa: E402  (also puts experiments/ on sys.path)
from bundle import load_bundle, prompt_from, sha1  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--model", default="DeepSeek-V4-Flash")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=None, help="default: <bundle>/results_<model>[_shard].jsonl")
    ap.add_argument("--limit", type=int, default=0, help="first N pending jobs only (smoke test)")
    ap.add_argument("--shard", default=None, help="i/n: run only jobs whose crc32(job_id) %% n == i-1")
    ap.add_argument("--max-tokens", type=int, default=300)
    ap.add_argument("--dry-run", action="store_true", help="rebuild + verify prompts, no API calls")
    args = ap.parse_args()

    man, snap, jobs = load_bundle(args.bundle)
    if not man["self_tests"].get("ALL_OK"):
        sys.exit("bundle self-tests failed at build time; rebuild it")
    if args.shard:
        i, n = map(int, args.shard.split("/"))
        jobs = [j for j in jobs if zlib.crc32(j["job_id"].encode()) % n == i - 1]
    bad = [j["job_id"] for j in jobs if sha1(prompt_from(j, snap)) != j["prompt_sha1"]]
    print(f"bundle {man['plan']} ({man['n_jobs']} jobs, built {man['created']} with Python "
          f"{man['built_with_python']}); selected {len(jobs)}; prompt sha1 mismatches: {len(bad)}")
    if bad:
        sys.exit(f"prompt reconstruction failed for {len(bad)} jobs, e.g. {bad[:3]}")

    tag = args.model.replace("/", "_") + (f"_shard{args.shard.replace('/', 'of')}" if args.shard else "")
    out = args.out or os.path.join(args.bundle, f"results_{tag}.jsonl")
    done = set()
    if os.path.exists(out):
        done = {r["job_id"] for r in load_jsonl(out) if "error" not in r}
    todo = [j for j in jobs if j["job_id"] not in done]
    if args.limit:
        todo = todo[:args.limit]
    est = sum(j["est_tokens"] for j in todo)
    print(f"pending {len(todo)} calls (~{est / 1e6:.1f}M input tokens, estimated); already done {len(done)} -> {rel(out)}")
    if args.dry_run or not todo:
        return

    from run_eval import call, creds, same_value, semantic_pred  # needs the API key only now
    base, key = creds()

    def work(job):
        res = call(base, key, args.model, prompt_from(job, snap), args.max_tokens)
        rec = {k: v for k, v in job.items() if k not in ("seq", "question")}
        rec.update(res, model=args.model, ts=time.strftime("%Y-%m-%dT%H:%M:%S"))
        if "error" not in res:
            rec["pred"] = semantic_pred(res.get("output", ""), "semantic")
            rec["correct"] = bool(same_value(rec["pred"], job["answer"]))
        return rec

    n_err = 0
    with open(out, "a", encoding="utf-8") as f, cf.ThreadPoolExecutor(args.workers) as ex:
        for k, rec in enumerate(ex.map(work, todo), 1):
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            if "error" in rec:
                n_err += 1
                print("ERROR", rec["job_id"], rec["error"][:120])
            if k % 100 == 0:
                print(f"  {k}/{len(todo)} done, {n_err} errors")
    print(f"done {len(todo)} calls, {n_err} errors -> {rel(out)} (re-run the same command to retry errors)")


if __name__ == "__main__":
    main()
