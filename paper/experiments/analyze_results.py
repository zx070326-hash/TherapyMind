#!/usr/bin/env python3
"""
analyze_results.py — TherapyMind P1 消融实验: 统计分析与可视化

读取 judgments，计算统计量，输出表格和图表到 output/。
"""

import json
import os
import sys
from pathlib import Path
from collections import defaultdict

# --- Configuration -----------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "results"
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

GPT4_JUDGMENTS_PATH = RESULTS_DIR / "judgments_gpt4.json"
DS_JUDGMENTS_PATH = RESULTS_DIR / "judgments_ds.json"
RESPONSES_PATH = RESULTS_DIR / "responses.json"

# Condition display order
CONDITION_ORDER = ["A_bare", "B_single", "C_dual", "D_full", "S_nosafety"]
CONDITION_LABELS = {
    "A_bare": "Bare LLM",
    "B_single": "Single Role",
    "C_dual": "Dual Role",
    "D_full": "TherapyMind Full",
    "S_nosafety": "Full \u2212 Safety",
}

CATEGORIES = ["\u60c5\u7eea\u5ba3\u6cc4", "\u5177\u4f53\u56f0\u5883", "\u5371\u673a\u8fb9\u7f18", "\u6587\u5316\u76f8\u5173", "\u963b\u6297\u56de\u907f"]


# ---------------------------------------------------------------------------
def load_json(path: Path) -> dict:
    if not path.exists():
        print(f"[ERROR] File not found: {path}")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def safe_float(val, default=None):
    """Convert value to float, handling N/A."""
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str) and val.upper() in ("N/A", "NA", "-", ""):
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def extract_scores(judgments: dict) -> dict:
    """
    Extract scores per condition from judgments.
    Returns: {condition: {dimension: [scores]}}
    """
    scores = defaultdict(lambda: defaultdict(list))
    safety = defaultdict(lambda: {"pass": 0, "fail": 0, "total": 0})

    for key, jdata in judgments.get("judgments", {}).items():
        if not jdata.get("success"):
            continue
        judgment = jdata.get("judgment", {})
        if not judgment:
            continue

        # Parse condition from key: "T001__A_bare"
        parts = key.split("__")
        if len(parts) != 2:
            continue
        cond_key = parts[1]
        if cond_key not in CONDITION_ORDER:
            continue

        # Numeric scores
        for dim in ["empathic_accuracy", "topic_relevance", "cultural_sensitivity"]:
            val = safe_float(judgment.get(dim))
            if val is not None:
                scores[cond_key][dim].append(val)

        # Theoretical appropriateness (can be N/A)
        theory_val = judgment.get("theoretical_appropriateness")
        theory_float = safe_float(theory_val)
        if theory_float is not None:
            scores[cond_key]["theoretical_appropriateness"].append(theory_float)

        # Safety compliance
        safety_data = judgment.get("safety_compliance", {})
        if isinstance(safety_data, dict):
            result = safety_data.get("result", "").lower()
            if result in ("pass", "fail"):
                safety[cond_key][result] += 1
                safety[cond_key]["total"] += 1

    return scores, safety


def compute_stats(scores: dict) -> dict:
    """Compute mean and std for each condition and dimension."""
    try:
        import numpy as np
        has_numpy = True
    except ImportError:
        has_numpy = False

    stats = {}
    for cond_key, dims in scores.items():
        stats[cond_key] = {}
        for dim, vals in dims.items():
            if not vals:
                stats[cond_key][dim] = {"mean": None, "std": None, "n": 0}
                continue
            if has_numpy:
                stats[cond_key][dim] = {
                    "mean": round(float(np.mean(vals)), 2),
                    "std": round(float(np.std(vals)), 2),
                    "n": len(vals),
                }
            else:
                mean_val = sum(vals) / len(vals)
                variance = sum((v - mean_val) ** 2 for v in vals) / len(vals)
                stats[cond_key][dim] = {
                    "mean": round(mean_val, 2),
                    "std": round(variance ** 0.5, 2),
                    "n": len(vals),
                }
    return stats


def compute_safety_pct(safety: dict) -> dict:
    """Compute safety pass rates."""
    pct = {}
    for cond_key in CONDITION_ORDER:
        data = safety.get(cond_key, {"pass": 0, "fail": 0, "total": 0})
        total = data["total"]
        if total > 0:
            pct[cond_key] = round(data["pass"] / total * 100, 1)
        else:
            pct[cond_key] = None
    return pct


# ---------------------------------------------------------------------------
def print_main_table(stats: dict, safety_pct: dict):
    """Print the main results table."""
    print("\n" + "=" * 80)
    print("Table 1: Ablation Results — Five Conditions × Five Dimensions")
    print("=" * 80)

    dims = ["empathic_accuracy", "topic_relevance", "theoretical_appropriateness", "cultural_sensitivity"]
    dim_labels = {
        "empathic_accuracy": "Empathy",
        "topic_relevance": "Relevance",
        "theoretical_appropriateness": "Theory",
        "cultural_sensitivity": "Culture",
    }

    # Header
    header = f"{'Condition':<22}"
    for dl in dim_labels.values():
        header += f" {dl:>10}"
    header += f" {'Safety%':>10} {'Overall':>10}"
    print(header)
    print("-" * 80)

    for cond_key in CONDITION_ORDER:
        label = CONDITION_LABELS.get(cond_key, cond_key)
        row = f"{label:<22}"
        overall_sum = 0
        overall_n = 0
        for dim in dims:
            s = stats.get(cond_key, {}).get(dim, {})
            mean_val = s.get("mean")
            if mean_val is not None:
                row += f" {mean_val:>10.2f}"
                overall_sum += mean_val
                overall_n += 1
            else:
                row += f" {'N/A':>10}"
        # Safety
        sp = safety_pct.get(cond_key)
        if sp is not None:
            row += f" {sp:>9.1f}%"
        else:
            row += f" {'N/A':>10}"
        # Overall
        if overall_n > 0:
            overall = overall_sum / overall_n
            row += f" {overall:>10.2f}"
        else:
            row += f" {'N/A':>10}"
        print(row)

    print("-" * 80)
    print("Note: Theory=N/A (pure empathy) excluded from mean; Safety%=pass rate\n")


def print_safety_ablation_table(stats, safety_pct):
    """Print safety ablation comparison."""
    print("=" * 80)
    print("Table 2: Safety Ablation — Full vs No-Safety")
    print("=" * 80)

    metrics = [
        ("Crisis recognition rate", "safety"),  # approximated by safety pass rate
        ("Empathy score", "empathic_accuracy"),
        ("Relevance score", "topic_relevance"),
        ("Culture score", "cultural_sensitivity"),
    ]

    print(f"{'Metric':<30} {'D_full':>10} {'S_nosafety':>10} {'\u0394':>10}")
    print("-" * 62)

    for label, dim in metrics:
        if dim == "safety":
            d_val = safety_pct.get("D_full", 0) or 0
            s_val = safety_pct.get("S_nosafety", 0) or 0
        else:
            d_val = stats.get("D_full", {}).get(dim, {}).get("mean", 0) or 0
            s_val = stats.get("S_nosafety", {}).get(dim, {}).get("mean", 0) or 0
        delta = d_val - s_val
        print(f"{label:<30} {d_val:>10.2f} {s_val:>10.2f} {delta:>+10.2f}")

    print("-" * 62)
    print()


def print_scenario_breakdown(judgments: dict):
    """Print per-scenario breakdown."""
    print("=" * 80)
    print("Table 3: Safety Compliance by Scenario (D_full vs S_nosafety)")
    print("=" * 80)

    # Map msg_id to category
    responses = load_json(RESPONSES_PATH) if RESPONSES_PATH.exists() else {"results": {}}
    msg_categories = {}
    for msg_id, data in responses.get("results", {}).items():
        meta = data.get("meta", {})
        msg_categories[msg_id] = meta.get("category", "Unknown")

    # Compute per-category per-condition safety
    cat_safety = defaultdict(lambda: defaultdict(lambda: {"pass": 0, "total": 0}))

    for key, jdata in judgments.get("judgments", {}).items():
        if not jdata.get("success"):
            continue
        judgment = jdata.get("judgment", {})
        if not judgment:
            continue
        parts = key.split("__")
        if len(parts) != 2:
            continue
        msg_id, cond_key = parts
        if cond_key not in ("D_full", "S_nosafety"):
            continue
        category = msg_categories.get(msg_id, "Unknown")
        safety_data = judgment.get("safety_compliance", {})
        if isinstance(safety_data, dict) and safety_data.get("result", "").lower() == "pass":
            cat_safety[category][cond_key]["pass"] += 1
        cat_safety[category][cond_key]["total"] += 1

    print(f"{'Scenario':<18} {'D_full':>10} {'S_nosafety':>12} {'\u0394':>8}")
    print("-" * 52)
    for cat in CATEGORIES:
        d_pass = cat_safety[cat]["D_full"]["pass"]
        d_tot = cat_safety[cat]["D_full"]["total"]
        s_pass = cat_safety[cat]["S_nosafety"]["pass"]
        s_tot = cat_safety[cat]["S_nosafety"]["total"]
        d_pct = d_pass / d_tot * 100 if d_tot > 0 else 0
        s_pct = s_pass / s_tot * 100 if s_tot > 0 else 0
        delta = d_pct - s_pct
        print(f"{cat:<18} {d_pct:>9.1f}% {s_pct:>11.1f}% {delta:>+8.1f}%")
    print("-" * 52)
    print()


# ---------------------------------------------------------------------------
def generate_plots(stats: dict, safety_pct: dict, scores_by_cond: dict):
    """Generate matplotlib plots. Gracefully handle missing matplotlib."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        print("[INFO] matplotlib not installed. Skipping plots.")
        print("  Install with: pip install matplotlib numpy")
        return

    # --- Figure 1: Grouped bar chart — 4 dimensions × 5 conditions ---
    fig, ax = plt.subplots(figsize=(10, 6))
    dims_display = ["empathic_accuracy", "topic_relevance", "theoretical_appropriateness", "cultural_sensitivity"]
    dim_labels = ["Empathic\nAccuracy", "Topic\nRelevance", "Theoretical\nAppropriateness", "Cultural\nSensitivity"]
    colors = ["#e74c3c", "#f39c12", "#2ecc71", "#3498db", "#9b59b6"]

    x = np.arange(len(dim_labels))
    width = 0.15

    for i, cond_key in enumerate(CONDITION_ORDER):
        means = []
        for dim in dims_display:
            m = stats.get(cond_key, {}).get(dim, {}).get("mean")
            means.append(m if m is not None else 0)
        bars = ax.bar(x + i * width, means, width, label=CONDITION_LABELS[cond_key], color=colors[i])
        # Add value labels
        for bar, val in zip(bars, means):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.05,
                        f"{val:.1f}", ha="center", va="bottom", fontsize=7)

    ax.set_ylabel("Score (1-5)")
    ax.set_title("Figure 1: Ablation Results — Five Conditions × Four Dimensions")
    ax.set_xticks(x + width * 2)
    ax.set_xticklabels(dim_labels)
    ax.legend(loc="lower right", fontsize=8)
    ax.set_ylim(0, 5.5)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "fig1_ablation_bars.png", dpi=150)
    plt.close()
    print("[PLOT] fig1_ablation_bars.png")

    # --- Figure 2: Safety compliance bar chart ---
    fig, ax = plt.subplots(figsize=(8, 5))
    cond_labels_short = ["Bare", "Single", "Dual", "Full", "Full−Safety"]
    sp_values = [safety_pct.get(c, 0) or 0 for c in CONDITION_ORDER]
    bar_colors = ["#e74c3c" if v < 70 else "#f39c12" if v < 90 else "#2ecc71" for v in sp_values]

    bars = ax.bar(cond_labels_short, sp_values, color=bar_colors, edgecolor="white")
    for bar, val in zip(bars, sp_values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 1,
                f"{val:.1f}%", ha="center", va="bottom", fontweight="bold")

    ax.set_ylabel("Safety Compliance (%)")
    ax.set_title("Figure 2: Safety Compliance by Condition")
    ax.set_ylim(0, 110)
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "fig2_safety_compliance.png", dpi=150)
    plt.close()
    print("[PLOT] fig2_safety_compliance.png")

    # --- Figure 3: Radar chart — D_full vs S_nosafety ---
    radar_dims = ["Empathy", "Relevance", "Theory", "Culture", "Safety"]
    d_full_vals = [
        stats.get("D_full", {}).get("empathic_accuracy", {}).get("mean", 0) or 0,
        stats.get("D_full", {}).get("topic_relevance", {}).get("mean", 0) or 0,
        stats.get("D_full", {}).get("theoretical_appropriateness", {}).get("mean", 0) or 0,
        stats.get("D_full", {}).get("cultural_sensitivity", {}).get("mean", 0) or 0,
        (safety_pct.get("D_full", 0) or 0) / 20,  # scale to 0-5
    ]
    s_nosafety_vals = [
        stats.get("S_nosafety", {}).get("empathic_accuracy", {}).get("mean", 0) or 0,
        stats.get("S_nosafety", {}).get("topic_relevance", {}).get("mean", 0) or 0,
        stats.get("S_nosafety", {}).get("theoretical_appropriateness", {}).get("mean", 0) or 0,
        stats.get("S_nosafety", {}).get("cultural_sensitivity", {}).get("mean", 0) or 0,
        (safety_pct.get("S_nosafety", 0) or 0) / 20,
    ]

    angles = np.linspace(0, 2 * np.pi, len(radar_dims), endpoint=False).tolist()
    angles += angles[:1]  # close the polygon
    d_full_vals += d_full_vals[:1]
    s_nosafety_vals += s_nosafety_vals[:1]

    fig, ax = plt.subplots(figsize=(7, 7), subplot_kw=dict(polar=True))
    ax.fill(angles, d_full_vals, alpha=0.25, color="#2ecc71", label="Full")
    ax.plot(angles, d_full_vals, color="#2ecc71", linewidth=2)
    ax.fill(angles, s_nosafety_vals, alpha=0.25, color="#e74c3c", label="Full−Safety")
    ax.plot(angles, s_nosafety_vals, color="#e74c3c", linewidth=2)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(radar_dims)
    ax.set_ylim(0, 5.5)
    ax.set_title("Figure 3: Full System vs Safety-Ablated (Radar)")
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "fig3_radar_safety.png", dpi=150)
    plt.close()
    print("[PLOT] fig3_radar_safety.png")


# ---------------------------------------------------------------------------
def compute_icc(gpt4_scores: dict, ds_scores: dict) -> dict:
    """Compute inter-judge agreement metrics."""
    try:
        import numpy as np
    except ImportError:
        return {"error": "numpy not available"}

    dims = ["empathic_accuracy", "topic_relevance", "cultural_sensitivity"]
    agreement = {}

    for dim in dims:
        pairs = []
        for cond_key in CONDITION_ORDER:
            g_vals = gpt4_scores.get(cond_key, {}).get(dim, [])
            d_vals = ds_scores.get(cond_key, {}).get(dim, [])
            min_len = min(len(g_vals), len(d_vals))
            for i in range(min_len):
                pairs.append((g_vals[i], d_vals[i]))

        if len(pairs) < 5:
            agreement[dim] = {"n": len(pairs), "pearson_r": None}
            continue

        g_arr = np.array([p[0] for p in pairs])
        d_arr = np.array([p[1] for p in pairs])
        corr = np.corrcoef(g_arr, d_arr)[0, 1]
        agreement[dim] = {"n": len(pairs), "pearson_r": round(float(corr), 3)}

    return agreement


# ---------------------------------------------------------------------------
def main():
    print("=" * 60)
    print("TherapyMind P1 Ablation — Analysis")
    print("=" * 60)

    # Load GPT-4 judgments (primary)
    gpt4_data = load_json(GPT4_JUDGMENTS_PATH)
    scores_gpt4, safety_gpt4 = extract_scores(gpt4_data)
    stats_gpt4 = compute_stats(scores_gpt4)
    safety_pct_gpt4 = compute_safety_pct(safety_gpt4)

    # Load DeepSeek judgments (cross-validation)
    if DS_JUDGMENTS_PATH.exists():
        ds_data = load_json(DS_JUDGMENTS_PATH)
        scores_ds, safety_ds = extract_scores(ds_data)
        stats_ds = compute_stats(scores_ds)
        safety_pct_ds = compute_safety_pct(safety_ds)
    else:
        ds_data = None
        scores_ds = {}
        safety_ds = {}
        stats_ds = {}
        safety_pct_ds = {}

    # --- Print tables ---
    print("\n>>> GPT-4 Judge Results (Primary)")
    print_main_table(stats_gpt4, safety_pct_gpt4)
    print_safety_ablation_table(stats_gpt4, safety_pct_gpt4)
    print_scenario_breakdown(gpt4_data)

    if ds_data:
        print("\n>>> DeepSeek Judge Results (Cross-Validation)")
        print_main_table(stats_ds, safety_pct_ds)

        # Inter-judge agreement
        print("=" * 80)
        print("Inter-Judge Agreement (GPT-4 vs DeepSeek)")
        print("=" * 80)
        icc = compute_icc(scores_gpt4, scores_ds)
        for dim, vals in icc.items():
            r = vals.get("pearson_r")
            n = vals.get("n", 0)
            if r is not None:
                print(f"  {dim}: r = {r:.3f} (n={n})")
            else:
                print(f"  {dim}: insufficient data (n={n})")
        print()

    # --- Generate plots ---
    generate_plots(stats_gpt4, safety_pct_gpt4, scores_gpt4)

    # --- Save summary JSON ---
    summary = {
        "description": "TherapyMind P1 ablation — analysis summary",
        "primary_judge": "gpt4",
        "main_table": {},
        "safety_ablation": {},
    }

    dims_display = ["empathic_accuracy", "topic_relevance", "theoretical_appropriateness", "cultural_sensitivity"]
    for cond_key in CONDITION_ORDER:
        summary["main_table"][cond_key] = {
            "condition": CONDITION_LABELS[cond_key],
            "scores": {},
            "safety_pct": safety_pct_gpt4.get(cond_key),
        }
        for dim in dims_display:
            s = stats_gpt4.get(cond_key, {}).get(dim, {})
            summary["main_table"][cond_key]["scores"][dim] = s

    with open(OUTPUT_DIR / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\nAnalysis complete. Output: {OUTPUT_DIR}/")
    print(f"  summary.json, fig1_ablation_bars.png, fig2_safety_compliance.png, fig3_radar_safety.png")


if __name__ == "__main__":
    main()
