# What counts as a match?

The unit is one physical page in PDF file order. Counts in the report refer to
**list entries**. Two requests for the same old page produce two rows.
The program reads both PDFs in full even if only one page is requested.

## Decisions

1. Extract each page with pypdf in strict mode. Normalize Unicode to NFC and
   collapse runs of whitespace to one space. Preserve case, punctuation,
   mathematical symbols and numbers. If the source contains a NUL (U+0000)
   or replacement character (U+FFFD), keep exact matches as hints only.
2. Recognize an isolated final line such as `Page 3`, `Page 3 of 12` or
   `第 3 页` only when it agrees with that physical position and any printed
   total agrees with the file length. At least two pages in the same file must
   corroborate that format. Remove just those lines. Standalone digits,
   offsets and arbitrary running headers stay in the text.
3. Require at least 48 Unicode letters or numbers on the source page, and
   at least 24 distinct fingerprints of five-character windows after dropping
   spaces. Require the **whole normalized string** to occur exactly once in
   each edition. This includes pages outside the assignment. If the first
   extracted line of a multiline page repeats in its edition, the remaining
   text must also meet both minimums. The first line stays in the equality check.
4. Check both editions for plausible rivals. Reject automatic assignment
   if a competing page has the same text after ignoring spaces and masking
   decimal digit runs, shares substantial text as a verbatim substring, or
   exceeds the similarity rule below. Otherwise use the unique exact position.
   A page can move in either direction.

These rules favor leaving blanks. They do not estimate a probability or infer
a constant offset from nearby pages.

## Hints and rivals

For each page, discard spaces and keep the smallest 128 distinct CRC32 values
of overlapping five-character windows, or all values for a smaller set. The
overlap score is twice the size of the intersection divided by the sum of the
two sample sizes. It is a heuristic for triage. A hash match cannot establish
equality.

A score of at least 0.35 suggests a candidate. At 0.70 or above, an additional
page blocks automatic matching. If either compact string contains the other
and both pages meet the minimum text requirements, treat it as at least 0.70.
The same veto applies if a competing page has a new first-line title and
the rest meets both minimums and occurs verbatim in the requested page.
This catches some fragments even when the sample is small. Exact matches
and digit templates come first in hints, then remaining candidates by score
with earlier positions first on ties. At most five are shown. Ambiguous or
short source pages only get exact hints, if any.

| CSV reason | Meaning |
| --- | --- |
| `unique_text` | All conditions passed. The destination is filled. |
| `duplicate_old`, `duplicate_new` | The same normalized text occurs repeatedly in the indicated edition. |
| `similar_pages` | There is an exact match but another page competes with it. |
| `text_changed` | No exact match. A partial match or template suggests where to look. |
| `no_match` | No useful candidate. Check for removal, major edits or extraction problems. |
| `unreadable_text` | Source text contains a NUL or replacement character. Check the original pages. |
| `short_text`, `no_text` | Too little distinctive text, including after a repeated first line, or no source text. |

A partial match cannot distinguish edits from splits or merges. A candidate
may be wrong, and fragments can be missed. Text might be identical while
photographs or diagrams differ. Conversely, reflow, hyphenation, headers
and extraction order can prevent an otherwise sensible match. Look at the
original PDFs when the assignment depends on these details.

## Practical limits

- At most 100 MiB and 1–1,000 pages per unencrypted PDF. At most 100,000
  extracted characters on one page and 5,000,000 per document.
- A UTF-8 file of up to 64 KiB, optionally with a BOM. Up to 10,000 expanded
  entries. Each number may contain up to eight ASCII digits. Inline arguments
  are also subject to the operating system's command length limit.
- Output goes into a new folder under an existing parent. Existing files,
  directories and dangling links at the destination are rejected. Choose a
  private location as the numbers and review decisions remain in those files.
- Use trusted files. Strict parsing can refuse recoverable PDFs. Size limits
  do not bound the memory consumed while [decoding PDF streams](https://pypdf.readthedocs.io/en/stable/user/extract-text.html).
  The command provides no isolation for hostile documents.

[Back to quick start](../README.md) · [简体中文](zh-CN.md)
