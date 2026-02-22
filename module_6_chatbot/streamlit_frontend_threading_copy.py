# module 6.3
import streamlit as st
from langgraph_backend import chatbot
from langchain_core.messages import HumanMessage
import uuid


# ============================= Utility Functinos ============================

def generate_thread_id():

    thread_id = uuid.uuid4()
    return thread_id


def reset_chat():
    thread_id = generate_thread_id()
    st.session_state['thread_id'] = thread_id
    add_thread(thread_id)
    st.session_state['message_history'] = []


def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)


def load_conversation(thread_id):
    state = chatbot.get_state({'configurable': {'thread_id': thread_id}})

    return state.values.get('messages', [])


def get_first_message():
    first_msg = st.session_state['message_history'][0]['content']
    st.session_state['chat_messages'].append(first_msg)
    return first_msg


# ============================= Title ========================================
st.title('Langgraph Bot')

# ============================= Session Setup ================================
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()

if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = []

if 'chat_messages' not in st.session_state:
    st.session_state['chat_messages'] = []

add_thread(st.session_state['thread_id'])


# ============================= Sidebar ======================================

st.sidebar.title('Langgraph Chatbot')

if st.sidebar.button('New Chat'):
    reset_chat()
    # st.rerun()

st.sidebar.header('My Conversations')

# st.sidebar.write(st.session_state['thread_id'])

for msg in st.session_state['chat_messages']:
    st.sidebar.button(msg)

"""
for thread in st.session_state['chat_threads'][::-1]:
    if st.sidebar.button(str(thread)):
        st.session_state['thread_id'] = thread
        result = load_conversation(thread)

        temp_msg = []
        for msg in result:
            if isinstance(msg, HumanMessage):
                role = 'user'
            else:
                role = 'assistant'
            temp_msg.append({'role': role, 'content': msg.content})

        st.session_state['message_history'] = temp_msg
"""

user_input = st.chat_input('Type Here...')

# ============================= Main UI =======================================

for messages in st.session_state['message_history']:
    with st.chat_message(messages['role']):
        st.text(messages['content'])

if user_input:

    st.session_state['message_history'].append(
        {'role': 'user', 'content': user_input}
        )

    first_msg = get_first_message()
    st.sidebar.button(first_msg)

    with st.chat_message('user'):
        st.write(user_input)

    with st.chat_message('assistant'):

        config = {'configurable': {'thread_id': st.session_state['thread_id']}}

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
