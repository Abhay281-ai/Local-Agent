"""
The agent: a tool-calling loop on top of Groq.

The model decides whether to answer directly or call a tool (search the
web, touch files, save/recall memory). Your code executes whatever it
asks for and feeds the result back, until it gives a final answer.
"""

import os
import json
from dotenv import load_dotenv

load_dotenv()


from groq import Groq

from tools.memory import save_memory, recall_memory
from tools.filesystem import list_files, read_file, create_folder, move_file, summarize_folder
from tools.web_search import search_web

load_dotenv()

client = Groq(api_key=os.environ["GROQ_API_KEY"])
MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")

SYSTEM_PROMPT = """You are a personal agent that helps with research, planning, \
building, and organizing projects and files. You have real tools: web search, \
file/folder management (sandboxed to one workspace directory), and long-term \
memory you can save to and recall from.

Use recall_memory before answering questions about past work or preferences. \
Use save_memory whenever you learn something worth remembering — a decision, \
a preference, a research finding, a project status. Use search_web for \
anything current or outside your own knowledge. Use the filesystem tools \
when the user wants files organized, inspected, or moved. \
Always tell the user plainly what you did, including which files you touched."""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "Search the web for current information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "The search query."}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_memory",
            "description": "Save a fact, decision, or finding to long-term memory.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "What to remember."},
                    "project": {"type": "string", "description": "Project name this belongs to. Default 'general'."},
                    "tag": {"type": "string", "description": "Short category, e.g. 'decision', 'finding', 'preference'."},
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "recall_memory",
            "description": "Search long-term memory for relevant past facts/findings.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "project": {"type": "string", "description": "Optionally restrict to one project."},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files and folders inside the workspace at a given path.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Path relative to the workspace root. Default '.'."}},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a text file's contents from the workspace.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_folder",
            "description": "Create a new folder inside the workspace.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string"}},
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "move_file",
            "description": "Move or rename a file/folder within the workspace.",
            "parameters": {
                "type": "object",
                "properties": {
                    "src": {"type": "string"},
                    "dest": {"type": "string"},
                },
                "required": ["src", "dest"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "summarize_folder",
            "description": "Get an overview of a folder: file counts, types, largest files.",
            "parameters": {
                "type": "object",
                "properties": {"path": {"type": "string", "description": "Default '.'."}},
            },
        },
    },
]

DISPATCH = {
    "search_web": lambda args: search_web(args["query"]),
    "save_memory": lambda args: save_memory(args["text"], args.get("project", "general"), args.get("tag", "note")),
    "recall_memory": lambda args: recall_memory(args["query"], args.get("project")),
    "list_files": lambda args: list_files(args.get("path", ".")),
    "read_file": lambda args: read_file(args["path"]),
    "create_folder": lambda args: create_folder(args["path"]),
    "move_file": lambda args: move_file(args["src"], args["dest"]),
    "summarize_folder": lambda args: summarize_folder(args.get("path", ".")),
}


def run_turn(messages: list) -> tuple[str, list]:
    """Run one user turn to completion, including any tool calls. Returns (reply, updated_messages)."""
    while True:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        msg = response.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))

        if not msg.tool_calls:
            return msg.content, messages

        for call in msg.tool_calls:
            fn_name = call.function.name
            try:
                args = json.loads(call.function.arguments)
            except json.JSONDecodeError:
                args = {}
            fn = DISPATCH.get(fn_name)
            result = fn(args) if fn else f"Unknown tool: {fn_name}"
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": str(result),
            })


def chat_loop():
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    print("Agent ready. Type 'exit' to quit.\n")
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("exit", "quit"):
            break
        messages.append({"role": "user", "content": user_input})
        reply, messages = run_turn(messages)
        print(f"\nAgent: {reply}\n")


if __name__ == "__main__":
    chat_loop()
