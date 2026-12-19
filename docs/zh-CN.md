# 讲义页码对照 · 快速开始

上周布置了旧版讲义的第 `3,1-2,3` 页。新版调整顺序，还插入了一页。
这个工具会逐页查找，保留原来的顺序和重复次数。示例得到 **`1,4,2,1`**，
不会把中途插入的新页 3 也布置给学生。

[English](../README.md) · [匹配规则与限制](matching.md) · [相近工具对比](../PRIOR-ART.md) · [测试记录](verification.md)

## 安装一次

准备 Python 3.10 或更新版本。下载并解压仓库，在含有 `pyproject.toml` 的目录打开终端。
macOS 和 Linux 使用以下命令。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
```

Windows 使用命令提示符（cmd）。

```bat
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install .
```

首次安装通常需要联网获取依赖。安装后可以完全离线运行。以后打开新终端时，在项目目录重新执行对应的第二行即可。

用 `handout-anchor-map --version` 检查安装版本，或用 `handout-anchor-map --help` 查看示例。
每个选项只写一次，多组页码请放在同一个 `--pages` 参数或清单中。

## 更新自己的页码

把文件路径换成自己的。**按 PDF 文件顺序从 1 开始数，封面、空白页都算在内**。
印刷页码、罗马数字和阅读器自定义页签可能不同。路径包含空格时请保留引号。

```sh
handout-anchor-map "上周讲义.pdf" "本周讲义.pdf" --pages "3,1-2,3" --out week-1
```

清单很长时，可将下面两行保存为 UTF-8 文本 `assigned.txt`。

```text
3,1-2
3
```

```sh
handout-anchor-map "上周讲义.pdf" "本周讲义.pdf" --list assigned.txt --out week-2
```

页码用半角数字。英文逗号、中文逗号、顿号和换行均可分隔条目。可写升序范围 `2-5` 或 `2–5`，包括两端。
每次指定一个**尚不存在**的输出目录，父目录必须存在。工具不会覆盖上次的清单。
也可以用 `python -m handout_anchor_map` 代替命令名。

## 读结果

双击输出目录中的 **report.html**。勾选「只看待确认项」可隐藏已匹配行，序号仍对应原清单。

| 退出码 | 结果 | 接下来怎么做 |
| --- | --- | --- |
| 0 | 所有条目均已匹配 | 复制 `pages.txt`。若作业依赖图示或公式排版，另行核对。 |
| 1 | 部分或全部需要人工确认 | 打开两版讲义，对照高亮行。复制一份 `mapping.csv`，按原顺序补全空白的新页码。此时不会生成 `pages.txt`。 |
| 2 | 输入或写入出错 | 检查页码范围、文件编码、PDF 是否加密或损坏，以及输出目录是否已存在。 |
| 130 | 操作被中断 | 检查输出目录，再用新目录名重试。 |

CSV 中 `old_page` 是旧页，`new_page` 是确认的新页。状态 `unchanged` 表示页码不变，
`moved` 表示页码移动，`review` 表示需要人工核对。`reason` 说明依据，`candidates`
最多列五个候选新页，以空格分隔。**只有一个候选也要确认**。拆成多页时，逐页核对后再决定布置哪些部分。

## 先用合成讲义试一遍

以下示例和测试才需要 ReportLab，日常使用只依赖 pypdf。

```sh
python -m pip install "reportlab>=4.2,<5"
python examples/make_demo.py demo
handout-anchor-map demo/old.pdf demo/new.pdf --list demo/assigned.txt --out demo/ready
handout-anchor-map demo/old.pdf demo/new.pdf --pages "1-6" --out demo/check
```

第一份结果可直接复制。第二份故意返回 1。旧页 4 在新版重复出现，旧页 5 拆成了 7、8 两页，
旧页 6 修改了实验要求。三项都不会填入新页码。

## 使用边界

仅用于来源可信、未加密、可选中文字的两版 PDF。工具读取两份完整文件以排除重复，
仅输出清单中的条目。只有足够长、规范化后全文相同、两版各自唯一且无明显竞争页的文字才自动通过。
若旧页含空字符（U+0000）或替换字符（U+FFFD），即使新版文字完全相同也只列候选页（`unreadable_text`）。
短页、改写、拆并、近似模板以及无法提取的文字都可能需要人工核对。

多行页面若首行在同一版本中重复，余下正文也须达到最低文字要求。若另一页去掉首行后，
余下正文足够长且完整出现在所选页中，工具会提示复核。两项检查都不会根据局部相同自动填入页码。
多行页眉、改写过的拆分页、字体映射错误仍可能漏判，即使返回 0 也请对照原件确认。

工具不做 OCR，不比较图片和版式，也不编辑 PDF。隐藏文字、错误字体映射或抽取顺序可能影响结果。
报告不包含原文、文件路径和元数据，但页码清单本身仍可能需要保密。命令行参数可能进入终端历史，
敏感清单可使用 `--list`。
