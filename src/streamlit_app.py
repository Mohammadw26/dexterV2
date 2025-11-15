"""Streamlit frontend for DexterV2"""
import sys
import os

# Add project root to Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import streamlit as st
import requests
from src.config import settings

# Page configuration
st.set_page_config(
    page_title="Dexter – Kubernetes AI Assistant",
    page_icon="🧠",
    layout="wide",
)

# Modern CSS Styling
st.markdown(
    """
<style>
/* Remove default padding */
.main > div {
    padding-top: 2rem;
}

/* Card container */
.card {
    background: #ffffff10;
    backdrop-filter: blur(10px);
    border-radius: 14px;
    padding: 1.2rem 1.5rem;
    border: 1px solid rgba(255,255,255,0.08);
    margin-bottom: 1.2rem;
}

/* For tables */
table {
    border-collapse: collapse;
    width: 100%;
    margin: 0.5rem 0;
}
th, td {
    border: 1px solid #eaeaea;
    padding: 8px;
    text-align: center;
}
th {
    background: #2c3e50;
    color: #ffffff;
    font-weight: 600;
    padding: 12px;
}
.status-ok {
    background-color: #e6f4ea;
    color: #1e7f38;
}
.status-warn {
    background-color: #fff8e1;
    color: #b8860b;
}
.status-bad {
    background-color: #fdecea;
    color: #b71c1c;
}
</style>
""",
    unsafe_allow_html=True,
)

# Title
st.markdown("<h1 style='text-align:center;'>🧠 Dexter</h1>", unsafe_allow_html=True)
st.markdown(
    "<p style='text-align:center;font-size:18px;color:#999;'>Kubernetes Environment AI Assistant</p>",
    unsafe_allow_html=True,
)
st.write("---")

# Get API port from environment or settings
api_port = int(os.environ.get("API_PORT", settings.api_port))
api_base_url = f"http://{settings.api_host}:{api_port}"

# Chat interface
if "messages" not in st.session_state:
    st.session_state["messages"] = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

user_prompt = st.chat_input("Ask Dexter anything about your environments...")

if user_prompt:
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    # Backend call
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                # Prepare conversation history (last 10 messages for context)
                conversation_history = []
                if len(st.session_state.messages) > 0:
                    # Get last 10 messages (5 user + 5 assistant pairs)
                    recent_messages = st.session_state.messages[-10:]
                    conversation_history = [
                        {"role": msg["role"], "content": msg["content"]}
                        for msg in recent_messages
                    ]
                
                response = requests.post(
                    f"{api_base_url}/agent/query",
                    json={
                        "query": user_prompt,
                        "context": {"conversation_history": conversation_history}
                    },
                    timeout=120,
                )
                response.raise_for_status()
                result = response.json()
                
                summary = result.get("summary", "")
                sections = result.get("sections", {})
                raw = result.get("raw", {})
                
                # Display AI output
                st.markdown("### 🧠 Summary")
                
                # Check if summary contains markdown tables and render them properly
                if "|" in summary and "---" in summary:
                    # Contains markdown table - render it properly
                    st.markdown(summary)
                else:
                    # Regular text - use card styling
                    st.markdown(f"<div class='card'>{summary}</div>", unsafe_allow_html=True)
                
                # Render tables/sections if available
                for section_title, html_table in sections.items():
                    st.markdown(f"### 📌 {section_title}")
                    if isinstance(html_table, str) and "|" in html_table:
                        # Markdown table
                        st.markdown(html_table)
                    else:
                        # HTML table
                        st.markdown(
                            f"<div class='card'>{html_table}</div>",
                            unsafe_allow_html=True,
                        )
                
                # Raw data is kept for internal use but not displayed to users
                
                # Store in session state
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": summary,
                    }
                )
                
            except requests.exceptions.RequestException as e:
                st.error(f"❌ Error connecting to backend: {str(e)}")
                st.info(f"Make sure the FastAPI server is running on {api_base_url}")
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": f"Error: {str(e)}",
                    }
                )
            except ValueError as e:
                st.error(f"❌ Error parsing response: {str(e)}")
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": f"Error parsing response: {str(e)}",
                    }
                )
            except Exception as e:
                st.error(f"❌ An error occurred: {str(e)}")
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": f"Error: {str(e)}",
                    }
                )

if __name__ == "__main__":
    pass
