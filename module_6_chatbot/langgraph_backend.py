# module 6.1
from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Annotated
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import InMemorySaver
from dotenv import load_dotenv
import os

load_dotenv()

gemini_key = os.getenv('gemini_key')

# loading the model
model = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    api_key=gemini_key
)

# making the state


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


# making the checkpointer object for persistance
checkpointer = InMemorySaver()

# making the graph object
graph = StateGraph(ChatState)

# making the chat function


def chat(state: ChatState):

    response = model.invoke(state['messages'])

    return {'messages': [response]}


# adding the nodes
graph.add_node('chat', chat)

# adding the edge
graph.add_edge(START, 'chat')
graph.add_edge('chat', END)

# making the config variable
config = {'configurable': {'thread_id': 'thread_1'}}

# compiling the workflow
chatbot = graph.compile(checkpointer=checkpointer)

"""
initial_state = {
        'messages': [
            HumanMessage(content='What is the Capital Of India?')
        ]
    }

response = chatbot.invoke(initial_state, config=config)

for message_chunks, metadata in chatbot.stream(
        {'messages': [
        HumanMessage(content='What is the recipe of making pasta')]},
        config=config, stream_mode='messages'):
    if message_chunks.content:
        print(message_chunks.content, end=" ", flush=True)
"""
