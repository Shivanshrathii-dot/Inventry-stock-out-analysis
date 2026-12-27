"""
Main Pipeline Runner — Inventory and Stock-Out Analysis
-------------------------------------------------------
Executes the complete end-to-end analytics pipeline using `sys.executable`
so it always runs with the exact Python interpreter you invoked.

Usage examples:
  Run full pipeline (Phases 1 -> 7):
    python main.py

  Skip ML retraining (reuse existing trained model & metrics):
    python main.py --skip-ml

  Skip PDF report generation:
    python main.py --skip-pdf
"""

import argparse
from pathlib import Path
import subprocess
import sys
import time


BASE_DIR = Path(__file__).resolve().parent


def run_step(step_name: str, script_rel_path: str) -> None:
    """Run a pipeline Python script using sys.executable and stop immediately on error."""
    script_path = BASE_DIR / script_rel_path
    if not script_path.exists():
        raise FileNotFoundError(f"Script not found: {script_path}")

    print(f"\n{'=' * 70}")
    print(f"RUNNING: {step_name} ({script_rel_path})")
    print(f"{'=' * 70}")
    t0 = time.perf_counter()

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(BASE_DIR),
        check=False,
    )
    elapsed = time.perf_counter() - t0
    if result.returncode != 0:
        print(f"\n[ERROR] {step_name} failed with exit code {result.returncode} ({elapsed:.1f}s).")
        sys.exit(result.returncode)

    print(f"[DONE] {step_name} completed in {elapsed:.1f}s.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the complete Inventory and Stock-Out Analysis pipeline."
    )
    parser.add_argument(
        "--skip-ml",
        action="store_true",
        help="Skip Phase 4A/4B ML model training and evaluation (reuse saved artifacts).",
    )
    parser.add_argument(
        "--skip-pdf",
        action="store_true",
        help="Skip generating reports/project_report.pdf.",
    )
    args = parser.parse_args()

    print("======================================================================")
    print("  INVENTORY AND STOCK-OUT ANALYSIS — END-TO-END PIPELINE RUNNER")
    print(f"  Python interpreter: {sys.executable}")
    print("======================================================================")

    steps = [
        ("Phase 1: Data Quality & Cleaning", "analysis/data_cleaning.py"),
        ("Phase 2: Advanced EDA & Charts", "analysis/eda.py"),
        ("Phase 3A: Stock-Out Risk Analysis", "analysis/stockout_analysis.py"),
        ("Phase 3B: Reorder Recommendation Engine", "analysis/reorder_recommendation.py"),
    ]

    if not args.skip_ml:
        steps.extend(
            [
                ("Phase 4A: Leak-Free ML Training", "models/demand_prediction.py"),
                ("Phase 4B: ML Evaluation & Leakage Audit", "models/model_evaluation.py"),
            ]
        )
    else:
        print("\n[INFO] --skip-ml enabled: reusing existing ML model & metrics.")

    steps.extend(
        [
            ("Phase 5: SQLite Database & Queries", "sql/setup_database.py"),
            ("Phase 6A: Power BI CSV Preparation", "dashboard/prepare_powerbi_data.py"),
        ]
    )

    if not args.skip_pdf:
        steps.append(("Phase 7: PDF Project Report", "reports/generate_pdf_report.py"))
    else:
        print("[INFO] --skip-pdf enabled: skipping PDF generation.")

    total_start = time.perf_counter()
    for name, rel_path in steps:
        run_step(name, rel_path)

    total_elapsed = time.perf_counter() - total_start
    print("\n======================================================================")
    print(f"  ALL PIPELINE STEPS COMPLETED SUCCESSFULLY in {total_elapsed:.1f}s!")
    print("======================================================================")
    print("\nTo launch the interactive Streamlit dashboard, run:")
    print(f'  "{sys.executable}" -m streamlit run dashboard/app.py')


if __name__ == "__main__":
    main()
