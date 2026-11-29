"""Tests for remote image downloader."""

from __future__ import annotations

from pathlib import Path
from typing import Any
from urllib.request import Request

import pytest
from archium.infrastructure.images.web_search import downloader as download_module
from archium.infrastructure.images.web_search.downloader import (
    SafeHTTPSRedirectHandler,
    _read_limited,
    download_image,
    is_safe_https_url,
)


def test_is_safe_https_url_allows_pexels_hosts() -> None:
    assert is_safe_https_url("https://images.pexels.com/photos/123.jpeg")
    assert is_safe_https_url("https://images.unsplash.com/photo-abc?fm=jpg")
    assert not is_safe_https_url("http://images.pexels.com/photos/123.jpeg")
    assert not is_safe_https_url("https://evil.example/photo.jpg")


def test_download_image_writes_payload(tmp_path: Path) -> None:
    payload = b"\xff\xd8\xff\xd9"

    def fake_fetch(url: str, timeout: float) -> bytes:
        assert url.startswith("https://images.pexels.com/")
        return payload

    dest = tmp_path / "web_image"
    saved = download_image(
        "https://images.pexels.com/photos/123.jpeg",
        dest,
        fetch_bytes=fake_fetch,
    )
    assert saved.exists()
    assert saved.read_bytes() == payload
    assert saved.suffix == ".jpeg"


def test_download_image_rejects_untrusted_host(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="untrusted"):
        download_image("https://example.com/photo.jpg", tmp_path / "x.jpg")


def test_read_limited_rejects_oversized_stream() -> None:
    class _FakeResponse:
        def __init__(self, chunks: list[bytes]) -> None:
            self._chunks = list(chunks)

        def read(self, size: int = -1) -> bytes:
            if not self._chunks:
                return b""
            return self._chunks.pop(0)

    with pytest.raises(ValueError, match="size limit"):
        _read_limited(_FakeResponse([b"abc", b"def"]), max_bytes=4)


def test_safe_redirect_handler_blocks_before_follow() -> None:
    handler = SafeHTTPSRedirectHandler()
    req = Request("https://images.pexels.com/photos/123.jpeg")
    with pytest.raises(ValueError, match="redirect"):
        handler.redirect_request(
            req,
            fp=None,
            code=302,
            msg="Found",
            headers={},
            newurl="https://169.254.169.254/latest/meta-data/",
        )


def test_fetch_bytes_rejects_redirect_to_untrusted_host(monkeypatch: Any) -> None:
    class _FakeResponse:
        headers = {"Content-Type": "image/jpeg"}

        def geturl(self) -> str:
            return "https://evil.example/photo.jpg"

        def read(self, size: int = -1) -> bytes:
            return b"\xff\xd8\xff\xd9"

        def __enter__(self) -> _FakeResponse:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    class _FakeOpener:
        def open(self, *args: object, **kwargs: object) -> _FakeResponse:
            return _FakeResponse()

    monkeypatch.setattr(download_module, "build_opener", lambda *a, **k: _FakeOpener())
    with pytest.raises(ValueError, match="redirect"):
        download_module._fetch_bytes(
            "https://images.pexels.com/photos/123.jpeg",
            5.0,
            max_bytes=1000,
        )