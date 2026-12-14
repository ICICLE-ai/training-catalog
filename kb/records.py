"""kb-manifest.json -> chunk records with full metadata (stdlib only).

Each record carries two hashes:
  chunk_key     identity: page URL + heading path + position in the section.
                "Is this the same chunk as one already in the store?"
  content_hash  what was embedded: embed profile + title + text.
                "Does it need a new vector?"
and meta_hash over the stable metadata, so a tag or release change updates the
point's metadata without re-embedding it.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from urllib.parse import quote

from chunker import CHUNKER_VERSION, chunk_page, tokens
from textclean import clean_api_mdx, clean_markdown

KB_SOURCE = "training-catalog"
KB_SCHEMA = 1

SECTION_NAMES = {
    "docs": "Components",
    "api": "API References",
    "Education": "Education",
    "workshops": "Workshops",
    "other_resources": "Resources",
}
DOC_TYPES = {"tutorials": "tutorial", "how-to": "how-to", "explanation": "explanation", "reference": "reference"}
RELEASE_TAG = re.compile(r"^Release (\d{4}-\d{2})[A-Za-z]?$")  # "Release 2026-07A" counts as 2026-07
GITHUB_REPO = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+)")
HF_REPO = re.compile(r"https://huggingface\.co/(?:(?:datasets|spaces)/)?[\w.-]+/[\w.-]+")
# A badge that links to a repo: "[![GitHub Repo](img)](https://github.com/Org/Repo)". The
# doc deploy standardizes this badge on every component page, so it beats any other link
# (READMEs also link to templates, upstream projects and related repos).
REPO_BADGE = re.compile(r"\[!\[[^\]]*\]\([^)]*\)\]\((https://(?:github\.com|huggingface\.co)/[^)\s]+)\)")
NOT_A_REPO = ("/actions/", "/blob/", "/tree/", "/issues", "/pulls", "/releases", "/wiki")
LICENSE_BADGE = re.compile(r"\[!\[[^\]]*licen[sc]e[^\]]*\]\([^)]*\)\]\(([^)\s]+)\)", re.I)
# Metadata fields that change on every run and must not trigger a metadata update.
VOLATILE = {"indexed_commit", "indexed_at", "meta_hash"}


@dataclass
class Record:
    chunk_key: str
    content_hash: str
    title: str          # breadcrumb, sent as the embed `title` (document prompt)
    text: str           # chunk body, sent as the embed `input`
    store_text: str     # breadcrumb + body, stored as the point's chunk (BM25 + rerank)
    metadata: dict


def sha(*parts: str, n: int = 64) -> str:
    return hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()[:n]


def meta_hash(metadata: dict) -> str:
    stable = {k: v for k, v in metadata.items() if k not in VOLATILE}
    return sha(json.dumps(stable, sort_keys=True, ensure_ascii=False), n=16)


def _url(origin: str, permalink: str, anchor: str = "") -> str:
    url = origin + quote(permalink, safe="/-_.~")
    return f"{url}#{anchor}" if anchor else url


def _doc_type(page: dict) -> str:
    plugin = page["plugin"]
    stem = page["source"].rsplit("/", 1)[-1].split(".", 1)[0].lower()
    if plugin == "docs":
        return DOC_TYPES.get(stem, "overview")
    if plugin == "api":
        if page.get("api_info"):
            return "api-overview"
        return "api-endpoint" if page["source"].endswith(".api.mdx") else "overview"
    return {"Education": "education", "workshops": "workshop", "other_resources": "resource"}.get(plugin, "page")


def _component_info(pages: list[dict], origin: str, base_url: str, slugs: dict) -> dict[str, dict]:
    """Per component (docs folder): repo, license, category page, releases, thrust tags."""
    info: dict[str, dict] = {}
    for page in pages:
        if page["plugin"] != "docs" or not page["folder"]:
            continue
        c = info.setdefault(page["folder_label"], {"tags": set(), "releases": set()})
        stem = page["source"].rsplit("/", 1)[-1].split(".", 1)[0].lower()
        is_main = stem not in DOC_TYPES
        if page.get("last_updated") and page["last_updated"] > c.get("last_updated", ""):
            c["last_updated"] = page["last_updated"]
        if is_main and page.get("description"):
            c["description"] = _first_sentence(page["description"])
        for tag in page["tags"]:
            m = RELEASE_TAG.match(tag)
            (c["releases"].add(m.group(1)) if m else c["tags"].add(tag))
        found = _repo_link(page["body"])
        if found:
            rank = found[0] + (0 if is_main else 3)  # the main page outranks sub-pages
            if rank < c.get("_repo_rank", 99):
                c["repo_url"], c["_repo_rank"] = found[1], rank
        if is_main or "license_url" not in c:
            lic = LICENSE_BADGE.search(page["body"])
            if lic and (is_main or "license_url" not in c):
                c["license_url"] = lic.group(1)
        slug = slugs.get(page["folder_label"])
        if slug:
            c["category_url"] = _url(origin, f"{base_url}docs/category/{slug}")
    for c in info.values():
        c.pop("_repo_rank", None)
    for page in pages:
        if page["plugin"] == "api" and page.get("api_info") and page["folder"] in info:
            info[page["folder"]]["api_url"] = _url(origin, page["permalink"])
    return info


def _first_sentence(text: str, limit: int = 220) -> str:
    m = re.match(r"(.+?[.!?])(\s|$)", text.strip())
    out = (m.group(1) if m else text.strip())
    return out if len(out) <= limit else out[: limit - 1].rsplit(" ", 1)[0] + "…"


def _repo_link(body: str) -> tuple[int, str] | None:
    """Best repo link on a page: (rank, url), lower rank wins. Badge 0, GitHub link 1, HF link 2."""
    for url in REPO_BADGE.findall(body):
        if not any(x in url for x in NOT_A_REPO):
            gh = GITHUB_REPO.match(url)
            if gh:
                return 0, f"https://github.com/{gh.group(1)}/{gh.group(2).removesuffix('.git')}"
            hf = HF_REPO.match(url)
            if hf:
                return 0, hf.group(0)
    gh = GITHUB_REPO.search(body)
    if gh:
        return 1, f"https://github.com/{gh.group(1)}/{gh.group(2).removesuffix('.git')}"
    hf = HF_REPO.search(body)
    return (2, hf.group(0)) if hf else None


def _page_label(page: dict, component: str) -> str:
    title = page["title"]
    if component and title.lower().startswith(component.lower() + ":"):
        return title[len(component) + 1:].strip()
    return title


SITE_NAME = "ICICLE AI Training Catalog"
SUMMARY_BUDGET = 1200  # tokens per summary chunk (EmbeddingGemma reads 2k)


def _header(meta: dict) -> str:
    """Facts that live in metadata, repeated as text so an LLM reading the chunk (and
    keyword search) sees them: component, tags, releases, repo, API, license, page."""
    lines = []
    if meta.get("component"):
        lines.append(f"Component: {meta['component']}")
    else:
        lines.append(f"Section: {meta.get('section', '')}")
    if meta.get("tags"):
        lines.append("Tags: " + ", ".join(meta["tags"]))
    if meta.get("releases"):
        lines.append("Released in ICICLE releases: " + ", ".join(meta["releases"]))
    for key, label in (("repo_url", "Repository"), ("api_url", "API reference"),
                       ("license_url", "License"), ("category_url", "Catalog page")):
        if meta.get(key):
            lines.append(f"{label}: {meta[key]}")
    if meta.get("last_updated"):
        lines.append(f"Page last updated: {meta['last_updated'][:10]}")
    if meta.get("component_last_updated"):
        lines.append(f"Component docs last updated: {meta['component_last_updated'][:10]}")
    lines.append(f"Source page: {meta['anchor_url']}")
    return "\n".join(lines)


def _finish(key: str, title: str, text: str, metadata: dict, embed_profile: str) -> Record:
    """Drop empty fields, attach hashes, build the stored text."""
    metadata = {k: v for k, v in metadata.items() if v not in (None, [], "")}
    store_text = f"{_header(metadata)}\n\n{title}\n\n{text}"
    content_hash = sha(embed_profile, title, text)
    metadata["content_hash"] = content_hash
    metadata["text_hash"] = sha(store_text, n=16)  # header changes patch the point, no re-embed
    metadata["meta_hash"] = meta_hash(metadata)
    return Record(key, content_hash, title, text, store_text, metadata)


def build_records(manifest: dict, embed_profile: str, indexed_commit: str = "", indexed_at: str = "") -> list[Record]:
    site = manifest["site"]
    origin = site["origin"]
    pages = manifest["pages"]
    components = _component_info(pages, origin, site["base_url"], manifest.get("category_slugs", {}))
    stamp = {"indexed_commit": indexed_commit or None, "indexed_at": indexed_at or None}
    records: list[Record] = []
    seen: set[str] = set()

    for page in pages:
        plugin = page["plugin"]
        component = page["folder_label"] if plugin in ("docs", "api") else ""
        comp = components.get(component, {})
        clean = clean_api_mdx(page["body"]) if page["source"].endswith(".mdx") and plugin == "api" else clean_markdown(page["body"])
        chunks = chunk_page(clean, page["title"])
        if not chunks:
            continue
        page_url = _url(origin, page["permalink"])
        page_label = _page_label(page, component)
        root = component or (page["folder_label"] if plugin != "other_resources" else "") or SECTION_NAMES.get(plugin, plugin)
        page_tags = {t for t in page["tags"] if not RELEASE_TAG.match(t)}
        page_releases = {RELEASE_TAG.match(t).group(1) for t in page["tags"] if RELEASE_TAG.match(t)}
        releases = sorted(page_releases | comp.get("releases", set()))
        tags = sorted(page_tags | comp.get("tags", set()))

        for i, ch in enumerate(chunks):
            crumbs = [root]
            if page_label and page_label != root:
                crumbs.append(page_label)
            crumbs += [p for p in ch.path if p not in crumbs]
            breadcrumb = " › ".join(crumbs)
            key = sha(page["permalink"], "\x1e".join(ch.path), str(ch.ordinal), n=24)
            if key in seen:  # identical heading path twice on one page
                key = sha(key, str(i), n=24)
            seen.add(key)
            records.append(_finish(key, breadcrumb, ch.text, {
                "kb_source": KB_SOURCE,
                "kb_schema": KB_SCHEMA,
                "chunk_key": key,
                "embed_profile": embed_profile,
                "section": SECTION_NAMES.get(plugin, plugin),
                "doc_type": _doc_type(page),
                "component": component or None,
                "page_title": page["title"],
                "page_url": page_url,
                "anchor_url": _url(origin, page["permalink"], ch.anchor),
                "breadcrumbs": breadcrumb,
                "heading_path": ch.path,
                "tags": tags,
                "releases": releases,
                "release": releases[-1] if releases else None,
                "repo_url": comp.get("repo_url"),
                "license_url": comp.get("license_url"),
                "api_url": comp.get("api_url"),
                "category_url": comp.get("category_url"),
                "last_updated": page.get("last_updated"),
                "component_last_updated": comp.get("last_updated"),
                "source_path": f"my-website/{page['source']}",
                "chunk_index": i,
                "chunk_count": len(chunks),
                "token_estimate": tokens(ch.text),
                **stamp,
            }, embed_profile))

    records += summary_records(manifest, components, embed_profile, stamp)
    return records


def _entry(name: str, c: dict) -> str:
    parts = [f"- {name}"]
    if c.get("description"):
        parts.append(f": {c['description']}")
    extra = []
    if c.get("tags"):
        extra.append("tags " + ", ".join(sorted(c["tags"])))
    if c.get("releases"):
        extra.append("releases " + ", ".join(sorted(c["releases"])))
    if c.get("last_updated"):
        extra.append("docs last updated " + c["last_updated"][:10])
    if extra:
        parts.append(f" ({'; '.join(extra)})")
    links = [f"{label} {c[k]}" for k, label in (("category_url", "Docs:"), ("repo_url", "Repo:"), ("api_url", "API:")) if c.get(k)]
    if links:
        parts.append(". " + " ".join(links))
    return "".join(parts)


def _pack(intro: str, lines: list[str]) -> list[str]:
    """Split a long list into parts under SUMMARY_BUDGET, each starting with the intro."""
    parts, cur = [], []
    for line in lines:
        if cur and tokens("\n".join([intro, *cur, line])) > SUMMARY_BUDGET:
            parts.append(cur)
            cur = []
        cur.append(line)
    if cur:
        parts.append(cur)
    n = len(parts)
    return [intro + (f" (part {i + 1} of {n})" if n > 1 else "") + "\n\n" + "\n".join(p) for i, p in enumerate(parts)]


def summary_records(manifest: dict, components: dict[str, dict], embed_profile: str, stamp: dict) -> list[Record]:
    """Index chunks for list questions ("what was released in 2026-11?", "which components
    are in Smart-Foodsheds?", "what is in the catalog?"), mirroring the site's tag pages."""
    origin = manifest["site"]["origin"]
    base = manifest["site"]["base_url"]
    tag_pages = manifest.get("tag_pages", {})
    by_release: dict[str, list[str]] = {}
    by_tag: dict[str, list[str]] = {}
    for name, c in components.items():
        for r in c.get("releases", ()):
            by_release.setdefault(r, []).append(name)
        for t in c.get("tags", ()):
            by_tag.setdefault(t, []).append(name)

    out: list[Record] = []

    def emit(kind: str, label: str, title: str, intro: str, names: list[str], url: str, extra: dict,
             order=None) -> None:
        ordered = order(names) if order else sorted(names, key=str.lower)
        lines = [_entry(n, components[n]) for n in ordered]
        newest = max((components[n].get("last_updated") or "" for n in names), default="") or None
        parts = _pack(intro, lines)
        for i, text in enumerate(parts):
            key = sha("summary", kind, label, str(i), n=24)
            out.append(_finish(key, title, text, {
                "kb_source": KB_SOURCE,
                "kb_schema": KB_SCHEMA,
                "chunk_key": key,
                "embed_profile": embed_profile,
                "section": "Catalog",
                "doc_type": f"{kind}-summary",
                "page_title": title.split(" › ")[-1],
                "page_url": url,
                "anchor_url": url,
                "breadcrumbs": title,
                "components": sorted(names, key=str.lower),
                "chunk_index": i,
                "chunk_count": len(parts),
                "token_estimate": tokens(text),
                "last_updated": newest,
                **extra,
                **stamp,
            }, embed_profile))

    tag_url = lambda label, fallback: _url(origin, tag_pages.get(label) or f"{base}docs/tags/{fallback}")
    releases = sorted(by_release, reverse=True)
    for r in releases:
        names = by_release[r]
        label = f"Release {r}"
        emit("release", r, f"{SITE_NAME} › Releases › {label}",
             f"ICICLE release {r} ({label}) of the {SITE_NAME} includes these {len(names)} components "
             f"(new or updated in {r}):",
             names, tag_url(label, f"release-{r}"), {"release": r, "releases": [r]})
    for t in sorted(by_tag, key=str.lower):
        names = by_tag[t]
        emit("tag", t, f"{SITE_NAME} › Tags › {t}",
             f"Components tagged {t} in the {SITE_NAME} ({len(names)} components):",
             names, tag_url(t, re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")), {"tags": [t]})

    names = list(components)
    by_date = lambda ns: sorted(ns, key=lambda n: components[n].get("last_updated") or "", reverse=True)
    emit("recent", "all", f"{SITE_NAME} › Recently updated components",
         f"Components of the {SITE_NAME}, most recently updated documentation first "
         f"(date = last change to the component's catalog pages):",
         names, _url(origin, f"{base}docs/intro"), {}, order=by_date)

    latest = releases[0] if releases else None
    intro = (f"The {SITE_NAME} documents {len(names)} ICICLE components."
             + (f" The latest release is {latest} with {len(by_release[latest])} components." if latest else "")
             + " Releases (newest first): " + ", ".join(f"{r} ({len(by_release[r])})" for r in releases) + "."
             + " Tags: " + ", ".join(f"{t} ({len(by_tag[t])})" for t in sorted(by_tag, key=str.lower)) + "."
             + " All components:")
    emit("catalog", "all", f"{SITE_NAME} › All components", intro, names,
         _url(origin, f"{base}docs/intro"), {"release": latest})
    return out


def embed_profile(model: str, dimensions: int) -> str:
    return f"{model}|{dimensions}d|doc-title-template|{CHUNKER_VERSION}"
