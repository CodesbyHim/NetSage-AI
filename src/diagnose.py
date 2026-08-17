from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

from rule_checker import (
    check_duplicate_ips,
    check_wrong_masks,
    check_interface_down,
)


BASE_DIR = Path(__file__).resolve().parent.parent

CASES_FILE = BASE_DIR / "data" / "cases.csv"
PROMPT_FILE = BASE_DIR / "prompts" / "diagnose_prompt.md"
OUTPUT_FILE = BASE_DIR / "outputs" / "diagnosis_results.csv"

load_dotenv(BASE_DIR / ".env")


def build_rule_findings(row: pd.Series) -> list[dict]:
    """Run deterministic network checks before asking the LLM."""

    findings = []

    show_output = str(row["show_outputs"])

    findings.extend(check_duplicate_ips(show_output))
    findings.extend(check_wrong_masks(show_output))
    findings.extend(check_interface_down(show_output))

    return findings


def build_prompt(
    row: pd.Series,
    findings: list[dict],
    prompt_template: str,
) -> str:
    """Build the complete troubleshooting prompt."""

    return f"""
{prompt_template}

Now diagnose this network troubleshooting case.

CASE ID:
{row["case_id"]}

ISSUE TYPE:
{row["issue_type"]}

SYMPTOM:
{row["symptom"]}

TOPOLOGY:
{row["topology_note"]}

SHOW OUTPUT:
{row["show_outputs"]}

DETERMINISTIC RULE CHECKER FINDINGS:
{json.dumps(findings, indent=2)}

KNOWN REFERENCE CONCEPT:
{row["concept"]}

IMPORTANT RULES:

1. Use only the information supplied above.
2. Do not invent command output.
3. Do not invent device configuration.
4. Do not claim that a command was executed.
5. If evidence is insufficient, explicitly say so.
6. Treat deterministic rule-checker findings as supporting evidence.
7. Diagnostic commands are recommendations only.
8. Do not automatically modify the network.
9. Human review is mandatory.
10. Return ONLY valid JSON.

Return exactly this JSON structure:

{{
    "root_cause": "string",
    "confidence": 0.0,
    "osi_layer": "string",
    "evidence": [
        "string"
    ],
    "next_command": "string",
    "fix_steps": [
        "string"
    ],
    "human_review_required": true
}}

Do not use alternative field names such as:
- diagnosis
- likely_root_cause
- os_i_layer
- next_diagnostic_command
- safe_fix_steps
"""


def call_llm(prompt: str) -> dict:
    """Send the troubleshooting case to Groq and return JSON."""

    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv(
        "GROQ_MODEL",
        "llama-3.1-8b-instant",
    )

    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Add it to the .env file."
        )

    client = OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1",
    )

    response = client.chat.completions.create(
        model=model,
        temperature=0.1,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are NetSage AI, a Cisco network "
                    "troubleshooting assistant. "
                    "Provide cautious, evidence-based diagnoses. "
                    "Never invent network state, command output, "
                    "or configuration."
                ),
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        response_format={
            "type": "json_object",
        },
    )

    content = response.choices[0].message.content

    if not content:
        raise RuntimeError(
            "The LLM returned an empty response."
        )

    content = content.strip()

    if content.startswith("```"):
        content = content.replace("```json", "")
        content = content.replace("```", "")
        content = content.strip()

    try:
        diagnosis = json.loads(content)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "Model returned invalid JSON:\n"
            f"{content}"
        ) from exc

    if not isinstance(diagnosis, dict):
        raise RuntimeError(
            "Model response is not a JSON object."
        )

    return diagnosis


def normalize_diagnosis(
    diagnosis: dict,
    row: pd.Series,
) -> dict:
    """
    Normalize the LLM response into the application's
    standard diagnosis format.
    """

    return {
        "case_id": row["case_id"],
        "issue_type": row["issue_type"],
        "root_cause": diagnosis.get(
            "root_cause",
            "Unknown",
        ),
        "confidence": diagnosis.get(
            "confidence",
            0.0,
        ),
        "osi_layer": diagnosis.get(
            "osi_layer",
            "Unknown",
        ),
        "evidence": json.dumps(
            diagnosis.get(
                "evidence",
                [],
            )
        ),
        "next_command": diagnosis.get(
            "next_command",
            "Manual review required.",
        ),
        "fix_steps": json.dumps(
            diagnosis.get(
                "fix_steps",
                [],
            )
        ),
        "human_review_required": True,
    }


def run_diagnosis() -> None:
    """Run AI diagnosis for the selected cases."""

    df = pd.read_csv(CASES_FILE)

    prompt_template = PROMPT_FILE.read_text(
        encoding="utf-8"
    )

    results = []

    for index, row in df.iterrows():

        print(
            f"[{index + 1}/{len(df)}] "
            f"Diagnosing {row['case_id']}..."
        )

        findings = build_rule_findings(row)

        prompt = build_prompt(
            row=row,
            findings=findings,
            prompt_template=prompt_template,
        )

        try:
            diagnosis = call_llm(prompt)

        except Exception as exc:
            print(
                f"ERROR: LLM diagnosis failed for "
                f"{row['case_id']}: {exc}"
            )

            # Fail loudly during development.
            # We do not want to silently create fake
            # diagnosis results.
            raise

        print("\n--- AI DIAGNOSIS ---")
        print(
            json.dumps(
                diagnosis,
                indent=2,
            )
        )
        print("--- END AI DIAGNOSIS ---\n")

        normalized = normalize_diagnosis(
            diagnosis,
            row,
        )

        results.append(normalized)

    output_df = pd.DataFrame(results)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_df.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    print(
        f"Completed {len(output_df)} AI diagnoses."
    )

    print(
        f"Saved to: {OUTPUT_FILE}"
    )


if __name__ == "__main__":
    run_diagnosis()