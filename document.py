"""
BHARAT AI v3 — Document Handler
PDF process karo, memory mein daalo
"""

import os
import logging
import httpx
import tempfile
from config import MAX_DOC_CHARS
from core.memory.rag import store_memory

logger = logging.getLogger(__name__)


async def process_document(
    doc_url: str,
    content_type: str,
    twilio_auth: tuple,
    user_id: str
) -> str:
    """PDF/doc download → text extract → memory mein store"""
    try:
        async with httpx.AsyncClient() as http:
            resp = await http.get(doc_url, auth=twilio_auth, timeout=30)
            resp.raise_for_status()
        doc_bytes = resp.content

        # Text extract
        text = ""
        if "pdf" in content_type.lower():
            text = _extract_pdf(doc_bytes)
        else:
            text = doc_bytes.decode("utf-8", errors="ignore")

        if not text or len(text.strip()) < 20:
            return (
                "Document mein padhne layak text nahi mila. 🙏\n"
                "Sirf typed (not scanned) PDF kaam karta hai."
            )

        text_to_store = text[:MAX_DOC_CHARS]

        # RAG memory mein store karo
        store_memory(
            user_id  = user_id,
            role     = "document",
            content  = text_to_store,
            metadata = {"type": "document"}
        )

        word_count = len(text.split())
        preview    = text_to_store[:300].strip()

        return (
            f"✅ Document store ho gaya! ({word_count} words)\n\n"
            f"📄 Preview:\n{preview}...\n\n"
            f"Ab koi bhi sawaal poochho is document ke baare mein. 👇"
        )

    except Exception as e:
        logger.error("Document process error: %s", e)
        return "Document process karne mein dikkat aayi. Dobara try karein. 🙏"


def _extract_pdf(pdf_bytes: bytes) -> str:
    """PyMuPDF se text extract"""
    tmp_path = None
    try:
        import fitz
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(pdf_bytes)
            tmp_path = tmp.name

        doc  = fitz.open(tmp_path)
        text = " ".join(page.get_text() for page in doc)
        doc.close()
        return " ".join(text.split())

    except Exception as e:
        logger.error("PDF extract error: %s", e)
        return ""
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass
