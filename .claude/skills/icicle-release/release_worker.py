#!/usr/bin/env python3
"""release_worker.py — mechanical per-component pipeline for icicle-release MAP
workers. **Standard library only** (like api_parser.py / resource_parser.py); the
one venv-dependent step (readme_parser.py) is shelled out to the repo-root
`.venv`. Collapses the per-component tool round-trips into ONE call that prints
ONE compact JSON status line per component, so worker agents spend turns only on
judgment, not mechanics.

Run from anywhere inside the training-catalog repo. Subcommands:

  init      Create the shared run directory layout and normalize the release CSV
            into <run-dir>/rows.csv (canonical headers, tolerant column matching).
  run       Per component: check manifest (skip-if-unchanged) → fetch README via
            the GitHub API (cached under cache/readme/) → structure check →
            tags (README Tags line, CSV fallback; neither → flagged, failed) →
            readme_parser.py --only → api_parser.py stage + config-snippet (if
            OpenAPI) → resource_parser.py check-link (if Resource Link) → write a
            SKELETON bundles/<Component>.json (mechanical fields filled, judgment
            fields null) → update manifest.json.
  manifest  Recompute input hashes for every row and report changed/unchanged
            per component without deploying anything.

Typical worker call (from the brief):
  python3 .claude/skills/icicle-release/release_worker.py run \
      --run-dir .release-run/2026-07 --only "HARP, iSpLib" --log agent-1

Judgment fields left null for the worker LLM to fill in the bundle afterwards:
resource.description, resource.placement, catalog.depends_on,
catalog.component_version, notes. Never invent a version.

Set GITHUB_PAT to fetch READMEs/specs from private repos.
"""

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Tag resolution (README **Tags:** line first, CSV Tags fallback, else flag) is shared
# with readme_parser.py; the module is stdlib-only, so import it from its skill folder.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "icicle-tc-deploy-doc"))
from readme_tags import resolve_tags  # noqa: E402

CANONICAL_COLUMNS = [
    "Component", "README", "Tags", "Release Dates",
    "OpenAPI JSON", "Resource Link", "Component Catalog YAML File",
]
TRAINING_URL_BASE = "https://icicle-ai.github.io/training-catalog/docs/category"
STRUCTURE_HEADINGS = ("Tutorials", "How-To Guides", "Explanation")
JUDGMENT_NOTE = "filled by worker LLM — never invented by this script"


# -----------------------------
# Repo / CSV / URL helpers
# -----------------------------

def find_repo_root(start: Path) -> Path:
    """Walk up until my-website/docusaurus.config.js is found."""
    p = start.resolve()
    for cand in (p, *p.parents):
        if (cand / "my-website" / "docusaurus.config.js").exists():
            return cand
    raise SystemExit("error: not inside the training-catalog repo "
                     "(my-website/docusaurus.config.js not found upwards of cwd)")


def find_column(fieldnames, *candidates):
    """Case-insensitive, prefix-tolerant column resolution ('Tags: …' → Tags)."""
    lower = {c.strip().lower(): c for c in fieldnames if c}
    for cand in candidates:
        if cand.strip().lower() in lower:
            return lower[cand.strip().lower()]
    for cand in candidates:
        for k, orig in lower.items():
            if k.startswith(cand.strip().lower()):
                return orig
    return None


def slugify(name: str) -> str:
    """'ICICLE Vector DB Service' -> 'icicle-vector-db-service' (api slugs)."""
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


def category_slug(name: str) -> str:
    """Docusaurus category slug: lowercase, '&' dropped, spaces→'-'.
    'Intelligent Semantic Segmentation & Annotation' →
    'intelligent-semantic-segmentation--annotation'."""
    return name.strip().lower().replace("&", "").replace(" ", "-")


HF_REPO_RE = re.compile(
    r"^https?://(?:www\.)?huggingface\.co/((?:datasets/|spaces/)?[^/?#]+/[^/?#]+)/?$",
    re.IGNORECASE)


def _host(url: str) -> str:
    return urllib.parse.urlparse(url.strip()).netloc.lower()


def blob_to_raw(url: str) -> str:
    """GitHub blob -> raw.githubusercontent.com; Hugging Face blob -> /resolve/
    (HF serves raw bytes from the same host under /resolve/<branch>/<path>)."""
    url = url.strip()
    m = re.match(r"https?://github\.com/([^/]+)/([^/]+)/blob/(.+)$", url)
    if m:
        return "https://raw.githubusercontent.com/{}/{}/{}".format(*m.groups())
    if _host(url) in ("huggingface.co", "www.huggingface.co") and "/blob/" in url:
        return url.replace("/blob/", "/resolve/", 1)
    return url


def http_get(url: str, timeout: float = 30.0) -> bytes:
    headers = {"User-Agent": "icicle-release-worker"}
    host = _host(url)
    pat = os.environ.get("GITHUB_PAT")
    if pat and host in ("github.com", "raw.githubusercontent.com", "api.github.com"):
        headers["Authorization"] = f"Bearer {pat}"
    hf_token = os.environ.get("HF_TOKEN")
    if hf_token and host in ("huggingface.co", "www.huggingface.co"):
        headers["Authorization"] = f"Bearer {hf_token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_readme(repo_link: str) -> str:
    """Fetch the README body. A /blob/ link is fetched raw; a bare repo link goes
    through the GitHub API (handles default branch + README casing); a bare Hugging
    Face repo link reads README.md from its main branch."""
    link = repo_link.strip().rstrip("/")
    if "/blob/" in link or "/resolve/" in link:
        return http_get(blob_to_raw(link)).decode("utf-8", "replace")
    hf = HF_REPO_RE.match(link)
    if hf:
        return http_get(f"https://huggingface.co/{hf.group(1)}/resolve/main/README.md"
                        ).decode("utf-8", "replace")
    m = re.match(r"https?://github\.com/([^/]+)/([^/]+)$", link)
    if not m:
        raise ValueError(f"unrecognized README link: {repo_link}")
    owner, repo = m.groups()
    url = f"https://api.github.com/repos/{owner}/{repo}/readme"
    headers = {"User-Agent": "icicle-release-worker",
               "Accept": "application/vnd.github.raw+json"}
    pat = os.environ.get("GITHUB_PAT")
    if pat:
        headers["Authorization"] = f"Bearer {pat}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30.0) as resp:
        return resp.read().decode("utf-8", "replace")


# -----------------------------
# Run-dir / manifest plumbing
# -----------------------------

def run_paths(run_dir: Path) -> dict:
    return {
        "rows": run_dir / "rows.csv",
        "bundles": run_dir / "bundles",
        "manifest": run_dir / "manifest.json",
        "cache": run_dir / "cache" / "readme",
        "logs": run_dir / "logs",
    }


def load_manifest(path: Path) -> dict:
    if path.exists():
        return json.loads(path.read_text())
    return {"components": {}}


def save_manifest(path: Path, manifest: dict) -> None:
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


class ManifestLock:
    """Cross-process lockfile — parallel MAP workers share one manifest.json."""

    def __init__(self, manifest_path: Path):
        self.lock_path = manifest_path.with_suffix(".lock")

    def __enter__(self):
        for _ in range(600):  # up to ~30 s
            try:
                self.fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                return self
            except FileExistsError:
                time.sleep(0.05)
        raise SystemExit(f"error: could not acquire {self.lock_path}")

    def __exit__(self, *exc):
        os.close(self.fd)
        os.unlink(self.lock_path)


def update_manifest(manifest_path: Path, name: str, entry: dict) -> None:
    """Atomic per-component read-modify-write, safe under parallel workers."""
    with ManifestLock(manifest_path):
        manifest = load_manifest(manifest_path)
        manifest["components"][name] = entry
        save_manifest(manifest_path, manifest)


def load_rows(rows_csv: Path, only=None) -> list:
    if not rows_csv.exists():
        raise SystemExit(f"error: {rows_csv} not found — run `init` first")
    with rows_csv.open(newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if (r.get("Component") or "").strip()]
    if only:
        names = [n.strip().lower() for n in ",".join(only).split(",") if n.strip()]
        picked = [r for r in rows if r["Component"].strip().lower() in names]
        missing = set(names) - {r["Component"].strip().lower() for r in picked}
        if missing:
            print(f"warning: --only names not found, skipped: {', '.join(sorted(missing))}",
                  file=sys.stderr)
        rows = picked
    return rows


def input_hash(row: dict, readme_text: str, spec_bytes: bytes) -> str:
    """sha256 over everything that should trigger reprocessing when it changes."""
    h = hashlib.sha256()
    for part in (readme_text,
                 row.get("Tags", ""), row.get("Release Dates", ""),
                 row.get("OpenAPI JSON", ""), row.get("Resource Link", ""),
                 row.get("Component Catalog YAML File", "")):
        h.update(part.encode("utf-8"))
        h.update(b"\x00")
    h.update(spec_bytes or b"")
    return h.hexdigest()


def structure_warnings(readme_text: str) -> list:
    warns = []
    for heading in STRUCTURE_HEADINGS:
        if not re.search(rf"^#{{1,2}}\s*{re.escape(heading)}\b",
                         readme_text, re.IGNORECASE | re.MULTILINE):
            warns.append(f"missing '# {heading}' section")
    if not re.search(r"^#{1,3}\s*Licen[cs]e", readme_text, re.IGNORECASE | re.MULTILINE):
        warns.append("missing License section")
    return warns


# -----------------------------
# Subcommands
# -----------------------------

def cmd_init(args):
    repo_root = find_repo_root(Path.cwd())
    run_dir = (repo_root / args.run_dir).resolve()
    paths = run_paths(run_dir)
    for d in (paths["bundles"], paths["cache"], paths["logs"]):
        d.mkdir(parents=True, exist_ok=True)

    src = Path(args.csv)
    if not src.exists():
        raise SystemExit(f"error: CSV not found: {src}")
    with src.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        cols = {c: find_column(reader.fieldnames, c) for c in CANONICAL_COLUMNS}
        if not cols["Component"] or not cols["README"]:
            raise SystemExit("error: CSV needs at least Component and README columns")
        out_rows = []
        for r in reader:
            if not (r.get(cols["Component"]) or "").strip():
                continue
            out_rows.append({c: (r.get(cols[c]) or "").strip() if cols[c] else ""
                             for c in CANONICAL_COLUMNS})
    with paths["rows"].open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CANONICAL_COLUMNS)
        writer.writeheader()
        writer.writerows(out_rows)
    if not paths["manifest"].exists():
        save_manifest(paths["manifest"], {"release": args.release, "components": {}})
    print(json.dumps({"run_dir": str(run_dir), "rows": len(out_rows),
                      "release": args.release}))


def _fetch_and_hash(row: dict, cache_dir: Path):
    """Fetch README (cache it) + spec bytes; return (readme_text, spec_bytes, hash)."""
    readme_text = fetch_readme(row["README"])
    cache_dir.mkdir(parents=True, exist_ok=True)
    (cache_dir / f"{slugify(row['Component'])}.md").write_text(readme_text)
    spec_bytes = b""
    if row.get("OpenAPI JSON"):
        src = row["OpenAPI JSON"]
        if src.startswith(("http://", "https://")):
            spec_bytes = http_get(blob_to_raw(src))
        else:  # local spec file (api_parser stage accepts paths too)
            spec_bytes = Path(src).read_bytes()
    return readme_text, spec_bytes, input_hash(row, readme_text, spec_bytes)


def _run_component(row, repo_root, run_dir, paths, args) -> dict:
    name = row["Component"].strip()
    website = repo_root / "my-website"
    skills = repo_root / ".claude" / "skills"
    status = {"component": name, "status": "ok", "changed": True, "steps": {},
              "warnings": [], "error": None,
              "bundle": str((paths["bundles"] / f"{name}.json").relative_to(repo_root))}

    readme_text, spec_bytes, digest = _fetch_and_hash(row, paths["cache"])
    prev = load_manifest(paths["manifest"])["components"].get(name, {})
    if prev.get("hash") == digest and prev.get("status") == "ok" and not args.force:
        status.update(status="skipped", changed=False,
                      steps={"skip": "input hash unchanged since last ok run"})
        print(json.dumps(status))
        return status

    status["warnings"] = structure_warnings(readme_text)
    status["steps"]["readme_validate"] = ("ok" if not status["warnings"]
                                          else f"warn: {'; '.join(status['warnings'])}")

    tags, tag_source, tag_note = resolve_tags(readme_text, row.get("Tags", ""))
    status["steps"]["tags"] = f"{tag_source}: {', '.join(tags)}" if tags else tag_source
    if tag_note:
        status["warnings"].append(tag_note)
    if tag_source == "missing":
        status.update(status="failed", error=tag_note)
        update_manifest(paths["manifest"], name,
                        {"hash": None, "status": "failed",
                         "updated": int(time.time()), "error": tag_note[:200]})
        print(json.dumps(status))
        return status

    # deploy-doc: the one venv-dependent step
    venv_py = repo_root / ".venv" / "bin" / "python"
    if not venv_py.exists():
        raise SystemExit("error: repo-root .venv missing — run `uv sync` first")
    r = subprocess.run(
        [str(venv_py), str(skills / "icicle-tc-deploy-doc" / "readme_parser.py"),
         "--csv_file", str(paths["rows"]), "--only", name, "--output_folder", "docs"]
        + (["--release", args.release] if args.release else []),
        cwd=website, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        status.update(status="failed",
                      error=f"readme_parser: {r.stderr.strip()[-500:] or r.stdout.strip()[-500:]}")
        status["steps"]["deploy_doc"] = "failed"
        update_manifest(paths["manifest"], name,
                        {"hash": None, "status": "failed",
                         "updated": int(time.time()), "error": status["error"][:200]})
        print(json.dumps(status))
        return status
    status["steps"]["deploy_doc"] = f"ok: docs/{name}/"

    # deploy-api (stage + config snippet only; gen-api-docs is REDUCE-side)
    api = None
    if row.get("OpenAPI JSON"):
        slug = slugify(name)
        stage = subprocess.run(
            [sys.executable, str(skills / "icicle-tc-deploy-api" / "api_parser.py"),
             "stage", "--source", row["OpenAPI JSON"], "--slug", slug],
            cwd=website, capture_output=True, text=True, timeout=300)
        snippet = subprocess.run(
            [sys.executable, str(skills / "icicle-tc-deploy-api" / "api_parser.py"),
             "config-snippet", "--name", name, "--slug", slug],
            cwd=website, capture_output=True, text=True, timeout=60)
        if stage.returncode != 0 or snippet.returncode != 0:
            err = (stage.stderr or snippet.stderr).strip()[-500:]
            status.update(status="failed", error=f"api_parser: {err}")
            status["steps"]["deploy_api"] = "failed"
            update_manifest(paths["manifest"], name,
                            {"hash": None, "status": "failed",
                             "updated": int(time.time()), "error": status["error"][:200]})
            print(json.dumps(status))
            return status
        api = {"slug": slug,
               "spec_path": f"my-website/api_config_files/{slug}.json",
               "config_block": snippet.stdout.strip()}
        status["steps"]["deploy_api"] = f"ok: staged {api['spec_path']}"

    # resource link check (insert is REDUCE-side)
    resource = None
    if row.get("Resource Link"):
        check = subprocess.run(
            [sys.executable, str(skills / "icicle-tc-deploy-resource" / "resource_parser.py"),
             "check-link", "--url", row["Resource Link"]],
            cwd=website, capture_output=True, text=True, timeout=60)
        link_ok = check.returncode == 0
        resource = {"name": name, "link": row["Resource Link"],
                    "link_ok": link_ok, "description": None, "placement": None}
        status["steps"]["resource_prep"] = "ok: link resolves" if link_ok else "warn: link check failed"
        if not link_ok:
            status["warnings"].append(f"resource link did not resolve: {row['Resource Link']}")

    release = args.release or row.get("Release Dates") or None
    bundle = {
        "component": name,
        "status": "ok",
        "error": None,
        "docs_dir": f"my-website/docs/{name}/",
        "tags": tags,
        "tags_source": tag_source,
        "api": api,
        "resource": resource,
        "catalog": {
            "source_yaml_url": row.get("Component Catalog YAML File") or None,
            "training_url": f"{TRAINING_URL_BASE}/{category_slug(name)}",
            "depends_on": None,          # judgment — worker LLM fills
            "component_version": None,   # judgment — worker LLM fills
            "release": release,
        },
        "notes": [tag_note] if tag_note else [],
        "_judgment_fields": JUDGMENT_NOTE,
    }
    bundle_path = paths["bundles"] / f"{name}.json"
    if bundle_path.exists() and not args.force:
        old = json.loads(bundle_path.read_text())
        # preserve judgment fields a worker already filled
        for key, sub in (("resource", "description"), ("resource", "placement"),
                         ("catalog", "depends_on"), ("catalog", "component_version")):
            if old.get(key) and bundle.get(key) and old[key].get(sub) is not None:
                bundle[key][sub] = old[key][sub]
        if old.get("notes"):
            bundle["notes"] = old["notes"] + [n for n in bundle["notes"] if n not in old["notes"]]
    bundle_path.write_text(json.dumps(bundle, indent=2) + "\n")

    update_manifest(paths["manifest"], name, {"hash": digest, "status": "ok",
                                              "updated": int(time.time()),
                                              "bundle": f"bundles/{name}.json"})
    print(json.dumps(status))
    return status


def cmd_run(args):
    repo_root = find_repo_root(Path.cwd())
    run_dir = (repo_root / args.run_dir).resolve()
    paths = run_paths(run_dir)
    args.release = args.release or load_manifest(paths["manifest"]).get("release")
    rows = load_rows(paths["rows"], args.only)
    failures = 0
    for row in rows:
        name = row["Component"].strip()
        try:
            result = _run_component(row, repo_root, run_dir, paths, args)
        except Exception as exc:  # fetch/parse failure — record, keep going
            failures += 1
            result = {"component": name, "status": "failed", "changed": False,
                      "steps": {}, "warnings": [], "error": str(exc)[:500],
                      "bundle": None}
            update_manifest(paths["manifest"], name,
                            {"hash": None, "status": "failed",
                             "updated": int(time.time()), "error": str(exc)[:200]})
            print(json.dumps(result))
        else:
            if result["status"] == "failed":
                failures += 1
        if args.log and result["status"] != "failed":
            log = paths["logs"] / f"{args.log}.csv"
            with log.open("a") as fh:
                fh.write(f"{name},{time.time()}\n")
    sys.exit(1 if failures else 0)


def cmd_manifest(args):
    repo_root = find_repo_root(Path.cwd())
    run_dir = (repo_root / args.run_dir).resolve()
    paths = run_paths(run_dir)
    manifest = load_manifest(paths["manifest"])
    for row in load_rows(paths["rows"], args.only):
        name = row["Component"].strip()
        try:
            _, _, digest = _fetch_and_hash(row, paths["cache"])
        except Exception as exc:
            print(json.dumps({"component": name, "changed": None,
                              "error": str(exc)[:200]}))
            continue
        prev = manifest["components"].get(name, {})
        changed = prev.get("hash") != digest or prev.get("status") != "ok"
        reason = ("no previous ok run" if not prev or prev.get("status") != "ok"
                  else ("inputs changed" if changed else "unchanged"))
        print(json.dumps({"component": name, "changed": changed, "reason": reason}))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init", help="create the run dir and normalize the release CSV")
    s.add_argument("--csv", required=True, help="release-testing CSV path")
    s.add_argument("--run-dir", required=True, help="e.g. .release-run/2026-07 (repo-root relative)")
    s.add_argument("--release", required=True, help="YYYY-MM")
    s.set_defaults(func=cmd_init)

    s = sub.add_parser("run", help="mechanical pipeline for one or more components")
    s.add_argument("--run-dir", required=True)
    s.add_argument("--only", nargs="+", metavar="COMPONENT",
                   help="comma-separated component names (case-insensitive)")
    s.add_argument("--release", help="YYYY-MM (defaults to the manifest's release)")
    s.add_argument("--force", action="store_true",
                   help="reprocess even if the input hash is unchanged; overwrite judgment fields")
    s.add_argument("--log", metavar="NAME",
                   help="append '<Component>,<epoch>' to logs/<NAME>.csv after each component")
    s.set_defaults(func=cmd_run)

    s = sub.add_parser("manifest", help="report changed/unchanged per component (no deploy)")
    s.add_argument("--run-dir", required=True)
    s.add_argument("--only", nargs="+", metavar="COMPONENT")
    s.set_defaults(func=cmd_manifest)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
