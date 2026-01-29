"""
키워드로 구글 뉴스 검색 + Gemini 요약/대화 + 키워드·뉴스 저장
API 키는 서버 환경 변수로만 주입 (Vercel: 프로젝트 환경 변수에 GEMINI_API_KEY 설정).
코드·클라이언트·응답·로그에 API 키가 노출되지 않도록 함.
"""
import json
import os
import re
import urllib.parse
import uuid
from datetime import datetime
from pathlib import Path

import feedparser
from dotenv import load_dotenv
from flask import Flask, request, jsonify
from flask_cors import CORS

# Vercel 배포 시 .env 파일을 읽지 않고 환경 변수만 사용 (키 유출 방지)
if not os.environ.get("VERCEL"):
    load_dotenv()

app = Flask(__name__)
CORS(app)

GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"
DEFAULT_PARAMS = {"hl": "ko", "gl": "KR", "ceid": "KR:ko"}
MAX_ITEMS = 10
DATA_DIR = Path(__file__).resolve().parent / "data"
SAVED_FILE = DATA_DIR / "saved.json"

# API 키는 환경 변수에서만 로드 (코드·클라이언트에 절대 포함하지 않음)
GEMINI_API_KEY = (os.environ.get("GEMINI_API_KEY") or "").strip() or None


def redact_secrets(text: str) -> str:
    """응답/로그에 API 키가 들어가지 않도록 패턴 제거"""
    if not text:
        return text
    # Gemini 등 Google API 키 패턴 (AIza 로 시작하는 39자)
    text = re.sub(r"AIza[0-9A-Za-z\-_]{35}", "[REDACTED]", text)
    return text


def get_gemini_model():
    if not GEMINI_API_KEY:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=GEMINI_API_KEY)
        return genai.GenerativeModel("gemini-1.5-flash")
    except Exception:
        return None


def gemini_summarize(keyword: str, news_items: list[dict]) -> str:
    """Gemini로 뉴스 요약"""
    model = get_gemini_model()
    if not model:
        return ""
    text_parts = [f"키워드: {keyword}\n\n뉴스 목록:"]
    for i, item in enumerate(news_items, 1):
        text_parts.append(f"{i}. [{item.get('source', '')}] {item.get('title', '')}")
        if item.get("summary") and item["summary"] != "(요약 없음)":
            text_parts.append(f"   요약: {item['summary'][:200]}")
    prompt = "\n".join(text_parts) + "\n\n위 뉴스들을 2~3문단으로 자연스럽게 요약해 주세요. 한국어로만 답하세요."
    try:
        response = model.generate_content(prompt)
        return (response.text or "").strip()
    except Exception:
        return ""


def gemini_chat(user_message: str, history: list[dict], news_context: list[dict]) -> str:
    """Gemini로 뉴스 기반 대화"""
    model = get_gemini_model()
    if not model:
        return "Gemini API 키가 설정되지 않았습니다. .env에 GEMINI_API_KEY를 설정해 주세요."
    context_lines = ["참고 뉴스:"]
    for i, item in enumerate(news_context[:10], 1):
        context_lines.append(f"{i}. {item.get('title', '')} - {item.get('source', '')}")
        if item.get("summary") and item["summary"] != "(요약 없음)":
            context_lines.append(f"   {item['summary'][:150]}")
    context_text = "\n".join(context_lines)
    system = (
        "당신은 사용자가 수집한 뉴스에 대해 질문에 답하는 도우미입니다. "
        "주어진 뉴스 내용만을 바탕으로 답하고, 모르면 '해당 뉴스에서 확인되지 않습니다'라고 하세요. 한국어로만 답하세요."
    )
    full_prompt = f"{system}\n\n{context_text}\n\n---\n\n사용자: {user_message}\n\n답변:"
    try:
        response = model.generate_content(full_prompt)
        return (response.text or "").strip()
    except Exception as e:
        return "오류: " + redact_secrets(str(e))


def fetch_news(keyword: str) -> list[dict]:
    """키워드로 구글 뉴스 RSS에서 최대 10건 가져오기"""
    query = urllib.parse.urlencode({"q": keyword, **DEFAULT_PARAMS})
    url = f"{GOOGLE_NEWS_RSS}?{query}"
    feed = feedparser.parse(url)
    items = []
    for entry in feed.entries[:MAX_ITEMS]:
        source = ""
        if hasattr(entry, "source"):
            s = entry.source
            source = getattr(s, "title", "") if hasattr(s, "title") else (s.get("title", "") if isinstance(s, dict) else "")
        published = ""
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            try:
                published = datetime(*entry.published_parsed[:6]).strftime("%Y-%m-%d %H:%M")
            except (TypeError, ValueError):
                published = getattr(entry, "published", "") or ""
        summary = ""
        if hasattr(entry, "summary"):
            summary = re.sub(r"<[^>]+>", "", entry.summary).strip()
        items.append({
            "title": entry.get("title", ""),
            "link": entry.get("link", ""),
            "source": source,
            "published": published,
            "summary": summary or "(요약 없음)",
        })
    return items


def make_plain_summary(keyword: str, items: list[dict]) -> str:
    """간단 목록 요약 (Gemini 없을 때 사용)"""
    if not items:
        return f"'{keyword}'에 대한 뉴스를 찾지 못했습니다."
    lines = [f"📌 '{keyword}' 관련 최근 뉴스 {len(items)}건\n"]
    for i, item in enumerate(items, 1):
        lines.append(f"{i}. [{item['source']}] {item['title']}")
        if item.get("summary") and item["summary"] != "(요약 없음)":
            snippet = item["summary"][:80] + "..." if len(item["summary"]) > 80 else item["summary"]
            lines.append(f"   → {snippet}")
    return "\n".join(lines)


def load_saved() -> list[dict]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not SAVED_FILE.exists():
        return []
    try:
        with open(SAVED_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("items", [])
    except Exception:
        return []


def save_item(keyword: str, news: list[dict], summary: str) -> dict:
    items = load_saved()
    item = {
        "id": str(uuid.uuid4()),
        "keyword": keyword,
        "news": news,
        "summary": summary,
        "createdAt": datetime.utcnow().isoformat() + "Z",
    }
    items.insert(0, item)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(SAVED_FILE, "w", encoding="utf-8") as f:
        json.dump({"items": items}, f, ensure_ascii=False, indent=2)
    return item


@app.route("/api/news", methods=["GET", "POST"])
def news():
    """키워드로 뉴스 검색 + Gemini 요약"""
    keyword = None
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        keyword = (data.get("keyword") or "").strip()
    else:
        keyword = (request.args.get("keyword") or "").strip()

    if not keyword:
        return jsonify({"ok": False, "error": "keyword를 입력해주세요.", "news": [], "summary": "", "geminiSummary": ""}), 400

    try:
        news_items = fetch_news(keyword)
        plain_summary = make_plain_summary(keyword, news_items)
        gemini_summary = gemini_summarize(keyword, news_items) if GEMINI_API_KEY else ""
        return jsonify({
            "ok": True,
            "keyword": keyword,
            "news": news_items,
            "summary": plain_summary,
            "geminiSummary": gemini_summary or plain_summary,
            "count": len(news_items),
        })
    except Exception as e:
        return jsonify({
            "ok": False,
            "error": redact_secrets(str(e)),
            "news": [],
            "summary": "",
            "geminiSummary": "",
        }), 500


@app.route("/api/summarize", methods=["POST"])
def summarize():
    """뉴스 목록을 Gemini로 요약 (이미 가져온 뉴스용)"""
    data = request.get_json(silent=True) or {}
    keyword = (data.get("keyword") or "").strip()
    news_items = data.get("news") or []
    if not news_items:
        return jsonify({"ok": False, "error": "뉴스가 없습니다.", "summary": ""}), 400
    summary = gemini_summarize(keyword or "뉴스", news_items)
    return jsonify({"ok": True, "summary": summary or "요약을 생성하지 못했습니다."})


@app.route("/api/chat", methods=["POST"])
def chat():
    """수집한 뉴스에 대해 Gemini와 대화"""
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    news_context = data.get("newsContext") or []
    if not message:
        return jsonify({"ok": False, "error": "메시지를 입력해주세요.", "reply": ""}), 400
    reply = gemini_chat(message, [], news_context)
    return jsonify({"ok": True, "reply": reply})


@app.route("/api/saved", methods=["GET", "POST"])
def saved():
    """저장 목록 조회 또는 새로 저장"""
    if request.method == "GET":
        items = load_saved()
        return jsonify({"ok": True, "items": items})
    # POST: 저장
    data = request.get_json(silent=True) or {}
    keyword = (data.get("keyword") or "").strip()
    news_items = data.get("news") or []
    summary = (data.get("summary") or "").strip()
    if not keyword and not news_items:
        return jsonify({"ok": False, "error": "키워드 또는 뉴스가 없습니다."}), 400
    item = save_item(keyword, news_items, summary)
    return jsonify({"ok": True, "item": item})


@app.route("/api/saved/<item_id>", methods=["GET", "DELETE"])
def saved_item(item_id):
    """저장된 항목 조회 또는 삭제"""
    items = load_saved()
    found = next((x for x in items if x.get("id") == item_id), None)
    if not found:
        return jsonify({"ok": False, "error": "항목을 찾을 수 없습니다."}), 404
    if request.method == "DELETE":
        items = [x for x in items if x.get("id") != item_id]
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(SAVED_FILE, "w", encoding="utf-8") as f:
            json.dump({"items": items}, f, ensure_ascii=False, indent=2)
        return jsonify({"ok": True})
    return jsonify({"ok": True, "item": found})


@app.route("/")
def index():
    from flask import send_file
    return send_file("static/index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
