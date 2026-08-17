
# Project Title

A brief description of what this project does and who it's for

# NetSage AI

NetSage AI is an AI-assisted network troubleshooting system developed for the Cisco Networking Academy Virtual Internship Program 2026.

The system analyzes Cisco-style network troubleshooting cases, combines deterministic rule-based checks with an LLM, and produces an evidence-based diagnosis while keeping a human in the loop.

## Problem

Network troubleshooting often requires engineers to inspect large amounts of Cisco command output and determine the likely cause of connectivity problems.

NetSage AI helps organize this process by:

- analyzing structured troubleshooting cases
- detecting selected configuration anomalies using deterministic rules
- using an LLM to reason over the supplied evidence
- recommending the next diagnostic command
- suggesting safe remediation steps
- requiring human review before any network change

## Architecture

```text
Cisco Troubleshooting Case
          |
          v
   Show Command Output
          |
          v
 Deterministic Rule Checker
          |
          v
     Evidence + Context
          |
          v
       Groq LLM
          |
          v
 Structured AI Diagnosis
          |
          v
     Human Review
          |
          v
 Recommended Fix
````


## Features
### 1. Deterministic Rule Checker

The rule checker performs selected high-confidence checks before AI reasoning.

Examples include:

duplicate IP detection
incorrect subnet masks
interface-down detection
gateway mismatch
missing VLAN
missing route

The rule checker does not automatically modify network configuration.

### 2. AI Diagnosis

The system sends the troubleshooting evidence and deterministic findings to an LLM through the Groq API.

The AI produces structured information including:

root cause
confidence
OSI layer
supporting evidence
next diagnostic command
safe fix steps
human review requirement

### 3. Human-in-the-Loop

AI output is treated as a recommendation rather than an authoritative network change.

Human review is mandatory before applying configuration changes.

During validation, six cases were manually corrected after identifying a systematic false-positive pattern in the duplicate-IP checker.

The rule checker was subsequently improved to avoid treating generic or repeated IP references as duplicate host/interface addresses.

Dataset

The project contains 30 troubleshooting cases covering:

Issue Type	Cases
Routing	5
VLAN	4
Gateway	4
DHCP	4
ACL	4
DNS	3
NAT	3
Wireless	3

Each case contains information such as:

case ID
issue type
symptom
topology notes
Cisco show output
expected fault
OSI layer
networking concept
severity
AI Model

The project uses a Groq-hosted Llama model through an OpenAI-compatible API.

The API is used only for diagnosis/reasoning.

The deterministic rule checker works independently of the LLM.

### Technologies
Python
Pandas
OpenAI Python SDK
Groq API
Llama
pytest
python-dotenv
CSV
Git/GitHub

```
Project Structure
NetSage AI/
│
├── data/
│   └── cases.csv
│
├── docs/
│   ├── responsible_ai_log.csv
│   ├── responsible_ai_log.md
│   ├── dashboard_summary.csv
│   ├── issue_theme_counts.csv
│   ├── human_review_counts.csv
│   ├── issue_theme_chart.png
│   ├── human_review_chart.png
│   ├── dashboard.md
│   └── rule_checker_sample.txt
│
├── prompts/
│   └── diagnose_prompt.md
│
├── src/
│   ├── __init__.py
│   ├── rule_checker.py
│   └── diagnose.py
│
├── tests/
│   └── test_rule_checker.py
│
├── outputs/
│   └── diagnosis_results.csv
│
├── .env
├── .gitignore
└── README.md

```
### Setup

Create a virtual environment:
```
python -m venv .venv
```
Activate it on Windows:
```
.venv\Scripts\Activate.ps1
```
Install dependencies:
```
pip install -r requirements.txt
```
Create a .env file:
```
GROQ_API_KEY=your_api_key_here
GROQ_MODEL=llama-3.1-8b-instant
```
Never commit the .env file.
Run the Rule Checker
```
python src/rule_checker.py
```
Run AI Diagnosis
from the project root:
```
python src/diagnose.py
```
The generated results are saved to:
```
outputs/diagnosis_results.csv
```
Run Tests
```
python -m pytest -q
```
Current validation:
```
6 passed
```

### Validation

The complete dataset contains 30 cases.

The final validation confirmed:

30 cases processed
30 diagnosis records generated
no missing output fields
human review enabled for all cases
deterministic rule checker integrated
AI diagnosis generated through Groq

During validation, the initial duplicate-IP rule produced several false positives because repeated IP references were incorrectly interpreted as duplicate host addresses.

This was identified through human review and corrected in the rule checker.

### Responsible AI

NetSage AI follows a human-in-the-loop approach.

The system:

uses supplied evidence only
avoids claiming that commands were executed
does not automatically modify network devices
identifies uncertainty where appropriate
requires human review before remediation
maintains a Responsible AI review log

The review log is available at:

docs/responsible_ai_log.md

### Dashboard

The project includes a lightweight dashboard/report showing:

troubleshooting issue themes
case distribution
AI/human review outcomes
agreement rate

Dashboard files are available in:

docs/

### Limitations

NetSage AI is an AI-assisted diagnostic tool and should not replace an experienced network engineer.

Its recommendations depend on the quality and completeness of the supplied command output.

The system does not directly connect to or modify production network devices.

All recommended configuration changes require human verification.

### Demo

The project demonstration shows:

* A broken networking case
* Supplied Cisco command output
* Deterministic rule checking
* AI-generated diagnosis
* Human review
* Recommended remediation
* Verification

# Internship

 Developed as part of the:

## Cisco Networking Academy Virtual Internship Program 2026