# 🇮🇳 Bharat AI v3 — Agentic Multi-Agent System

> **4 saal ke bacche se 80 saal ke bujurg tak — koi login nahi, koi barrier nahi.**

---

## 🔥 Round 1 — Kya Implement Hai

| Feature | Technology | Kya Karta Hai |
|---|---|---|
| 🧠 Smart Memory | **mem0** | Auto-extract karta hai facts — "User kisan hai UP mein" |
| 🔍 RAG + Reranking | **ChromaDB + CrossEncoder** | Past baatein retrieve + rerank |
| 🤖 Multi-Agent | **LangGraph** | Plan → Search/Calc → Answer pipeline |
| 🎤 Voice | **faster-whisper** | Hindi accuracy 90%+ |
| 🌐 Hybrid Search | **Tavily + DuckDuckGo** | Dono se search, best results |
| 📸 Image | **Groq Vision** | Photo dekh ke Hindi mein batao |
| 📄 PDF | **PyMuPDF** | Document padho, sawaal poochho |

---

## ⚡ Setup — 5 Steps

### Step 1 — Python version check
```bash
python --version   # 3.10+ chahiye
```

### Step 2 — Install dependencies
```bash
pip install -r requirements.txt
```
> ⚠️ Pehli baar thoda time lagega — models download honge (~1GB total, ek baar hi)

### Step 3 — API Keys lo (Sab FREE)

| Key | Website | Free Limit |
|---|---|---|
| `GROQ_API_KEY` | console.groq.com | 14,400 req/day |
| `TAVILY_API_KEY` | app.tavily.com | 1,000 req/month |
| Twilio | twilio.com/console | Sandbox free |

### Step 4 — .env file banao
```bash
cp .env.example .env
# .env file mein apni keys daalo
```

### Step 5 — Chalao
```bash
python main.py
```

### Step 6 — Internet pe expose karo
```bash
# ngrok.com se download karo
ngrok http 8000
# URL copy karo → Twilio Dashboard → WhatsApp Sandbox → Webhook
# Example: https://abc123.ngrok.io/whatsapp
```

---

## 🏗️ Architecture

```
WhatsApp Message
      ↓
   FastAPI
      ↓
┌─────────────────────────────────────────┐
│         LangGraph Pipeline              │
│                                         │
│  [Memory Node]                          │
│   ├── ChromaDB RAG + CrossEncoder       │
│   └── mem0 Smart Facts                  │
│         ↓                               │
│  [Planner Node]                         │
│   └── Decides: Search? Calc? Direct?    │
│         ↓                               │
│  [Tool Nodes] (parallel agar ho sake)  │
│   ├── Hybrid Search (Tavily+DDG)        │
│   └── Calculator                        │
│         ↓                               │
│  [Responder Node]                       │
│   └── Final answer generate             │
│         ↓                               │
│  [Memory Store Node]                    │
│   ├── RAG mein store                    │
│   └── mem0 mein store                   │
└─────────────────────────────────────────┘
      ↓
WhatsApp Reply
```

---

## 📁 Project Structure

```
bharat-ai-v3/
├── main.py                        → FastAPI entry point
├── config.py                      → All settings
├── prompts.py                     → AI prompts
├── requirements.txt
├── .env.example
├── .gitignore
└── core/
    ├── graph/
    │   ├── graph.py               → LangGraph workflow (MAIN BRAIN)
    │   ├── nodes.py               → All agent nodes
    │   └── state.py               → Shared state definition
    ├── memory/
    │   ├── rag.py                 → ChromaDB + CrossEncoder reranking
    │   └── mem0_handler.py        → mem0 smart memory
    ├── tools/
    │   ├── web_search.py          → Tavily + DuckDuckGo hybrid
    │   └── utils_tool.py          → Calculator + DateTime
    ├── handlers/
    │   ├── voice.py               → faster-whisper + fallback
    │   ├── image.py               → Groq Vision
    │   └── document.py            → PDF processing
    └── whatsapp/
        └── client.py              → Twilio client
```

---

## 🔄 Special WhatsApp Commands

| Likho | Kya hoga |
|---|---|
| `reset` | Poori memory + history clear |
| `help` | Full guide |
| `clear` | Same as reset |

---

## 🧪 Test Examples

```
"Aaj ka petrol price kya hai Delhi mein?"
→ Hybrid web search karega, live price batayega

"500 ka 18% GST kitna hoga?"
→ Calculator use karega, accurate answer

"Mera naam Ramesh hai, UP ke kisan hoon"
→ mem0 yaad rakhega — baar baar batana nahi padega

Photo bhejo khet ki
→ Groq Vision — Hindi mein batayega kya dikha

PDF bhejo sarkari form ka
→ Padh ke sawaal ka jawab dega
```

---

## ⚠️ Important Notes

1. **API Key share mat karo** — .env private rakho
2. **Nayi Groq key banao** — purani leak ho gayi thi
3. **Health advice** — Sirf general info, doctor replace nahi
4. **faster-whisper** — Pehli baar download hoga (~150MB)

---

*Bharat AI — Sab ke liye, sabki bhasha mein.* 🙏
