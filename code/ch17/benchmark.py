"""Times the matcher on 5,000 invented village names: 5% with a missing letter, 5% without a district.

Run: python ch17/benchmark.py
"""
import random
import sys
import time

from entity_matcher import EntityIndex

r = random.Random(3)
SYLLABLES = "qa ra şl ba ğı nə zir çay də rə bo lu pa dar kü yu xa mı ə li kə nd sə ta gü lü".split()
DISTRICTS = ["Ağsu", "Oğuz", "Quba", "Şəki", "Qəbələ"]


def misspell(entry: str, k: int) -> str:
    district, name = entry.split(" rayonu, ")
    name = name.removesuffix(" kəndi")
    if k % 20 == 0:
        i = r.randrange(1, len(name))
        name = name[:i] + name[i + 1:]
    if k % 20 == 1:
        return f"{name} k/b"
    return r.choice([f"{name} kəndi ({district})", f"{district} r., {name} k.",
                     f"{district.upper()} RAYONU, {name.upper()} KƏNDİ"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    names = sorted({"".join(r.choice(SYLLABLES) for _ in range(r.randint(3, 5))).capitalize() for _ in range(9000)})[:5000]
    r.shuffle(names)
    register = [f"{r.choice(DISTRICTS)} rayonu, {n} kəndi" for n in names]
    dirty = [misspell(entry, k) for k, entry in enumerate(register)]
    for run in range(3):
        start = time.perf_counter()
        index = EntityIndex(register)
        found = [index.find(entry) for entry in dirty]
        print(f"run {run + 1}: {time.perf_counter() - start:.2f} s for {len(dirty)} entries")
    pairs = list(zip(found, register))
    print("matched correctly:", sum(f == ("match", [e]) for f, e in pairs))
    print("matched wrongly:", sum(f[0] == "match" and f[1] != [e] for f, e in pairs))
    print("sent to review:", sum(f[0] == "review" for f, _ in pairs),
          "- with the right village listed:", sum(f[0] == "review" and e in f[1] for f, e in pairs))
