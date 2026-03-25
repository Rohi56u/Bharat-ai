"""
BHARAT AI v3 — Voice Handler
faster-whisper — 3x faster, 90%+ Hindi accuracy
Fallback: Google Speech Recognition
"""

import os
import logging
import tempfile
import httpx
from gtts import gTTS

logger = logging.getLogger(__name__)

# ── faster-whisper model — lazy load ────────────────
_whisper_model = None


def _get_whisper():
    global _whisper_model
    if _whisper_model is not None:
        return _whisper_model

    try:
        from faster_whisper import WhisperModel
        from config import WHISPER_MODEL_SIZE, WHISPER_DEVICE, WHISPER_COMPUTE

        logger.info("Loading faster-whisper model: %s", WHISPER_MODEL_SIZE)
        _whisper_model = WhisperModel(
            WHISPER_MODEL_SIZE,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE
        )
        logger.info("✅ faster-whisper loaded")
        return _whisper_model
    except Exception as e:
        logger.warning("faster-whisper load failed: %s", e)
        return None


# ── Audio Download ────────────────────────────────

async def _download_audio(url: str, auth: tuple) -> str | None:
    """URL se audio download karo — temp file mein"""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(url, auth=auth, timeout=20)
            resp.raise_for_status()

        suffix = ".ogg"
        ct = resp.headers.get("content-type", "")
        if "mp4" in ct or "m4a" in ct:
            suffix = ".mp4"
        elif "webm" in ct:
            suffix = ".webm"
        elif "wav" in ct:
            suffix = ".wav"

        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(resp.content)
            return tmp.name
    except Exception as e:
        logger.error("Audio download error: %s", e)
        return None


# ── Voice → Text ──────────────────────────────────

async def voice_to_text(audio_url: str, twilio_auth: tuple) -> str | None:
    """
    WhatsApp voice → text
    faster-whisper pehle try karo, Google fallback
    """
    tmp_path = None
    try:
        tmp_path = await _download_audio(audio_url, twilio_auth)
        if not tmp_path:
            return None

        # ── Method 1: faster-whisper ──────────────
        model = _get_whisper()
        if model:
            try:
                segments, info = model.transcribe(
                    tmp_path,
                    language="hi",          # Hindi
                    beam_size=5,
                    vad_filter=True,        # Silence filter
                    vad_parameters=dict(min_silence_duration_ms=500)
                )
                text = " ".join(s.text for s in segments).strip()

                if text:
                    logger.info("faster-whisper: '%s' (lang: %s, prob: %.2f)",
                                text[:60], info.language, info.language_probability)
                    return text
                # Agar Hindi nahi detect hua — retry without language hint
                segments2, _ = model.transcribe(tmp_path, beam_size=5, vad_filter=True)
                text2 = " ".join(s.text for s in segments2).strip()
                if text2:
                    return text2

            except Exception as e:
                logger.warning("faster-whisper transcribe failed: %s", e)

        # ── Method 2: Google Speech (fallback) ───
        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            recognizer.energy_threshold = 300
            recognizer.pause_threshold  = 0.8

            with sr.AudioFile(tmp_path) as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.3)
                audio = recognizer.record(source)

            # Hindi try
            try:
                return recognizer.recognize_google(audio, language="hi-IN")
            except sr.UnknownValueError:
                pass
            # Hinglish fallback
            return recognizer.recognize_google(audio, language="en-IN")

        except Exception as e:
            logger.warning("Google SR fallback failed: %s", e)
            return None

    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass


# ── Text → Voice ──────────────────────────────────

def text_to_voice(text: str, lang: str = "hi") -> str | None:
    """Text → MP3 file"""
    try:
        os.makedirs("audio", exist_ok=True)
        fname = f"audio/reply_{abs(hash(text))}.mp3"
        if not os.path.exists(fname):
            gTTS(text=text, lang=lang, slow=False).save(fname)
        return fname
    except Exception as e:
        logger.error("TTS error: %s", e)
        return None
