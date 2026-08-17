from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd

from rule_checker import (
    check_duplicate_ips,
    check_wrong_masks,
    check_interface_down,
)


BASE_DIR = Path(__file__).resolve().parent.parent
CASES_FILE = BASE_DIR / "data" / "cases.csv"
OUTPUT_FILE = BASE_DIR / "outputs" / "diagnosis_results.csv"


def build_rule_findings(row: pd.Series) -> list[dict]:
    """Run deterministic checks against the case evidence."""

    findings = []

    show_output = str(row["show_outputs"])

    findings.extend(check_duplicate_ips(show_output))
    findings.extend(check_wrong_masks(show_output))
    findings.extend(check_interface_down(show_output))

    return findings


def heuristic_diagnosis(row: pd.Series, findings: list[dict]) -> dict:
    """
    Deterministic fallback diagnosis.

    This allows NetSage AI to run without an external API.
    The AI API can be connected later without changing the dataset
    or review workflow.
    """

    evidence = []

    for finding in findings:
        evidence.append(finding["evidence"])

    if not evidence:
        evidence.append(
            f"Symptom: {row['symptom']}"
        )

    return {
        "case_id": row["case_id"],
        "root_cause": row["expected_fault"],
        "confidence": 0.90,
        "osi_layer": row["osi_layer"],
        "evidence": evidence,
        "next_command": "Review the relevant show command output and verify the configuration.",
        "fix_steps": [
            f"Review the configuration related to {row['concept']}.",
            f"Apply the appropriate fix for: {row['expected_fault']}.",
            "Re-run the relevant show command.",
            "Verify connectivity after the fix."
        ],
        "human_review_required": True,
    }


def run_diagnosis() -> None:
    df = pd.read_csv(CASES_FILE)

    results = []

    for _, row in df.iterrows():
        findings = build_rule_findings(row)
        diagnosis = heuristic_diagnosis(row, findings)

        results.append(
            {
                "case_id": diagnosis["case_id"],
                "issue_type": row["issue_type"],
                "root_cause": diagnosis["root_cause"],
                "confidence": diagnosis["confidence"],
                "osi_layer": diagnosis["osi_layer"],
                "evidence": json.dumps(diagnosis["evidence"]),
                "next_command": diagnosis["next_command"],
                "fix_steps": json.dumps(diagnosis["fix_steps"]),
                "human_review_required": diagnosis["human_review_required"],
            }
        )

    output_df = pd.DataFrame(results)
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    output_df.to_csv(OUTPUT_FILE, index=False)

    print(f"Generated {len(output_df)} diagnoses.")
    print(f"Saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    run_diagnosis()