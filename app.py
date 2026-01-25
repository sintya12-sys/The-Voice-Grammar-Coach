import os
import tempfile
from pathlib import Path
import glob
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

# 1. Inisialisasi Environment & Client
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)

# 2. Inisialisasi Session State agar data tetap persistent (bertahan)
if 'transcript' not in st.session_state: st.session_state.transcript = ""
if 'optimized' not in st.session_state: st.session_state.optimized = ""
if 'explanation' not in st.session_state: st.session_state.explanation = ""

def cleanup_temporary_files():
    """Menghapus file sementara agar memori tidak congested (sesak)."""
    temp_dir = tempfile.gettempdir()
    patterns = [os.path.join(temp_dir, "tmp*.wav"), os.path.join(temp_dir, "tmp*")]
    for pattern in patterns:
        for file_path in glob.glob(pattern):
            try:
                if os.path.isfile(file_path): os.remove(file_path)
            except: pass

# Konfigurasi Halaman
st.set_page_config(page_title="Voice Grammar Coach", layout="wide", page_icon="🎙️")
cleanup_temporary_files()

# --- Custom UI Styling (Aesthetic Enhancement) ---
st.markdown("""
    <style>
    .main-title { font-size: 45px; font-weight: bold; color: #4A90E2; text-align: center; margin-bottom: 10px; }
    .sub-title { font-size: 18px; color: #666; text-align: center; margin-bottom: 30px; }
    .stButton>button { border-radius: 8px; }
    </style>
    """, unsafe_allow_html=True)

st.markdown('<p class="main-title">🎙️ The Voice Grammar Coach</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">You are going to get effective sentence and detailed grammar insights from your voice.</p>', unsafe_allow_html=True)

# --- SIDEBAR ---
with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/3444/3444437.png", width=100)
    st.title("Study Dashboard")
    st.info("💡 **Tip:** Fitur analisis hanya akan aktif jika Anda berbicara dalam Bahasa Inggris.")
    st.divider()
    if st.button("🗑️ Reset All Sessions", use_container_width=True):
        st.session_state.transcript = ""
        st.session_state.optimized = ""
        st.session_state.explanation = ""
        st.rerun()

# --- STEP 1: RECORDING ---
st.subheader("Step 1: Record Your Voice")
with st.container(border=True):
    audio_file = st.audio_input("Tekan ikon mikrofon dan mulai berbicara...")

if audio_file:
    st.audio(audio_file, format="audio/wav")
    audio_bytes = audio_file.read()
    
    # Membuat file audio sementara
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        tmp.write(audio_bytes)
        audio_path = Path(tmp.name)

    st.divider()
    col_btn = st.columns([1, 1, 1])
    
    # --- TOMBOL 1: TRANSCRIBE & LANGUAGE DETECTION ---
    if col_btn[0].button("🔍 1. Transcribe Voice", use_container_width=True, type="primary"):
        # Reset hasil lama agar tidak terjadi overlap (tumpang tindih)
        st.session_state.transcript = ""
        st.session_state.optimized = ""
        st.session_state.explanation = ""
        
        with st.status("Detecting language and transcribing...", expanded=False) as status:
            try:
                with open(audio_path, "rb") as f:
                    # Menggunakan verbose_json untuk akses ke metadata bahasa
                    response = client.audio.transcriptions.create(
                        model="whisper-1", 
                        file=f,
                        response_format="verbose_json"
                    )
                
                detected_lang = response.language.lower()
                
                # Validasi Bahasa Inggris
                if "english" in detected_lang:
                    st.session_state.transcript = response.text
                    status.update(label=f"English Detected! ({detected_lang})", state="complete")
                else:
                    st.error(f"⚠️ Bahasa terdeteksi: **{detected_lang}**. Mohon gunakan Bahasa Inggris untuk melanjutkan ke tahap analisis.")
                    status.update(label="Language validation failed.", state="error")
                    
            except Exception as e:
                st.error(f"Terjadi kesalahan: {e}")
            finally:
                if audio_path.exists(): os.unlink(audio_path)

    # Menampilkan Transkrip jika validasi sukses
    if st.session_state.transcript:
        with st.chat_message("assistant", avatar="🎙️"):
            st.write(f"**Recognized Speech:** {st.session_state.transcript}")

        # --- STEP 2: DEEP ANALYSIS (Hanya muncul jika transkrip ada) ---
        st.subheader("Step 2: Deep Analysis")
        col1, col2 = st.columns(2)

        with col1:
            if st.button("✨ 2. Optimize Sentence", use_container_width=True):
                with st.spinner("Polishing your sentence..."):
                    prompt_correction = f"""
                    Rewrite the following English sentence to be more professional, effective, and natural: '{st.session_state.transcript}'. 
                    Provide ONLY the corrected version. Do not include any introductory text.
                    """
                    res = client.chat.completions.create(
                        model="gpt-4o", 
                        messages=[{"role": "system", "content": "You are a world-class English Editor."},
                                  {"role": "user", "content": prompt_correction}]
                    )
                    st.session_state.optimized = res.choices[0].message.content
            
            if st.session_state.optimized:
                st.success("**✅ Effective Version:**")
                st.markdown(f"> {st.session_state.optimized}")

        with col2:
            if st.button("📚 3. Detailed Grammar Insight", use_container_width=True):
                with st.spinner("Analyzing grammar patterns..."):
                    prompt_explanation = f"""
                    Explain the tenses and grammar for: '{st.session_state.transcript}'.
                    Please provide the explanation in Indonesian (Bahasa Indonesia) in a friendly way. Do not include introductory text
                    Structure your response as follows:
                    1. Identify the main Tense used and the formula.
                    2. Grammatical errors (if any).
                    3. The correct rule behind it.
                    Keep it educational and clear.
                    """
                    res = client.chat.completions.create(
                        model="gpt-4o",
                        messages=[{"role": "system", "content": "You are a professional English Teacher explaining in Indonesian."},
                                  {"role": "user", "content": prompt_explanation}]
                    )
                    st.session_state.explanation = res.choices[0].message.content

            if st.session_state.explanation:
                st.warning("**📖 Grammar & Tenses Explanation:**")
                st.write(st.session_state.explanation)
else:
    st.info("Menunggu rekaman suara Anda...")