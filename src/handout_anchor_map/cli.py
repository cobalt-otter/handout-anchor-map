"""Command line boundary. Never echo paths or exception text from PDF parsing."""

import argparse
import logging
import sys
import warnings
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

from .core import LIST_LIMIT, InputError, map_pages, parse_pages
from .report import candidates, write_report


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise InputError("Invalid arguments. Run handout-anchor-map --help for usage.")


def _arguments(argv):
    parser = _Parser(
        prog="handout-anchor-map", allow_abbrev=False,
        description="Transfer a reading list between two local text PDFs. Physical pages start at 1.",
    )
    parser.add_argument("old", type=Path, metavar="OLD.pdf")
    parser.add_argument("new", type=Path, metavar="NEW.pdf")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--pages", help="Old pages, e.g. 3,1-2,3")
    source.add_argument("--list", type=Path, metavar="FILE", help="UTF-8 list, comma or newline separated")
    parser.add_argument("--out", type=Path, required=True, help="Fresh directory under an existing parent")
    return parser.parse_args(argv)


def _read_list(path: Path) -> str:
    try:
        if not path.is_file():
            raise InputError("Expected a regular page list file.")
        with path.open("rb") as stream:
            data = stream.read(LIST_LIMIT + 1)
        if len(data) > LIST_LIMIT:
            raise InputError("Page list exceeds 64 KiB.")
        return data.decode("utf-8-sig")
    except (OSError, UnicodeError):
        raise InputError("Cannot read page list. Check the file and UTF-8 encoding.") from None


def _read_pdf(path: Path, edition: str) -> list[str]:
    # Parser warnings and exceptions may contain fragments of the source file.
    previous = logging.root.manager.disable
    try:
        logging.disable(logging.CRITICAL)
        if not path.is_file() or path.stat().st_size > 100 * 1024**2:
            raise InputError(f"Expected a regular {edition} PDF of at most 100 MiB.")
        with warnings.catch_warnings(), path.open("rb") as stream:
            warnings.simplefilter("ignore")
            reader = PdfReader(stream, strict=True)
            if reader.is_encrypted:
                raise InputError(f"The {edition} PDF is encrypted.")
            if not 1 <= len(reader.pages) <= 1000:
                raise InputError(f"The {edition} PDF must have 1 to 1,000 pages.")
            texts = []
            total = 0
            for page in reader.pages:
                text = page.extract_text()
                total += len(text)
                if len(text) > 100000 or total > 5000000:
                    raise InputError(f"The {edition} PDF exceeds extracted text limits.")
                texts.append(text)
            return texts
    except InputError:
        raise
    except Exception:
        raise InputError(f"Cannot read the {edition} PDF. Check file access and PDF structure.") from None
    finally:
        logging.disable(previous)


def main(argv=None) -> int:
    try:
        args = _arguments(argv)
        if args.out.exists() or args.out.is_symlink() or not args.out.parent.is_dir():
            raise InputError("Choose a new output directory under an existing parent.")
        spec = args.pages if args.list is None else _read_list(args.list)
        old = _read_pdf(args.old, "old")
        pages = parse_pages(spec, len(old))
        rows = map_pages(old, _read_pdf(args.new, "new"), pages)
        write_report(args.out, rows)
    except InputError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError):
        print("Error: Check input encoding, output location and permissions.", file=sys.stderr)
        return 2

    counts = Counter(row.status for row in rows)
    print(f"Unchanged: {counts['unchanged']}  Moved: {counts['moved']}  Review: {counts['review']}")
    if counts["review"]:
        for row in dict.fromkeys(rows):
            if row.status == "review":
                print(f"Old {row.old_page}: {row.reason} | candidates: {candidates(row) or '-'}")
        print("Check report.html or mapping.csv. No pages.txt created.")
        return 1
    print("New page list in pages.txt. See report.html or mapping.csv for details.")
    return 0
