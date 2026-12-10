import pytest

from ska.auth.keys import AuthenticationError, resolve_api_key


def test_resolve_valid_keys(test_settings):
    assert resolve_api_key("hr_key", test_settings).team.value == "hr"
    assert resolve_api_key("finance_key", test_settings).team.value == "finance"
    assert resolve_api_key("general_key", test_settings).team.value == "general"


def test_missing_and_invalid_key(test_settings):
    with pytest.raises(AuthenticationError):
        resolve_api_key(None, test_settings)
    with pytest.raises(AuthenticationError):
        resolve_api_key("bad_key", test_settings)


def test_revoked_key(test_settings):
    test_settings.revoked_api_keys = "revoked_key"
    with pytest.raises(AuthenticationError):
        resolve_api_key("revoked_key", test_settings)