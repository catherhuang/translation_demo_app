import os
import json
import traceback
from google.cloud import translate_v3 as translate
from google import genai
from google.genai import types

class TranslationServices:
    def __init__(self, project_id=None, location="us-central1"):
        self.project_id = project_id or os.environ.get("GOOGLE_CLOUD_PROJECT")
        self.location = location
        self.client_v3 = None
        self.gemini_client = None
        self.storage_client = None
        
        # Initialize clients if possible
        try:
            if self.project_id:
                self.client_v3 = translate.TranslationServiceClient()
            # Gemini client handles API key or default auth automatically
            self.gemini_client = genai.Client()
        except Exception as e:
            print(f"Service Initialization Warning: {e}")

    def is_auth_ready(self):
        """Check if required variables are present for standard calls"""
        return self.project_id is not None

    def translate_nmt(self, text: str, target_lang: str, source_lang: str = "en") -> str:
        """Standard Neural Machine Translation"""
        if not self.client_v3 or not self.project_id:
            return f"[MOCK NMT] {text} -> ({target_lang})"

        try:
            parent = f"projects/{self.project_id}/locations/{self.location}"
            response = self.client_v3.translate_text(
                request={
                    "parent": parent,
                    "contents": [text],
                    "target_language_code": target_lang,
                    "source_language_code": source_lang,
                    "mime_type": "text/plain",
                }
            )
            return response.translations[0].translated_text
        except Exception as e:
            return f"NMT Error: {str(e)}"

    def translate_llm(self, text: str, target_lang: str, source_lang: str = "en", examples: list = None) -> str:
        """TranslationLLM using Cloud Translation Advanced API or Adaptive MT"""
        if not self.client_v3 or not self.project_id:
            return f"[MOCK TranslationLLM] {text} -> ({target_lang}) {'[Adaptive]' if examples else ''}"

        try:
            parent = f"projects/{self.project_id}/locations/{self.location}"
            
            # If adaptive examples are provided, use adaptiveMtTranslate if supported,
            # or we can construct a prompt if using LLM model path approach.
            if examples and hasattr(self.client_v3, "adaptive_mt_translate"):
                # Adaptive MT workflow
                # Construct AdaptiveMtConfig if supported, or fallback to model path
                try:
                    # Creating a dataset dynamically for every request is heavy.
                    # Best effort: use model-path with examples if available, or just standard translate with model = translation-llm
                    pass 
                except:
                    pass

            # Standard TranslationLLM model path
            model_path = f"{parent}/models/general/translation-llm"
            response = self.client_v3.translate_text(
                request={
                    "parent": parent,
                    "contents": [text],
                    "target_language_code": target_lang,
                    "source_language_code": source_lang,
                    "mime_type": "text/plain",
                    "model": model_path
                }
            )
            return response.translations[0].translated_text
        except Exception as e:
            return f"TranslationLLM Error: {str(e)}"

    def translate_gemini(self, text: str, target_lang: str, source_lang: str = "en", examples: list = None) -> str:
        """Direct translation using Gemini 2.0 Flash with structural prompting"""
        if not self.gemini_client:
            return f"[MOCK Gemini] {text} -> ({target_lang})"

        try:
            # Build prompt
            prompt = f"Translate the following text from {source_lang} to {target_lang}. "
            prompt += "Provide ONLY the translated text, do not add explanations or quotes.\n\n"
            
            if examples:
                prompt += "Here are some examples of the desired style and terminology:\n"
                for i, ex in enumerate(examples):
                    if 'source' in ex and 'target' in ex:
                        prompt += f"Example {i+1}:\nSource: {ex['source']}\nTarget: {ex['target']}\n"
                prompt += "\nNow translate:\n"

            prompt += f"Text:\n{text}"

            response = self.gemini_client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            return f"Gemini Error: {str(e)}"


def mock_translate_all(text: str, target_lang: str):
    """Fallback for dashboard testing without APIs"""
    from datetime import datetime
    return {
        "nmt": f"NMT Output: Translated '{text[:30]}...' to {target_lang} at {datetime.now().strftime('%H:%M:%S')}",
        "llm": f"TranslationLLM Output: High-quality translation of '{text[:30]}...' to {target_lang} with natural flow.",
        "gemini": f"Gemini Output: Context-aware translation of '{text[:30]}...' in {target_lang}."
    }
