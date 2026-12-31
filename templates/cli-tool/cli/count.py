"""Example of the work behind a command. Replace it with your own."""


def count_text(text: str) -> dict[str, int]:
    return {
        "lines": len(text.splitlines()),
        "words": len(text.split()),
        "characters": len(text),
    }
