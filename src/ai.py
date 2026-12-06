import json
import re

import streamlit as st
from google import genai
from google.genai import errors, types

from . import prompts

MODEL = "gemini-3.5-flash-lite"
SEARCH_TOOL = types.Tool(google_search=types.GoogleSearch())


@st.cache_resource
def _client() -> genai.Client:
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"].strip())


def _run(prompt: str, use_search: bool = False, json_mode: bool = False,
         max_tokens: int = 4096) -> tuple[str, list[dict]]:
    """เรียก Gemini 1 ครั้ง คืน (ข้อความ, รายการแหล่งข่าวจาก Google Search)"""
    config = types.GenerateContentConfig(
        system_instruction=prompts.SYSTEM,
        max_output_tokens=max_tokens,
        # หมายเหตุ: 3.5 Flash-Lite ไม่รองรับการตั้ง temperature/top_p เอง จึงไม่ใส่
    )
    if use_search:
        config.tools = [SEARCH_TOOL]
    if json_mode:
        config.response_mime_type = "application/json"

    resp = _client().models.generate_content(
        model=MODEL, contents=prompt, config=config)

    text = resp.text or ""

    # ดึงแหล่งอ้างอิงจาก grounding metadata (ถ้ามี)
    sources = []
    try:
        meta = resp.candidates[0].grounding_metadata
        for chunk in (meta.grounding_chunks or []):
            if chunk.web and chunk.web.uri:
                sources.append({"title": chunk.web.title or chunk.web.uri,
                                "url": chunk.web.uri})
    except (AttributeError, IndexError, TypeError):
        pass

    unique = list({s["url"]: s for s in sources}.values())[:5]
    return text, unique


def _parse_json(raw: str) -> dict:
    cleaned = re.sub(r"```(?:json)?", "", raw).strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("ไม่พบ JSON ในคำตอบของ AI")
    return json.loads(cleaned[start:end + 1])


def _call_json(prompt: str, max_tokens: int = 4096, retries: int = 2) -> dict:
    last_error = None
    for _ in range(retries + 1):
        try:
            text, _ = _run(prompt, json_mode=True, max_tokens=max_tokens)
            return _parse_json(text)
        except (ValueError, json.JSONDecodeError) as e:
            last_error = e
    raise RuntimeError(f"AI ตอบรูปแบบผิดพลาด: {last_error}")


def _extract_article(text: str) -> tuple[str, str]:
    titles = re.findall(r"<title>(.*?)</title>", text, re.S)
    bodies = re.findall(r"<article>(.*?)</article>", text, re.S)
    if not titles or not bodies:
        raise RuntimeError("AI ตอบไม่ตรงรูปแบบ ลองกดสุ่มข่าวใหม่")
    return titles[-1].strip(), bodies[-1].strip()


# ---------- ฟังก์ชันที่ app.py เรียกใช้ (ชื่อและค่าที่คืนเหมือนเดิม) ----------

@st.cache_data(show_spinner=False, ttl=3600)
@st.cache_data(show_spinner=False, ttl=3600)
def generate_news(topic: str, today: str, exclude: tuple, nonce: int) -> dict:
    excl = "; ".join(exclude) or "aucun"
    live = True
    try:
        text, sources = _run(
            prompts.NEWS.format(today=today, topic=topic, exclude=excl),
            use_search=True, max_tokens=6000)
    except errors.ClientError:
        # search ใช้ไม่ได้หรือโควตา search เต็ม -> ข่าวจำลอง (ไม่ใช้ search)
        live = False
        text, sources = _run(
            prompts.NEWS_OFFLINE.format(topic=topic, exclude=excl), max_tokens=4000)

    title, body = _extract_article(text)
    return {"title": title, "text": body, "sources": sources, "live": live}

@st.cache_data(show_spinner=False)
def rewrite_article(text: str, level: str) -> str:
    if level == "B2":          # บทความฐานเขียนไว้ที่ B2 อยู่แล้ว
        return text
    return _run(prompts.REWRITE.format(text=text, level=level), max_tokens=4000)[0]


@st.cache_data(show_spinner=False)
def generate_quiz(text: str, level: str, n_mcq: int = 5, n_written: int = 2) -> dict:
    prompt = prompts.QUIZ.format(text=text, level=level, n_mcq=n_mcq, n_written=n_written)
    return _call_json(prompt, max_tokens=5000)


@st.cache_data(show_spinner=False)
def extract_vocab(text: str, level: str, n: int = 10) -> list[dict]:
    return _call_json(prompts.VOCAB.format(text=text, level=level, n=n))["vocab"]


def grade_written(text: str, question: str, answer: str, level: str) -> dict:
    prompt = prompts.GRADE.format(text=text, question=question, answer=answer, level=level)
    return _call_json(prompt, max_tokens=3000)