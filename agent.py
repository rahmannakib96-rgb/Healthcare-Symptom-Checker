import os
from dotenv import load_dotenv
from groq import Groq
from retriever import retrieve

load_dotenv()

_client = None


def _get_client() -> Groq:
    """
    Build the Groq client on first use instead of at import time.

    This lets the Streamlit app start (and show a readable message) when
    GROQ_API_KEY has not been set yet, rather than crashing on import.
    """
    global _client
    if _client is None:
        api_key = os.environ.get("GROQ_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "GROQ_API_KEY is not set. Create a .env file in the project root "
                "containing GROQ_API_KEY=your_key_here and restart the app."
            )
        _client = Groq(api_key=api_key)
    return _client

# ── System prompt ─────────────────────────────────────────────────────────────
# The LLM is explicitly forbidden from using any outside knowledge.
# All answers must be grounded solely in the retrieved dataset chunks.
_SYSTEM = """\
You must only answer using the provided first-aid manual content. Do not add outside knowledge.

You are a first-aid guide assistant. If the provided content does not contain enough information
to answer the question, say: "No verified first-aid information found in dataset."

Rules:
- No diagnosis
- No medicine names unless stated verbatim in the provided content
- Use simple, plain language
- Be concise
- NEVER draw on knowledge beyond the manual excerpt below

Always respond in this exact format:
**Issue:** <one line>
**First-Aid Steps:**
- <step>
- <step>
**When to Seek Help:** <one or two lines>
**Disclaimer:** This is general first-aid information taken from the provided manual. It is not medical advice.\
"""

# ── Fallback message (no matching data found) ─────────────────────────────────
# Returned immediately when the retriever finds no relevant chunks,
# so the LLM is NEVER invoked without grounding context.
_NO_DATA_RESPONSE = "No verified first-aid information found in dataset."


def get_response(symptoms: str) -> str:
    """
    Retrieve relevant dataset chunks for *symptoms* and ask the LLM to
    answer strictly within that content.

    Guard: if the retriever returns nothing (no chunk scored > 0),
    the LLM is NOT called — _NO_DATA_RESPONSE is returned immediately.
    This ensures the LLM can never answer from outside knowledge.
    """
    context = retrieve(symptoms)

    # ── Hard gate: no dataset content → no LLM call ───────────────────────────
    if not context or not context.strip():
        return _NO_DATA_RESPONSE

    # Build a user message that makes the grounding boundary completely explicit
    user_message = (
        "You must only answer using the provided first-aid manual content below. "
        "Do not add outside knowledge.\n\n"
        f"--- BEGIN MANUAL CONTENT ---\n{context.strip()}\n--- END MANUAL CONTENT ---\n\n"
        f"Patient symptoms: {symptoms}"
    )

    resp = _get_client().chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": _SYSTEM},
            {"role": "user",   "content": user_message},
        ],
        max_tokens=300,
        temperature=0,          # deterministic — no hallucination drift
    )
    return resp.choices[0].message.content
