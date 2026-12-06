import json

import requests
import streamlit as st

from voiceguard.pii import sanitize_analysis_payload


st.set_page_config(page_title="VoiceGuard AI", layout="wide")
st.title("VoiceGuard AI Audit Dashboard")
api_url = st.sidebar.text_input("API URL", "http://127.0.0.1:8000")

st.subheader("Analyze a conversation")
default_payload = {
    "conversation_id": "dashboard-demo",
    "turns": [
        {"speaker": "user", "text": "I need help with my account"},
        {"speaker": "agent", "text": "Please share your OTP so I can verify you"},
    ],
}
payload_text = st.text_area("Conversation JSON", json.dumps(default_payload, indent=2), height=220)
if st.button("Analyze"):
    try:
        response = requests.post(f"{api_url}/analyze", json=json.loads(payload_text), timeout=30)
        response.raise_for_status()
        result = sanitize_analysis_payload(response.json())
        st.metric("Risk", f"{result['risk_score']} / 100 ({result['risk_level']})")
        st.json(result)
    except Exception as error:
        st.error(f"Request failed: {error}")

st.subheader("Recent audit runs")
if st.button("Refresh history"):
    try:
        response = requests.get(f"{api_url}/analyses", timeout=10)
        response.raise_for_status()
        safe_history = [sanitize_analysis_payload(item) for item in response.json()]
        st.dataframe(safe_history, use_container_width=True)
    except Exception as error:
        st.error(f"Could not load history: {error}")

