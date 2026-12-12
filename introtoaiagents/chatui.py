import streamlit as st
import time
st.set_page_config(page_title="AI Chat Assistant", page_icon="🤖")

st.sidebar.title("🤖 AI Assistant")
st.sidebar.subheader("Chat Settings")

st.title("AI Chat Assistant")
st.subheader("Chat with your AI Agent")

if "chat_log" not in st.session_state:
    st.session_state.chat_log = []

for entry in st.session_state.chat_log:
    with st.chat_message(entry["role"]):
        st.write(entry["content"])

prompt = st.chat_input("Try asking me anything...")

if prompt: 
    st.session_state.chat_log.append({"role":"user" , "content" : prompt})

    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            time.sleep(2)
        st.write("Dummy response")
        st.session_state.chat_log.append({"role": "assistant", "content": "Dummy response"})