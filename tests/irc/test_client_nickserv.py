import pytest

from shelfmark.release_sources.irc.client import IRCClient


def _identify(monkeypatch: pytest.MonkeyPatch, password: str) -> list[str]:
    monkeypatch.setenv("NICKSERV_PASSWORD", password)
    client = IRCClient(nick="reader", server="irc.example.test", port=6697)
    sent: list[str] = []
    monkeypatch.setattr(client, "_send", sent.append)
    reply = client._parse_message(
        ":NickServ!services@example.test NOTICE reader :Password accepted - you are now recognized."
    )
    monkeypatch.setattr(client, "read_messages", lambda **_kwargs: iter([reply]))
    client._identify_nickserv()
    return sent


def test_identifies_when_a_password_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _identify(monkeypatch, "example") == ["PRIVMSG NickServ :IDENTIFY example"]


def test_sends_nothing_without_a_password(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _identify(monkeypatch, "") == []
