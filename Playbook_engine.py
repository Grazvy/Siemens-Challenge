import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from io import BytesIO

from openpyxl import load_workbook


VALID_LABELS = ["Relevant", "Helpful", "Irrelevant"]
REQUIRED_COLUMNS = [
    "Clause #",
    "Clause Name",
    "Why It Matters (Summary)",
    "Preferred Position",
    "Fallback 1",
    "Fallback 2",
    "Red Line",
    "Escalation Trigger",
]


def get_openai_client():
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("The openai package is not installed") from exc

    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")
    return OpenAI(api_key=api_key)


def normalize_clause(clause_id, value):
    return {
        "id": int(clause_id),
        "name": str(value["Clause Name"]).strip(),
        "summary": str(value["Why It Matters (Summary)"]).strip(),
        "preferred": str(value["Preferred Position"]).strip(),
        "fallbacks": [
            str(value["Fallback 1"]).strip(),
            str(value["Fallback 2"]).strip(),
        ],
        "redline": str(value["Red Line"]).strip(),
        "escalation": str(value["Escalation Trigger"]).strip(),
    }


def load_playbook(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    raw = data["Sample NDA Playbook"]
    clauses = [normalize_clause(key, value) for key, value in raw.items()]
    return sorted(clauses, key=lambda clause: clause["id"])


def load_playbook_xlsx(file_or_bytes):
    if isinstance(file_or_bytes, (bytes, bytearray)):
        source = BytesIO(file_or_bytes)
    else:
        source = file_or_bytes

    workbook = load_workbook(source, read_only=True, data_only=True)
    worksheet = workbook.active

    rows = list(worksheet.iter_rows(values_only=True))
    if not rows:
        raise ValueError("Workbook is empty")

    headers = [str(value).strip() if value is not None else "" for value in rows[0]]
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in headers]
    if missing_columns:
        raise ValueError(f"Missing required columns: {', '.join(missing_columns)}")

    indexes = {header: headers.index(header) for header in REQUIRED_COLUMNS}
    clauses = []

    for row in rows[1:]:
        if not row or all(value is None or str(value).strip() == "" for value in row):
            continue

        row_data = {}
        for column in REQUIRED_COLUMNS:
            value = row[indexes[column]] if indexes[column] < len(row) else None
            if value is None or str(value).strip() == "":
                raise ValueError(f"Missing value for '{column}'")
            row_data[column] = value

        clauses.append(normalize_clause(row_data["Clause #"], row_data))

    if not clauses:
        raise ValueError("Workbook does not contain any clauses")

    return sorted(clauses, key=lambda clause: clause["id"])


def classify_clause(clause, context, max_retries=2, client=None):
    client = client or get_openai_client()

    def make_request():
        prompt = f"""
You are a legal assistant helping pick Playbook clauses for current negotiations.

Classify the clause into ONE:
- Relevant
- Helpful
- Irrelevant

If unsure, choose "Irrelevant".
Do NOT invent new labels.

---

Negotiation Context:
{context}

---

Clause:
Name: {clause['name']}
Summary: {clause['summary']}
Preferred Position: {clause['preferred']}
Fallbacks: {clause['fallbacks']}
Red Line: {clause['redline']}

---

explain for each label why it was included or excluded, then give the conclusion and final label.
Return ONLY valid JSON:

{{
  "explanation for relevant": "...",
  "explanation for helpful": "...",
  "explanation for relevant": "...",
  "conclusion": "...",
  "clause_id": {clause['id']},
  "clause_name": "{clause['name']}",
  "label": "..."
}}
"""
        response = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-5.5"),
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content

    for attempt in range(max_retries):
        content = make_request()

        try:
            parsed = json.loads(content)

            if "label" not in parsed:
                raise ValueError("Missing label")

            if parsed["label"] not in VALID_LABELS:
                raise ValueError(f"Invalid label: {parsed['label']}")

            parsed["clause_id"] = int(parsed.get("clause_id", clause["id"]))
            parsed["clause_name"] = parsed.get("clause_name") or clause["name"]
            parsed["reason"] = parsed.get("reason", "")
            return parsed

        except Exception:
            print(f"Retry {attempt + 1} failed for Clause {clause['id']}")
            time.sleep(1)

    return {
        "clause_id": clause["id"],
        "clause_name": clause["name"],
        "label": "Irrelevant",
        "reason": "Fallback after invalid AI responses",
    }


def run_parallel_review(clauses, context):
    results = []
    client = get_openai_client()

    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = [
            executor.submit(classify_clause, clause, context, client=client)
            for clause in clauses
        ]

        for future in as_completed(futures):
            results.append(future.result())

    return sorted(results, key=lambda result: int(result["clause_id"]))


if __name__ == "__main__":
    clauses = load_playbook("Playbook.json")

    print("\nEnter negotiation context:")
    context = input()

    output = run_parallel_review(clauses, context)

    print("\nFINAL SUMMARY (Sorted)\n")
    print(json.dumps(output, indent=2))
