"""HTTP clients for the ICICLE embed service and vector service (stdlib only).

The same TAPIS_TOKEN is sent as `X-Tapis-Token` and as `Authorization: Bearer`, so the
call works whichever header the service's AUTH_HEADERS reads. Transient failures
(429, 5xx, timeouts) are retried with exponential backoff; 401/403 fail at once with
a message that names the likely cause.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from urllib.parse import quote, urlencode

RETRY_STATUS = {408, 425, 429, 500, 502, 503, 504}


class ApiError(RuntimeError):
    def __init__(self, status: int, url: str, body: str):
        super().__init__(f"HTTP {status} from {url}: {body[:500]}")
        self.status = status
        self.body = body


class Http:
    def __init__(self, base_url: str, token: str, timeout: float = 120, retries: int = 5, label: str = ""):
        self.base = base_url.rstrip("/")
        self.token = token
        self.timeout = timeout
        self.retries = retries
        self.label = label or self.base

    def request(self, method: str, path: str, body: object = None, query: dict | None = None) -> dict:
        url = self.base + path + (f"?{urlencode({k: v for k, v in query.items() if v is not None})}" if query else "")
        data = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"Accept": "application/json"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if self.token:
            headers["X-Tapis-Token"] = self.token
            headers["Authorization"] = f"Bearer {self.token}"
        delay = 2.0
        for attempt in range(1, self.retries + 1):
            req = urllib.request.Request(url, data=data, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    raw = resp.read().decode("utf-8")
                    return json.loads(raw) if raw else {}
            except urllib.error.HTTPError as e:
                text = e.read().decode("utf-8", "replace")
                if e.code in (401, 403):
                    raise ApiError(e.code, f"{self.label}{path}", _auth_hint(e.code) + text) from None
                if e.code not in RETRY_STATUS or attempt == self.retries:
                    raise ApiError(e.code, f"{self.label}{path}", text) from None
                retry_after = e.headers.get("Retry-After")
                wait = float(retry_after) if retry_after and retry_after.isdigit() else delay
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if attempt == self.retries:
                    raise ApiError(0, f"{self.label}{path}", str(e)) from None
                wait = delay
            time.sleep(min(wait, 60))
            delay *= 2
        raise AssertionError("unreachable")

    def wait_ready(self, path: str = "/readyz", max_wait: float = 600) -> None:
        """Poll until the service answers 200 (a cold embed pod takes 6-7 minutes)."""
        deadline = time.monotonic() + max_wait
        while True:
            try:
                req = urllib.request.Request(self.base + path, method="GET")
                with urllib.request.urlopen(req, timeout=15) as resp:
                    if resp.status == 200:
                        return
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                pass
            if time.monotonic() > deadline:
                raise ApiError(0, f"{self.label}{path}", f"not ready after {max_wait:.0f}s")
            time.sleep(15)


def _auth_hint(code: int) -> str:
    if code == 401:
        return "token rejected (expired TAPIS_TOKEN, or its tenant missing from AUTH_TENANTS): "
    return "token accepted but not allowed (is the token's user an editor of the shared collection?): "


class EmbedClient:
    """Embeds in requests bounded by count AND size.

    The service rejects a request above MAX_TOKENS_PER_REQUEST (16,384 on the ICICLE
    deployment), and long inputs such as summary chunks reach that with few texts. Requests
    are packed up to `max_chars` of text (characters run ~3-4 per token, so 36,000 chars is
    roughly 9-12k tokens, well under the limit). If the service still answers that a
    request is too large, the batch is halved and retried; one oversized text is an error.
    """

    def __init__(self, http: Http, dimensions: int, batch_size: int = 16, max_chars: int = 36_000):
        self.http = http
        self.dimensions = dimensions
        self.batch_size = batch_size
        self.max_chars = max_chars
        self._model: str | None = None

    @property
    def model(self) -> str:
        if self._model is None:
            models = self.http.request("GET", "/v2/models").get("data", [])
            if not models:
                raise ApiError(0, f"{self.http.label}/v2/models", "no model served")
            self._model = models[0]["id"]
        return self._model

    def _batches(self, texts: list[str], titles: list[str] | None) -> list[range]:
        """Consecutive index ranges, each within batch_size texts and max_chars characters."""
        batches: list[range] = []
        start, size = 0, 0
        for i, text in enumerate(texts):
            n = len(text) + (len(titles[i]) if titles else 0) + 32  # + prompt template
            if i > start and (i - start >= self.batch_size or size + n > self.max_chars):
                batches.append(range(start, i))
                start, size = i, 0
            size += n
        if start < len(texts):
            batches.append(range(start, len(texts)))
        return batches

    def _request(self, texts: list[str], titles: list[str] | None, input_type: str) -> list[list[float]]:
        body: dict = {"model": self.model, "input": texts, "input_type": input_type, "dimensions": self.dimensions}
        if titles is not None:
            body["title"] = titles
        try:
            data = self.http.request("POST", "/v2/embeddings", body)["data"]
        except ApiError as e:
            too_big = e.status in (400, 413, 422) and "token" in e.body.lower() and "limit" in e.body.lower()
            if not too_big or len(texts) == 1:
                raise
            mid = len(texts) // 2
            return (self._request(texts[:mid], titles[:mid] if titles else None, input_type)
                    + self._request(texts[mid:], titles[mid:] if titles else None, input_type))
        vectors = [d["embedding"] for d in sorted(data, key=lambda d: d["index"])]
        if len(vectors) != len(texts) or any(len(v) != self.dimensions for v in vectors):
            raise ApiError(0, f"{self.http.label}/v2/embeddings", f"expected {len(texts)} {self.dimensions}-d vectors")
        return vectors

    def embed(self, texts: list[str], titles: list[str] | None = None, input_type: str = "document") -> list[list[float]]:
        out: list[list[float]] = []
        for r in self._batches(texts, titles):
            out.extend(self._request(texts[r.start:r.stop], titles[r.start:r.stop] if titles else None, input_type))
        return out


class VectorClient:
    def __init__(self, http: Http, collection: str):
        self.http = http
        self.collection = collection
        self.path = f"/v2/collections/{quote(collection, safe='')}"

    def list(self, topic: str) -> list[dict]:
        items: list[dict] = []
        cursor = None
        while True:
            try:
                page = self.http.request("GET", f"{self.path}/embeddings", query={"topic": topic, "limit": 500, "cursor": cursor})
            except ApiError as e:
                if e.status == 404 and not items:
                    return []  # collection not created yet
                raise
            items.extend(page.get("items", []))
            cursor = page.get("next_cursor")
            if not cursor:
                return items

    def add(self, items: list[dict]) -> list[str]:
        res = self.http.request("POST", f"{self.path}/embeddings", {"items": items})
        ids = [r["id"] for r in res.get("items", [])]
        if len(ids) != len(items):
            raise ApiError(0, f"{self.http.label}{self.path}/embeddings", f"sent {len(items)} items, stored {len(ids)}")
        return ids

    def patch(self, point_id: str, metadata: dict, chunks: list[str] | None = None) -> None:
        """Update metadata (and the stored text) of a point without re-embedding it."""
        body: dict = {"metadata": metadata}
        if chunks is not None:
            body["chunks"] = chunks
        self.http.request("PATCH", f"{self.path}/embeddings/{quote(point_id, safe='')}", body)

    def delete_ids(self, ids: list[str]) -> int:
        deleted = 0
        for i in range(0, len(ids), 1000):
            res = self.http.request("POST", f"{self.path}/embeddings:delete", {"ids": ids[i:i + 1000]})
            deleted += int(res.get("deleted", 0))
        return deleted

    def delete_filter(self, topic: str, metadata: dict) -> int:
        res = self.http.request("POST", f"{self.path}/embeddings:delete", {"filter": {"topic": topic, "metadata": metadata}})
        return int(res.get("deleted", 0))

    def search(self, body: dict) -> dict:
        return self.http.request("POST", "/v2/search", {"collection": self.collection, **body})
