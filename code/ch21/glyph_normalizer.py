import unicodedata

def visual_char_width(char: str) -> int:
    """Returns the visual monospace column width of a single character."""
    # 1. Zero-width combining characters and non-spacing marks
    category = unicodedata.category(char)
    if category in ('Mn', 'Me', 'Cf'):
        return 0

    # 2. East Asian Fullwidth (F) and Wide (W) characters occupy 2 cells
    east_asian = unicodedata.east_asian_width(char)
    if east_asian in ('F', 'W'):
        return 2

    # 3. Standard Latin, Extended Cyrillic, and Azerbaijani glyphs occupy 1 cell
    return 1

def visual_string_width(text: str) -> int:
    """Returns the monospace column width of a complete string."""
    # Compose into canonical normalized form (NFC)
    normalized = unicodedata.normalize('NFC', text)
    return sum(visual_char_width(c) for c in normalized)

def pad_monospace(text: str, target_width: int, align: str = "left") -> str:
    """Pads a string with spaces to the target monospace width."""
    current_width = visual_string_width(text)
    padding_needed = max(0, target_width - current_width)
    spaces = " " * padding_needed

    if align == "left":
        return text + spaces
    elif align == "right":
        return spaces + text
    elif align == "center":
        left_pad = " " * (padding_needed // 2)
        right_pad = " " * (padding_needed - len(left_pad))
        return left_pad + text + right_pad
    raise ValueError(f"Unknown alignment: {align}")
