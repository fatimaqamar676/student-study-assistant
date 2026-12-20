import os
import tempfile
import ollama
import streamlit as st
from pypdf import PdfReader
from faster_whisper import WhisperModel

st.set_page_config(page_title="Student Study Assistant", page_icon="📚", layout="wide")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pdf_context" not in st.session_state:
    st.session_state.pdf_context = ""
if "last_audio" not in st.session_state:
    st.session_state.last_audio = None


@st.cache_resource
def load_whisper():
    return WhisperModel("base", device="cpu", compute_type="int8")


def ask(question: str, pdf_text: str = "") -> str:
    msgs = [
        {
            "role": "system",
            "content": "You are a helpful Student Study Assistant. Explain clearly with simple examples.",
        }
    ]
    if pdf_text:
        msgs.append({
            "role": "system",
            "content": f"Answer using these uploaded PDF notes:\n{pdf_text}",
        })
    for m in st.session_state.messages:
        msgs.append({"role": m["role"], "content": m["content"]})
    msgs.append({"role": "user", "content": question})

    res = ollama.chat(model="qwen2.5:3b", messages=msgs)
    return res["message"]["content"]


# --- Sidebar ---
with st.sidebar:
    if st.button("➕ Nayi chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_audio = None
        st.rerun()

    st.markdown("### 📄 PDFs")
    files = st.file_uploader("PDF upload karo", type=["pdf"], accept_multiple_files=True)
    if st.button("PDFs process karo", use_container_width=True):
        if files:
            all_text = ""
            for f in files:
                reader = PdfReader(f)
                for page in reader.pages:
                    all_text += (page.extract_text() or "") + "\n"
            st.session_state.pdf_context = all_text[:12000]
            st.success("PDFs process ho gayi hain!")
        else:
            st.warning("Pehle PDF upload karo.")

    voice_reply = st.checkbox("🔊 Jawab bol kar sunao", value=False)

# --- Main Screen ---
st.title("📚 Student Study Assistant")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

q = ""

import speech_recognition as sr

audio = st.audio_input("Ya bol kar poocho")
if audio is not None:
    data = audio.getvalue()
    if data != st.session_state.last_audio:
        st.session_state.last_audio = data
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
                tmp.write(data)
                tmp_path = tmp.name

            recognizer = sr.Recognizer()
            with sr.AudioFile(tmp_path) as source:
                audio_data = recognizer.record(source)

            try:
                q = recognizer.recognize_sphinx(audio_data).strip()
            except Exception:
                q = recognizer.recognize_google(audio_data).strip()
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

typed = st.chat_input("Apna sawal likho...")
if typed:
    q = typed

if q:
    st.session_state.messages.append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.write(q)

    with st.chat_message("assistant"):
        with st.spinner("Soch raha hoon..."):
            a = ask(q, st.session_state.pdf_context)
            st.write(a)
            if voice_reply:
                try:
                    import pyttsx3
                    engine = pyttsx3.init()
                    engine.say(a[:500])
                    engine.runAndWait()
                except Exception as e:
                    st.error(f"Voice playback error: {e}")

    st.session_state.messages.append({"role": "assistant", "content": a})