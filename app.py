import streamlit as st
import os
import io
import time
from pypdf import PdfReader
from translation_services import TranslationServices, mock_translate_all

# Initialize Session State
if 'created_glossaries' not in st.session_state:
    st.session_state.created_glossaries = []
if 'created_datasets' not in st.session_state:
    st.session_state.created_datasets = []

# Page Configuration
st.set_page_config(page_title="Translation Comparison Dashboard", layout="wide", page_icon="🧬")

# Custom CSS for Rich Aesthetic
st.markdown("""
<style>
    .stApp {
        background-color: #f0f2f6;
        color: #1e252c;
    }
    .main-header {
        font-family: 'Inter', sans-serif;
        font-weight: 800;
        font-size: 2.5rem;
        background: linear-gradient(135deg, #FF6B6B 0%, #4D96FF 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 2rem;
    }
    .comparison-card {
        background-color: #1e252c;
        border-radius: 12px;
        padding: 1.5rem;
        border: 1px solid #2d3748;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        min-height: 400px;
    }
    .card-header {
        font-weight: 700;
        font-size: 1.2rem;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid;
    }
    .nmt-header { border-color: #4CAF50; color: #4CAF50; }
    .llm-header { border-color: #2196F3; color: #2196F3; }
    .gemini-header { border-color: #9C27B0; color: #9C27B0; }
    
    .stButton>button {
        background: linear-gradient(135deg, #4D96FF 0%, #FF6B6B 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 15px -3px rgba(77, 150, 255, 0.3);
    }
    
    .metric-bubble {
        background: #2d3748;
        padding: 0.2rem 0.5rem;
        border-radius: 4px;
        font-size: 0.8rem;
        color: #a0aec0;
        float: right;
    }
</style>
""", unsafe_allow_html=True)

# Application Header
st.markdown('<div class="main-header">Translation Comparison Matrix</div>', unsafe_allow_html=True)

target_lang = st.sidebar.selectbox(
    "🎯 Target Language",
    ["es", "fr", "de", "ja", "zh", "ko", "it"],
    index=0,
    format_func=lambda x: {
        "es": "Spanish (es)", "fr": "French (fr)", "de": "German (de)",
        "ja": "Japanese (ja)", "zh": "Chinese (zh)", "ko": "Korean (ko)", "it": "Italian (it)"
    }[x]
)

source_lang = st.sidebar.selectbox(
    "🌍 Source Language",
    ["en", "es", "fr", "de", "ja"],
    index=0,
    format_func=lambda x: {
        "en": "English (en)", "es": "Spanish (es)", "fr": "French (fr)", "de": "German (de)", "ja": "Japanese (ja)"
    }[x]
)

st.sidebar.markdown("---")

# Sidebar: Credentials and Configuration
with st.sidebar.expander("🔌 Configuration", expanded=False):
    project_id = st.text_input("Google Cloud Project ID", value=os.environ.get("GOOGLE_CLOUD_PROJECT", ""))
    gemini_api_key = st.text_input("Gemini API Key", value=os.environ.get("GEMINI_API_KEY", ""), type="password")

    if gemini_api_key:
        os.environ["GEMINI_API_KEY"] = gemini_api_key

    location = st.selectbox("Region/Location", ["us-central1", "global"], index=0)

# Adaptive Translation Section in Sidebar
with st.sidebar.expander("🧠 Adaptive Translation (Few-Shot)", expanded=False):
    use_adaptive = st.checkbox("Enable Few-Shot Adaptive")

    adaptive_examples = []
    if use_adaptive:
        st.caption("Provide up to 3 few-shot examples for styling:")
        for i in range(1, 4):
            with st.expander(f"Example {i}"):
                src = st.text_input(f"Source Text {i}", key=f"src_ex_{i}", placeholder="Hello general")
                tgt = st.text_input(f"Target Text {i}", key=f"tgt_ex_{i}", placeholder="¡Hola general!")
                if src and tgt:
                    adaptive_examples.append({"source": src, "target": tgt})

# Resources Section in Sidebar

# Load Translation Services
services = TranslationServices(project_id=project_id if project_id else None, location=location)

# Main Workspace
st.markdown("### 📄 Step 1: Upload Document")
uploaded_file = st.file_uploader("Upload a PDF document to begin", type=["pdf"])

extracted_text = ""
if uploaded_file is not None:
    try:
        reader = PdfReader(uploaded_file)
        # Extract text from the first few pages for demo safety
        num_pages = len(reader.pages)
        st.info(f"PDF uploaded. Pages: {num_pages}. Extracting content...")
        
        preview_text = ""
        max_pages = min(num_pages, 3) # Limit to 3 pages for quick demo comparison
        for i in range(max_pages):
            preview_text += reader.pages[i].extract_text() + "\n"
            
        extracted_text = preview_text.strip()
        
        # UI preview of extracted text
        with st.expander("🔍 View Extracted Text Preview"):
            st.text_area("Extracted Full Text", value=extracted_text, height=250, disabled=True)
            
    except Exception as e:
         st.error(f"Error reading PDF: {e}")

# Trigger Button
st.markdown("### ⚡ Step 2: Compare Models")
if st.button("🚀 Run Comparison", disabled=not extracted_text):
    
    # Check if we should use Mock Mode to prevent crashes if not set up
    is_mock = not services.is_auth_ready() or "GEMINI_API_KEY" not in os.environ and "GOOGLE_APPLICATION_CREDENTIALS" not in os.environ
    if is_mock:
        st.warning("⚠️ Running in **Mock Mode** (Credentials missing). Showing simulated side-by-side view template.")
    
    st.markdown("---")
    
    # Side-by-Side Reference Layout (Source vs Tabs)
    st.markdown('### 📄 Original Source Text')
    st.info(extracted_text)
    st.markdown("---")
    st.markdown('### 🔀 Translations')
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown('<div class="card-header nmt-header">Translation NMT <span class="metric-bubble">v2/v3</span></div>', unsafe_allow_html=True)
        with st.spinner("Translating via NMT..."):
            start_time = time.time()
            if is_mock:
                time.sleep(1)
                res = mock_translate_all(extracted_text, target_lang)["nmt"]
            else:
                res = services.translate_nmt(extracted_text, target_lang, source_lang)
            elapsed = time.time() - start_time
            st.markdown(f'<div class="metric-bubble">⏱️ {elapsed:.2f}s</div>', unsafe_allow_html=True)
            st.write(res)

    with col2:
        st.markdown('<div class="card-header llm-header">TranslationLLM <span class="metric-bubble">general/translation-llm</span></div>', unsafe_allow_html=True)
        with st.spinner("Translating via TranslationLLM..."):
            start_time = time.time()
            if is_mock:
                time.sleep(1.5)
                res = mock_translate_all(extracted_text, target_lang)["llm"]
            else:
                res = services.translate_llm(extracted_text, target_lang, source_lang, examples=adaptive_examples if use_adaptive else None)
            elapsed = time.time() - start_time
            st.markdown(f'<div class="metric-bubble">⏱️ {elapsed:.2f}s</div>', unsafe_allow_html=True)
            st.write(res)

    with col3:
        st.markdown('<div class="card-header gemini-header">Gemini 2.0 Flash <span class="metric-bubble">Generative AI</span></div>', unsafe_allow_html=True)
        with st.spinner("Translating via Gemini..."):
            start_time = time.time()
            if is_mock:
                time.sleep(1.2)
                res = mock_translate_all(extracted_text, target_lang)["gemini"]
            else:
                res = services.translate_gemini(extracted_text, target_lang, source_lang, examples=adaptive_examples if use_adaptive else None)
            elapsed = time.time() - start_time
            st.markdown(f'<div class="metric-bubble">⏱️ {elapsed:.2f}s</div>', unsafe_allow_html=True)
            st.write(res)

# Footer instructions
st.sidebar.markdown("---")
st.sidebar.info(
    "💡 **Instructions:**\n"
    "1. Set your Project ID above.\n"
    "2. Upload a PDF with some text content.\n"
    "3. Provide Adaptive Translation examples if you want to test formatting customization.\n"
    "4. Click 'Run Comparison' to view results."
)
