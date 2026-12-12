# What happens to a reading list after a handout changes?

A teacher assigned physical PDF pages `8, 4-6, 8`. The new file moves an
exercise, inserts a page inside that range and repeats a worksheet. The task
is to update those *particular* references in their original order, keep
intentional repeats, and leave uncertain destinations blank for review.
Filling in every number between two new endpoints can assign extra reading.

## Related tools

The following comparison is based on the linked project documentation,
reviewed on 2026-12-12. It describes the workflows we found, not a claim that
no one else has solved the problem.

| Project | Documented capability | Where the reading-list task differs |
| --- | --- | --- |
| [diff-pdf](https://github.com/vslavik/diff-pdf#usage) | Compares PDF appearance, returns a status, can highlight differences in a PDF or show a viewer. | A visual change does not give a replacement number for each old assignment. |
| [diff-pdf-visually](https://github.com/bgeron/diff-pdf-visually#how-it-works) | Renders PDFs for image comparison and exposes a command and a Python similarity check. | A check for visible changes does not reconstruct an ordered list of assigned pages. |
| [PDF Diff Browser Only](https://github.com/petrtr/pdf-diff#features) | Compares same-numbered pages or accepts manually specified pairs for local visual overlays. | Custom pairs are an input. A teacher still needs to discover those pairs. |
| [PDF Page Matcher](https://github.com/evank28/pdf-page-matching#usage) | Transfers source numbering onto a differently paginated book and writes another PDF. | The desired output here is a separate assignment and review list. Both originals stay untouched. |
| [PDF Compare](https://github.com/ttomohisa/htmlapps-pdf-compare#features) | Automatically aligns pages using appearance and text, handles insertions and deletions, and exports a document-wide CSV. | The closest match. Its documented workflow leaves the user to join the CSV to their assignments, decide which ambiguous pairs to withhold and rebuild ordered ranges. Use it for visual inspection. |
| [Book Converter](https://apps.apple.com/us/app/book-converter/id1560701912) | A teacher enters the start and end of the text in two editions to get a page conversion table. | A table based on endpoints cannot check the individual PDF texts for a moved or duplicated exercise. |

## Scope chosen

Accept an old-page list and two local text PDFs. Expand ranges before looking
up pages. Check uniqueness against **both entire documents**, including pages
outside the assignment. Keep review candidates out of the destination column.
Withhold the copy-ready list if any item needs a decision. Preserve order and
multiplicity even when pages have moved.

This is deliberately conservative. A visual comparison tool is still useful
for pictures, formula layout, and deciding what to do with a split page.
