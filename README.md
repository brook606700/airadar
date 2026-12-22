# AI 實戰情報站（中文版）

每天整理公開分享的 AI Agent 實戰案例，翻成繁體中文，依 11 個分類與 28 種工具整理。

- 網站首頁：`index.html`
- 每日精選（每天看這一頁就知道今天最新案例）：`daily.html`，機器可讀版在 `data/digest.json`
- 全部公開資料（只含標題與摘要）：`data/articles.json`
- 完整做法、注意事項與 Prompt 在 CubeLV「AI 實戰情報站」（每月 8 點訂閱）

## 每天早上 6 點自動更新

`.github/workflows/daily.yml` 每天 UTC 22:00（台北時間 06:00）自動執行：

1. `scripts/update_from_source.py`：讀 agentusecases.ai 的 RSS，抓新案例頁，翻成繁體中文，寫進 `data/` 並產生當天的每日精選
2. `scripts/build_site.py`：重新產生首頁、文章頁、分類頁、工具頁、每日精選頁、封面圖、RSS 與 sitemap

也可以到 GitHub 的 Actions 頁面手動按「Run workflow」立即更新一次。

## 本機重建

```
python3 scripts/update_from_source.py
python3 scripts/build_site.py
```
