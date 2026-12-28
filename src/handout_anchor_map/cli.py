"""Command line boundary. Never echo paths or exception text from PDF parsing."""

import argparse
import logging
import os
import stat
import sys
import warnings
from collections import Counter
from pathlib import Path

from .core import LIST_LIMIT, InputError, map_pages, parse_pages
from .report import candidates, write_report


_EXAMPLE = 'handout-anchor-map old.pdf new.pdf --pages "3,1-2,3" --out week-1'


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse diagnostics can include arbitrary file names and list values.
        raise InputError("Check the arguments and quote paths with spaces. Run handout-anchor-map --help.")


class _Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            raise InputError(f"Use {option_string} only once.")
        setattr(namespace, self.dest, values)


def _arguments(argv):
    parser = _Parser(
        prog="handout-anchor-map", allow_abbrev=False, exit_on_error=False,
        usage="%(prog)s OLD.pdf NEW.pdf (--pages PAGES | --list FILE) --out DIR",
        description="Transfer a reading list offline between PDFs with selectable text. "
                    "Count physical pages from 1, including covers.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=f"""Examples
  {_EXAMPLE}
  handout-anchor-map old.pdf new.pdf --list assigned.txt --out week-2

Exit codes
  0  Copy the new list from pages.txt. Check diagrams separately.
  1  Open report.html to review uncertain pages. No pages.txt created.
  2  Check the input or output location.
130  Interrupted.""",
    )
    parser.add_argument("old", type=Path, nargs="?", metavar="OLD.pdf", help="Original handout")
    parser.add_argument("new", type=Path, nargs="?", metavar="NEW.pdf", help="Revised handout")
    parser.add_argument("--pages", action=_Once, help="Old pages and ascending ranges, e.g. 3,1-2,3")
    parser.add_argument("--list", action=_Once, type=Path, metavar="FILE",
                        help="UTF-8 list of old pages, comma or newline separated")
    parser.add_argument("--out", action=_Once, type=Path, metavar="DIR",
                        help="New directory under an existing parent")
    parser.add_argument("--json", dest="with_json", action="store_true",
                        help="Also write mapping.json inside --out")
    parser.add_argument("--version", action="store_true", help="Show installed version and exit")
    try:
        args = parser.parse_args(argv)
    except argparse.ArgumentError as error:
        if error.argument_name in ("--pages", "--list", "--out"):
            raise InputError(f"Provide a value for {error.argument_name}.") from None
        parser.error(None)
    if args.version:
        from importlib.metadata import PackageNotFoundError, version
        try:
            release = version("handout-anchor-map")
        except PackageNotFoundError:
            release = "source build"
        print(f"{parser.prog} {release}")
        parser.exit()
    if args.old is None or args.new is None:
        raise InputError(f"Provide OLD.pdf then NEW.pdf. Run handout-anchor-map --help.\n  {_EXAMPLE}")
    if (args.pages is None) == (args.list is None):
        raise InputError("Choose exactly one of --pages or --list.")
    if args.out is None:
        raise InputError("Use --out to name a new output directory.")
    return args


def _open_regular(path: Path, label: str, max_size: int):
    try:
        stream = path.open("rb")
    except (FileNotFoundError, NotADirectoryError):
        raise InputError(f"{label} not found. Check the path and current directory.") from None
    except OSError:
        raise InputError(f"Cannot access the {label}. Check file permissions.") from None
    try:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise InputError(f"Choose a regular file for the {label}.")
        if info.st_size > max_size:
            stream.close()
            if max_size == 100 * 1024**2:
                raise InputError(f"The {label} exceeds 100 MiB.")
            raise InputError("Page list exceeds 64 KiB.")
        return stream, info.st_size
    except BaseException:
        stream.close()
        raise


def _read_list(path: Path) -> str:
    stream, _ = _open_regular(path, "--list file", LIST_LIMIT)
    with stream:
        try:
            data = stream.read(LIST_LIMIT + 1)
            if len(data) > LIST_LIMIT:
                raise InputError("Page list exceeds 64 KiB.")
            return data.decode("utf-8-sig")
        except UnicodeError:
            raise InputError("Save the --list file as UTF-8 plain text.") from None
        except OSError:
            raise InputError("Cannot read the --list file. Check file permissions.") from None


def _read_pdf(path: Path, edition: str) -> list[str]:
    stream, size = _open_regular(path, f"{edition} PDF", 100 * 1024**2)
    with stream:
        if not size:
            raise InputError(f"The {edition} PDF is empty. Choose a complete copy.")

        from pypdf import PdfReader

        previous = logging.root.manager.disable
        try:
            logging.disable(logging.CRITICAL)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                reader = PdfReader(stream, strict=True)
                if reader.is_encrypted:
                    raise InputError(f"The {edition} PDF is encrypted. Choose an unencrypted copy.")
                if not 1 <= len(reader.pages) <= 1000:
                    raise InputError(f"The {edition} PDF must have 1 to 1,000 pages.")
                texts = []
                total = 0
                for number, page in enumerate(reader.pages, 1):
                    text = page.extract_text()
                    total += len(text)
                    if len(text) > 100000:
                        raise InputError(f"The {edition} PDF exceeds 100,000 characters on page {number}.")
                    if total > 5000000:
                        raise InputError(f"The {edition} PDF exceeds 5,000,000 extracted characters.")
                    texts.append(text)
                return texts
        except InputError:
            raise
        except PermissionError:
            raise InputError(f"Cannot access the {edition} PDF. Check file permissions.") from None
        except Exception:
            raise InputError(f"Cannot read the {edition} PDF. Check file access or re-export the PDF.") from None
        finally:
            logging.disable(previous)


def _run(argv) -> int:
    args = _arguments(argv)
    if args.out.exists() or args.out.is_symlink():
        raise InputError("The --out path already exists. Choose a new directory name.")
    if not args.out.parent.is_dir():
        raise InputError("Choose an existing parent directory for --out.")
    spec = args.pages if args.list is None else _read_list(args.list)
    old = _read_pdf(args.old, "old")
    pages = parse_pages(spec, len(old))
    rows = map_pages(old, _read_pdf(args.new, "new"), pages)
    write_report(args.out, rows, with_json=args.with_json)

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


def main(argv=None) -> int:
    try:
        return _run(argv)
    except KeyboardInterrupt:
        print("Interrupted. Check the output directory before retrying.", file=sys.stderr)
        return 130
    except InputError as error:
        print(f"Error: {error}", file=sys.stderr)
    except (OSError, ValueError):
        print("Error: Check input encoding, output location and permissions.", file=sys.stderr)
    return 2
