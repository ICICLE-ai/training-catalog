"""Heading-aware chunking with overlap (stdlib only).

1. Split a page into sections at H2/H3 headings. A chunk never crosses a section,
   so every chunk has one heading path ("How-To Guides > Install").
2. Inside a section, pack whole blocks (paragraphs, lists, tables, code fences) up to
   TARGET_TOKENS. When a section has to be split, the next chunk starts with the last
   ~OVERLAP_TOKENS of the previous one (whole sentences/lines), so an answer that
   straddles a split point is still found.
3. A block larger than MAX_TOKENS is split by sentences (prose) or lines (code).
4. Sections smaller than MIN_TOKENS merge into the previous chunk of the same page.
5. On glossary pages, every "* **Term:** ..." item is its own chunk, so one letter's
   section doesn't match every question that mentions any of its terms.

Token counts are estimated as characters / 4, which is close enough for budgeting
against EmbeddingGemma's context (2k tokens) and keeps this dependency-free.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from textclean import BOILERPLATE_HEADINGS, FENCE

CHUNKER_VERSION = "chunker-v1"
TARGET_TOKENS = 350
MAX_TOKENS = 500
OVERLAP_TOKENS = 50
MIN_TOKENS = 40

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9`\"'(\[])")


def tokens(text: str) -> int:
    return (len(text) + 3) // 4


@dataclass
class Section:
    path: list[str]          # heading path below the page title
    anchor: str              # slug of the deepest H2/H3, "" for the page intro
    text: str


@dataclass
class Chunk:
    path: list[str]
    anchor: str
    ordinal: int             # position inside its section
    text: str
    merged_paths: list[list[str]] = field(default_factory=list)
    atomic: bool = False     # a glossary term: never merged with its neighbours


def slugify(heading: str) -> str:
    """GitHub/Docusaurus-style anchor: lowercase, drop punctuation, spaces -> '-'."""
    h = re.sub(r"`|\*|_{2,}", "", heading).strip().lower()
    h = re.sub(r"[^\w\- ]", "", h, flags=re.UNICODE)
    return re.sub(r"\s", "-", h)


def split_sections(text: str, page_title: str) -> list[Section]:
    """Split on H1-H3 outside code fences. H1 is the page title; H4+ stay inline."""
    sections: list[Section] = []
    path: list[str] = []
    anchor = ""
    buf: list[str] = []
    in_fence: str | None = None

    def flush() -> None:
        body = "\n".join(buf).strip()
        if body and not _is_boilerplate(path):
            sections.append(Section(list(path), anchor, body))
        buf.clear()

    for line in text.split("\n"):
        stripped = line.strip()
        m = FENCE.match(stripped)
        if m:
            if in_fence is None:
                in_fence = m.group(1)
            elif stripped.startswith(in_fence):
                in_fence = None
        h = None if in_fence or m else HEADING.match(line)
        if h and len(h.group(1)) <= 3:
            flush()
            level, title = len(h.group(1)), h.group(2).strip()
            if level == 1:
                path, anchor = [], ""
                if title.strip().lower() != page_title.strip().lower():
                    path = [title]
            else:
                depth = level - 2  # H2 -> 0, H3 -> 1
                path = path[:depth] + [title]
                anchor = slugify(title)
            continue
        buf.append(line)
    flush()
    return sections


def _is_boilerplate(path: list[str]) -> bool:
    return any(p.strip().lower() in BOILERPLATE_HEADINGS for p in path)


def split_blocks(text: str) -> list[str]:
    """Blank-line separated blocks; a fenced code block is one block even with blank lines."""
    blocks: list[str] = []
    buf: list[str] = []
    in_fence: str | None = None
    for line in text.split("\n"):
        m = FENCE.match(line.strip())
        if in_fence is None and m:
            if buf:
                blocks.append("\n".join(buf))
            buf, in_fence = [line], m.group(1)
            continue
        if in_fence is not None:
            buf.append(line)
            if line.strip().startswith(in_fence) and len(buf) > 1:
                blocks.append("\n".join(buf))
                buf, in_fence = [], None
            continue
        if not line.strip():
            if buf:
                blocks.append("\n".join(buf))
                buf = []
        else:
            buf.append(line)
    if buf:
        blocks.append("\n".join(buf))
    return [b for b in (b.strip("\n") for b in blocks) if b.strip()]


def _pieces(block: str) -> list[str]:
    """Split an oversized block into sentence (prose) or line (code/list/table) pieces."""
    if FENCE.match(block.strip()) or "\n" in block.strip():
        return [ln for ln in block.split("\n")]
    return SENTENCE_END.split(block)


def _join(pieces: list[str], block: str) -> str:
    sep = "\n" if (FENCE.match(block.strip()) or "\n" in block.strip()) else " "
    return sep.join(pieces)


def _units(blocks: list[str]) -> list[str]:
    """Blocks, with any block above MAX_TOKENS broken into <=TARGET-sized units."""
    units: list[str] = []
    for block in blocks:
        if tokens(block) <= MAX_TOKENS:
            units.append(block)
            continue
        fence = FENCE.match(block.strip())
        opener = block.strip().split("\n", 1)[0] if fence else ""
        cur: list[str] = []
        for piece in _pieces(block):
            if cur and tokens(_join(cur + [piece], block)) > TARGET_TOKENS:
                units.append(_close_fence(_join(cur, block), opener))
                cur = [opener] if fence else []
            cur.append(piece)
        if cur:
            units.append(_close_fence(_join(cur, block), opener))
    return units


def _close_fence(text: str, opener: str) -> str:
    """Keep every piece of a split code block a valid fence."""
    if not opener:
        return text
    fence = FENCE.match(opener.strip()).group(1)  # type: ignore[union-attr]
    if not text.lstrip().startswith(fence):
        text = opener + "\n" + text
    if not text.rstrip().endswith(fence) or text.strip() == opener.strip():
        text = text + "\n" + fence
    return text


def _tail(text: str, budget: int) -> str:
    """The last whole sentences/lines of text that fit in `budget` tokens."""
    if FENCE.match(text.strip()):
        return ""  # don't overlap into the middle of a code block
    parts = text.split("\n") if "\n" in text else SENTENCE_END.split(text)
    out: list[str] = []
    for part in reversed(parts):
        if tokens(" ".join(out + [part])) > budget:
            break
        out.insert(0, part)
    sep = "\n" if "\n" in text else " "
    return sep.join(out).strip()


DEFINITION = re.compile(r"^[*-]\s+\*\*(.+?)\*\*")


def _definitions(text: str) -> tuple[list[tuple[str, str]], str]:
    """Glossary items ("* **Term:** meaning", nested examples allowed) -> ([(term, item)], rest),
    where rest is every other line of the section (e.g. a list of sources)."""
    items: list[tuple[str, list[str]]] = []
    rest: list[str] = []
    in_item = False
    for line in text.split("\n"):
        m = DEFINITION.match(line)
        if m:
            items.append((m.group(1).strip().rstrip(":").strip(), [line]))
            in_item = True
        elif in_item and (line.startswith((" ", "\t")) or not line.strip()):
            items[-1][1].append(line)
        else:
            in_item = False
            rest.append(line)
    rest_text = "\n".join(l for l in rest if l.strip() not in ("---", "***")).strip()
    return [(term, "\n".join(lines).strip()) for term, lines in items], rest_text


def chunk_section(section: Section, glossary: bool = False) -> list[Chunk]:
    if glossary:
        defs, rest = _definitions(section.text)
        if defs:
            chunks = [Chunk(section.path + [term], section.anchor, i, item, atomic=True) for i, (term, item) in enumerate(defs)]
            if len(re.findall(r"[A-Za-z]{3,}", rest)) >= 5:
                chunks.append(Chunk(section.path, section.anchor, len(chunks), rest, atomic=True))
            return chunks
    units = _units(split_blocks(section.text))
    chunks: list[Chunk] = []
    cur: list[str] = []
    for unit in units:
        if cur and tokens("\n\n".join(cur + [unit])) > TARGET_TOKENS:
            chunks.append(Chunk(section.path, section.anchor, len(chunks), "\n\n".join(cur)))
            overlap = _tail(cur[-1], OVERLAP_TOKENS)
            cur = [overlap] if overlap and overlap != unit else []
        cur.append(unit)
    if cur:
        chunks.append(Chunk(section.path, section.anchor, len(chunks), "\n\n".join(cur)))
    return chunks


def chunk_page(text: str, page_title: str) -> list[Chunk]:
    out: list[Chunk] = []
    glossary = "glossary" in page_title.lower()
    for section in split_sections(text, page_title):
        for chunk in chunk_section(section, glossary):
            prev = out[-1] if out else None
            small = tokens(chunk.text) < MIN_TOKENS and chunk.ordinal == 0 and not chunk.atomic
            if prev and small and not prev.atomic and tokens(prev.text) + tokens(chunk.text) <= MAX_TOKENS:
                heading = "#" * (len(chunk.path) + 1) + " " + chunk.path[-1] if chunk.path else ""
                prev.text = f"{prev.text}\n\n{heading}\n{chunk.text}".replace("\n\n\n", "\n\n")
                prev.merged_paths.append(chunk.path)
                continue
            out.append(chunk)
    return out
