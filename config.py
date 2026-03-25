"""
BHARAT AI v3 — Central Config
Ek jagah se sab kuch control karo
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── Groq ─────────────────────────────────────────────
GROQ_API_KEY        = os.getenv("GROQ_API_KEY", "")
GROQ_BASE_URL       = "https://api.groq.com/openai/v1"
GROQ_CHAT_MODEL     = "llama-3.3-70b-versatile"       # Main model
GROQ_VISION_MODEL   = "meta-llama/llama-4-scout-17b-16e-instruct"  # Image

# ── Web Search ───────────────────────────────────────
TAVILY_API_KEY      = os.getenv("TAVILY_API_KEY", "")

# ── Twilio ───────────────────────────────────────────
TWILIO_ACCOUNT_SID      = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN       = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_NUMBER  = os.getenv("TWILIO_WHATSAPP_NUMBER", "")

# ── RAG / Memory ─────────────────────────────────────
CHROMA_DB_PATH      = "./chroma_db"
EMBEDDING_MODEL     = "paraphrase-multilingual-MiniLM-L12-v2"
RAG_TOP_K           = 6
RAG_MIN_SCORE       = 0.25
RERANK_TOP_N        = 3      # After reranking — top N rakhno

# ── mem0 ─────────────────────────────────────────────
MEM0_COLLECTION     = "bharat_ai_mem0"

# ── Whisper (faster-whisper) ─────────────────────────
WHISPER_MODEL_SIZE  = "small"   # tiny/base/small/medium — small best for Hindi
WHISPER_DEVICE      = "cpu"
WHISPER_COMPUTE     = "int8"    # CPU ke liye int8 fastest

# ── App ──────────────────────────────────────────────
APP_PORT            = int(os.getenv("APP_PORT", 8000))
MAX_TOKENS          = 700
HISTORY_MAX         = 20
MAX_DOC_CHARS       = 8000
MAX_SEARCH_RESULTS  = 4
