#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
每日资讯与阅读推荐 - 后端服务
架构说明：
  - Flask 提供 Web 页面与 JSON API
  - 数据自动更新策略（双保险）：
      1) 内置定时线程：服务运行期间每天 07:30 自动刷新当日数据
      2) 请求惰性刷新：任何请求到达时发现当日数据缺失，立即抓取并落盘
    因此即使无人值守（不开 Codex），只要服务在运行，数据就会每天自动更新
  - 数据免费来源：
      新闻: RSSHub 镜像(rssforever) 的 36氪快讯 / 虎嗅文章 + 60s 日报 API
      图书: 内置真实书目库（40+ 本经典/热门书籍），按日期种子稳定推荐，
            可自行在 books_pool.py 中增删
  - 历史记录: data/history/YYYY-MM-DD.json 永久保存，支持回看
  - 收藏: 浏览器 localStorage 保存（无需登录，零成本）
费用: 全部免费（RSS / 开源 API / 本地存储），无任何付费项
"""
import hashlib
import json
import os
import random
import re
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import requests
from flask import Flask, jsonify, render_template, request, send_from_directory

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
HISTORY_DIR = DATA_DIR / "history"
HISTORY_DIR.mkdir(parents=True, exist_ok=True)

RSS_SOURCES = [
    {"name": "36氪快讯", "url": "https://rsshub.rssforever.com/36kr/newsflashes", "tag": "科技商业"},
    {"name": "虎嗅", "url": "https://rsshub.rssforever.com/huxiu/article", "tag": "深度商业"},
    {"name": "少数派", "url": "https://rsshub.rssforever.com/sspai/matrix", "tag": "数字生活"},
]
RSS_MIRRORS = ["https://rsshub.rssforever.com", "https://rsshub.ktachibana.party"]
SIXTY_API = "https://60s.viki.moe/v2/60s"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}

app = Flask(__name__, static_folder="static")


# ---------------- 工具 ----------------
def clean(text, limit=90):
    import html as _html
    text = _html.unescape(text or "")
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def today_str():
    return date.today().strftime("%Y-%m-%d")


def seed_for(day: str):
    return int(hashlib.md5(day.encode()).hexdigest(), 16)


# ---------------- 新闻抓取 ----------------
def fetch_rss_items(source_url, source_name, tag, limit=30):
    for mirror in RSS_MIRRORS:
        url = source_url
        for m in RSS_MIRRORS:
            if url.startswith(m):
                url = source_url.replace(m, mirror)
                break
        try:
            r = requests.get(url, headers=UA, timeout=12)
            if r.status_code != 200 or "<item>" not in r.text:
                continue
            items = []
            for block in r.text.split("<item>")[1:limit]:
                title = re.search(r"<title>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</title>", block, re.S)
                desc = re.search(r"<description>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</description>", block, re.S)
                link = re.search(r"<link>(.*?)</link>", block)
                if not title:
                    continue
                items.append({
                    "title": title.group(1).strip(),
                    "summary": clean(desc.group(1) if desc else ""),
                    "link": (link.group(1).strip() if link else ""),
                    "source": source_name,
                    "tag": tag,
                })
            if items:
                return items
        except Exception:
            continue
    return []


def fetch_60s():
    try:
        r = requests.get(SIXTY_API, headers=UA, timeout=12)
        data = r.json().get("data", {})
        return [
            {"title": t, "summary": "每日60秒读懂世界 · 当日要闻", "link": "", "source": "60秒日报", "tag": "综合要闻"}
            for t in data.get("news", [])[:20]
        ]
    except Exception:
        return []


def pick_news(day: str, n=5):
    """汇总各源新闻，按日期种子稳定挑选 5 条，尽量覆盖不同来源。"""
    pool = []
    for s in RSS_SOURCES:
        pool.extend(fetch_rss_items(s["url"], s["name"], s["tag"]))
    pool.extend(fetch_60s())
    if not pool:
        return []
    rnd = random.Random(seed_for(day))
    by_source = {}
    for it in pool:
        by_source.setdefault(it["source"], []).append(it)
    picked = []
    while len(picked) < n and any(by_source.values()):
        src = rnd.choice([k for k, v in by_source.items() if v])
        picked.append(by_source[src].pop(rnd.randrange(len(by_source[src]))))
    return picked[:n]


# ---------------- 图书推荐（轮换制：全部轮过一遍才重复） ----------------
ROTATION_FILE = DATA_DIR / "rotation.json"


def _load_rotation():
    try:
        state = json.loads(ROTATION_FILE.read_text(encoding="utf-8"))
        return state.get("books", []), state.get("poems", [])
    except Exception:
        return [], []


def _save_rotation(used_books, used_poems):
    ROTATION_FILE.write_text(
        json.dumps({"books": used_books, "poems": used_poems}, ensure_ascii=False),
        encoding="utf-8")


def _init_rotation_from_history():
    """首次启用轮换时，从已有历史记录中读取已推荐过的书/诗，避免与往期重复。"""
    used_b, used_p = [], []
    for f in sorted(HISTORY_DIR.glob("*.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            if d.get("book", {}).get("title"):
                used_b.append(d["book"]["title"])
            if d.get("poem", {}).get("title"):
                used_p.append(d["poem"]["title"])
        except Exception:
            continue
    _save_rotation(used_b[-80:], used_p[-200:])
    return used_b, used_p


def pick_book(day: str):
    from books_pool import BOOKS
    if not ROTATION_FILE.exists():
        _init_rotation_from_history()
    used_b, used_p = _load_rotation()
    rnd = random.Random(seed_for(day) ^ 0xB00C0)
    # 从未推荐过的书里随机选；全部轮完则清空历史重新开始
    available = [b for b in BOOKS if b["title"] not in used_b]
    if not available:
        used_b = []
        available = list(BOOKS)
    book = rnd.choice(available)
    used_b.append(book["title"])
    _save_rotation(used_b, used_p)
    return book


def pick_poem(day: str):
    from poems_pool import POEMS
    if not ROTATION_FILE.exists():
        _init_rotation_from_history()
    used_b, used_p = _load_rotation()
    rnd = random.Random(seed_for(day) ^ 0x504B0)
    # 偏好 4 句以上的完整作品；并避开最近推荐过的 200 首，保证每天不重样
    pool = [p for p in POEMS if len(p.get("lines", [])) >= 4] or POEMS
    available = [p for p in pool if p["title"] not in used_p]
    if not available:
        available = list(pool)
    poem = dict(rnd.choice(available))
    poem["author"] = "白居易"
    poem["dynasty"] = "唐"
    used_p.append(poem["title"])
    _save_rotation(used_b, used_p[-200:])
    return poem


def render_index(payload):
    """把数据快照注入 index.html，使页面即使离线打开也能显示内容。"""
    html = (BASE / "index.html").read_text(encoding="utf-8")
    data = dict(payload)
    data["news"] = data["news"][:5]
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    # 首次注入用占位符；后续更新覆盖已有快照（占位符可能已被上次注入替换）
    if "/*__DATA__*/null" in html:
        return html.replace("/*__DATA__*/null", js)
    import re as _re
    return _re.sub(r'window\.__DAILY__ = .*?;\n</script>',
                   f'window.__DAILY__ = {js};\n</script>', html, count=1, flags=_re.S)


def write_snapshot(payload):
    """每次数据更新后同步刷新 index.html 快照（供离线/静态托管场景）。"""
    (BASE / "index.html").write_text(render_index(payload), encoding="utf-8")


# ---------------- 每日数据生成与存储 ----------------
def build_daily(day: str):
    news = pick_news(day)
    book = pick_book(day)
    poem = pick_poem(day)
    payload = {
        "date": day,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "news": news,
        "book": book,
        "poem": poem,
    }
    (HISTORY_DIR / f"{day}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA_DIR / "latest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_snapshot(payload)
    return payload


def get_daily(day: str = None):
    day = day or today_str()
    f = HISTORY_DIR / f"{day}.json"
    if f.exists():
        try:
            payload = json.loads(f.read_text(encoding="utf-8"))
            if "poem" not in payload:  # 兼容历史数据
                payload["poem"] = pick_poem(day)
            return payload
        except Exception:
            pass
    return build_daily(day)


# ---------------- 定时任务（服务内线程） ----------------
def scheduler_loop():
    """每天 07:30 刷新当日数据；启动时若当日数据缺失也会立即补齐（由请求触发亦可）。"""
    while True:
        now = datetime.now()
        target = now.replace(hour=7, minute=30, second=0, microsecond=0)
        if now >= target:
            target += timedelta(days=1)
        time.sleep(max(0, (target - now).total_seconds()))
        try:
            build_daily(today_str())
            print("[scheduler] 每日数据已刷新", flush=True)
        except Exception as e:
            print("[scheduler] 刷新失败:", e, flush=True)


# ---------------- 路由 ----------------
@app.route("/")
def index():
    payload = get_daily()
    return render_index(payload)


@app.route("/api/daily")
def api_daily():
    day = request.args.get("date") or today_str()
    return jsonify(get_daily(day))


@app.route("/api/refresh", methods=["POST"])
def api_refresh():
    payload = build_daily(today_str())
    return jsonify({"ok": True, "date": payload["date"], "news_count": len(payload["news"])})


@app.route("/api/history")
def api_history():
    days = sorted([p.stem for p in HISTORY_DIR.glob("*.json")], reverse=True)
    return jsonify({"days": days[:90]})


if __name__ == "__main__":
    write_snapshot(get_daily())  # 启动即确保今天有数据并刷新快照
    threading.Thread(target=scheduler_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
