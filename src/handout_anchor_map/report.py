"""Local output. Only fixed labels and page numbers enter the report."""

import csv
import json
from collections import Counter
from pathlib import Path

from .core import Row


REASONS = {
    "unique_text": "Unique text match / 文字唯一匹配",
    "no_text": "No extracted text / 未提取到文字",
    "unreadable_text": "NUL or replacement character in text / 文字含空字符或替换字符",
    "short_text": "Too little distinctive text / 有效文字不足",
    "duplicate_old": "Repeated in old PDF / 旧版有重复页",
    "duplicate_new": "Repeated in new PDF / 新版有重复页",
    "similar_pages": "Similar pages compete / 有高度相似的页面",
    "text_changed": "Partial match only, check edits or splits / 仅部分相似，请检查改动或拆并页",
    "no_match": "No clear match / 未找到明确匹配",
}
STATUS = {
    "review": "Review / 待确认",
    "moved": "Moved / 已移动",
    "unchanged": "Unchanged / 页码不变",
}


def candidates(row: Row) -> str:
    return " ".join(map(str, row.candidates))


def page_list(rows: list[Row]) -> str | None:
    if any(row.new_page is None for row in rows):
        return None
    return ",".join(str(row.new_page) for row in rows)


def _html(rows: list[Row], ready: str | None) -> str:
    counts = Counter(row.status for row in rows)
    if ready is None:
        toggle = (
            '<input type="checkbox" id="only-review"> '
            '<label for="only-review">Show only items to check / 只看待确认项</label>'
        )
        action = (
            "Check the highlighted entries in both PDFs. Candidates are hints only "
            "(up to five per entry). No pages.txt was created.<br>"
            "请对照两版讲义核对高亮项。每项最多列出五个候选页，仅供参考。未生成 pages.txt。"
        )
    else:
        toggle = ""
        action = f"New list / 新页码清单 · pages.txt<pre>{ready}</pre>"
    entries = "".join(
        f'<tr class="{row.status}"><td>{index}</td><td>{row.old_page}</td>'
        f'<td><strong>{row.new_page or "—"}</strong></td><td>{STATUS[row.status]}</td>'
        f'<td>{REASONS[row.reason]}</td><td>{", ".join(map(str, row.candidates)) or "—"}</td></tr>'
        for index, row in enumerate(rows, 1)
    )
    summary = "".join(
        f'<div class="{code}"><b>{counts[code]}</b>{label}</div>'
        for code, label in STATUS.items()
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Handout Anchor Map · 讲义页码对照</title>
<style>
* {{box-sizing:border-box}}
body {{margin:0;background:#f6f8f5;color:#183531;font:1rem/1.55 system-ui,sans-serif}}
main {{max-width:72rem;margin:auto;padding:clamp(1rem,4vw,3rem)}}
header {{border-top:4px solid #116b5d;padding-top:1.3rem;color:#49615c}}
h1 {{font-size:clamp(1.55rem,4vw,2.5rem);margin:0 0 .4rem;color:#123c34;line-height:1.2}}
h1 span {{display:inline-block;font-size:.8em}}
section {{display:flex;gap:2rem;margin:1.5rem 0}}
section div {{color:#29534d}}
section .review {{color:#954709}}
b {{display:block;font-size:2rem;line-height:1.2}}
aside {{background:#e1f0ea;border-left:4px solid #116b5d;padding:1rem}}
aside.pending {{background:#fff1d8;border-color:#b6651a;color:#713d02}}
pre {{white-space:pre-wrap;overflow-wrap:anywhere;font-size:1.2rem;margin:.4rem 0 0}}
input {{accent-color:#116b5d;width:1rem;height:1rem;vertical-align:middle;margin:1.4rem 0 .6rem}}
label {{cursor:pointer;font-weight:600}}
#only-review:checked ~ article tbody tr:not(.review) {{display:none}}
article {{margin-top:1rem;overflow:auto}}
table {{border-collapse:collapse;width:100%;text-align:left;background:white}}
th,td {{padding:.85rem;border-bottom:1px solid #d6e2dc}}
th {{background:#153934;color:white;font-size:.9rem}}
td:nth-child(-n+3) {{font-variant-numeric:tabular-nums}}
td:nth-child(3) {{font-size:1.15rem;color:#146959}}
td:nth-child(4) {{min-width:12rem}}
td:nth-child(6) {{min-width:8rem}}
tr.review {{background:#fff6e6;color:#713d02}}
tr.review td:nth-child(3) {{color:inherit}}
td:first-child {{opacity:.75}}
@media screen and (max-width:48rem) {{
 section {{gap:1rem;font-size:.86rem}}
 table,tbody {{display:block}}
 thead {{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}}
 tr {{display:grid;grid-template-columns:auto auto auto 1fr;align-items:center;
      gap:.4rem .75rem;padding:1rem;border-bottom:2px solid #d6e2dc}}
 td {{padding:0;border:none}}
 td:first-child::before {{content:"#"}}
 td:nth-child(2)::after {{content:"  →"}}
 td:nth-child(4) {{font-weight:600;min-width:0;text-align:right}}
 td:nth-child(n+5) {{grid-column:1/-1;font-size:.93rem}}
 td:last-child::before {{content:"Candidates / 候选新页  "}}
 tr:not(.review) td:last-child {{display:none}}
}}
@media print {{
 main {{padding:0}} table {{font-size:9pt}}
 th,td {{padding:3pt}} th {{color:black}} tr {{break-inside:avoid}}
 td:nth-child(n) {{min-width:0}} input:not(:checked),input:not(:checked)+label {{display:none}}
}}
</style></head>
<body><main><header><h1>Handout Anchor Map <span lang="zh-Hans">讲义页码对照</span></h1>
Physical pages start at 1. Only text was compared. Check diagrams and layout separately.<br>
按文件顺序从第 1 页起算。仅核对文字，请另行检查图表和版式。</header>
<section>{summary}</section><aside class="{"pending" if ready is None else "ready"}">{action}</aside>
{toggle}
<article tabindex="0"><table><thead><tr><th>#</th><th>Old<br>旧页</th><th>New<br>新页</th>
<th>Status<br>状态</th><th>Reason<br>依据</th><th>Candidates<br>候选新页</th></tr></thead>
<tbody>{entries}</tbody></table></article></main></body></html>
"""


def write_report(directory: Path, rows: list[Row], *, with_json: bool = False) -> None:
    ready = page_list(rows)
    directory.mkdir(mode=0o700)
    created = []

    def create(name):
        path = directory / name
        handle = path.open("x", encoding="utf-8", newline="")
        created.append(path)
        return handle

    try:
        with create("mapping.csv") as stream:
            writer = csv.writer(stream)
            writer.writerow(["old_page", "new_page", "status", "reason", "candidates"])
            for row in rows:
                writer.writerow([row.old_page, row.new_page, row.status, row.reason, candidates(row)])
        with create("report.html") as stream:
            stream.write(_html(rows, ready))
        if ready is not None:
            with create("pages.txt") as stream:
                stream.write(ready + "\n")
        if with_json:
            counts = Counter(row.status for row in rows)
            payload = {
                "schema_version": 1,
                "ready": ready is not None,
                "page_list": ready,
                "pages": [row.new_page for row in rows] if ready is not None else None,
                "counts": {key: counts.get(key, 0) for key in STATUS},
                "rows": [
                    {"old_page": row.old_page, "new_page": row.new_page,
                     "status": row.status, "reason": row.reason,
                     "candidates": list(row.candidates)}
                    for row in rows
                ],
            }
            with create("mapping.json") as stream:
                stream.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    except BaseException:
        for path in created:
            path.unlink(missing_ok=True)
        directory.rmdir()
        raise
