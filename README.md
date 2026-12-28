# Handout Anchor Map · 讲义页码对照

Update an assigned reading list after a handout changes. Give the command two
PDFs with selectable text and the **old physical page numbers**. It checks each
entry, keeps repeats and returns the new numbers in assignment order.

[简体中文快速开始](docs/zh-CN.md) · [How matching works](docs/matching.md) · [Related tools](PRIOR-ART.md) · [Test record](docs/verification.md)

In the included example, the old assignment `3,1-2,3` becomes **`1,4,2,1`**.
The inserted cover sheet at new page 3 stays out. Adding old page 4 to this
assignment would trigger review because its text occurs twice in the revision.

| Old page | New page | Result | What to check |
| ---: | ---: | --- | --- |
| 1 | 4 | Moved | |
| 2 | 2 | Same position | |
| 3 | 1 | Moved | |
| 4 | — | Repeated worksheet | Compare new pages 5 and 6 |
| 5 | — | Partial text match | The example splits this page across 7 and 8 |
| 6 | — | Partial text match | New page 9 changes the number of measurements |

--json 选项：在 `--out` 目录中额外生成机器可读的 `mapping.json`（`schema_version: 1`），包含 `ready`、`page_list`（与 `pages.txt` 内容一致）、`pages`（新页码数组或 `null`）、固定状态的 `counts` 和逐条 `rows`。不指定 `--json` 时原有输出文件与 stdout 逐字节不变。PDF 与列表文件现在在同一个已验证的普通文件句柄上读取。

## Quick start

Use Python 3.10+ and a local copy of this repository. In the extracted folder,
create a virtual environment once. On macOS or Linux run

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

On Windows in Command Prompt run

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install .
```

Run `handout-anchor-map --help` for examples or `handout-anchor-map --version`
to check the installation. Supply each option once. Combine several ranges
in one `--pages` value or one list file.

With that environment active, choose a **new** output directory. Quote paths
containing spaces. Count every page starting at 1, including any title pages.
Ignore printed numbers, Roman numerals and custom viewer labels.

```sh
handout-anchor-map old.pdf new.pdf --pages "3,1-2,3" --out week-1
```

For longer lists, save UTF-8 text with one or more entries per line and use

```sh
handout-anchor-map old.pdf new.pdf --list assigned.txt --out week-2
```

Use decimal digits 0–9. Separate entries with commas, `，`, `、` or newlines.
Ranges are inclusive and ascending, with a hyphen or en dash. Blank lines are
ignored. Each range expands **before** mapping. Nothing gets sorted or deduplicated.
The equivalent module entry point is `python -m handout_anchor_map`.

## Use the output

Open **report.html** locally in a browser. Select **Show only items to check**
for a shorter review queue. Each row keeps its original position in the list.
The HTML has no scripts or external assets.

| Exit | Files in the new directory | Next step |
| --- | --- | --- |
| 0 | `pages.txt`, `report.html`, `mapping.csv` | Copy the comma-separated numbers from the text file. Check any essential diagrams separately. |
| 1 | `report.html`, `mapping.csv` | Compare highlighted pages in the PDFs. Fill the blank destinations in a **copy** of the CSV before sharing the assignment. |
| 2 | Input or output error | Check the message, PDF structure, list bounds and output path. The parent folder must already exist. |
| 130 | Interrupted | Check the destination before retrying with a fresh name. |

The CSV columns are `old_page,new_page,status,reason,candidates`. Only
`unchanged` and `moved` rows carry a destination. A `review` row can show up to
five space-separated hints. Even a lone hint needs checking. There is no
automatic list when any destination is unresolved.

## Try it with fictional handouts

ReportLab is only needed to create the example or run the tests.

```sh
python -m pip install "reportlab>=4.2,<5"
python examples/make_demo.py demo
handout-anchor-map demo/old.pdf demo/new.pdf --list demo/assigned.txt --out demo/ready
handout-anchor-map demo/old.pdf demo/new.pdf --pages "1-6" --out demo/check
```

The last command deliberately exits 1. Compare `demo/ready/pages.txt` with
`demo/check/report.html`. To repeat, choose fresh directory names.

## Scope and privacy

- After installation the command runs offline with [pypdf](https://pypdf.readthedocs.io/en/stable/user/extract-text.html).
  No accounts, server, OCR or PDF editing. Reports omit PDF text, metadata and file paths.
  They still disclose assignment numbers. The terminal shows counts and review hints.
- A match requires sufficiently distinctive, unique, identical normalized
  extracted text across both editions. Similarity can raise a warning or suggest
  a page. It cannot approve an edit. See the [rules and limits](docs/matching.md).
- Use trusted, unencrypted text PDFs. Scans, diagrams, invisible text, wrong
  font mappings and layout changes can defeat text extraction or make a text
  match misleading. A matching position says nothing about visual identity.
  **Check the originals even on exit 0** if a full copy coexists with retitled
  split sections, a long shared header dominates a short prompt, or both
  text layers contain the same garbled text. The tool flags NUL and Unicode
  replacement characters for review, but other encoding errors may pass.
- For visual changes use a [comparison tool](PRIOR-ART.md). This command only
  maps the requested entries. It does not inventory every insertion or deletion.

[MITNC-1.0](LICENSE)

本分支中本项目有权授权的原创材料使用 [MITNC-1.0](LICENSE)。已发布的旧版、第三方组件和单独标注许可的快照，均保留各自的原许可。
