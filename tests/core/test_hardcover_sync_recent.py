"""Syncs between whole-shelf reads fetch only the latest changes."""

from types import SimpleNamespace

import pytest

from shelfmark.core import hardcover_sync
from shelfmark.core.user_db import UserDB
from shelfmark.metadata_providers import BookMetadata
from shelfmark.metadata_providers.hardcover import HardcoverProvider


class _Provider:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.fail = False
        self.shelf = [BookMetadata(provider="hardcover", provider_id="1", title="Emma")]

    def _fetch_current_user_books_by_status(self, status_id, page, limit):
        self.calls.append("full")
        if self.fail:
            raise RuntimeError("down")
        return SimpleNamespace(books=self.shelf, has_more=False)

    def _fetch_recent_user_books_by_status(self, status_id, limit):
        self.calls.append("recent")
        return self.shelf


@pytest.fixture
def sync(tmp_path, monkeypatch):
    db = UserDB(str(tmp_path / "users.db"))
    db.initialize()
    db.create_user(username="admin", role="admin")
    provider = _Provider()
    values = {"HARDCOVER_SYNC_FULL_INTERVAL_HOURS": 6}
    clock = [1000.0]
    monkeypatch.setattr(
        hardcover_sync.app_config,
        "get",
        lambda key, default=None, user_id=None: values.get(key, default),
    )
    monkeypatch.setattr(hardcover_sync, "_build_provider", lambda user_id=None: provider)
    monkeypatch.setattr(hardcover_sync.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(hardcover_sync, "_full_reads", {})

    def run(**kwargs):
        hardcover_sync.sync_wishlist(db, **kwargs)
        return provider.calls[-1]

    return SimpleNamespace(run=run, provider=provider, values=values, clock=clock)


def test_the_whole_shelf_is_read_first_and_then_only_when_due(sync):
    assert sync.run() == "full"
    assert sync.run() == "recent"
    sync.clock[0] += 6 * 3600
    assert sync.run() == "full"


def test_off_by_default_and_a_manual_sync_reads_everything(sync):
    sync.run()
    assert sync.run(full=True) == "full"
    sync.values.pop("HARDCOVER_SYNC_FULL_INTERVAL_HOURS")
    assert sync.run() == "full"


def test_a_failed_or_empty_read_is_tried_again_in_full(sync):
    sync.provider.fail = True
    sync.run()
    sync.provider.fail = False
    sync.provider.shelf = []
    assert sync.run() == "full"
    assert sync.run() == "full"


def test_the_recent_fetch_lists_a_book_once(monkeypatch):
    provider = HardcoverProvider(api_key="token")
    row = {"book": {"id": 1, "title": "Emma"}}
    monkeypatch.setattr(
        provider, "_execute_query", lambda *a, **k: {"me": [{"status_books": [row, row]}]}
    )
    assert [b.title for b in provider._fetch_recent_user_books_by_status(1, 25)] == ["Emma"]
