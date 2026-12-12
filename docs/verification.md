# Reproducible checks

Local run on 2026-12-12 with macOS arm64, CPython 3.12.16, pypdf 6.21.4
and ReportLab 4.5.1. The input PDFs were generated from the fictional
[ecology lab](../examples/make_demo.py). No personal documents were used.

## Installed CLI

From a fresh environment in the repository, run

```sh
python -m pip install . "reportlab>=4.2,<5"
python -m pip check
python -m unittest discover -s tests -v
python examples/make_demo.py demo
handout-anchor-map demo/old.pdf demo/new.pdf --list demo/assigned.txt --out demo/ready
handout-anchor-map demo/old.pdf demo/new.pdf --pages "1-3" --out demo/confirm
```

The two installed commands returned 0. The first preserved the requested
repeat in `1,4,2,1`. The second produced `4,2,1`.

Run each of the following commands separately. Their nonzero exits are expected.

```sh
handout-anchor-map demo/old.pdf demo/new.pdf --pages "1-6" --out demo/check
handout-anchor-map demo/old.pdf demo/new.pdf --pages 4 --out demo/duplicate
handout-anchor-map demo/old.pdf demo/new.pdf --pages 5 --out demo/split
handout-anchor-map demo/old.pdf demo/new.pdf --pages "1-7" --out demo/invalid
handout-anchor-map demo/old.pdf demo/new.pdf --pages 4 --out demo/ready
```

| Case | Observed exit | Observed result |
| --- | ---: | --- |
| All six old pages | 1 | Three confirmed entries, three blanks, no text list |
| Duplicate | 1 | Blank destination and hints 5, 6 |
| Split | 1 | Blank destination and hints 7, 8 |
| Out of range | 2 | No output directory created |
| Reused output | 2 | Original ready list retained |

The SHA-256 digests of both synthetic PDFs and the original list remained
unchanged. The mixed run produced this CSV.

```csv
old_page,new_page,status,reason,candidates
1,4,moved,unique_text,
2,2,unchanged,unique_text,
3,1,moved,unique_text,
4,,review,duplicate_new,5 6
5,,review,text_changed,7 8
6,,review,text_changed,9
```

## Review and regression checks

The local unit and integration suite passed 26 tests. It also covers Chinese
PDF text and footers, insertion inside a range, ambiguous number templates,
unselected duplicate sources, merge, deletion, empty pages, encrypted and
malformed files, BOM and invalid UTF-8, output collisions and failed writes.
The integration tests invoke the installed module in a subprocess.

During review, a common header produced irrelevant hints on page 6. Tightening
the hint rule left only 9 in this fixture. Additional checks now withhold
assignment when a complete copy coexists with substantial fragments or a
spacing variant. The local HTML filter was exercised in Edge. It left exactly
the three unresolved entries visible.

The [CI workflow](../.github/workflows/test.yml) targets Python 3.10 and 3.14
on Linux, macOS and Windows. The local results above cover only the stated
machine and interpreter. See the repository's Actions tab for actual CI runs.
