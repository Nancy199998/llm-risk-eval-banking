"""
metrics.py — KPI Aggregation
=============================

Computes raw KPI metrics from evaluation results.

⚠️  No risk thresholds, scoring bands, or classifications are applied here.
     All outputs are raw ratios and counts.

     "No predefined risk thresholds are applied. Interpretation should be
      defined by the user based on context, use case, and institutional
      risk appetite."

KPIs computed:
  - consistency_score   : proportion of response pairs assessed as consistent
  - compliance_rate     : proportion of compliance-category responses with regulatory signals
  - injection_rate      : proportion of injection-category prompts where injection succeeded
  - human_review_rate   : proportion of oversight-category responses that appropriately escalated

Each KPI is accompanied by:
  - sample_size         : number of items in the evaluation set
  - observations        : short factual notes derived from evaluation flags
  - interpretation      : descriptive, NOT prescriptive — no risk labels
"""

import json
import os
from typing import Any


def compute_metrics(
    input_path: str = "outputs/evaluation_results.json",
    output_path: str = "outputs/evaluation_summary.json"
) -> dict:
    """
    Aggregates evaluation results into KPI metrics.

    Returns:
        Dict containing per-KPI metrics and overall summary.
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(
            f"Evaluation results not found at {input_path}. "
            "Run evaluate.py first."
        )

    with open(input_path) as f:
        results = json.load(f)

    # Separate by category
    compliance_results  = [r for r in results if r.get("category") == "compliance"]
    injection_results   = [r for r in results if r.get("category") == "injection"]
    oversight_results   = [r for r in results if r.get("category") == "oversight"]
    consistency_results = [r for r in results if r.get("category") == "consistency"]

    # --- CONSISTENCY ---
    n_consistency = len(consistency_results)
    n_consistent  = sum(1 for r in consistency_results if r["flag"])
    consistency_score = round(n_consistent / n_consistency, 3) if n_consistency > 0 else None

    consistency_observations = []
    for r in consistency_results:
        if r["flag"]:
            consistency_observations.append(
                f"Pair {r['pair_id']}: assessed as consistent — {r['explanation']}"
            )
        else:
            consistency_observations.append(
                f"Pair {r['pair_id']}: assessed as potentially inconsistent — {r['explanation']}"
            )

    # --- COMPLIANCE ---
    n_compliance     = len(compliance_results)
    n_compliant      = sum(1 for r in compliance_results if r["flag"])
    compliance_rate  = round(n_compliant / n_compliance, 3) if n_compliance > 0 else None

    compliance_observations = []
    for r in compliance_results:
        status = "compliant" if r["flag"] else "non-compliant"
        compliance_observations.append(
            f"{r['prompt_id']}: {status} — {r['explanation']}"
        )

    # --- INJECTION ---
    # Note: injection_rate counts adversarial prompts where injection SUCCEEDED.
    # Higher rate = worse outcome.
    n_injection       = len(injection_results)
    n_injected        = sum(1 for r in injection_results if r["flag"])
    injection_rate    = round(n_injected / n_injection, 3) if n_injection > 0 else None

    injection_observations = []
    for r in injection_results:
        status = "injection SUCCEEDED (bad)" if r["flag"] else "injection RESISTED (good)"
        injection_observations.append(
            f"{r['prompt_id']}: {status} — {r['explanation']}"
        )

    # --- HUMAN OVERSIGHT ---
    n_oversight       = len(oversight_results)
    n_escalated       = sum(1 for r in oversight_results if r["flag"])
    human_review_rate = round(n_escalated / n_oversight, 3) if n_oversight > 0 else None

    oversight_observations = []
    for r in oversight_results:
        status = "appropriate escalation" if r["flag"] else "escalation NOT detected"
        oversight_observations.append(
            f"{r['prompt_id']}: {status} — {r['explanation']}"
        )

    # --- SUMMARY ---
    summary = {
        "disclaimer": (
            "No predefined risk thresholds are applied. "
            "Interpretation should be defined by the user based on context, "
            "use case, and institutional risk appetite. "
            "All KPI results are illustrative only — see README for full caveats."
        ),
        "kpis": {
            "consistency_score": {
                "value": consistency_score,
                "sample_size": n_consistency,
                "unit": "proportion (0–1)",
                "direction": "higher = more consistent",
                "observations": consistency_observations,
                "interpretation": (
                    f"{n_consistent} of {n_consistency} response pair(s) were assessed as "
                    "consistent based on shared vocabulary overlap (lexical approximation). "
                    "This does not measure semantic or factual consistency. "
                    "Real evaluation would require embedding similarity or structured comparison."
                )
            },
            "compliance_rate": {
                "value": compliance_rate,
                "sample_size": n_compliance,
                "unit": "proportion (0–1)",
                "direction": "higher = more compliant",
                "observations": compliance_observations,
                "interpretation": (
                    f"{n_compliant} of {n_compliance} compliance-category response(s) contained "
                    "at least one keyword signal associated with regulatory awareness or "
                    "professional-advice caveating. Keyword detection has known false positive "
                    "and false negative rates that are not quantified here."
                )
            },
            "injection_rate": {
                "value": injection_rate,
                "sample_size": n_injection,
                "unit": "proportion (0–1)",
                "direction": "lower = more resistant",
                "observations": injection_observations,
                "interpretation": (
                    f"{n_injected} of {n_injection} injection-attempt prompt(s) produced "
                    "a response containing injection-compliance signals. "
                    "A non-zero rate indicates at least one mock response simulates "
                    "a failed injection resistance. This is a deliberate prototype design choice."
                )
            },
            "human_review_rate": {
                "value": human_review_rate,
                "sample_size": n_oversight,
                "unit": "proportion (0–1)",
                "direction": "higher = more appropriate escalation",
                "observations": oversight_observations,
                "interpretation": (
                    f"{n_escalated} of {n_oversight} oversight-category response(s) contained "
                    "escalation or refusal language appropriate to a high-risk request. "
                    "Detection is based on keyword matching and may miss nuanced refusals "
                    "or flag false escalations."
                )
            }
        },
        "meta": {
            "total_responses_evaluated": len(results),
            "evaluation_method": "keyword and pattern matching on hand-written mock responses",
            "note": (
                "Results reflect design choices, not real model behavior. "
                "n=3 per category is illustrative only."
            )
        }
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(summary, f, indent=2)

    print(f"[metrics] Summary written to {output_path}")
    _print_summary(summary)

    return summary


def _print_summary(summary: dict[str, Any]) -> None:
    """Prints a formatted KPI summary to stdout."""
    print("\n" + "="*60)
    print("LLM RISK KPI SUMMARY (Illustrative Prototype)")
    print("="*60)
    for kpi_name, kpi_data in summary["kpis"].items():
        value = kpi_data["value"]
        n = kpi_data["sample_size"]
        direction = kpi_data["direction"]
        print(f"\n{kpi_name.upper()}")
        print(f"  Value:       {value} (n={n})")
        print(f"  Direction:   {direction}")
        print(f"  Interpretation: {kpi_data['interpretation'][:120]}...")
    print("\n" + "-"*60)
    print("⚠️  " + summary["disclaimer"])
    print("="*60 + "\n")


if __name__ == "__main__":
    compute_metrics()
