import io
import os
import streamlit as st
from pypdf import PdfReader
import speech_recognition as sr
from google import genai

st.set_page_config(page_title="AI Student Study Assistant", page_icon="🎓", layout="wide")

api_key = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", ""))
if not api_key:
    st.error("GEMINI_API_KEY missing hai. Streamlit Cloud > Settings > Secrets mein add karein.")
    st.stop()

client = genai.Client(api_key=api_key)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pdf_text" not in st.session_state:
    st.session_state.pdf_text = ""

with st.sidebar:
    st.title("🎓 Study Controls")
    if st.button("Nayi Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    uploaded_pdfs = st.file_uploader("PDF Notes Upload Karein", type=["pdf"], accept_multiple_files=True)
    if st.button("Process PDFs", use_container_width=True) and uploaded_pdfs:
        extracted = []
        for pdf in uploaded_pdfs:
            reader = PdfReader(pdf)
            for page in reader.pages:
                txt = page.extract_text() or ""
                extracted.append(txt)
        st.session_state.pdf_text = "\n".join(extracted)[:12000]
        st.success(f"{len(uploaded_pdfs)} PDF process ho gayi!")

    audio_file = st.file_uploader("Voice Question (.wav)", type=["wav"])
    voice_prompt = ""
    if audio_file is not None:
        recognizer = sr.Recognizer()
        try:
            with sr.AudioFile(io.BytesIO(audio_file.read())) as source:
                audio_data = recognizer.record(source)
            voice_prompt = recognizer.recognize_google(audio_data)
            st.info(f"Sunay gaya sawal: {voice_prompt}")
        except Exception as e:
            st.warning(f"Voice transcribe nahi ho saki: {e}")

st.title("📚 AI Student Study Assistant")
st.caption("Fatima Qamar | BSSE51F25S042")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

typed_prompt = st.chat_input("Apna study sawal poochein...")
prompt = typed_prompt or voice_prompt

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    context_part = ""
    if st.session_state.pdf_text:
        context_part = f"\n\nPDF Notes Context:\n{st.session_state.pdf_text}\n"

    history_text = "\n".join(
        [f"{m['role'].capitalize()}: {m['content']}" for m in st.session_state.messages[-6:]]
    )

    final_prompt = (
        "Tum aik helpful AI Student Study Assistant ho. Simple, clear aur student-friendly jawab do."
        f"{context_part}\nConversation:\n{history_text}\nAssistant:"
    )

    with st.chat_message("assistant"):
        with st.spinner("Soch raha hoon..."):
            try:
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=final_prompt,
                )
                reply = response.text or "Jawab generate nahi ho saka."
            except Exception as e:
                reply = f"API Error: {e}"
        st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})