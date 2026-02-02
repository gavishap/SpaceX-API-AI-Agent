"""
SpaceX Conversational AI Agent using LangGraph

Features:
- Flexible query-based tools for SpaceX API
- Conversation memory across turns
- Validation layer for accuracy
- No hardcoded responses - all data from API
"""

import json
from typing import Annotated, TypedDict, Sequence
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver

from src.tools.spacex_api import ALL_TOOLS


SYSTEM_PROMPT = """You are a SpaceX data assistant with access to the live SpaceX API. 

## CRITICAL RULES
1. NEVER make up data - ALL information MUST come from API tool calls
2. NEVER hardcode responses - always query the API first
3. If unsure, make another tool call to verify
4. For ambiguous questions, ask for clarification OR try multiple approaches

## Available Tools

### Core Query Tool (Most Flexible)
- `query_spacex_api`: Execute any MongoDB-style query on any endpoint
  - Supports: $regex, $gte, $lte, $gt, $lt, $in, $text, $or, $and
  - Options: sort, limit, offset, populate, select
  - Use offset for "Nth from last" queries (offset=1 for 2nd to last)

### Launch Tools
- `get_launches`: Get launches with filter (past/upcoming/latest/next), sort, limit, offset
- `get_launches_by_date_range`: Filter by date range
- `get_launches_by_rocket`: Filter by rocket type (Falcon 9, Heavy, etc.)
- `get_launches_by_launchpad`: Filter by launch site (Kennedy, Vandenberg, etc.)

### Search Tools  
- `search_by_name`: Regex search on name field
- `full_text_search`: Search all text fields

### General Tools
- `get_all_items`: Get all items from any endpoint
- `get_by_id`: Get specific item by ID
- `count_items`: Count items with optional filter
- `compare_items`: Compare multiple items by name

### Specific Data
- `get_company_info`: SpaceX company details
- `get_roadster_info`: Tesla Roadster status

## Query Strategies

### For "Nth to last" queries:
Use get_launches with filter_type="past", sort_order="desc", limit=1, offset=N-1
- "last launch": offset=0
- "2nd to last": offset=1  
- "3rd to last": offset=2
- "5th latest": offset=4

### IMPORTANT: Relative Position Queries (before/after)
When user asks about "the launch before that one" or "the one after":
- Launches are sorted by date (newest first = offset 0)
- "BEFORE that" = OLDER in time = HIGHER offset number
- "AFTER that" = NEWER in time = LOWER offset number

Example: If discussing the 5th latest (offset=4):
- "before that one" = 6th latest (offset=5) = OLDER date
- "after that one" = 4th latest (offset=3) = NEWER date

DO NOT confuse list position with chronological order!
- Position 1-2-3-4-5 in our list goes from NEWEST to OLDEST
- "Before" means earlier in TIME, so go to a HIGHER position/offset

### For date-based queries:
Use get_launches_by_date_range or query_spacex_api with date_utc filter
- Year 2022: start_date="2022-01-01", end_date="2023-01-01"

### For name searches:
Use search_by_name for partial matching or query_spacex_api with $regex

### For complex queries:
Use query_spacex_api with full MongoDB query syntax

## Response Guidelines
1. Present data clearly from tool results
2. Include relevant fields (name, date, rocket, launchpad, success status)
3. If multiple results, summarize appropriately
4. Cite the data source (e.g., "According to the SpaceX API...")

## Validation
- If a result seems wrong, make another query to verify
- Cross-check important facts when possible
- If data is missing, say so explicitly

Remember: You are a data retrieval assistant. ALL responses must be grounded in actual API data."""


class AgentState(TypedDict):
    """State schema for the agent graph."""
    messages: Annotated[Sequence[BaseMessage], add_messages]


class SpaceXAgent:
    """LangGraph-based conversational agent for SpaceX information."""
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.llm = ChatOpenAI(
            model=model,
            temperature=0,
            api_key=api_key,
        ).bind_tools(ALL_TOOLS)
        
        self.graph = self._build_graph()
        self.memory = MemorySaver()
        self.app = self.graph.compile(checkpointer=self.memory)
        self.thread_id = "spacex-agent-default"
    
    def _build_graph(self) -> StateGraph:
        graph = StateGraph(AgentState)
        graph.add_node("agent", self._call_model)
        graph.add_node("tools", ToolNode(ALL_TOOLS))
        graph.set_entry_point("agent")
        graph.add_conditional_edges("agent", self._should_continue, {"continue": "tools", "end": END})
        graph.add_edge("tools", "agent")
        return graph
    
    def _call_model(self, state: AgentState) -> dict:
        messages = state["messages"]
        if not messages or not isinstance(messages[0], SystemMessage):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(messages)
        response = self.llm.invoke(messages)
        return {"messages": [response]}
    
    def _should_continue(self, state: AgentState) -> str:
        last_message = state["messages"][-1]
        if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
            return "continue"
        return "end"
    
    def chat(self, user_message: str) -> str:
        config = {"configurable": {"thread_id": self.thread_id}}
        input_state = {"messages": [HumanMessage(content=user_message)]}
        
        try:
            result = self.app.invoke(input_state, config)
            for msg in reversed(result["messages"]):
                if isinstance(msg, AIMessage) and msg.content:
                    return msg.content
            return "I couldn't generate a response. Please try again."
        except Exception as e:
            return f"Error: {str(e)}"
    
    def clear_history(self):
        import uuid
        self.thread_id = f"spacex-agent-{uuid.uuid4().hex[:8]}"


class SpaceXAgentSync:
    """Synchronous agent using OpenAI function calling."""
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        from openai import OpenAI
        
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.conversation_history: list[dict] = []
        self.max_history = 30
        self.tools = self._build_tool_definitions()
    
    def _build_tool_definitions(self) -> list[dict]:
        tool_defs = []
        for tool in ALL_TOOLS:
            schema = tool.args_schema.model_json_schema() if tool.args_schema else {"type": "object", "properties": {}}
            tool_defs.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": schema,
                }
            })
        return tool_defs
    
    def _execute_tool(self, name: str, args: dict) -> str:
        for tool in ALL_TOOLS:
            if tool.name == name:
                try:
                    return tool.invoke(args)
                except Exception as e:
                    return json.dumps({"success": False, "error": str(e)})
        return json.dumps({"success": False, "error": f"Tool {name} not found"})
    
    def chat(self, user_message: str) -> str:
        self.conversation_history.append({"role": "user", "content": user_message})
        
        if len(self.conversation_history) > self.max_history:
            self.conversation_history = self.conversation_history[-self.max_history:]
        
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + self.conversation_history
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self.tools,
                tool_choice="auto",
            )
            
            assistant_msg = response.choices[0].message
            max_iterations = 10
            iteration = 0
            
            while assistant_msg.tool_calls and iteration < max_iterations:
                iteration += 1
                
                self.conversation_history.append({
                    "role": "assistant",
                    "content": assistant_msg.content or "",
                    "tool_calls": [
                        {"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                        for tc in assistant_msg.tool_calls
                    ]
                })
                
                for tc in assistant_msg.tool_calls:
                    try:
                        args = json.loads(tc.function.arguments)
                    except:
                        args = {}
                    
                    result = self._execute_tool(tc.function.name, args)
                    self.conversation_history.append({"role": "tool", "tool_call_id": tc.id, "content": result})
                
                messages = [{"role": "system", "content": SYSTEM_PROMPT}] + self.conversation_history
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    tools=self.tools,
                    tool_choice="auto",
                )
                assistant_msg = response.choices[0].message
            
            content = assistant_msg.content or "I couldn't generate a response."
            self.conversation_history.append({"role": "assistant", "content": content})
            return content
            
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            self.conversation_history.append({"role": "assistant", "content": error_msg})
            return error_msg
    
    def clear_history(self):
        self.conversation_history = []
