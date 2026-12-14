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
RELEASE_TAG = re.compile(r"^Release (\d{4}-\d{2})$")
GITHUB_REPO = re.compile(r"https://github\.com/([\w.-]+)/([\w.-]+)")
HF_REPO = re.compile(r"https://huggingface\.co/(?:(?:datasets|spaces)/)?[\w.-]+/[\w.-]+")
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
        for tag in page["tags"]:
            m = RELEASE_TAG.match(tag)
            (c["releases"].add(m.group(1)) if m else c["tags"].add(tag))
        if is_main or "repo_url" not in c:
            gh = GITHUB_REPO.search(page["body"])
            hf = HF_REPO.search(page["body"])
            if gh and (is_main or "repo_url" not in c):
                c["repo_url"] = f"https://github.com/{gh.group(1)}/{gh.group(2).removesuffix('.git')}"
            elif hf and "repo_url" not in c:
                c["repo_url"] = hf.group(0)
            lic = LICENSE_BADGE.search(page["body"])
            if lic and (is_main or "license_url" not in c):
                c["license_url"] = lic.group(1)
        slug = slugs.get(page["folder_label"])
        if slug:
            c["category_url"] = _url(origin, f"{base_url}docs/category/{slug}")
    for page in pages:
        if page["plugin"] == "api" and page.get("api_info") and page["folder"] in info:
            info[page["folder"]]["api_url"] = _url(origin, page["permalink"])
    return info


def _page_label(page: dict, component: str) -> str:
    title = page["title"]
    if component and title.lower().startswith(component.lower() + ":"):
        return title[len(component) + 1:].strip()
    return title


def build_records(manifest: dict, embed_profile: str, indexed_commit: str = "", indexed_at: str = "") -> list[Record]:
    site = manifest["site"]
    origin = site["origin"]
    pages = manifest["pages"]
    components = _component_info(pages, origin, site["base_url"], manifest.get("category_slugs", {}))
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
            metadata = {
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
                "source_path": f"my-website/{page['source']}",
                "chunk_index": i,
                "chunk_count": len(chunks),
                "token_estimate": tokens(ch.text),
                "indexed_commit": indexed_commit or None,
                "indexed_at": indexed_at or None,
            }
            metadata = {k: v for k, v in metadata.items() if v not in (None, [], "")}
            content_hash = sha(embed_profile, breadcrumb, ch.text)
            metadata["content_hash"] = content_hash
            metadata["meta_hash"] = meta_hash(metadata)
            records.append(Record(key, content_hash, breadcrumb, ch.text, f"{breadcrumb}\n\n{ch.text}", metadata))
    return records


def embed_profile(model: str, dimensions: int) -> str:
    return f"{model}|{dimensions}d|doc-title-template|{CHUNKER_VERSION}"
