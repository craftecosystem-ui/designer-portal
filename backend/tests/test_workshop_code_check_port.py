from app.services.design_workshop_access import code_check

BROWSER_VECTORS: tuple[tuple[str, str], ...] = (
    ("DPW1:G:CMSIK2JG8000EH8XC1LCY661A", "0PK3"),
    ("DPW1:A:CMSIK2JG8000EH8XC1LCY661A", "NEWD"),
    ("", "S7E5"),
)


def test_the_check_matches_the_browsers_own_vectors():
    for prefix, expected in BROWSER_VECTORS:
        assert code_check(prefix) == expected, prefix
