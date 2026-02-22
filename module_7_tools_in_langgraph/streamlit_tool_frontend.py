# module 6.4
import streamlit as st
from langgraph_tool_backend import chatbot, retreive_all_threads
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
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


# ============================= Title ========================================
st.title('Langgraph Bot')

# ============================= Session Setup ================================
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()

if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = retreive_all_threads()

add_thread(st.session_state['thread_id'])


# ============================= Sidebar ======================================

st.sidebar.title('Langgraph Chatbot')

if st.sidebar.button('New Chat'):
    reset_chat()
    st.rerun()

st.sidebar.header('My Conversations')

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


user_input = st.chat_input('Type Here...')

# ============================= Main UI =======================================


for messages in st.session_state['message_history']:
    with st.chat_message(messages['role']):
        st.text(messages['content'])

if user_input:
    st.session_state['message_history'].append(
        {'role': 'user', 'content': user_input}
        )
    with st.chat_message('user'):
        st.write(user_input)

    config = {'configurable': {'thread_id': st.session_state['thread_id']},
              'metadata': {'thread_id': st.session_state['thread_id']},
              'run_name': 'chat-turn'}

    with st.chat_message('assistant'):

        status_holder = {'box': None}
        # this is the normal config variable
        # config = {'configurable': {'thread_id': st.session_state['thread_id']}}

        # this is the new config variable to give to chatbot.invoke/stream
        # for using the observability in LangSmith

        def ai_only_stream():
            for message_chunks, metadata in chatbot.stream(
                    {'messages': HumanMessage(
                        content=user_input)}, config=config,
                    stream_mode='messages'):
                    if isinstance(message_chunks, ToolMessage):
                        tool_name = getattr(message_chunks, "name", "tool")
                        if status_holder['box'] is None:
                                status_holder['box'] = st.status(
                                    f"🔧 Using `{tool_name}` …", expanded=True
                                )
                        else:
                                status_holder['box'].update(
                                    label=f"🔧 Using `{tool_name}` …",
                                    state="running",
                                    expanded=True,
                                )
                    if isinstance(message_chunks, AIMessage):
                        yield message_chunks.content

        ai_message = st.write_stream(ai_only_stream())

        # Finalize only if a tool was actually used
        if status_holder["box"] is not None:
            status_holder["box"].update(
                label="✅ Tool finished", state="complete", expanded=False
            )

        st.session_state['message_history'].append({'role': 'assistant',
                                                    'content': ai_message})
