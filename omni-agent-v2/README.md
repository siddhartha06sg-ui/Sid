# Omni-Agent 🤖

One Python agent that does **research** (ChatGPT-style), generates **images**
(Gemini-style), writes **code** (Claude-style), and makes **video** (Kling-style)
— by orchestrating free / bring-your-own-key AI services.

> ### Read this first — honest expectations
> You **cannot** rebuild GPT-4, Gemini, Claude, or Kling on your laptop. Those
> are billion-dollar trained models. What you *can* build — and what this is —
> is the **agent that orchestrates** such models through APIs. That's how real
> AI apps are made. This project is fully working; you just plug in (mostly free)
> backends. **Image generation works with no signup at all.** Truly-free
> *unlimited* video generation does not currently exist anywhere.

---

## What works for free

| Capability | Free option | Needs a key? |
|-----------|-------------|--------------|
| Chat / Code | **Groq** free API *or* **Ollama** (offline, local) | Groq: free key · Ollama: none |
| Research | DuckDuckGo (keyless) → upgrade with **Tavily** free tier | optional |
| Images | **Pollinations.ai** | **No key needed** ✅ |
| Video | **Replicate** (free trial credits, cheap per run) | yes (free trial) |

---

## Setup (2 minutes)

```bash
cd omni-agent
cp .env.example .env        # then edit .env to add any keys you want
```

There are **no packages to install** — it uses only the Python standard
library, so it runs cleanly on Python 3.13 / 3.14.

### Minimum to get talking (free)
Pick ONE:

**A) Groq (cloud, free, fast):** get a key at <https://console.groq.com>, put it in `.env`:
```
OMNI_CHAT_API_KEY=gsk_your_key_here
```

**B) Ollama (local, offline, free):** install <https://ollama.com>, then:
```bash
ollama run llama3.2
```
and set in `.env`:
```
OMNI_USE_OLLAMA=1
```

Images already work with zero config.

---

## Run

**Terminal:**
```bash
python cli.py
```

**Web UI (browser chat):**
```bash
python web.py      # open http://localhost:8000
```

### Try these
```
hello, who are you?
write a python function to merge two sorted lists      -> code
/image a red fox in snow, cinematic lighting           -> image
what is the latest news about the James Webb telescope -> research
/video a paper plane gliding over mountains            -> video (needs Replicate)
```
Generated files land in `outputs/`.

---

## How it works (architecture)

```
            ┌─────────────┐
 your text → │   Router    │  rule-based intent detection
            └──────┬──────┘
                   │  Intent: chat / code / research / image / video
            ┌──────▼──────┐
            │    Agent    │  memory + dispatch (omni/agent.py)
            └──────┬──────┘
        ┌──────────┼───────────┬──────────────┐
   ┌────▼───┐ ┌────▼────┐ ┌────▼────┐    ┌─────▼─────┐
   │ chat   │ │research │ │  image  │    │   video   │   providers/
   │(Groq/  │ │(search+ │ │(Pollin- │    │(Replicate)│
   │ Ollama)│ │  LLM)   │ │ ations) │    └───────────┘
   └────────┘ └─────────┘ └─────────┘
```

- `omni/router.py` — decides intent (transparent regex rules; upgradeable to LLM).
- `omni/agent.py` — the brain: routing + short conversation memory.
- `omni/providers/*` — one file per capability; each is swappable and degrades
  gracefully when a key is missing (it tells you how to enable it).
- `cli.py` / `web.py` — two front-ends over the **same** Agent.

## How to extend it
- **Better images:** add `OMNI_REPLICATE_KEY` to use Flux instead of Pollinations.
- **Streaming responses:** swap `post_json` for an SSE reader in `providers/chat.py`.
- **Smarter routing:** replace `router.classify` with an LLM call.
- **More tools:** add `providers/<name>.py` with `available()` + a main function,
  add an `Intent`, and wire it into `Agent.handle`.

## Cost reality check
- Chat/code: free via Groq tier or fully free/offline via Ollama.
- Research: free.
- Images: free.
- Video: not free at scale — Replicate gives trial credits; each clip costs
  cents. Build the rest first; add video when you're ready to spend a little.
