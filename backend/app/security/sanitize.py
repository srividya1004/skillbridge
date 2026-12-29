import re

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def is_valid_email(email: str) -> bool:
    norm = normalize_email(email)
    return bool(norm) and len(norm) <= 254 and bool(EMAIL_RE.match(norm))


def validate_password_strength(password: str):
    if not isinstance(password, str) or len(password) < 8 or len(password) > 128:
        return False, "Password must be between 8 and 128 characters."
    has_letter = any(c.isalpha() for c in password)
    has_digit = any(c.isdigit() for c in password)
    if not (has_letter and has_digit):
        return False, "Password must include at least one letter and one number."
    return True, ""


def clean_str(value, max_len=200) -> str:
    if not isinstance(value, str):
        return ""
    return value.strip()[:max_len]


def clean_str_list(values, max_items=20, max_len=100) -> list[str]:
    if not isinstance(values, list):
        return []
    seen = set()
    result = []
    for item in values[:max_items]:
        cleaned = clean_str(item, max_len=max_len)
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            result.append(cleaned)
    return result


def contains_nosql_operators(obj) -> bool:
    """Reject dicts containing MongoDB operator keys ($) or dotted keys."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and (k.startswith("$") or "." in k):
                return True
            if contains_nosql_operators(v):
                return True
    elif isinstance(obj, list):
        return any(contains_nosql_operators(item) for item in obj)
    return False
