"""
qc_eval.py - how far can we trust the automatic vision QC? And what do the pilot numbers look like?

Step 1  python src/qc_eval.py
        Collects every generated crossing video (Topazette and Love Bonito logs) into
        outputs/human_review.csv (keeps verdicts already filled in).
        Open it in Excel/Numbers and fill two columns per video after watching it:
          human_verdict : approved / rejected
          human_issue   : short reason if rejected (e.g. "half-and-half outfit at 8s", "white sneakers")
Step 2  python src/qc_eval.py   (again, after filling)
        Prints and saves outputs/sg_crossing/qc_eval_report.md:
          - QC vs human agreement, false approvals (QC said OK, human said no = risky), false rejections
          - pass rate by resolution/model, by auto-repair round
          - tokens, render time and estimated cost per video and per APPROVED video
Prices: set USD per million tokens below (check the ModelArk console / bill; Pro price not confirmed yet).
"""
import os

import pandas as pd

LOGS = {"topazette": "outputs/crossing_topazette/generation_log.csv",
        "lovebonito": "outputs/crossing_lovebonito/generation_log.csv"}
REVIEW = "outputs/human_review.csv"
REPORT = "outputs/qc_eval_report.md"
PRICE_PER_M = {"dreamina-seedance-2-5-flash-261115": 7.0,    # USD per 1M tokens (used in earlier runs)
               "dreamina-seedance-2-5-260628": 10.70}        # Pro: BytePlus list price (480p/720p; 1080p rate not published)


def collect():
    parts = []
    for brand, path in LOGS.items():
        if os.path.exists(path):
            d = pd.read_csv(path)
            d["brand"] = brand
            parts.append(d[d["video_path"].notna()] if "video_path" in d else d.iloc[0:0])
    vids = pd.concat(parts, ignore_index=True)
    cols = ["variant", "brand", "run_id", "round", "model", "resolution", "video_tokens", "render_s", "qc_verdict",
            "qc_failed", "qc_main_issue", "video_path"]
    vids = vids[[c for c in cols if c in vids]].drop_duplicates("variant", keep="last")
    if os.path.exists(REVIEW):
        old = pd.read_csv(REVIEW)[["variant", "human_verdict", "human_issue", "verdict_source"]]
        vids = vids.merge(old, on="variant", how="left")
    else:
        vids["human_verdict"], vids["human_issue"], vids["verdict_source"] = "", "", ""
    vids.to_csv(REVIEW, index=False)
    return vids


def cost(row):
    p = PRICE_PER_M.get(row.get("model"))
    return None if p is None or pd.isna(row.get("video_tokens")) else row["video_tokens"] / 1e6 * p


def report(df):
    lines = ["# QC evaluation and pilot metrics", ""]
    df["cost_usd"] = df.apply(cost, axis=1)
    lines.append(f"Videos generated: {len(df)}")
    lab = df[df["human_verdict"].isin(["approved", "rejected"])].copy()
    lines.append(f"Videos with a human verdict: {len(lab)}")
    if len(lab):
        both = lab[lab["qc_verdict"].isin(["approved", "rejected"])]
        agree = (both["qc_verdict"] == both["human_verdict"]).mean() if len(both) else float("nan")
        fa = both[(both["qc_verdict"] == "approved") & (both["human_verdict"] == "rejected")]
        fr = both[(both["qc_verdict"] == "rejected") & (both["human_verdict"] == "approved")]
        lines += ["", "## Can we trust the automatic QC?",
                  f"- Agreement with the human reviewer: {agree:.0%} ({len(both)} videos)",
                  f"- False approvals (QC passed a video the human rejected - the risky case): {len(fa)}"]
        lines += [f"  - {r.variant}: human says '{r.human_issue}'" for r in fa.itertuples()]
        lines += [f"- False rejections (QC rejected a video the human accepted - wasted reruns): {len(fr)}"]
        lines += [f"  - {r.variant}: QC said '{r.qc_main_issue}'" for r in fr.itertuples()]
        lines += ["", "## Human pass rate by setting"]
        g = lab.groupby(["model", "resolution"])["human_verdict"].apply(lambda s: f"{(s == 'approved').mean():.0%} of {len(s)}")
        lines += [f"- {m} {r}: {v}" for (m, r), v in g.items()]
        if "round" in lab and lab["round"].notna().any():
            lines += ["", "## Auto-repair loop: pass rate by round"]
            g = lab[lab["round"].notna()].groupby("round")["human_verdict"].apply(lambda s: f"{(s == 'approved').mean():.0%} of {len(s)}")
            lines += [f"- round {int(k)}: {v}" for k, v in g.items()]
        n_ok = (lab["human_verdict"] == "approved").sum()
        spent = lab["cost_usd"].sum(skipna=True)
        lines += ["", "## Cost",
                  f"- Known cost of reviewed videos: USD {spent:.2f} (list prices: Flash 7.00, Pro 10.70 USD per 1M tokens, before tax)",
                  f"- Approved videos: {n_ok}" + (f" -> USD {spent / n_ok:.2f} per approved video" if n_ok else "")]
    lines += ["", "## Tokens and render time by setting"]
    g = df.groupby(["model", "resolution"]).agg(videos=("variant", "count"), tokens=("video_tokens", "mean"),
                                                 render_s=("render_s", "mean"))
    lines += [f"- {m} {r}: {int(v.videos)} videos, {v.tokens:,.0f} tokens, {v.render_s:.0f}s render on average"
              for (m, r), v in g.iterrows()]
    text = "\n".join(lines)
    with open(REPORT, "w") as fh:
        fh.write(text + "\n")
    print(text)


if __name__ == "__main__":
    df = collect()
    print(f"Review sheet: {REVIEW}")
    report(df)
