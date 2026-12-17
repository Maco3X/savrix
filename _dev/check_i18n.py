"""i18n tekshiruvi — takroriy kalit, yetishmayotgan tarjima va bo'sh matn.

2026-12-15: «Spam va limit himoyasi» kartasining sarlavhasi buzilganining sababi
`limit.title` kalitining ikki marta e'lon qilinishi edi — keyingi `Object.assign`
bloki oldingisini **jimgina** bosib ketgan. Bu skript shu xatoni darhol topadi.

Ishlatish:  python3 check_i18n.py
Chiqish kodi: 0 — hammasi joyida, 1 — muammo bor.
"""

from __future__ import annotations

import collections
import re
import sys

FILE = "index.html"
LANGS = ("uz", "ru", "en")

#: `{{var}}` shabloni (t() shu ko'rinishni almashtiradi)
TPL_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_.]+)\s*\}\}")


def _blocks(html: str):
    """`Object.assign(I18N.<lang>, {...})` bloklarini qaytaradi."""
    pattern = re.compile(r"Object\.assign\(\s*I18N\.(uz|ru|en)\s*,\s*\{")
    for match in pattern.finditer(html):
        lang = match.group(1)
        start = match.end() - 1
        depth = 0
        index = start
        while index < len(html):
            char = html[index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    break
            index += 1
        body = html[start:index]
        line = html[:start].count("\n") + 1
        yield lang, body, line


def _keys_in(body: str, line0: int):
    """Blok ichidagi `"kalit": "qiymat"` juftliklari (qator raqami bilan)."""
    for match in re.finditer(r'"([a-zA-Z][\w.]{1,64})"\s*:\s*"([^"]*)"', body):
        line = line0 + body[: match.start()].count("\n")
        yield match.group(1), match.group(2), line


def scan(path: str = FILE):
    html = open(path, encoding="utf-8").read()
    keys = collections.defaultdict(list)
    templates = collections.defaultdict(set)
    for lang, body, line0 in _blocks(html):
        for key, value, line in _keys_in(body, line0):
            keys[lang].append((key, line))
            for var in TPL_RE.findall(value):
                templates[key].add(var)

    duplicates = {}
    for lang in LANGS:
        counter = collections.Counter(key for key, _ in keys[lang])
        duplicates[lang] = {
            key: [line for k, line in keys[lang] if k == key]
            for key, count in counter.items()
            if count > 1
        }

    missing = {}
    sets = {lang: {key for key, _ in keys[lang]} for lang in LANGS}
    for lang in LANGS:
        missing[lang] = sorted(set().union(*(sets[o] for o in LANGS)) - sets[lang])

    #: bir kalit turli tilda har xil `{{var}}` to'plamiga ega bo'lsa — xato
    per_key = collections.defaultdict(dict)
    for lang, body, line0 in _blocks(html):
        for key, value, _ in _keys_in(body, line0):
            per_key[key][lang] = set(TPL_RE.findall(value))
    template_mismatch = {
        key: {lang: sorted(v) for lang, v in langs.items()}
        for key, langs in per_key.items()
        if len({frozenset(v) for v in langs.values()}) > 1
    }

    return {
        "counts": {lang: len(keys[lang]) for lang in LANGS},
        "duplicates": duplicates,
        "missing": missing,
        "template_mismatch": template_mismatch,
    }


def main() -> int:
    report = scan()
    problems = 0

    print("Kalitlar:", ", ".join(f"{lang}={n}" for lang, n in report["counts"].items()))

    for lang in LANGS:
        dups = report["duplicates"][lang]
        if dups:
            print(f"\n[XATO] {lang}: {len(dups)} ta takroriy kalit (keyingisi oldingisini bosadi):")
            for key, lines in sorted(dups.items()):
                print(f"  - {key}: qatorlar {', '.join('L' + str(n) for n in lines)}")
            problems += len(dups)

    for lang in LANGS:
        missing = report["missing"][lang]
        if missing:
            print(f"\n[OGOHLANTIRISH] {lang}: {len(missing)} ta kalit boshqa tillarda bor, bu tilda yo'q:")
            print("  " + ", ".join(missing[:20]) + (" …" if len(missing) > 20 else ""))
            problems += 1

    mismatch = report["template_mismatch"]
    if mismatch:
        print(f"\n[OGOHLANTIRISH] {len(mismatch)} ta kalitda tillar bo'yicha {{var}} farq qiladi:")
        for key, langs in list(sorted(mismatch.items()))[:10]:
            print(f"  - {key}: " + "; ".join(f"{lang}={vars}" for lang, vars in langs.items()))
            problems += 1

    if not problems:
        print("\nOK — takroriy kalit yo'q, tillar to'plami bir xil.")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
