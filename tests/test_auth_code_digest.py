from backend.database.db import _auth_code_digest

def test_auth_code_is_stored_as_keyed_digest_not_plaintext():
    code = "042731"
    digest = _auth_code_digest(code)
    assert digest != code
    assert len(digest) == 64
    assert _auth_code_digest(code) == digest

def test_auth_code_digest_changes_for_different_codes():
    assert _auth_code_digest("042731") != _auth_code_digest("042732")
