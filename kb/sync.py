"""Reconcile the desired chunks with what the store holds (stdlib only).

plan() is a pure function (unit-tested); apply() performs it in a safe order:
  1. add new/changed chunks (embed only these)   -> on any failure, stop: old points stay
  2. patch metadata/header-only changes (no re-embed)
  3. delete replaced, removed and duplicate points
Adding before deleting means search never has a gap; for a moment a changed chunk can
exist twice, and the next run (or search-side dedupe on chunk_key) clears that.
Only points with metadata.kb_source == KB_SOURCE are ever touched, so other writers
sharing the topic are safe.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from records import KB_SOURCE, Record


class BrakeError(RuntimeError):
    """A safety brake stopped the run before anything was written."""


@dataclass
class Plan:
    add: list[Record] = field(default_factory=list)
    patch: list[tuple[str, Record]] = field(default_factory=list)
    delete: list[str] = field(default_factory=list)
    unchanged: int = 0
    replaced: int = 0          # chunk keys whose content changed (re-embedded)
    removed: int = 0           # chunk keys no longer on the site
    duplicates: int = 0        # extra points for one chunk key
    existing_points: int = 0
    existing_keys: int = 0
    foreign_points: int = 0    # points in the topic written by someone else (left alone)

    def summary(self) -> dict:
        return {
            "desired_chunks": len(self.add) + len(self.patch) + self.unchanged,
            "existing_points": self.existing_points,
            "add": len(self.add),
            "of_which_changed": self.replaced,
            "patch_metadata": len(self.patch),
            "unchanged": self.unchanged,
            "delete": len(self.delete),
            "of_which_removed_keys": self.removed,
            "duplicates": self.duplicates,
            "foreign_points_ignored": self.foreign_points,
        }


def plan(desired: list[Record], existing: list[dict], full_rebuild: bool = False) -> Plan:
    p = Plan()
    groups: dict[str, list[dict]] = {}
    orphans: list[str] = []
    for item in existing:
        meta = item.get("metadata") or {}
        if meta.get("kb_source") != KB_SOURCE:
            p.foreign_points += 1
            continue
        p.existing_points += 1
        key = meta.get("chunk_key")
        if key:
            groups.setdefault(key, []).append(item)
        else:
            orphans.append(item["id"])
    p.existing_keys = len(groups)

    for rec in desired:
        points = groups.pop(rec.chunk_key, [])
        match = None if full_rebuild else next(
            (pt for pt in points if (pt.get("metadata") or {}).get("content_hash") == rec.content_hash), None
        )
        if match is None:
            p.add.append(rec)
            if points:
                p.replaced += 1
            p.delete.extend(pt["id"] for pt in points)
            continue
        extras = [pt["id"] for pt in points if pt is not match]
        p.duplicates += len(extras)
        p.delete.extend(extras)
        if (match.get("metadata") or {}).get("meta_hash") != rec.metadata.get("meta_hash"):
            p.patch.append((match["id"], rec))
        else:
            p.unchanged += 1

    for points in groups.values():
        p.removed += 1
        p.delete.extend(pt["id"] for pt in points)
    p.delete.extend(orphans)
    return p


def check_brakes(p: Plan, desired: int, max_delete_ratio: float, allow_large_delete: bool) -> None:
    if desired == 0:
        raise BrakeError("the manifest produced no chunks; refusing to touch the store")
    if allow_large_delete or p.existing_keys < 20:
        return
    ratio = p.removed / p.existing_keys
    if ratio > max_delete_ratio:
        raise BrakeError(
            f"{p.removed} of {p.existing_keys} chunks ({ratio:.0%}) would be removed, above the "
            f"{max_delete_ratio:.0%} brake. If pages really were removed, re-run with allow_large_delete."
        )
    if desired < 0.5 * p.existing_keys:
        raise BrakeError(
            f"the site now yields {desired} chunks but the store holds {p.existing_keys}; "
            "this looks like a broken build. Re-run with allow_large_delete if it is intended."
        )


def apply(p: Plan, embed, vectors, topic: str, embedding_model: str, add_batch: int = 64, log=None) -> dict:
    """Execute a plan. `embed` is an EmbedClient, `vectors` a VectorClient."""
    log = log or (lambda msg: print(msg, flush=True))
    added = 0
    for i in range(0, len(p.add), add_batch):
        batch = p.add[i:i + add_batch]
        vecs = embed.embed([r.text for r in batch], titles=[r.title for r in batch])
        vectors.add([
            {
                "embedding": v,
                "chunks": [r.store_text],
                "embedding_model": embedding_model,
                "topic": topic,
                "metadata": r.metadata,
            }
            for r, v in zip(batch, vecs)
        ])
        added += len(batch)
        log(f"  added {added}/{len(p.add)}")

    patched = 0
    for point_id, rec in p.patch:
        vectors.patch(point_id, rec.metadata, [rec.store_text])
        patched += 1
    if patched:
        log(f"  patched metadata on {patched} point(s)")

    deleted = vectors.delete_ids(p.delete) if p.delete else 0
    if p.delete:
        log(f"  deleted {deleted} point(s)")
    return {"added": added, "patched": patched, "deleted": deleted}
