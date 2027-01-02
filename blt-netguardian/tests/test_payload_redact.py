import pytest

from payload_redact import redact_payload, redact_value
from pdf_report import redact_secret_bearing_text


def test_redacts_top_level_sensitive_key():
    result = redact_payload({"password": "hunter2", "host": "a.com"})
    assert result == {"password": "[REDACTED]", "host": "a.com"}


def test_key_match_is_case_insensitive():
    result = redact_payload({"Password": "x", "TOKEN": "y"})
    assert result == {"Password": "[REDACTED]", "TOKEN": "[REDACTED]"}


def test_redacts_inside_nested_dict():
    result = redact_payload({"auth": {"secret": "s", "user": "u"}})
    assert result == {"auth": {"secret": "[REDACTED]", "user": "u"}}


def test_redacts_inside_list_of_dicts():
    result = redact_payload({"items": [{"token": "t"}, {"name": "n"}]})
    assert result == {"items": [{"token": "[REDACTED]"}, {"name": "n"}]}


def test_sensitive_key_with_dict_value_is_redacted_whole():
    result = redact_payload({"credential": {"user": "u"}})
    assert result == {"credential": "[REDACTED]"}


@pytest.mark.parametrize("value", ["text", 5, None])
def test_non_dict_values_pass_through(value):
    assert redact_value(value) == value


def test_does_not_modify_input():
    payload = {"password": "hunter2"}
    redact_payload(payload)
    assert payload == {"password": "hunter2"}


def test_redacts_in_mixed_nested_collections():
    payload = {"groups": [[{"secret": "s"}], {"inner": [{"token": "t"}]}, "plain", 3]}
    assert redact_payload(payload) == {
        "groups": [[{"secret": "[REDACTED]"}], {"inner": [{"token": "[REDACTED]"}]}, "plain", 3]
    }


def test_sensitive_key_with_list_value_is_redacted_whole():
    assert redact_payload({"token": ["a", "b"]}) == {"token": "[REDACTED]"}


@pytest.mark.parametrize(
    "payload, expected",
    [({}, {}), ({"items": []}, {"items": []}), ({"auth": {}}, {"auth": {}})],
)
def test_empty_collections_are_unchanged(payload, expected):
    assert redact_payload(payload) == expected


def test_redact_value_redacts_dict_input():
    assert redact_value({"token": "t", "host": "h"}) == {"token": "[REDACTED]", "host": "h"}


def test_redact_value_redacts_top_level_list():
    # redact_payload expects a dict; a top-level list goes through redact_value.
    assert redact_value([{"secret": "s"}, "plain"]) == [{"secret": "[REDACTED]"}, "plain"]


@pytest.mark.parametrize(
    "key",
    [
        "access_token", "refresh-token", "accessToken", "tokens", "api-key", "apiKey", "X-API-Key",
        "client_secret", "db_password", "private-key", "Proxy-Authorization", "aws_access_key_id",
        "credentials",
    ],
)
def test_key_variants_are_redacted(key):
    assert redact_payload({key: "v"}) == {key: "[REDACTED]"}


@pytest.mark.parametrize("key", ["key", "host", "keyboard", "author", "pass_count", "public_key", 5])
def test_unrelated_keys_are_kept(key):
    assert redact_payload({key: "v"}) == {key: "v"}


@pytest.mark.parametrize(
    "text, secret",
    [
        ("sent access_token=abc123 to host", "abc123"),
        ('{"api-key": "k-9"}', "k-9"),
        ("clientSecret: s3", "s3"),
        ("Password = hunter2", "hunter2"),
    ],
)
def test_key_variants_in_free_text_are_redacted(text, secret):
    redacted = redact_secret_bearing_text(text)
    assert secret not in redacted
    assert "[REDACTED]" in redacted
