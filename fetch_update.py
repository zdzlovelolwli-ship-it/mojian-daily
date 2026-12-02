#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
静态托管版数据更新脚本（供 GitHub Actions 每天定时调用）
复用 app.py 的抓取与推荐逻辑，但不启动 Web 服务：
  1. 生成当日数据 data/history/YYYY-MM-DD.json + data/latest.json
  2. 刷新 index.html 内置快照（离线打开也能看）
  3. 生成往期索引 data/history/index.json（供页面「往期回顾」使用）
"""
import json
import sys
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from app import build_daily, HISTORY_DIR  # noqa: E402


def main():
    day = date.today().strftime("%Y-%m-%d")
    payload = build_daily(day)
    days = sorted([p.stem for p in HISTORY_DIR.glob("*.json")
                   if p.stem != "index"], reverse=True)
    (HISTORY_DIR / "index.json").write_text(
        json.dumps({"days": days[:90]}, ensure_ascii=False), encoding="utf-8")
    print(f"[ok] {day} 更新完成 | 新闻 {len(payload['news'])} 条 | "
          f"书《{payload['book']['title']}》| 诗《{payload['poem']['title']}》")


if __name__ == "__main__":
    main()
