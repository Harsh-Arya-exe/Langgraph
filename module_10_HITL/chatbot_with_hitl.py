from langgraph.graph import StateGraph, START, END
from langchain_groq import ChatGroq
import os
from dotenv import load_dotenv
from langgraph.checkpoint.memory import MemorySaver
from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages
from langchain_core.tools import tool
import requests
from langgraph.types import interrupt, Command
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.prebuilt import ToolNode, tools_condition

load_dotenv()
groq_key = os.getenv('GROQ_API_KEY')


# -------------------
# 1. LLM + embeddings
# -------------------
llm = ChatGroq(
    groq_api_key=groq_key,
    model="llama-3.1-8b-instant"
)


@tool
def get_stock_price(symbol: str) -> dict:
    """
    Fetch latest stock price for a given symbol (e.g. 'AAPL', 'TSLA')
    using Alpha Vantage with API key in the URL.
    """
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey=RTYFHPJJ5FZIVVUV"
    r = requests.get(url)
    return r.json()


@tool
def purchase_stock(symbol: str, quantity: int):
    """
    Simulate purchasing a stock by returning a confirmation message.

    HUMAN-IN-THE-LOOP:
        - Before executing the purchase, ask the user for confirmation.
        - If the user confirms, proceed with the purchase and return a success message.
        - If the user declines, return a cancellation message.
        - Handle unexpected inputs gracefully by asking the user to respond with 'yes' or 'no'.
    """
    decision = interrupt(f"Purchasing {quantity} shares of {symbol}. Confirm? (yes/no)")

    if isinstance(decision, str) and decision.lower() == "yes":
        return {
            "status": "success",
            "message":  f"Purchased {quantity} shares of {symbol}.",
            "symbol": symbol,
            "quantity": quantity
        }

    else:
        return {
            "status": "cancelled",
            "message": f"Purchase of {quantity} shares of {symbol} cancelled.",
            "symbol": symbol,
            "quantity": quantity
        }


class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


tools = [get_stock_price, purchase_stock]
llm_with_tools = llm.bind_tools(tools)


def chat_node(state: ChatState) -> ChatState:
    response = llm_with_tools.invoke(state['messages'])
    return {"messages": [response]}


tool_node = ToolNode(tools)


memory = MemorySaver()


graph = StateGraph(ChatState)

graph.add_node('chat_node', chat_node)
graph.add_node('tools', tool_node)

graph.add_edge(START, 'chat_node')
graph.add_conditional_edges('chat_node', tools_condition)
graph.add_edge('tools', 'chat_node')

chatbot = graph.compile(checkpointer=memory)


if __name__ == '__main__':

    thread_id = "chat1"

    while True:

        user_input = input("User: ")
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break

        state = {'messages': [HumanMessage(content=user_input)]}

        result = chatbot.invoke(state, config={'configurable': {'thread_id': thread_id}})

        interrupts = result.get('__interrupt__', [])

        if interrupts:
            prompt_to_human = interrupts[0].value
            decision = input("Your decision: ").strip().lower()

            result = chatbot.invoke(
                Command(resume=decision),
                config={'configurable': {'thread_id': thread_id}}
            )

        messages = result['messages']
        last_message = messages[-1]
        print(f"AI: {last_message.content}")
