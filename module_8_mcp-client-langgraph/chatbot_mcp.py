from langgraph.graph import StateGraph, START
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.tools import DuckDuckGoSearchRun
from typing import TypedDict,Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.tools import tool
import os
import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_groq import ChatGroq


load_dotenv()  # Load environment variables from .env file
groq_key = os.getenv('GROQ_API_KEY')
gemini_key = os.getenv('GEMINI_KEY')

llm = ChatGroq(
    groq_api_key=groq_key,
    model="llama-3.1-8b-instant"
)

client = MultiServerMCPClient(
    {
        'arith': {
            'transport': 'stdio',
            'command': r'C:\Users\harsh\AppData\Local\Programs\Python\Python312\Scripts\uv.exe',
            'args': ['--directory',
                     "D:\\mcp-math-server",
                     "run",
                     "main.py"
                     ]
        },
        "expense": {
            "url": "https://mild-aqua-baboon.fastmcp.app/mcp",
            "transport": "streamable_http"
            }
    }
)


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


async def build_graph():

    tools = await client.get_tools()

    print(tools)

    llm_with_tools = llm.bind_tools(tools)

    async def chat_node(state: ChatState):

        messages = state["messages"]
        response = await llm_with_tools.ainvoke(messages)
        return {'messages': [response]}

    tool_node = ToolNode(tools)

    # defining graph and nodes
    graph = StateGraph(ChatState)

    graph.add_node("chat_node", chat_node)
    graph.add_node("tools", tool_node)

    # defining graph connections
    graph.add_edge(START, "chat_node")
    graph.add_conditional_edges("chat_node", tools_condition)
    graph.add_edge("tools", "chat_node")

    chatbot = graph.compile()

    return chatbot


async def main():
    chatbot = await build_graph()

    result = await chatbot.ainvoke({"messages": [HumanMessage(content="Give me all my expenses for the month of November 2025, from 1st Nov to 30th Nov.")]})

    print(result['messages'][-1].content)


if __name__ == '__main__':
    asyncio.run(main())
