import re


def validate_password(password: str) -> tuple[bool, str]:
    if not password or len(password) < 8:
        return False, "密码至少需要 8 个字符"
    if not re.search(r"[A-Za-z]", password):
        return False, "密码必须包含字母"
    if not re.search(r"[0-9]", password):
        return False, "密码必须包含数字"
    return True, ""
