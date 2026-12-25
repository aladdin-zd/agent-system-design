import re
from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher

LETTERS = str.maketrans("əğıöüşç", "egiousc")   # one spelling for registers typed without Azerbaijani keys
DISTRICT = re.compile(r"(\w+)\s+(?:rayonu|ray\.|r\.)")   # "Yeni r.", "Yeni rayonu"
IN_BRACKETS = re.compile(r"\(([^)]*)\)")                 # "Örnək kəndi (Yeni)"
KIND = re.compile(r"(?<!\w)(?:kendi|k/b|k\.|qesebesi|qes\.|seheri|s\.)(?!\w)")
ORDINALS = {"birinci": 1, "ikinci": 2, "ucuncu": 3, "dorduncu": 4, "i": 1, "ii": 2, "iii": 3, "iv": 4}


@dataclass(frozen=True)
class Entity:
    name: str             # what is left when district, kind and number are taken out
    district: str | None
    number: int | None    # "Birinci", "II" and "2" are different villages, not typing errors


def fold(raw: str) -> str:
    # lower() turns İ into i plus a combining dot, which has to go
    return raw.lower().replace("\u0307", "").translate(LETTERS)


def parse_entity(raw: str) -> Entity:
    """Splits a register entry into the parts that must agree and the part that may be misspelled."""
    s, district = fold(raw), None
    if m := IN_BRACKETS.search(s):
        inside = KIND.sub(" ", re.sub(r"\b(?:rayonu|ray\.|r\.)", " ", m[1])).strip(" .,")
        district, s = inside or None, IN_BRACKETS.sub(" ", s)
    if m := DISTRICT.search(s):
        district, s = m[1], DISTRICT.sub(" ", s, count=1)
    words, number = [], None
    for word in re.findall(r"\w+", KIND.sub(" ", s)):
        if word in ORDINALS or word.isdigit():
            number = ORDINALS.get(word) or int(word)
        else:
            words.append(word)
    return Entity(" ".join(words), district, number)


def compare(a: Entity, b: Entity) -> tuple[str, float]:
    """Returns ("match" | "review" | "different", similarity of the names)."""
    if a.number != b.number or (a.district and b.district and a.district != b.district):
        return "different", 0.0
    if not a.name or not b.name:
        return "different", 0.0
    seq = SequenceMatcher(None, a.name, b.name)
    if seq.real_quick_ratio() < 0.75 or seq.quick_ratio() < 0.75:   # cheap upper bounds first
        return "different", 0.0
    score = seq.ratio()
    if score < 0.75:
        return "different", score
    # A missing district is not proof of the same village: a person decides
    sure = score >= 0.88 and a.district == b.district and a.district is not None
    return ("match" if sure else "review"), score


class EntityIndex:
    """Exact lookup on the cleaned parts first; similarity only for the rest, within a small block."""

    def __init__(self, candidates: list[str]):
        self.exact, self.blocks = defaultdict(list), defaultdict(list)
        for raw in candidates:
            e = parse_entity(raw)
            self.exact[e].append(raw)
            self.blocks[e.name[:1], e.number].append((raw, e))

    def find(self, raw: str) -> tuple[str, list[str]]:
        """Returns ("match", [one]), ("review", [possible ones]) or ("none", [])."""
        e = parse_entity(raw)
        same = self.exact.get(e, [])
        if e.district and len(same) == 1:
            return "match", same
        hits = [(verdict, score, cand) for cand, other in self.blocks[e.name[:1], e.number]
                for verdict, score in [compare(e, other)] if verdict != "different"]
        hits.sort(key=lambda h: -h[1])
        sure = [h for h in hits if h[0] == "match"]
        if sure and (len(sure) == 1 or sure[0][1] > sure[1][1]):
            return "match", [sure[0][2]]
        return ("review", [h[2] for h in hits]) if hits else ("none", [])
