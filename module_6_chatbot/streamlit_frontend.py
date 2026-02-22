# module 6.1
import streamlit as st
from langgraph_backend import chatbot, config
from langchain_core.messages import HumanMessage

if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

for messages in st.session_state['message_history']:
    with st.chat_message(messages['role']):
        st.text(messages['content'])

user_input = st.chat_input('Type Here...')

if user_input:
    st.session_state['message_history'].append(
        {'role': 'user', 'content': user_input}
        )
    with st.chat_message('user'):
        st.text(user_input)

    response = chatbot.invoke({'messages': [
        HumanMessage(content=user_input)
    ]}, config=config)

    final_response = response['messages'][-1].content

    st.session_state['message_history'].append(
        {'role': 'assistant', 'content': final_response}
        )
    with st.chat_message('assistant'):
        st.text(final_response)
