# module 6.4
from langgraph.graph import StateGraph, START
from typing import TypedDict, Annotated
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
import requests
from dotenv import load_dotenv
import os
import sqlite3

load_dotenv()

gemini_key = os.getenv('gemini_key')

# loading the model
model = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    api_key=gemini_key
)


# 3. Setting up Tools
search_tool = DuckDuckGoSearchRun()


@tool
def calculate_tool(first_num: int, second_num: int, operation: str) -> int:
    """Perform a basic arithmetic operation on two numbers.
    Supported operations: add, sub, mul, div"""
    try:
        if operation == "add":
            result = first_num + second_num
        elif operation == "sub":
            result = first_num - second_num
        elif operation == "mul":
            result = first_num * second_num
        elif operation == "div":
            if second_num == 0:
                return {"error": "Division by zero is not allowed"}
            result = first_num / second_num
        else:
            return {"error": f"Unsupported operation '{operation}'"}

        return {"first_num": first_num, "second_num": second_num, "operation": operation, "result": result}
    except Exception as e:
        return {"error": str(e)}


@tool
def get_stock_price(symbol: str) -> dict:
    """
    Fetch latest stock price for a given symbol (e.g. 'AAPL', 'TSLA')
    using Alpha Vantage with API key in the URL.
    """
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=RTYFHPJJ5FZIVVUV"
    r = requests.get(url)
    return r.json()


# 4. making the tool list
tools = [search_tool, calculate_tool, get_stock_price]

# 5. making the llm tool aware

llm_with_tools = model.bind_tools(tools)


# making the state


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


conn = sqlite3.connect(database='chatbot.db', check_same_thread=False)

# making the checkpointer object for persistance
checkpointer = SqliteSaver(conn=conn)

# making the graph object
graph = StateGraph(ChatState)

# making the chat function


def chat(state: ChatState):
    """LLM node that may answer or request a tool call."""
    response = llm_with_tools.invoke(state['messages'])

    return {'messages': [response]}


tool_node = ToolNode(tools)


# 7. adding the nodes
graph.add_node('chat_node', chat)
graph.add_node('tools', tool_node)

# 8. adding the edges
graph.add_edge(START, 'chat_node')
graph.add_conditional_edges('chat_node', tools_condition)
graph.add_edge('tools', 'chat_node')

chatbot = graph.compile(checkpointer=checkpointer)

# making the config variable
config = {'configurable': {'thread_id': 'thread_1'}}

# compiling the workflow
chatbot = graph.compile(checkpointer=checkpointer)

# extracting no. of thread in the db


def retreive_all_threads():
    all_threads = set()
    for checkpoint in checkpointer.list(None):
        # this list function gives checkpoints either all of the checkpoints in
        #  the db or the checkpoints corresponding to a particular thread
        all_threads.add(checkpoint.config['configurable']['thread_id'])

    return list(all_threads)


"""
initial_state = {
        'messages': [
            HumanMessage(content='Where is sansad bhawan')
        ]
    }

response = chatbot.invoke(initial_state, config=config)

print(response)


for message_chunks, metadata in chatbot.stream(
        {'messages': [
        HumanMessage(content='What is the recipe of making pasta')]},
        config=config, stream_mode='messages'):
    if message_chunks.content:
        print(message_chunks.content, end=" ", flush=True)
"""
