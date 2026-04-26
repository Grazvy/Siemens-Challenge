import json
import os
from docx import Document
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter

# =========================
# 🔑 API CLIENT
# =========================
client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


# =========================
# LOAD PLAYBOOK
# =========================
def load_playbook(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return data["Sample NDA Playbook"]


# =========================
# LOAD CONTRACT (WORD FILE)
# =========================
def load_contract(file_path):
    doc = Document(file_path)
    text = "\n".join([para.text for para in doc.paragraphs])
    return text


# =========================
# AI RULE EVALUATION
# =========================
def evaluate_rule(rule_id, rule_data, contract_text):

    prompt = f"""
You are a legal contract analysis assistant.

Compare the contract with the playbook rule.

Classify into ONE:
- Preferred Position
- Fallback 1
- Fallback 2
- Not existent

---

RULE:
Name: {rule_data['Clause Name']}
Preferred: {rule_data['Preferred Position']}
Fallback 1: {rule_data['Fallback 1']}
Fallback 2: {rule_data['Fallback 2']}
Red Line: {rule_data['Red Line']}

---

CONTRACT:
{contract_text}

---

Return ONLY valid JSON:

{{
  "reason": "..."
  "rule": "{rule_id}",
  "classification": "...",  
}}
"""

    response = client.chat.completions.create(
        model="gpt-5.5",
        messages=[{"role": "user", "content": prompt}],
    )

    content = response.choices[0].message.content

    try:
        return json.loads(content)
    except:
        return {
            "rule": rule_id,
            "classification": "ERROR",
            "reason": content
        }


# =========================
# PARALLEL ENGINE
# =========================
def run_parallel_analysis(playbook, contract_text):

    results = []

    with ThreadPoolExecutor(max_workers=5) as executor:

        futures = []

        for rule_id, rule_data in playbook.items():
            futures.append(
                executor.submit(
                    evaluate_rule,
                    rule_id,
                    rule_data,
                    contract_text
                )
            )

        for future in as_completed(futures):
            result = future.result()
            print(f"✅ Processed Rule {result['rule']}")
            results.append(result)

    return results


# =========================
# MAIN
# =========================
if __name__ == "__main__":

    print("🚀 Loading Playbook + Contract...\n")

    playbook = load_playbook("Playbook.json")
    contract_text = load_contract("Sample Standard NDA.docx")

    print("⚙️ Running parallel validation...\n")

    output = run_parallel_analysis(playbook, contract_text)

    # =========================
    # SORT RESULTS
    # =========================
    output_sorted = sorted(output, key=lambda x: int(x["rule"]))

    # =========================
    # PRINT FINAL OUTPUT
    # =========================
    print("\n📊 FINAL OUTPUT (Sorted)\n")
    print(json.dumps(output_sorted, indent=2))

    # =========================
    # SUMMARY STATS
    # =========================
    labels = [item["classification"] for item in output_sorted]
    summary = Counter(labels)

    print("\n📊 SUMMARY\n")
    for k, v in summary.items():
        print(f"{k}: {v}")
