"""stream_detokenizer.py: swap VAULT_ tokens back to real values in a streamed answer."""
import re

TOKEN = re.compile(r"VAULT_[A-Z]+_\d{3}(?!\d)")
# A tail that could still change. A complete token is held too: the next character may be a digit.
PARTIAL = re.compile(r"(?:V|VA|VAU|VAUL|VAULT|VAULT_[A-Z]*|VAULT_[A-Z]+_\d{0,3})$")


class UnknownToken(ValueError):
    """The model returned a VAULT_ string that the vault cannot resolve."""


class StreamDetokenizer:
    def __init__(self, vault: dict[str, str]):
        self.vault = vault  # token -> real value; in memory only
        self.held = ""

    def feed(self, chunk: str) -> str:
        """Return the text that is safe to show now; hold back a possible partial token."""
        text = self.held + chunk
        tail = PARTIAL.search(text)
        cut = tail.start() if tail else len(text)
        self.held = text[cut:]
        return self._restore(text[:cut])

    def close(self) -> str:
        """End of stream: release what is held, or fail if it is a broken token."""
        text, self.held = self.held, ""
        return self._restore(text)

    def _restore(self, text: str) -> str:
        parts, pos = [], 0
        for m in TOKEN.finditer(text):
            if m.group() not in self.vault:
                raise UnknownToken(m.group())
            parts += [text[pos:m.start()], self.vault[m.group()]]
            pos = m.end()
        parts.append(text[pos:])
        # Check only the model's own text, so a real value may contain any characters.
        for part in parts[::2]:
            if "VAULT_" in part.upper():
                raise UnknownToken(part.strip()[:40])
        return "".join(parts)
