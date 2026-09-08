import os
import requests
import streamlit as st
from dotenv import load_dotenv

# Load from .env if present (for local use)
load_dotenv()

# First priority: .env, fallback to Streamlit/Render secrets
GROQ_API_KEY = os.getenv("GROQ_API_KEY") or st.secrets.get("GROQ_API_KEY", None)

if not GROQ_API_KEY:
    raise ValueError("🚨 GROQ_API_KEY not found! Please set it in .env or Render secrets.")


PREFERRED_GROQ_MODELS = (
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
)
GROQ_MODEL = os.getenv("GROQ_MODEL", "").strip()


def _get_available_model(headers):
    """Choose a chat-capable model exposed to the current API key."""
    response = requests.get(
        "https://api.groq.com/openai/v1/models",
        headers=headers,
        timeout=30,
    )
    response.raise_for_status()
    models = response.json().get("data", [])
    available_ids = {model.get("id") for model in models}

    if GROQ_MODEL in available_ids:
        return GROQ_MODEL

    for model in PREFERRED_GROQ_MODELS:
        if model in available_ids:
            return model

    excluded_terms = ("whisper", "guard", "safety", "embedding")
    for model_id in available_ids:
        if model_id and not any(term in model_id.lower() for term in excluded_terms):
            return model_id

    raise RuntimeError("No chat-capable Groq model is available for this API key.")


def query_groq(prompt, language="Hindi"):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": f"You are a helpful assistant who explains content in {language}."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 1000
    }

    try:
        data["model"] = _get_available_model(headers)
        response = requests.post(url, headers=headers, json=data, timeout=60)
        res_json = response.json()
    except requests.RequestException as exc:
        st.error(f"Groq request failed: {exc}")
        return None
    except (ValueError, RuntimeError) as exc:
        st.error(f"Groq model discovery failed: {exc}")
        return None

    if "choices" in res_json:
        return res_json["choices"][0]["message"]["content"]

    error = res_json.get("error", {})
    st.error(f"Groq API Error: {error.get('message', 'Unknown error')}")
    return None