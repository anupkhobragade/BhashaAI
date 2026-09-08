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


DEFAULT_GROQ_MODEL = "llama-3.1-8b-instant"
GROQ_MODEL = os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL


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

    models_to_try = [GROQ_MODEL]
    if GROQ_MODEL != DEFAULT_GROQ_MODEL:
        models_to_try.append(DEFAULT_GROQ_MODEL)

    for model in models_to_try:
        data["model"] = model
        try:
            response = requests.post(url, headers=headers, json=data, timeout=60)
        except requests.RequestException as exc:
            st.error(f"Groq request failed: {exc}")
            return None

        try:
            res_json = response.json()
        except ValueError:
            st.error("❌ Failed to parse Groq API response.")
            st.text(response.text)
            return None

        if "choices" in res_json:
            return res_json["choices"][0]["message"]["content"]

        error = res_json.get("error", {})
        error_message = error.get("message", "Unknown error")
        model_unavailable = "does not exist" in error_message or "do not have access" in error_message
        if not model_unavailable or model == models_to_try[-1]:
            st.error(f"Groq API Error: {error_message}")
            return None

    return None