# module 6.2
import streamlit as st
from langgraph_backend import chatbot, config
from langchain_core.messages import HumanMessage


st.title('Langgraph Bot')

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
        st.write(user_input)

    with st.chat_message('assistant'):
        ai_message = st.write_stream(
            message_chunks.content for message_chunks, metadata in chatbot.
            stream(
                {'messages': HumanMessage(
                    content=user_input)}, config=config,
                stream_mode='messages'
            )
        )
        st.session_state['message_history'].append({'role': 'assistant',
                                                    'content': ai_message})
