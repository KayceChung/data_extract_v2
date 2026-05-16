"""Tien ich lam sach so dien thoai."""


def clean_sdt(sdt: str) -> str:
    """Bo ky tu du thua de dua SDT ve dang so lien tuc."""
    if sdt is None:
        return ""

    v = str(sdt).strip()
    if v.lower() in {"nan", "none"}:
        return ""

    if v.endswith(".0"):
        v = v[:-2]

    # Giu lai ky tu so, bo dau gach ngang va ky tu khac
    digits = "".join(ch for ch in v if ch.isdigit())
    return digits
