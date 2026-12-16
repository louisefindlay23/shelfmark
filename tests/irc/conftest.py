import pytest


@pytest.fixture(autouse=True)
def _no_post_join_delay(monkeypatch):
    monkeypatch.setattr("shelfmark.release_sources.irc.connection_manager.POST_JOIN_DELAY", 0.0)
