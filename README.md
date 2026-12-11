# MediGuide - AI First-Aid Assistant

A Streamlit app that answers first-aid questions using only a local set of first-aid reference files. You describe an injury or symptom in plain language, it finds the closest matching passages in `data/`, and a Groq-hosted Llama model turns those passages into a short structured answer: the likely issue, first-aid steps, when to seek help, and a disclaimer.

If nothing in the reference set matches the question, the app says so and never calls the model. That guard is the point of the project: the model is not allowed to answer from its own knowledge.

> **This is not medical advice and it is not a diagnosis.** MediGuide is a small demo of retrieval-grounded answering, built from public first-aid reference text. It has not been reviewed by a clinician, it does not know your history, and it can be wrong. For anything urgent, contact your local emergency number or a qualified healthcare professional.

## How it works

| Stage | What happens | Where |
| --- | --- | --- |
| Load | Every `.txt` and `.pdf` in `data/` is read once at startup and cached in memory | `retriever.py` |
| Chunk | Each file is cut into non-overlapping windows of 4 lines | `retriever.py` |
| Score | File score from the `keywords:` header (whole phrase in the question +3, any single word +1), plus chunk score (each question word found in the chunk +2) | `retriever.py` |
| Rank | All scored chunks are sorted and the top 2 are returned, joined by `---` | `retriever.py` |
| Gate | If no chunk scores above zero, `get_response()` returns "No verified first-aid information found in dataset." and the model is never called | `agent.py` |
| Answer | Otherwise the top chunks go into the prompt with a system prompt that forbids outside knowledge, diagnosis and medicine names that are not in the source text, and fixes the output format | `agent.py` |
| Render | The four bold sections are parsed and drawn as coloured cards; a miss draws a "not found" card listing the topics that are loaded | `app.py` |

The model is `llama-3.1-8b-instant` on Groq, called with `temperature=0` and `max_tokens=300`, so the same question against the same reference text produces the same answer.

## The knowledge base

Six topics ship in `data/`:

- burns and scalds
- choking
- cuts and bleeding
- fever
- suspected fracture or sprain
- headache and migraine

Each file is plain text, so a topic is added by dropping a file in the folder. `data/README.md` documents both file layouts the loader understands.

The original project also carried three large reference PDFs (an American Red Cross first aid manual, a WHO participant workbook and a WHO policy brief, roughly 22 MB together). They are third-party copyrighted publications, so they are not redistributed here and `data/*.pdf` is ignored by git. The app runs on the six bundled topics without them.

## Project structure

```text
.
|-- app.py              Streamlit UI: styling, symptom box, response cards
|-- agent.py            Groq call, grounding system prompt, no-match fallback
|-- retriever.py        Loads data/, chunks it, scores chunks against the question
|-- requirements.txt    Python dependencies, pinned
|-- data/
|   |-- burns.txt       Six first-aid topics, plus one README explaining the format
|   |-- choking.txt
|   |-- cuts.txt
|   |-- fever.txt
|   |-- fracture.txt
|   |-- headache.txt
|   `-- README.md
|-- .env.example        Template for the one setting the app needs
`-- .gitignore          Ignores .env, virtualenvs, caches and the third-party PDFs
```

## Getting started

### Prerequisites

- Python 3.10 or newer (developed and tested on 3.10.12)
- A Groq API key, free tier is enough: <https://console.groq.com/keys>

### 1. Clone the repository

```bash
git clone https://github.com/rahmannakib96-rgb/Healthcare-Symptom-Checker.git
cd Healthcare-Symptom-Checker
```

### 2. Install the dependencies

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Add your API key

Copy `.env.example` to `.env` and paste the key in:

```env
GROQ_API_KEY=your_key_here
```

`agent.py` loads this file with `python-dotenv`. Without it the app still starts, and tells you the key is missing when you submit a question.

### 4. Run the app

```bash
streamlit run app.py
```

Streamlit prints a local URL, usually <http://localhost:8501>. Open it, type something like "I spilled hot coffee on my arm, it is red and stinging", and submit.

## What the answers look like

Every answer uses the same four sections, which the UI turns into cards:

```text
**Issue:** <one line>
**First-Aid Steps:**
- <step>
- <step>
**When to Seek Help:** <one or two lines>
**Disclaimer:** This is general first-aid information taken from the provided manual. It is not medical advice.
```

If the question does not match the reference text, the app shows a "not found in our dataset" card with the list of topics it does know, and suggests describing the problem using one of them.

## Limitations

- **Keyword retrieval, no embeddings.** Matching is word overlap against the question, and stop-words are deliberately kept. Phrasing matters: "something stuck in my throat" and "choking" score very differently.
- **No evaluation.** There is no test set, no held-out questions and no measured accuracy anywhere in this project. Nothing here has been scored against a clinician's answers.
- **Four-line chunks, two chunks.** A long numbered procedure can be cut mid-step, and only the two best chunks reach the model, so part of the relevant text may be dropped.
- **Six topics only.** Anything outside burns, choking, cuts, fever, fracture and headache hits the "not found" path by design.
- **Small model, fixed prompt.** `llama-3.1-8b-instant` at temperature 0 is steady but not careful; it can misread an ambiguous source passage even when the right text was retrieved.
- **Stateless.** No conversation history: each question is answered on its own, and the app keeps nothing between queries.
- **Free-text input, no validation** beyond a minimum length. The question goes straight into retrieval and into the prompt.
- **Not a medical device.** No triage, no dosage calculation, no interaction checking, no patient context.

## Tech stack

- **Python** - application logic
- **Streamlit** - UI, layout and the custom CSS for the cards
- **Groq** - hosted inference for `llama-3.1-8b-instant`
- **python-dotenv** - reads `GROQ_API_KEY` from `.env`
- **PyPDF2** - optional PDF loading for any reference PDFs you add to `data/`

## Credits

Built by [mohammad-siddiq](https://github.com/mohammad-siddiq), who published the original repository at <https://github.com/mohammad-siddiq/Healthcare-Symptom-Checker>. This copy keeps the app and the retrieval logic as they were and changes only what it takes to run it from a fresh clone: a rewritten README, pinned dependencies, a `.env.example`, a Groq client that is created on first use so the app starts without a key, and the third-party PDFs left out of the repository.
