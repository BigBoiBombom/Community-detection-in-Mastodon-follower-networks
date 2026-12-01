import json

import pytest

from consts_and_methods import (
    MissingTokenError,
    check_access_tokens,
    get_access_token,
    get_headers,
    load_env_file,
    save_data,
    token_env_var,
)


@pytest.mark.parametrize(
    "instance_url, expected",
    [
        ("https://hostux.social", "MASTODON_TOKEN_HOSTUX_SOCIAL"),
        ("https://ioc.exchange", "MASTODON_TOKEN_IOC_EXCHANGE"),
        ("https://musicworld.social/", "MASTODON_TOKEN_MUSICWORLD_SOCIAL"),
        ("https://my-instance.example", "MASTODON_TOKEN_MY_INSTANCE_EXAMPLE"),
    ],
)
def test_token_env_var(instance_url, expected):
    assert token_env_var(instance_url) == expected


def test_get_access_token_reads_the_instance_variable():
    environ = {"MASTODON_TOKEN_HOSTUX_SOCIAL": " abc123\n"}
    assert get_access_token("https://hostux.social", environ) == "abc123"


@pytest.mark.parametrize(
    "environ",
    [
        {},
        {"MASTODON_TOKEN_HOSTUX_SOCIAL": ""},
        {"MASTODON_TOKEN_HOSTUX_SOCIAL": "   "},
        {"MASTODON_TOKEN_IOC_EXCHANGE": "token-for-another-instance"},
    ],
)
def test_missing_token_raises_an_error_naming_the_variable(environ):
    with pytest.raises(MissingTokenError, match="MASTODON_TOKEN_HOSTUX_SOCIAL"):
        get_access_token("https://hostux.social", environ)


def test_get_headers_uses_the_environment(monkeypatch):
    monkeypatch.setenv("MASTODON_TOKEN_HOSTUX_SOCIAL", "abc123")
    assert get_headers("https://hostux.social") == {"Authorization": "Bearer abc123"}


def test_get_headers_without_a_token_raises(monkeypatch):
    monkeypatch.delenv("MASTODON_TOKEN_HOSTUX_SOCIAL", raising=False)
    with pytest.raises(MissingTokenError):
        get_headers("https://hostux.social")


def test_check_access_tokens_names_every_missing_variable():
    instances = ["https://hostux.social", "https://ioc.exchange", "https://musicworld.social"]
    environ = {"MASTODON_TOKEN_IOC_EXCHANGE": "abc123"}

    with pytest.raises(MissingTokenError) as excinfo:
        check_access_tokens(instances, environ)

    message = str(excinfo.value)
    assert "MASTODON_TOKEN_HOSTUX_SOCIAL" in message
    assert "MASTODON_TOKEN_MUSICWORLD_SOCIAL" in message
    assert "MASTODON_TOKEN_IOC_EXCHANGE" not in message


def test_check_access_tokens_passes_when_every_token_is_set():
    instances = ["https://hostux.social", "https://ioc.exchange"]
    environ = {"MASTODON_TOKEN_HOSTUX_SOCIAL": "a", "MASTODON_TOKEN_IOC_EXCHANGE": "b"}
    check_access_tokens(instances, environ)


def test_load_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# Mastodon tokens\n"
        "\n"
        "MASTODON_TOKEN_HOSTUX_SOCIAL=abc123\n"
        'MASTODON_TOKEN_IOC_EXCHANGE="double quoted"\n'
        "MASTODON_TOKEN_MUSICWORLD_SOCIAL='single quoted'\n"
        "MASTODON_TOKEN_EMPTY=\n"
        "  SPACED_KEY = spaced value  \n"
        "a line without an equals sign\n",
        encoding="utf-8",
    )
    environ = {}

    load_env_file(env_file, environ)

    assert environ == {
        "MASTODON_TOKEN_HOSTUX_SOCIAL": "abc123",
        "MASTODON_TOKEN_IOC_EXCHANGE": "double quoted",
        "MASTODON_TOKEN_MUSICWORLD_SOCIAL": "single quoted",
        "SPACED_KEY": "spaced value",
    }


def test_load_env_file_keeps_values_already_in_the_environment(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "MASTODON_TOKEN_HOSTUX_SOCIAL=from-file\n"
        "MASTODON_TOKEN_IOC_EXCHANGE=from-file\n",
        encoding="utf-8",
    )
    # An empty value counts as not set, so the file fills it in.
    environ = {"MASTODON_TOKEN_HOSTUX_SOCIAL": "already-set", "MASTODON_TOKEN_IOC_EXCHANGE": ""}

    load_env_file(env_file, environ)

    assert environ == {
        "MASTODON_TOKEN_HOSTUX_SOCIAL": "already-set",
        "MASTODON_TOKEN_IOC_EXCHANGE": "from-file",
    }


def test_load_env_file_ignores_a_missing_file(tmp_path):
    environ = {}
    load_env_file(tmp_path / ".env", environ)
    assert environ == {}


def test_load_env_file_handles_a_byte_order_mark(tmp_path):
    # Notepad and Windows PowerShell can save UTF-8 files with a BOM.
    env_file = tmp_path / ".env"
    env_file.write_text("MASTODON_TOKEN_HOSTUX_SOCIAL=abc123\n", encoding="utf-8-sig")
    environ = {}

    load_env_file(env_file, environ)

    assert environ == {"MASTODON_TOKEN_HOSTUX_SOCIAL": "abc123"}


def test_save_data_creates_the_data_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    data = {"alice": {"followers": [], "following": []}}

    save_data(data, "network_data-example_test.json")

    saved = tmp_path / "data" / "network_data-example_test.json"
    assert json.loads(saved.read_text(encoding="utf-8")) == data
