# Personal agent

A tool-calling agent with long-term memory, web research, and file/folder
organization — Groq for inference, self-hosted Qdrant for memory, Tavily
for search, all free-tier.

## What it can do
- Remember things across sessions (`save_memory` / `recall_memory`), scoped by project
- Research the web (`search_web`)
- Organize files inside a sandboxed workspace folder (`list_files`, `read_file`, `create_folder`, `move_file`, `summarize_folder`)

## 1. Get your free API keys
- Groq: https://console.groq.com — no card required
- Tavily: https://tavily.com — free tier, 1000 searches/month

## 2. Set up
```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env and paste in your GROQ_API_KEY and TAVILY_API_KEY
```

## 3. Start Qdrant (memory store)
```bash
docker compose up -d
```
Check it's running: http://localhost:6333/dashboard

## 4. Set your workspace
By default the agent can only touch files inside `./workspace`. Either
drop files in there, or edit `BASE_DIR` in `.env` to point at a real
folder you want it to help organize (e.g. `~/Documents/projects`).
It will never read or write outside that directory.

## 5. Run it
Terminal chat, for testing:
```bash
python agent.py
```

Or as a server, so you can reach it from your phone over Tailscale:
```bash
uvicorn server:app --host 0.0.0.0 --port 8000
```
Then from any device on your Tailscale network:
```
POST http://<tailscale-ip>:8000/chat
{"message": "What files are in my workspace?"}
```
Pass the `session_id` you get back on the next request to continue the
same conversation.

## Projects
There's no special "project" mechanism beyond tagging — just tell the
agent which project you're working on and it'll tag memories accordingly:
> "Remember this for Project Alpha: we decided to use Postgres over MongoDB."

Later:
> "What did we decide about the database for Project Alpha?"

## Notes on the model
Default is `llama-3.3-70b-versatile` on Groq — reliable tool-calling and
fast. You can swap `GROQ_MODEL` in `.env` for other Groq-hosted models if
you want to compare (e.g. `qwen/qwen3-32b`).

## Safety note on the filesystem tool
`tools/filesystem.py` resolves every path against `BASE_DIR` and refuses
anything that would escape it. Still, review what it does with `move_file`
before pointing `BASE_DIR` at anything you can't afford to lose — keep a
backup, especially the first few times you use it on real folders.
