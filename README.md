# 墨见 · 每日资讯与阅读推荐

> **👉 点击访问网站：https://zdzlovelolwli-ship-it.github.io/mojian-daily/**
>
> 每日自动更新：5 条新闻 + 1 本好书 + 1 首白居易的诗。

每天自动更新：5 条精选新闻 + 1 本好书（139 本轮换）+ 1 首白居易的诗（3061 首全库）。

## 两种运行方式

### 方式一：GitHub Pages 静态托管（推荐，永不休眠）

- 页面：`index.html`（单文件自包含，内置当日数据快照）
- 数据：`data/latest.json`（今日）+ `data/history/日期.json`（往期）
- 自动更新：`.github/workflows/daily-update.yml` 每天北京时间 07:30 自动抓取、生成数据、提交推送，GitHub Pages 自动发布
- 更新脚本：`fetch_update.py`（无 Flask 依赖，Actions 每日调用）

### 方式二：自有服务器 / 本地运行（Flask 动态版）

```bash
pip install flask requests
python app.py          # 默认端口 8080，PORT 环境变量可改
```

- 内置定时线程每天 07:30 自动刷新，访问时数据缺失也会立即补齐
- API：`/api/daily`、`/api/daily?date=YYYY-MM-DD`、`/api/history`、`/api/refresh`（POST）

## 文件说明

| 文件 | 作用 |
|---|---|
| `index.html` | 前端页面（单文件：样式 + 脚本 + 当日数据快照） |
| `app.py` | Flask 后端 + 抓取/推荐逻辑（静态版由 `fetch_update.py` 复用其逻辑） |
| `fetch_update.py` | 静态托管版数据更新脚本 |
| `books_pool.py` | 书池（139 本，含思想/内容/地位介绍） |
| `poems_pool.py` | 诗歌池入口（读取 `data/bai-juyi.json`，3061 首） |
| `data/bai-juyi.json` | 白居易全诗库（来自开源全唐诗数据集） |
| `data/history/` | 每日历史数据（永久保存，支持回看） |
| `static/` | 应用图标与 PWA 清单 |

## 数据来源（全部免费）

- 新闻：RSSHub 镜像的 36氪快讯 / 虎嗅 / 少数派 + 60s 日报 API
- 图书：内置书目库，按轮换制推荐（全部轮完一遍才重复）
- 诗歌：白居易全部诗作，避开最近 200 首，每天不重样
- 收藏：浏览器 localStorage，零成本免登录

## 修改书池 / 调整推荐

- 增删书籍：编辑 `books_pool.py` 的 `BOOKS` 列表
- 调整每日新闻条数：`app.py` 中 `pick_news(day, n=5)`
- 修改自动更新时间（Flask 版）：`app.py` 的 `scheduler_loop`；
  静态版改 `.github/workflows/daily-update.yml` 里的 cron（UTC 时间，北京 07:30 = UTC 23:30）
