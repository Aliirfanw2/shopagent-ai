"""ShopAgent LangGraph definition and shared conversation memory."""

from langchain_core.messages import SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import interrupt

from app.llm import llm
from app.rag.policy_tool import search_policy
from app.tool.order_tools import add_order, cancel_order, get_order_status


tools = [get_order_status, cancel_order, add_order, search_policy]
llm_with_tools = llm.bind_tools(tools)

SYSTEM_PROMPT = """
You are a helpful customer support assistant for ShopAgent.

Use order tools for order status, cancellation, and new orders. Never invent
an order ID or order status. Use search_policy for refunds, returns, shipping,
delivery, company policies, and company rules. For policy questions, rely only
on retrieved policy information and say when the policy lacks an answer.

Use tools whenever needed. Never invent business data. Answer clearly,
politely, and concisely.
"""


def agent_node(state: MessagesState):
    """Ask the model whether to answer or call a tool."""

    response = llm_with_tools.invoke(
        [SystemMessage(content=SYSTEM_PROMPT), *state["messages"]]
    )
    return {"messages": [response]}


def human_approval_node(state: MessagesState):
    """Pause cancellation requests until a human approves or rejects them."""

    for tool_call in getattr(state["messages"][-1], "tool_calls", []):
        if tool_call["name"] != "cancel_order":
            continue

        order_id = tool_call["args"]["order_id"]
        approval = interrupt(
            {
                "action": "cancel_order",
                "order_id": order_id,
                "message": f"Customer requested cancellation of order {order_id}. Approve this cancellation?",
            }
        )
        if approval != "approved":
            return {
                "messages": [
                    {
                        "role": "tool",
                        "content": f"Cancellation of order {order_id} was not approved.",
                        "tool_call_id": tool_call["id"],
                    }
                ]
            }
    return {}


def route_after_agent(state: MessagesState):
    """Route cancellation calls through approval and other calls to tools."""

    for tool_call in getattr(state["messages"][-1], "tool_calls", []):
        if tool_call["name"] == "cancel_order":
            return "human_approval"
    return tools_condition(state)


builder = StateGraph(MessagesState)
builder.add_node("agent", agent_node)
builder.add_node("human_approval", human_approval_node)
builder.add_node("tools", ToolNode(tools))
builder.add_edge(START, "agent")
builder.add_conditional_edges("agent", route_after_agent)
builder.add_edge("human_approval", "tools")
builder.add_edge("tools", "agent")

# InMemorySaver preserves the existing thread-based short-term memory.
checkpointer = InMemorySaver()
graph = builder.compile(checkpointer=checkpointer)