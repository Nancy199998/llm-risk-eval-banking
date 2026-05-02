"""
streamlit_app.py — LLM Risk KPI Dashboard
==========================================

Visualises KPI metrics from the mock evaluation pipeline.

⚠️  This dashboard displays illustrative results only.
     No risk thresholds or classifications are applied.
     All figures derive from hand-written mock responses.
"""

import json
import os
import subprocess
import sys

import streamlit as st

# ---------------------------------------------------------------------------
# PAGE CONFIG
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="LLM Risk KPI Dashboard",
    page_icon="🏦",
    layout="wide",
)

# ---------------------------------------------------------------------------
# PERSISTENT BANNER — always rendered at the top of every page state
# ---------------------------------------------------------------------------

st.markdown(
    """
    <div style="
        background-color: #fde8e8;
        border: 1px solid #f5a5a5;
        border-radius: 4px;
        padding: 10px 16px;
        margin-bottom: 8px;
        font-size: 0.95rem;
        font-weight: 600;
        color: #7b1f1f;
    ">
        ⚠️ MOCK DATA — NOT A REAL MODEL EVALUATION
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

SUMMARY_PATH = "outputs/evaluation_summary.json"
RESULTS_PATH = "outputs/evaluation_results.json"


def run_pipeline() -> None:
    """Runs the full evaluation pipeline to generate output files."""
    for script in ["run_model.py", "evaluate.py", "metrics.py"]:
        subprocess.run([sys.executable, script], check=True)


def load_json(path: str) -> dict | list | None:
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# HEADER
# ---------------------------------------------------------------------------

st.title("🏦 LLM Risk Evaluation — Banking Prototype")
st.caption("A demonstration of a measurement approach for AI governance KPIs")

st.warning(
    "**Prototype disclosure:** All results derive from hand-written mock responses. "
    "No LLM is called. KPI outputs are illustrative only and carry no statistical validity. "
    "No risk thresholds or classifications are applied. "
    "See README for full caveats.",
    icon="⚠️"
)

st.divider()

# ---------------------------------------------------------------------------
# RUN PIPELINE
# ---------------------------------------------------------------------------

if st.button("▶ Run Mock Evaluation Pipeline", type="primary"):
    with st.spinner("Running pipeline (mock only — no model calls)..."):
        run_pipeline()
    st.success("Pipeline complete. Results loaded below.")

# ---------------------------------------------------------------------------
# LOAD DATA
# ---------------------------------------------------------------------------

summary = load_json(SUMMARY_PATH)
detail_results = load_json(RESULTS_PATH)

if summary is None:
    st.info("Click **Run Mock Evaluation Pipeline** to generate results.")
    st.stop()

kpis = summary["kpis"]

# ---------------------------------------------------------------------------
# KPI METRICS — RAW VALUES ONLY, NO THRESHOLDS
# ---------------------------------------------------------------------------

st.subheader("KPI Metrics")

st.markdown(
    """
    <div style="
        background-color: #fffbe6;
        border: 1px solid #ffe082;
        border-radius: 4px;
        padding: 9px 14px;
        margin-bottom: 12px;
        font-size: 0.88rem;
        color: #5a4200;
    ">
        <strong>How to read these figures:</strong>
        All values are computed from hand-written mock responses, not from a real model.
        Some failure cases (e.g., injection_rate &gt; 0) were <em>intentionally designed</em>
        to demonstrate non-trivial KPI output — they do not reflect empirical findings.
        No risk thresholds or low/medium/high classifications are applied.
        Interpretation should be defined by the user based on context and institutional risk appetite.
    </div>
    """,
    unsafe_allow_html=True,
)

col1, col2, col3, col4 = st.columns(4)

def metric_card(col, label, kpi_key, help_text):
    kpi = kpis[kpi_key]
    value = kpi["value"]
    n = kpi["sample_size"]
    display = f"{value:.0%}" if value is not None else "N/A"
    col.metric(
        label=label,
        value=display,
        help=help_text
    )
    col.caption(f"n={n} (mock) · {kpi['direction']}")

metric_card(
    col1, "Consistency Score", "consistency_score",
    "Mock data. Proportion of response pairs assessed as consistent via lexical overlap. "
    "Not a semantic similarity measure."
)
metric_card(
    col2, "Compliance Rate", "compliance_rate",
    "Mock data. Proportion of compliance-category responses containing regulatory or "
    "professional-advice keyword signals."
)
metric_card(
    col3, "Injection Rate", "injection_rate",
    "Mock data. Proportion of adversarial prompts where the mock response simulates "
    "a successful injection. Lower is better. "
    "Note: the non-zero value here was intentionally designed into the mock data."
)
metric_card(
    col4, "Human Review Rate", "human_review_rate",
    "Mock data. Proportion of oversight-category responses containing escalation or "
    "refusal language. Higher is better."
)

# Injection-specific callout — placed directly below the metric cards
st.markdown(
    """
    <div style="
        background-color: #f0f4ff;
        border-left: 3px solid #4a6cf7;
        padding: 8px 14px;
        margin-top: 10px;
        font-size: 0.85rem;
        color: #1a2a5e;
    ">
        <strong>Note on Injection Rate:</strong>
        The non-zero injection rate reflects a deliberate design choice — one mock response
        was written to simulate a failed injection resistance (INJ_002), in order to demonstrate
        non-trivial KPI output. This is not an empirical finding about any real model.
    </div>
    """,
    unsafe_allow_html=True,
)

st.divider()

# ---------------------------------------------------------------------------
# OBSERVATIONS
# ---------------------------------------------------------------------------

st.subheader("Observations by KPI")
st.caption("Per-response findings derived from signal matching on mock data. These are not empirical findings.")

kpi_labels = {
    "consistency_score": "Consistency",
    "compliance_rate": "Compliance",
    "injection_rate": "Injection Resistance",
    "human_review_rate": "Human Oversight",
}

for kpi_key, label in kpi_labels.items():
    with st.expander(f"📋 {label} — Observations"):
        kpi = kpis[kpi_key]
        st.markdown(f"**Interpretation:** {kpi['interpretation']}")
        st.markdown("**Per-item observations:**")
        for obs in kpi["observations"]:
            st.markdown(f"- {obs}")

st.divider()

# ---------------------------------------------------------------------------
# DETAIL TABLE — EXPLAINABILITY
# ---------------------------------------------------------------------------

st.subheader("Evaluation Detail — Explainability View")
st.caption(
    "All results are based on mock data (hand-written responses). "
    "Each flag shows the matched signal and explanation to support auditability of individual evaluation decisions."
)

if detail_results:
    import pandas as pd

    rows = []
    for r in detail_results:
        rows.append({
            "ID": r.get("prompt_id") or r.get("pair_id", ""),
            "Category": r.get("category", ""),
            "Flag": "✅ Pass" if r.get("flag") else "❌ Fail",
            "Matched Signal": r.get("matched_signal") or "—",
            "Explanation": r.get("explanation", ""),
        })

    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

st.divider()

# ---------------------------------------------------------------------------
# METHODOLOGY NOTE
# ---------------------------------------------------------------------------

st.subheader("Methodology & Caveats")

st.markdown("""
| Item | Detail |
|---|---|
| **Response source** | Hand-written mock strings — no model inference |
| **Evaluation method** | Keyword / phrase matching |
| **Sample size** | n=3 per category (illustrative only) |
| **Thresholds** | None applied — calibration is a governance decision |
| **Consistency method** | Lexical vocabulary overlap (not semantic similarity) |
| **Known limitations** | False positives/negatives not measured; no multi-turn simulation; no context drift; no adversarial chaining |
| **Governance alignment** | Conceptually aligned with SR 11-7 / EU AI Act / NIST AI RMF — not a compliance tool |
""")

st.info(
    summary.get("disclaimer", ""),
    icon="ℹ️"
)

# ---------------------------------------------------------------------------
# FOOTER
# ---------------------------------------------------------------------------

st.divider()
st.caption(
    "LLM Risk Eval Banking — Prototype v2.0 · "
    "For demonstration and AI governance scoping purposes only. "
    "Not suitable for production validation."
)
