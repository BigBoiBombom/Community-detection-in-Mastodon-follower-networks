import socket

import pytest


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Make any test that tries to use the network fail."""

    def guard(*args, **kwargs):
        raise RuntimeError("Tests must not use the network")

    monkeypatch.setattr(socket, "getaddrinfo", guard)
    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.setattr(socket.socket, "connect_ex", guard)
