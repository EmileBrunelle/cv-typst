"""Laziness guard of the hidden-text ink check: at most one page raster is alive at a time, however many pages the
document has. The tracemalloc memory test cannot see a `list(...)` that holds every raster (the bound is set on a
small fixture); this one counts live rasters directly.

The fake page source makes a small image per page and, when it produces page N, counts how many of the images it made
are still alive (weakref, after gc.collect). Page N is alive and the consumer has just asked for it, so a lazy consumer
has released page N-1 by then: the maximum is 1. A `list(...)` over the source (in `hidden_word_stats` or in
`render_hidden_pages`) makes all N alive when the last one is produced.
"""
import gc
import weakref
from collections.abc import Iterator
from pathlib import Path

import pytest
from PIL import Image
from vitae.core.base import WordBox
from vitae.verify import pdf as vpdf
from vitae.verify import text

N_PAGES = 5
Page = tuple[float, float, list[WordBox]]


class Source:
    """Yields N_PAGES small RGB images and records the number alive each time one is produced."""

    def __init__(self) -> None:
        self.refs: list[weakref.ref[Image.Image]] = []
        self.alive_at_produce: list[int] = []

    def __call__(self, *_args: object, **_kwargs: object) -> Iterator[Image.Image]:
        for n in range(N_PAGES):
            im = Image.new("RGB", (40, 40), (255, 255, 255))
            im.putpixel((0, 0), (n, n, n))   # distinct content; the image is a plain object, weakref-able
            self.refs.append(weakref.ref(im))
            gc.collect()
            self.alive_at_produce.append(sum(r() is not None for r in self.refs))
            yield im
            del im


def _pages() -> list[Page]:
    return [(40.0, 40.0, [((1.0, 1.0, 20.0, 10.0), "word")]) for _ in range(N_PAGES)]


def test_hidden_word_stats_keeps_one_raster_alive() -> None:
    src = Source()
    stats = text.hidden_word_stats("unused.pdf", pages=_pages(), pngs=src())
    assert len(src.alive_at_produce) == N_PAGES
    assert [s[0] for s in stats] == list(range(1, N_PAGES + 1))   # every page was consumed and measured
    assert max(src.alive_at_produce) <= 1, src.alive_at_produce


def test_render_hidden_pages_stays_lazy(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    src = Source()
    monkeypatch.setattr(vpdf, "importable", lambda _name: True)
    monkeypatch.setattr(vpdf, "pdf_backend", lambda: "pdfium")
    monkeypatch.setattr(vpdf, "pdfium_render_iter", src)
    rasters = vpdf.render_hidden_pages("unused.pdf", str(tmp_path))
    assert rasters is not None
    assert src.alive_at_produce == []   # nothing rendered before the consumer asks
    stats = text.hidden_word_stats("unused.pdf", pages=_pages(), pngs=rasters)
    assert len(stats) == N_PAGES
    assert len(src.alive_at_produce) == N_PAGES
    assert max(src.alive_at_produce) <= 1, src.alive_at_produce
