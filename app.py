import streamlit as st
import re
from agent import get_response

# Sentinel returned by agent.py when no dataset chunk matched the query
_NO_DATA = "No verified first-aid information found in dataset."

st.set_page_config(
    page_title="MediGuide – AI First-Aid Assistant",
    page_icon="🩺",
    layout="centered",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Syne:wght@700;800&display=swap');

/* ── Reset & Base ── */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

html, body,
[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > .main {
    font-family: 'Inter', sans-serif !important;
    background: #f0f9ff !important;  /* sky-50 — clean medical background */
    color: #0c1a2e !important;
}

[data-testid="stAppViewContainer"] > .main > .block-container {
    max-width: 720px !important;
    padding: 0 20px 80px !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

/* Hide Streamlit chrome */
#MainMenu, footer, header,
[data-testid="stDecoration"],
[data-testid="stToolbar"] {
    visibility: hidden !important;
    display: none !important;
}

/* ── Top Nav Bar ── */
.top-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 24px 0 32px;
}
.brand {
    display: flex;
    align-items: center;
    gap: 10px;
}
.brand-icon {
    width: 40px; height: 40px;
    background: linear-gradient(135deg, #0284c7, #0ea5e9); /* sky-600 → sky-500 */
    border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    font-size: 18px;
    box-shadow: 0 4px 14px rgba(2,132,199,.30);
}
.brand-name {
    font-family: 'Syne', sans-serif;
    font-size: 1.25rem;
    font-weight: 800;
    color: #1a1d2e;
    letter-spacing: -.02em;
}
.brand-tag {
    font-size: .68rem;
    font-weight: 600;
    background: #e0f2fe;  /* sky-100 */
    color: #0369a1;       /* sky-700 — 7:1 contrast on sky-100 */
    border-radius: 100px;
    padding: 2px 8px;
    letter-spacing: .04em;
    text-transform: uppercase;
    margin-top: 2px;
}

/* ── Hero ── */
.hero {
    padding: 8px 0 36px;
}
.hero-eyebrow {
    font-size: .78rem;
    font-weight: 700;
    letter-spacing: .12em;
    text-transform: uppercase;
    color: #0284c7;  /* sky-600 — healthcare trust colour */
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    gap: 8px;
}
.hero-eyebrow::before {
    content: '';
    display: inline-block;
    width: 24px; height: 2px;
    background: linear-gradient(90deg, #0284c7, #0d9488); /* sky → teal */
    border-radius: 2px;
}
.hero-title {
    font-family: 'Syne', sans-serif;
    font-size: clamp(2rem, 5vw, 3rem);
    font-weight: 800;
    line-height: 1.1;
    letter-spacing: -.03em;
    color: #1a1d2e;
    margin-bottom: 16px;
}
.hero-title span {
    background: linear-gradient(135deg, #0284c7 0%, #0d9488 100%); /* sky-600 → teal-600 */
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.hero-desc {
    font-size: 1.05rem;
    color: #64748b;
    line-height: 1.7;
    max-width: 520px;
}

/* ── Input Card ── */
.input-card {
    background: #ffffff;
    border-radius: 20px;
    padding: 28px;
    box-shadow: 0 2px 16px rgba(2,132,199,.06),
                0 1px 3px rgba(2,132,199,.04);
    border: 1px solid #bae6fd; /* sky-200 */
    margin-bottom: 20px;
}
.input-card-label {
    font-size: .82rem;
    font-weight: 700;
    color: #374151;
    letter-spacing: .04em;
    text-transform: uppercase;
    margin-bottom: 10px;
}

/* Textarea */
.stTextArea textarea {
    background: #f0f9ff !important; /* sky-50 */
    border: 1.5px solid #bae6fd !important; /* sky-200 */
    border-radius: 14px !important;
    color: #0c1a2e !important;
    font-family: 'Inter', sans-serif !important;
    font-size: .98rem !important;
    line-height: 1.65 !important;
    padding: 14px 16px !important;
    resize: none !important;
    transition: border-color .2s ease, box-shadow .2s ease !important;
}
.stTextArea textarea::placeholder { color: #94a3b8 !important; }
.stTextArea textarea:focus {
    border-color: #0284c7 !important; /* sky-600 */
    box-shadow: 0 0 0 3px rgba(2,132,199,.14) !important;
    background: #fff !important;
    outline: none !important;
}
.stTextArea label { display: none !important; }

/* ── Submit Button ── */
.stButton > button {
    width: 100% !important;
    margin-top: 14px !important;
    padding: 15px 28px !important;
    background: linear-gradient(135deg, #0284c7 0%, #0d9488 100%) !important; /* sky-600 → teal-600 */
    color: #fff !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 1rem !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 14px !important;
    cursor: pointer !important;
    letter-spacing: -.01em !important;
    transition: transform .18s ease, box-shadow .18s ease, filter .18s ease !important;
    box-shadow: 0 6px 20px rgba(2,132,199,.32) !important;
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 10px 28px rgba(2,132,199,.42) !important;
    filter: brightness(1.07) !important;
}
.stButton > button:active {
    transform: translateY(0) scale(.98) !important;
}

/* ── Spinner ── */
[data-testid="stSpinner"] { color: #0284c7 !important; }

/* ── Section divider ── */
.section-div {
    display: flex;
    align-items: center;
    gap: 14px;
    margin: 32px 0 24px;
}
.section-div-line { flex: 1; height: 1px; background: #e5e7f0; }
.section-div-label {
    font-size: .72rem;
    font-weight: 700;
    letter-spacing: .1em;
    text-transform: uppercase;
    color: #9ca3af;
    white-space: nowrap;
}

/* ── Response Cards ── */
.rcard {
    border-radius: 18px;
    padding: 22px 24px;
    margin-bottom: 14px;
    animation: fadeUp .28s ease both;
}
@keyframes fadeUp {
    from { opacity: 0; transform: translateY(12px); }
    to   { opacity: 1; transform: translateY(0); }
}

/* ── Not-found card ── */
.rcard-notfound {
    background: linear-gradient(135deg, #fafafa 0%, #f1f5f9 100%);
    border: 1.5px dashed #94a3b8;
    border-radius: 18px;
    animation: fadeUp .28s ease both;
    text-align: center;
    padding: 36px 24px;
    margin-bottom: 14px;
}
.notfound-icon { font-size: 2.4rem; margin-bottom: 12px; }
.notfound-title {
    font-size: 1.05rem;
    font-weight: 700;
    color: #374151;
    margin-bottom: 8px;
}
.notfound-desc {
    font-size: .9rem;
    color: #64748b;
    line-height: 1.65;
    max-width: 400px;
    margin: 0 auto;
}
.notfound-topics {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    justify-content: center;
    margin-top: 16px;
}
.topic-chip {
    background: #e0f2fe;
    color: #0369a1;
    border-radius: 100px;
    padding: 4px 12px;
    font-size: .78rem;
    font-weight: 600;
    border: 1px solid #bae6fd;
}

/* ── Semantic card colours (Skill.md §6: color-semantic, color-accessible-pairs) ── */
/* Issue  = emerald (health, safe, positive)   contrast 5.8:1 on #f0fdf4 bg */
/* Steps  = sky-blue (information, guidance)   contrast 4.9:1 on #f0f9ff bg */
/* Help   = amber   (caution, not alarm-red)   contrast 5.2:1 on #fffbeb bg */
.rcard-issue {
    background: linear-gradient(135deg, #f0fdf4 0%, #d1fae5 100%); /* emerald-50 → emerald-100 */
    border: 1px solid #6ee7b7;  /* emerald-300 */
    animation-delay: 0ms;
}
.rcard-steps {
    background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%); /* sky-50 → sky-100 */
    border: 1px solid #7dd3fc;  /* sky-300 */
    animation-delay: 80ms;
}
.rcard-help {
    background: linear-gradient(135deg, #fffbeb 0%, #fef3c7 100%); /* amber-50 → amber-100 */
    border: 1px solid #fcd34d;  /* amber-300 */
    animation-delay: 160ms;
}

.rcard-top {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 12px;
}
.rcard-badge {
    font-size: .68rem;
    font-weight: 800;
    letter-spacing: .1em;
    text-transform: uppercase;
    padding: 4px 10px;
    border-radius: 100px;
}
/* Badge text colours all pass 4.5:1 on their backgrounds */
.badge-issue { background: #a7f3d0; color: #065f46; }  /* emerald-200 / emerald-800 */
.badge-steps { background: #bae6fd; color: #075985; }  /* sky-200    / sky-800     */
.badge-help  { background: #fde68a; color: #78350f; }  /* amber-200  / amber-800   */

.rcard-icon { font-size: 1.2rem; }

.rcard-heading {
    font-size: 1.05rem;
    font-weight: 700;
    line-height: 1.4;
    margin-bottom: 6px;
}
.heading-issue { color: #065f46; }  /* emerald-800 */
.heading-steps { color: #075985; }  /* sky-800     */
.heading-help  { color: #78350f; }  /* amber-800   */

.rcard-body {
    font-size: .93rem;
    line-height: 1.7;
    color: #374151;
}

/* Steps list */
.step-ul { list-style: none; display: flex; flex-direction: column; gap: 7px; }
.step-ul li {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    font-size: .93rem;
    color: #374151;
    line-height: 1.6;
}
.step-dot {
    width: 20px; height: 20px;
    background: linear-gradient(135deg, #0284c7, #0d9488); /* sky → teal */
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    flex-shrink: 0;
    margin-top: 2px;
    font-size: .65rem;
    font-weight: 800;
    color: #fff;
}

/* ── Info / Error overrides ── */
[data-testid="stAlert"] {
    border-radius: 14px !important;
}

/* ── Caption ── */
[data-testid="stCaptionContainer"] {
    color: #9ca3af !important;
    font-size: .78rem !important;
    text-align: center !important;
    line-height: 1.6 !important;
    margin-top: 8px !important;
}

/* ── Markdown text ── */
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li {
    font-size: .95rem !important;
    line-height: 1.7 !important;
    color: #374151 !important;
}

/* ── Main Container ── */
/* Skill.md §5: consistent max-width, 8dp spacing, elevation-consistent */
div[data-testid="stVerticalBlock"]:has(#app-shell) {
    background: #ffffff !important;
    border-radius: 24px !important;
    border: 1px solid #bae6fd !important; /* sky-200 — ties to brand */
    padding: 48px 52px !important;
    box-shadow:
        0 2px 4px rgba(2,132,199,.04),
        0 8px 24px rgba(2,132,199,.07),
        0 24px 48px -12px rgba(13,148,136,.07) !important; /* sky + teal glow */
}

/* ── Mobile ── */
@media (max-width: 540px) {
    .hero-title { font-size: 1.8rem !important; }
    .input-card { padding: 20px !important; }
    .rcard { padding: 18px !important; }
    div[data-testid="stVerticalBlock"]:has(#app-shell) {
        padding: 28px 20px !important;
        border-radius: 16px !important;
    }
}
</style>
""", unsafe_allow_html=True)


# ── Parse helper ──────────────────────────────────────────────────────────────
def parse(raw: str) -> dict:
    def ext(tag):
        m = re.search(rf"\*\*{tag}:\*\*\s*(.*?)(?=\n\*\*|$)", raw, re.DOTALL | re.IGNORECASE)
        return m.group(1).strip() if m else ""
    return {
        "issue": ext("Issue"),
        "steps": ext("First-Aid Steps"),
        "help":  ext("When to Seek Help"),
        "disc":  ext("Disclaimer"),
    }


def build_steps(raw: str) -> str:
    items = [
        l.lstrip("-*•123456789. ").strip()
        for l in raw.splitlines() if l.strip()
    ]
    lis = "".join(
        f'<li><span class="step-dot">{i+1}</span>{item}</li>'
        for i, item in enumerate(items) if item
    )
    return f'<ul class="step-ul">{lis}</ul>'


# ── UI ────────────────────────────────────────────────────────────────────────
# Top bar — sits ABOVE the container
st.markdown("""
<div class="top-bar">
  <div class="brand">
    <div class="brand-icon">🩺</div>
    <div>
      <div class="brand-name">MediGuide</div>
      <div class="brand-tag">AI Powered</div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

# ── Everything below goes inside the container ──
with st.container():
    st.markdown('<span id="app-shell"></span>', unsafe_allow_html=True)

    # Hero
    st.markdown("""
<div class="hero">
  <div class="hero-eyebrow">First-Aid Assistant</div>
  <h1 class="hero-title">Get <span>instant guidance</span><br>when it matters most</h1>
  <p class="hero-desc">Describe your symptoms clearly and receive step-by-step first-aid instructions powered by AI — fast, safe, and reliable.</p>
</div>
""", unsafe_allow_html=True)

    # Input card
    st.markdown('<div class="input-card"><p class="input-card-label">Describe your symptoms</p>', unsafe_allow_html=True)
    symptoms = st.text_area(
        "symptoms",
        placeholder="e.g. I spilled hot coffee on my arm — it's red and stinging badly…",
        height=130,
        label_visibility="collapsed",
    )
    submit = st.button("🔍  Analyze Symptoms")
    st.markdown('</div>', unsafe_allow_html=True)

    # Output
    if submit:
        txt = symptoms.strip()
        if not txt:
            st.error("⚠️  Please describe your symptoms before submitting.")
        elif len(txt) < 10:
            st.info("💡  Add a bit more detail so we can give you accurate guidance.")
        else:
            with st.spinner("Analyzing your symptoms…"):
                try:
                    raw = get_response(txt)
                except RuntimeError as err:
                    st.error(f"⚙️  {err}")
                    st.stop()

            # ── Divider ───────────────────────────────────────────────
            st.markdown("""
            <div class="section-div">
              <div class="section-div-line"></div>
              <div class="section-div-label">Your First-Aid Report</div>
              <div class="section-div-line"></div>
            </div>
            """, unsafe_allow_html=True)

            # ── Case 2: NOT in dataset ────────────────────────────────
            if _NO_DATA in raw:
                # List topics from whatever files are loaded in data/
                from retriever import list_topics
                topics = [t.replace("_", " ").title() for t in list_topics()] or [
                    "Burns", "Cuts", "Fever", "Choking", "Fracture", "Headache"
                ]
                chips = "".join(
                    f'<span class="topic-chip">{t}</span>' for t in topics
                )
                preview = txt[:60] + ("…" if len(txt) > 60 else "")
                st.markdown(f"""
                <div class="rcard-notfound">
                  <div class="notfound-icon">🔍</div>
                  <div class="notfound-title">Not found in our dataset</div>
                  <div class="notfound-desc">
                    Your query <strong>"{preview}"</strong> did not match
                    any topic in the first-aid knowledge base.
                  </div>
                  <div class="notfound-topics">{chips}</div>
                  <div class="notfound-desc" style="margin-top:14px;">
                    Try describing your concern using one of the topics above,
                    or consult a qualified healthcare professional directly.
                  </div>
                </div>
                """, unsafe_allow_html=True)

            # ── Case 1: IN dataset — parse and render 3 cards ─────────
            else:
                p      = parse(raw)
                issue  = p["issue"] or "Condition identified — see steps below."
                steps  = p["steps"] or raw
                help_t = p["help"]
                disc   = p["disc"]

                # Card 1 — Identified Issue  (emerald)
                st.markdown(f"""
                <div class="rcard rcard-issue">
                  <div class="rcard-top">
                    <span class="rcard-badge badge-issue">Identified Issue</span>
                  </div>
                  <div class="rcard-heading heading-issue">{issue}</div>
                </div>
                """, unsafe_allow_html=True)

                # Card 2 — First-Aid Steps  (sky blue)
                st.markdown(f"""
                <div class="rcard rcard-steps">
                  <div class="rcard-top">
                    <span class="rcard-badge badge-steps">Recommended Steps</span>
                  </div>
                  <div class="rcard-body">{build_steps(steps)}</div>
                </div>
                """, unsafe_allow_html=True)

                # Card 3 — When to Seek Help  (amber)
                if help_t:
                    st.markdown(f"""
                    <div class="rcard rcard-help">
                      <div class="rcard-top">
                        <span class="rcard-badge badge-help">When to Seek Help</span>
                      </div>
                      <div class="rcard-body">{help_t}</div>
                    </div>
                    """, unsafe_allow_html=True)

                # Disclaimer caption
                if disc:
                    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
                    st.caption(f"⚕️ {disc}")


