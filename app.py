import os
import json
import streamlit as st
import plotly.graph_objects as go
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
from report import generate_pdf_report
from utils import extract_text
from prompts import resume_prompt, chatbot_system_prompt

load_dotenv()

# PAGE CONFIG
st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)


def load_css(path: str) -> None:
    """Inject the external stylesheet, failing gracefully if missing."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning("Stylesheet not found — the app will use default styling.")


load_css(os.path.join(os.path.dirname(__file__), "style.css"))

JOB_ROLES = [
    "Python Developer",
    "App Developer",
    "Data Scientist",
    "AI Engineer",
    "Software Engineer",
]

# SESSION STATE
defaults = {
    "analysis_done": False,
    "messages": [],
    "resume_text": "",
    "result": None,
    "job_role": JOB_ROLES[0],
}
for key, value in defaults.items():
    st.session_state.setdefault(key, value)


# HELPERS
@st.cache_resource(show_spinner=False)
def get_llm():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None
    return ChatGroq(groq_api_key=api_key, model="llama-3.3-70b-versatile", temperature=0)


def ats_gauge(score: int) -> go.Figure:
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "%", "font": {"color": "#E5E9F0", "size": 40}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#93A0B4"},
                "bar": {"color": "#818CF8"},
                "bgcolor": "rgba(0,0,0,0)",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, 40], "color": "rgba(248,113,113,0.35)"},
                    {"range": [40, 70], "color": "rgba(250,204,21,0.35)"},
                    {"range": [70, 100], "color": "rgba(52,211,153,0.35)"},
                ],
            },
        )
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": "#E5E9F0"},
        margin=dict(t=30, b=10, l=20, r=20),
        height=260,
    )
    return fig


def render_chips(items, css_class="chip"):
    if not items:
        st.caption("None detected.")
        return
    st.markdown(
        "".join(f"<span class='{css_class}'>{item}</span>" for item in items),
        unsafe_allow_html=True,
    )


def run_analysis(llm, resume_text: str, job_role: str):
    prompt = PromptTemplate(input_variables=["resume", "job_role"], template=resume_prompt)
    chain = prompt | llm
    response = chain.invoke({"resume": resume_text, "job_role": job_role})
    content = response.content.strip()

    # Guard against the model wrapping JSON in a code fence despite instructions.
    if content.startswith("```"):
        content = content.strip("`")
        content = content.replace("json\n", "", 1)

    return json.loads(content)


# HEADER

st.markdown(
    """
    <div class="app-header">
        <div class="app-title">📄 AI Resume Analyzer</div>
        <div class="app-subtitle">Get an instant ATS score, skill gap analysis, and personalized career coaching</div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.write("")


# SIDEBAR

with st.sidebar:
    st.markdown("### 📤 Upload Resume")
    uploaded_file = st.file_uploader("Upload a PDF resume", type=["pdf"], label_visibility="collapsed")

    st.markdown("### 💼 Target Role")
    job_role = st.selectbox("Target role", JOB_ROLES, label_visibility="collapsed")

    analyze = st.button("🚀 Analyze Resume", use_container_width=True)

    st.divider()
    st.markdown(
        """
        **How it works**
        1. Upload your resume (PDF)
        2. Select your target role
        3. Get an instant AI analysis
        4. Review your ATS score & gaps
        5. Chat with the AI coach for tips
        """
    )

    if not os.getenv("GROQ_API_KEY"):
        st.warning(" No `GROQ_API_KEY` found. Add one to your `.env` file to enable analysis.", icon="⚠️")


# ANALYSIS TRIGGER

if analyze:
    if uploaded_file is None:
        st.warning("Please upload a resume before analyzing.")
    else:
        llm = get_llm()
        if llm is None:
            st.error("Missing `GROQ_API_KEY`. Add it to your `.env` file and reload the app.")
        else:
            with st.spinner("Reading your resume..."):
                resume_text = extract_text(uploaded_file)

            if not resume_text:
                st.error("Couldn't extract any text from that PDF. Try a different file.")
            else:
                with st.spinner("Analyzing your resume with AI..."):
                    try:
                        result = run_analysis(llm, resume_text, job_role)
                    except (json.JSONDecodeError, ValueError):
                        st.error("The AI returned an unexpected response. Please try again.")
                        result = None

                if result is not None:
                    st.session_state.analysis_done = True
                    st.session_state.result = result
                    st.session_state.resume_text = resume_text
                    st.session_state.job_role = job_role
                    st.session_state.messages = []  # reset chat for the new resume


# DASHBOARD

if st.session_state.analysis_done and st.session_state.result:
    result = st.session_state.result
    score = result.get("ats_score", 0)
    skills = result.get("skills", [])
    missing_skills = result.get("missing_skills", [])
    suggestions = result.get("suggestions", [])
    strengths = result.get("strengths", [])
    experience_level = result.get("experience_level", "—")

    rating = "Excellent" if score >= 85 else "Good" if score >= 70 else "Needs Work"

    st.markdown("## 📊 Resume Dashboard")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(
            f"""<div class="dashboard-card">
                    <div class="card-title">ATS Score</div>
                    <div class="card-number">{score}%</div>
                </div>""",
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f"""<div class="dashboard-card">
                    <div class="card-title">Skills Found</div>
                    <div class="card-number">{len(skills)}</div>
                </div>""",
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f"""<div class="dashboard-card">
                    <div class="card-title">Skill Gaps</div>
                    <div class="card-number">{len(missing_skills)}</div>
                </div>""",
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            f"""<div class="dashboard-card">
                    <div class="card-title">Rating</div>
                    <div class="card-number">{rating}</div>
                </div>""",
            unsafe_allow_html=True,
        )

    st.write("")
    left, right = st.columns([1, 2], gap="large")

    with left:
        st.markdown("<div class='section-title'>🎯 ATS Score</div>", unsafe_allow_html=True)
        st.markdown("<div class='glass'>", unsafe_allow_html=True)
        st.plotly_chart(ats_gauge(score), use_container_width=True, config={"displayModeBar": False})
        st.caption(f"Estimated experience level: **{experience_level}**")
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div class='section-title'>🤖 AI Analysis</div>", unsafe_allow_html=True)
        st.markdown("<div class='glass'>", unsafe_allow_html=True)
        st.write(result.get("summary", "No summary available."))
        st.progress(min(max(score, 0), 100) / 100)

        if strengths:
            st.markdown("**✅ Strengths**")
            for s in strengths:
                st.markdown(f"<div class='strength-item'>{s}</div>", unsafe_allow_html=True)

        st.markdown("**💡 Suggestions**")
        for suggestion in suggestions:
            st.markdown(f"<div class='suggestion-item'>{suggestion}</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.write("")
    st.markdown("<div class='section-title'> Detected Skills</div>", unsafe_allow_html=True)
    render_chips(skills, "chip")

    st.markdown("<div class='section-title'> Skill Gaps</div>", unsafe_allow_html=True)
    render_chips(missing_skills, "chip-red")

    st.write("")
    pdf_bytes = generate_pdf_report(
        result=result,
        job_role=st.session_state.job_role,
        candidate_note=(uploaded_file.name if uploaded_file else ""),
    )
    st.download_button(
        "⬇️ Download Full Report (PDF)",
        data=pdf_bytes,
        file_name="resume_analysis_report.pdf",
        mime="application/pdf",
    )

   
    # AI CHATBOT
    st.divider()
    st.markdown("##  AI Career Coach")
    st.caption("Ask anything about your resume, ATS results, or how to improve your chances.")

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input("Ask about your resume, skills, or interview prep...")

    if question:
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        llm = get_llm()
        with st.chat_message("assistant"):
            if llm is None:
                answer_text = "I can't respond right now — no `GROQ_API_KEY` is configured."
                st.markdown(answer_text)
            else:
                with st.spinner("Thinking..."):
                    system_prompt = chatbot_system_prompt.format(
                        job_role=st.session_state.job_role,
                        resume=st.session_state.resume_text,
                        analysis=json.dumps(st.session_state.result, indent=2),
                    )
                    response = llm.invoke(
                        [
                            {"role": "system", "content": system_prompt},
                            *[
                                {"role": m["role"], "content": m["content"]}
                                for m in st.session_state.messages[-8:]
                            ],
                        ]
                    )
                    answer_text = response.content
                st.markdown(answer_text)

        st.session_state.messages.append({"role": "assistant", "content": answer_text})

else:
    st.info(" Upload your resume and click **Analyze Resume** to get started.")
