#!/usr/bin/env python3
"""
make-redirects.py
替 WordPress 時代的文章產生轉址頁：/slug/ → /年/月/slug/
在 hugo 建站之後跑，直接寫進輸出目錄（部署時由 .github/workflows/hugo.yml 呼叫）。

用法：python3 make-redirects.py [輸出目錄]   # 預設 public

只處理 CUTOFF 之前的文章，之後的新文章沒有舊網址。
搬站時網址最後一段改過的文章猜不到，手動加在 EXTRA。
有任何對不上的情況就以離開碼 1 結束，不部署。

— Claude Code／claude-opus-5-6／effort:未知／2026-12-24
"""

import csv
import html
import io
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

CUTOFF = "2026-04-01"  # 網站 repo 第一筆 commit 的日期
EXTRA = {  # 舊網址最後一段 -> 現在的網址最後一段
    "the-world-is-sound-世界就是聲音": "the-world-is-sound",
}
PAGE = """<!DOCTYPE html>
<html lang="zh-tw">
  <head>
    <meta charset="utf-8">
    <title>{url}</title>
    <link rel="canonical" href="{url}">
    <meta http-equiv="refresh" content="0; url={url}">
  </head>
  <body><a href="{url}">{url}</a></body>
</html>
"""

out = Path(sys.argv[1] if len(sys.argv) > 1 else "public")
site = Path(__file__).resolve().parent
listing = subprocess.run(["hugo", "list", "all"], cwd=site, check=True,
                         stdout=subprocess.PIPE, text=True).stdout

targets, errors = {}, []
for p in csv.DictReader(io.StringIO(listing)):
    if p["section"] != "posts" or p["draft"] == "true" or p["date"][:10] >= CUTOFF:
        continue
    slug = unquote(urlparse(p["permalink"]).path).strip("/").split("/")[-1]
    if slug in targets:
        errors.append(f"兩篇舊文章的網址最後一段相同：{slug}")
    targets[slug] = p["permalink"]

for old, new in EXTRA.items():
    if new in targets:
        targets[old] = targets[new]
    else:
        errors.append(f"EXTRA 指到不存在的文章：{new}")

for slug, url in targets.items():
    if (out / slug).exists():
        errors.append(f"/{slug}/ 已經有別的頁面，不能蓋掉")
    if not (out / unquote(urlparse(url).path).strip("/") / "index.html").exists():
        errors.append(f"轉址目標不存在：{url}")

if errors or not targets:
    print("轉址頁沒有產生：\n  " + "\n  ".join(errors or ["找不到任何舊文章"]))
    sys.exit(1)

for slug, url in targets.items():
    (out / slug).mkdir()
    (out / slug / "index.html").write_text(PAGE.format(url=html.escape(url)), encoding="utf-8")
print(f"產生 {len(targets)} 個轉址頁")
