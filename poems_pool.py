# -*- coding: utf-8 -*-
"""白居易诗池。
优先使用 data/bai-juyi.json（3061 首全量诗库，源自开源数据集 chinese-poetry / Werneror Poetry）；
若文件不存在，则回退到内置精选 CURATED（15 首名篇赏析）。"""

import json
from pathlib import Path

DATA_FILE = Path(__file__).resolve().parent / "data" / "bai-juyi.json"

CURATED = [
    {"title": "赋得古原草送别", "lines": [
        "离离原上草，一岁一枯荣。",
        "野火烧不尽，春风吹又生。",
        "远芳侵古道，晴翠接荒城。",
        "又送王孙去，萋萋满别情。"],
     "note": "少年白居易的成名之作，『野火烧不尽，春风吹又生』道尽了生命最坚韧的姿态。"},
    {"title": "钱塘湖春行", "lines": [
        "孤山寺北贾亭西，水面初平云脚低。",
        "几处早莺争暖树，谁家新燕啄春泥。",
        "乱花渐欲迷人眼，浅草才能没马蹄。",
        "最爱湖东行不足，绿杨阴里白沙堤。"],
     "note": "早春西湖的即景名篇，禽鸟花草各尽其妙，读之如随诗人信马湖畔。"},
    {"title": "问刘十九", "lines": [
        "绿蚁新醅酒，红泥小火炉。",
        "晚来天欲雪，能饮一杯无？"],
     "note": "寒冬黄昏里的一封酒约，短短二十字，是中国人关于友情最温暖的意象。"},
]


def load_poems():
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            data = [p for p in data if p.get("lines")]
            if data:
                return data
        except Exception:
            pass
    return CURATED


POEMS = load_poems()
