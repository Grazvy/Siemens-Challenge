# Siemens Living Playbook

Siemens Living Playbook is a legal technology prototype. The application lets a legal user upload an Excel-based contract playbook, describe the current negotiation context, and receive AI-assisted clause classifications that identify which playbook positions are relevant, helpful, or irrelevant for the scenario.

The project was built for the Siemens legal challenge and combines a lightweight FastAPI backend with a browser-based interface for playbook review, clause inspection, and legal workflow support.

## Features

- Upload an NDA playbook from an `.xlsx` file.
- Parse required clause fields such as preferred position, fallback positions, red lines, and escalation triggers.
- Classify each clause against a negotiation context using the OpenAI API.
- Run clause evaluations in parallel for faster review.
- View uploaded clauses, relevance labels, and AI reasoning in a web interface.
- Track negotiation statistics through uploads of finalized contracts and lawyer review requests.
- Use a standalone validation script to compare a Word contract against the playbook rules.
- Review included sample Siemens NDA documents, PDFs, statistics assets, and playbook examples.

## Project Structure

```text
.
├── app.py                         # FastAPI server and API routes
├── Playbook_engine.py             # Playbook parsing and clause classification logic
├── Validation_engine.py           # Contract-vs-playbook validation script
├── v3.html                        # Browser UI for the Living Playbook app
├── Playbook.json                  # JSON playbook sample
├── Sample NDA Playbook.csv.xlsx   # Excel playbook sample
├── Siemens Sample Documents/      # Sample NDA and playbook documents
├── statistics/                    # Generated analysis images
└── requirements.txt               # Python dependencies
```

## Requirements

- Python 3.11 or newer
- OpenAI API key
- Python packages listed in `requirements.txt`

## Setup

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Set your OpenAI API key:

```bash
export OPENAI_API_KEY="your_api_key_here"
```

You can also create a local `.env` file:

```bash
cp .env.example .env
```

Then edit `.env` and set `OPENAI_API_KEY`.

Optionally choose a model:

```bash
export OPENAI_MODEL="gpt-5.5"
```

## Run the Web App

Run the launcher:

```bash
python main.py
```

This starts the FastAPI server and opens the web app in your browser.

You can also start the FastAPI server directly:

```bash
uvicorn app:app --host 127.0.0.1 --port 8000
```

Open the app in a browser:

```text
http://127.0.0.1:8000
```

In the interface, upload `Sample NDA Playbook.csv.xlsx`, enter a negotiation scenario, and review the clause classifications.

## API Endpoints

- `GET /api/health` - health check
- `POST /api/playbook/upload` - upload an `.xlsx` playbook
- `POST /api/playbook/classify` - classify uploaded clauses against a negotiation context

## Standalone Contract Validation

The validation script compares a Word contract against the JSON playbook:

```bash
python Validation_engine.py
```

By default, it loads:

- `Playbook.json`
- `Sample Standard NDA.docx`

The script prints a sorted JSON result and summary counts for the evaluated playbook rules.

## Playbook Format

Uploaded Excel playbooks must include these columns:

- `Clause #`
- `Clause Name`
- `Why It Matters (Summary)`
- `Preferred Position`
- `Fallback 1`
- `Fallback 2`
- `Red Line`
- `Escalation Trigger`

## Security Notes

Do not commit API keys or `.env` files. The application reads `OPENAI_API_KEY` from the environment, and `.gitignore` excludes local environment files and Python cache output.

## Disclaimer

This is a hackathon prototype and should not be treated as legal advice. AI-generated classifications should be reviewed by qualified legal professionals before use in real negotiations.
