"""An example to replace."""

import re
import unicodedata


def slugify(text: str, *, max_length: int | None = None) -> str:
    """Turns a title into something that's safe in a web address or file name.

    The examples below run as tests.

    >>> slugify("Crème Brûlée: a guide!")
    'creme-brulee-a-guide'
    >>> slugify("A long title", max_length=6)
    'a-long'
    """
    if max_length is not None and max_length < 1:
        raise ValueError("max_length must be at least 1")
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = "-".join(re.findall(r"[a-z0-9]+", plain.lower()))
    return slug[:max_length].rstrip("-")
