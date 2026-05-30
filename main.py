import streamlit as st
import PyPDF2
import io
import os
import re
from openai import OpenAI
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="centered"
)

st.markdown("<h1 style='text-align:center; color:#4CAF50;'>📄 AI Resume Analyzer</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;'>Upload your resume & get smart AI feedback</p>", unsafe_allow_html=True)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
st.write("GROQ KEY:", os.getenv("GROQ_API_KEY") is not None)

if not GROQ_API_KEY:
    st.error("❌ OpenAI API key missing")
    st.stop()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

st.markdown("## 📤 Upload Resume")

uploaded_file = st.file_uploader("Upload (PDF / TXT)", type=["pdf", "txt"])
job_role = st.text_input("🎯 Target Job Role (optional)")

analyze = st.button("🚀 Analyze Resume")

def extract_text_from_pdf(pdf_file):
    pdf_reader = PyPDF2.PdfReader(pdf_file)
    text = ""
    for page in pdf_reader.pages:
        page_text = page.extract_text()
        if page_text:
            text += page_text
    return text


def extract_text(uploaded_file):
    if uploaded_file.type == "application/pdf":
        return extract_text_from_pdf(io.BytesIO(uploaded_file.read()))
    return uploaded_file.read().decode("utf-8")


def calculate_keyword_match(resume_text, job_role):
    if not job_role:
        return 0, []

    keywords = job_role.lower().split()
    resume_words = re.findall(r"\w+", resume_text.lower())

    matched = [word for word in keywords if word in resume_words]
    score = int((len(matched) / len(keywords)) * 100)

    return score, matched

if analyze and uploaded_file:

    with st.spinner("🤖 AI is analyzing your resume..."):

        try:
            resume_text = extract_text(uploaded_file)

            if not resume_text.strip():
                st.error("❌ No readable content found")
                st.stop()

            keyword_score, matched_keywords = calculate_keyword_match(resume_text, job_role)

            prompt = f"""
Analyze this resume and give:

1. ATS Score (0-100)
2. Strengths
3. Weaknesses
4. Improvements
5. Missing keywords for {job_role if job_role else "general jobs"}

Resume:
{resume_text}
"""

            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You are an expert ATS resume reviewer."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )

            result = response.choices[0].message.content

            st.markdown("---")
            st.markdown("## 📊 Results")

            import re
            ats_match = re.search(r"\b(\d{1,3})\b", result)
            ats_score = int(ats_match.group(1)) if ats_match else 70

            st.metric("📈 ATS Score", f"{ats_score}%")

            if job_role:
                st.markdown("### 🔍 Keyword Matching")
                st.progress(keyword_score)
                st.write(f"Match Score: **{keyword_score}%**")
                st.write(f"Matched Keywords: {', '.join(matched_keywords) if matched_keywords else 'None'}")


            st.markdown("### 🤖 AI Feedback")
            st.markdown(result)

        except Exception as e:
            st.error(f"❌ Error: {str(e)}")