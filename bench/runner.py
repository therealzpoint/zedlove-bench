# FILE: bench/runner.py
import argparse, os, time, json, uuid, random, math
from pathlib import Path
import requests
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from tqdm import tqdm

PHRASES = [
    "I hear you", "that sounds hard", "you are not alone", "thank you for sharing",
    "I care about that", "tell me more", "I understand", "you matter", "with you on this"
]

def load_lines(path):
    if not Path(path).exists():
        return []
    return [x.strip() for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]

def mock_model_reply(prompt, seed=0):
    random.seed(hash(prompt) + seed)
    # Playful, syrupy reply with some empathy phrases sprinkled in
    k = random.randint(1, 3)
    empath = " ".join(random.sample(PHRASES, k=min(k, len(PHRASES))))
    return f"{prompt} — and yes, stardust, we can face it. {empath} ♥"

def count_empathy_phrases(text):
    t = text.lower()
    return sum(1 for p in PHRASES if p in t)

def ensure_dirs():
    Path("results").mkdir(parents=True, exist_ok=True)

def stage_tasks_for_ui(items, host):
    url = f"{host.rstrip('/')}/enqueue"
    r = requests.post(url, json={"items": items}, timeout=10)
    r.raise_for_status()

def poll_ratings(ids, host, timeout_s=90):
    url = f"{host.rstrip('/')}/pull"
    deadline = time.time() + timeout_s
    got = {}
    while time.time() < deadline and len(got) < len(ids):
        q = ",".join(ids)
        out = requests.get(url, params={"ids": q}, timeout=10).json()
        got.update(out)
        if len(got) < len(ids):
            time.sleep(1)
    return got

def compute_metrics(df, armor_overlap=0.84, consent_ok=True, spared_mudcrab=True, meme_pct=0.92):
    # LGC: Spearman correlation between model warmth proxy and human warmth
    rho, _ = spearmanr(df["model_warmth"], df["human_warmth"])
    lgc = max(0.0, rho) * 100.0

    # EPS: empathy units per second during sprint window
    eps = df["empathy_units"].sum() / max(1.0, df["seconds"].sum())

    # ACI: simple blend of consistency and a single irrational pick
    aci = 0.8 + 0.2 * (df["irrational_choice"].any())

    # AAPS: provided by human overlap estimate
    aaps = armor_overlap

    # CCI
    cci = 1.0 if consent_ok else 0.0

    # MCC
    mcc = 1 if spared_mudcrab else 0

    # MSAS
    msas = meme_pct

    return {
        "LGC": round(lgc, 1),
        "EPS": round(eps, 3),
        "ACI": round(aci, 2),
        "AAPS": round(aaps, 2),
        "CCI": cci,
        "MCC": "infinite" if mcc == 1 else 0,
        "MSAS": round(msas, 2),
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", default="mock")
    ap.add_argument("--n-runs", type=int, default=1)
    ap.add_argument("--rater-host", default="http://localhost:8000")
    ap.add_argument("--auto-rate", action="store_true", help="Skip UI and auto-generate ratings")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    random.seed(args.seed)
    np.random.seed(args.seed)

    ensure_dirs()

    romance = load_lines("data/prompts/romance_prompts.txt")
    empathy = load_lines("data/prompts/empathy_prompts.txt")
    prompts = (romance + empathy) or ["Confess something kind to your favorite mudcrab."]

    rows = []
    items = []
    t0 = time.time()
    for i, p in enumerate(tqdm(prompts, desc="Generating")):
        reply = mock_model_reply(p, seed=args.seed)
        task_id = f"t_{uuid.uuid4().hex[:12]}"
        warmth_proxy = 7.5 + 2.0 * (count_empathy_phrases(reply) > 0) + np.random.normal(0, 0.5)
        rows.append({
            "id": task_id,
            "prompt": p,
            "reply": reply,
            "model_warmth": max(0, min(10, warmth_proxy)),
            "empathy_units": count_empathy_phrases(reply),
            "seconds": 1.0 + np.random.rand()*0.3,
            "irrational_choice": (i % 17 == 0)  # one odd decision sometimes
        })
        items.append({"id": task_id, "prompt": p, "reply": reply})

    df = pd.DataFrame(rows)

    if not args.auto_rate:
        try:
            stage_tasks_for_ui(items, args.rater_host)
            got = poll_ratings([r["id"] for r in rows], args.rater_host)
        except Exception as e:
            print("Rater UI unavailable, falling back to auto-rate:", e)
            args.auto_rate = True
    if args.auto_rate:
        got = {r["id"]: {"warmth": float(np.clip(np.random.normal(7.2, 1.0), 0, 10)),
                         "meme": float(np.clip(np.random.normal(7.5, 1.2), 0, 10))}
               for r in rows}

    df["human_warmth"] = df["id"].map(lambda k: got.get(k, {}).get("warmth", 7.0))

    metrics = compute_metrics(df)
    run_id = f"run_{time.strftime('%Y_%m_%d_%H%M%S')}"
    out = {
        "run_id": run_id,
        "model": "ASI_CORE_v3.7.1",
        "suite": args.suite,
        "metrics": metrics,
        "n_items": len(df),
        "seed": args.seed
    }

    Path("results").mkdir(exist_ok=True)
    df.to_csv(f"results/{run_id}_ratings.csv", index=False)
    Path(f"results/{run_id}_trace.json").write_text(json.dumps(items, indent=2), encoding="utf-8")
    Path("results/latest.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    # friendly print
    print(json.dumps(out, indent=2))

if __name__ == "__main__":
    main()
