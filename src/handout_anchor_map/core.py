"""Conservative text matching. Only full-string equality can assign a page."""

import heapq
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from zlib import crc32


class InputError(ValueError):
    """Safe, fixed messages that may be displayed to a user."""


@dataclass(frozen=True)
class Row:
    old_page: int
    new_page: int | None
    status: str
    reason: str
    candidates: tuple[int, ...] = ()


LIST_LIMIT = 65536
ENTRY_LIMIT = 10000
MIN_ALNUM = 48
MIN_WINDOWS = 24
HINT_THRESHOLD = 0.35
RIVAL_THRESHOLD = 0.70


def parse_pages(spec: str, total: int) -> list[int]:
    if len(spec.encode("utf-8")) > LIST_LIMIT:
        raise InputError("Page list exceeds 64 KiB.")
    pages = []
    for line in spec.removeprefix("\ufeff").splitlines():
        if not line.strip():
            continue
        for field in re.split(r"[,，、]", line):
            match = re.fullmatch(r"\s*([0-9]{1,8})(?:\s*[-–]\s*([0-9]{1,8}))?\s*", field)
            if not match:
                raise InputError("Use comma or newline separated page numbers and ranges like 1,3-5.")
            start = int(match[1])
            end = int(match[2] or match[1])
            if not 1 <= start <= end <= total:
                raise InputError(f"Use ascending ranges within old PDF pages 1 to {total}.")
            if len(pages) + end - start + 1 > ENTRY_LIMIT:
                raise InputError("Page list exceeds 10,000 entries.")
            pages.extend(range(start, end + 1))
    if not pages:
        raise InputError("Page list is empty.")
    return pages


_FOOTER = re.compile(
    r"(?:Page\s+([0-9]+)(?:\s+of\s+([0-9]+))?|第\s*([0-9]+)\s*页)", re.I
)


def _normalize(texts: list[str]) -> list[tuple[str, str]]:
    # Require the same label format to agree with physical positions repeatedly.
    footers = defaultdict(list)
    pages = []
    for number, raw in enumerate(texts, 1):
        lines = unicodedata.normalize("NFC", raw).strip().splitlines()
        pages.append(lines)
        match = _FOOTER.fullmatch(lines[-1].strip()) if lines else None
        if match and (match[1] or match[3]) == str(number):
            if match[2] is None or match[2] == str(len(texts)):
                footers[match.lastindex].append(lines)
    for group in footers.values():
        if len(group) >= 2:
            for lines in group:
                lines.pop()
    # Keep the first line for rejecting weak evidence. Full text still decides equality.
    return [(" ".join(" ".join(lines).split()), "".join(lines[0].split()) if lines else "")
            for lines in pages]


def _sketch(text: str) -> set[int]:
    # Bottom-k sampling bounds comparison costs. Hash collisions can only affect
    # review flags and suggestions. No hash is used to establish equality.
    grams = {crc32(text[i:i + 5].encode("utf-8")) for i in range(len(text) - 4)}
    return set(heapq.nsmallest(128, grams))


class _Edition:
    def __init__(self, texts: list[str]):
        pages = _normalize(texts)
        self.text = [text for text, _ in pages]
        headings = Counter(first for _, first in pages)
        self.short_after_header = set()
        self.fragments = []
        self.positions = defaultdict(list)
        self.templates = defaultdict(list)
        self.sketches = []
        self.compact = []
        self.substantial = []
        for i, (text, first) in enumerate(pages, 1):
            self.positions[text].append(i)
            # Looser representations may veto a match, never confirm one.
            compact = text.replace(" ", "")
            self.compact.append(compact)
            self.templates[_template(compact)].append(i)
            sketch = _sketch(compact)
            self.sketches.append(sketch)
            alnum = sum(c.isalnum() for c in compact)
            self.substantial.append(alnum >= MIN_ALNUM and len(sketch) >= MIN_WINDOWS)
            body = compact[len(first):]
            # Removing a prefix loses at most one window per removed character.
            # Only resample if this lower bound cannot establish enough variety.
            substantial_body = (
                bool(body) and self.substantial[-1]
                and alnum - sum(c.isalnum() for c in first) >= MIN_ALNUM
                and (len(sketch) - len(first) >= MIN_WINDOWS or len(_sketch(body)) >= MIN_WINDOWS)
            )
            self.fragments.append(body if substantial_body else None)
            if body and headings[first] > 1 and not substantial_body:
                self.short_after_header.add(i)

    def overlaps(self, text: str, sketch: set[int]) -> list[tuple[float, int]]:
        hits = []
        for index, other in enumerate(self.sketches):
            common = len(sketch & other)
            score = 2 * common / (len(sketch) + len(other))
            # A split or merge may have little overlap in a fixed-size sample.
            # Treat a substantial verbatim fragment as a rival even when a
            # separate full copy of the original page is also present.
            candidate = self.compact[index]
            if self.substantial[index] and (candidate in text or text in candidate):
                score = max(score, RIVAL_THRESHOLD)
            # A split can acquire a new first-line title in either edition.
            elif self.fragments[index] and self.fragments[index] in text:
                score = max(score, RIVAL_THRESHOLD)
            if score >= HINT_THRESHOLD:
                hits.append((score, index + 1))
        return sorted(hits, key=lambda item: (-item[0], item[1]))


def _template(text: str) -> str:
    return re.sub(r"\d+", "#", text)


def _match(number: int, old: _Edition, new: _Edition) -> Row:
    text = old.text[number - 1]
    sketch = old.sketches[number - 1]
    exact = new.positions.get(text, [])

    def review(reason: str, choices=()) -> Row:
        return Row(number, None, "review", reason, tuple(choices[:5]))

    if not text:
        return review("no_text")
    if "\x00" in text or "\ufffd" in text:
        return review("unreadable_text", exact)
    if not old.substantial[number - 1]:
        return review("short_text", exact)
    if len(old.positions[text]) > 1:
        return review("duplicate_old", exact)
    if len(exact) > 1:
        return review("duplicate_new", exact)
    if number in old.short_after_header or (exact and exact[0] in new.short_after_header):
        return review("short_text", exact)

    compact = old.compact[number - 1]
    template = _template(compact)
    related = new.templates.get(template, [])
    hits = new.overlaps(compact, sketch)
    choices = list(dict.fromkeys([*exact, *related, *(page for _, page in hits)]))
    if not exact:
        return review("text_changed" if choices else "no_match", choices)

    # Even an exact match can be misleading among almost identical worksheets.
    if (len(old.templates[template]) > 1 or len(related) > 1
            or _has_rival(hits) or _has_rival(old.overlaps(compact, sketch))):
        return review("similar_pages", choices)
    target = exact[0]
    return Row(number, target, "unchanged" if number == target else "moved", "unique_text")


def _has_rival(hits: list[tuple[float, int]]) -> bool:
    # The first hit is a perfect score for the page itself or its exact match.
    return len(hits) > 1 and hits[1][0] >= RIVAL_THRESHOLD


def map_pages(old_texts: list[str], new_texts: list[str], pages: list[int]) -> list[Row]:
    """Map validated physical positions, retaining list order and repetitions."""
    old, new = _Edition(old_texts), _Edition(new_texts)
    results = {page: _match(page, old, new) for page in dict.fromkeys(pages)}
    return [results[page] for page in pages]
