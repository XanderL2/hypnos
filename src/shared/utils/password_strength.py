import re
from collections import Counter
from math import lgamma, log, log2
from unicodedata import combining, normalize

LEVELS = (25, 45, 65, 90)
"""Bits needed for weak, fair, strong and very strong. One bit more is twice the guesses."""

MAX_LENGTH = 1000
"""With more characters, only the first ones are checked."""

KINDS = {"lower": 26, "upper": 26, "digit": 10, "symbol": 33, "other": 100}
"""How many characters there are of each kind."""

ROWS = (
    "abcdefghijklmnopqrstuvwxyz",
    "01234567890",
    "qwertyuiop",
    "asdfghjkl",
    "zxcvbnm",
    "qazwsxedcrfvtgbyhnujmikolp",
    "1qaz2wsx3edc4rfv5tgb6yhn7ujm8ik9ol0p",
    "!@#$%^&*()",
)
"""In the alphabet or in the keyboard, one next to the other."""

WORD_LIST = """
    password passwd pass word secret login admin root user guest test master
    welcome hello changeme letmein qwerty abcd access default hypnos keepass google
    facebook love loveyou baby angel princess sunshine flower dragon monkey tiger
    shadow killer superman batman pokemon starwars football soccer baseball summer
    winter spring autumn january february march april june july august september
    october november december monday tuesday wednesday thursday friday saturday
    sunday house happy forever family mother father computer internet michael
    jordan jessica daniel charlie thomas contrasena clave secreto usuario hola
    bienvenido prueba amor teamo tequiero corazon bebe princesa estrella dios jesus
    perro gato familia siempre casa mama papa futbol barcelona madrid verano
    invierno primavera otono enero febrero marzo abril mayo junio julio agosto
    septiembre octubre noviembre diciembre lunes martes miercoles jueves viernes
    sabado domingo carlos maria jose juan antonio alejandro
"""
"""The first ones that anybody would try, without accents."""

WORDS = WORD_LIST.split()

YEAR = r"(?:19|20)\d\d"
DATES = [
    rf"[0-3]?\d[-/._ ]?[01]?\d[-/._ ]?{YEAR}",
    rf"{YEAR}[-/._ ]?[01]\d[-/._ ]?[0-3]\d",
    YEAR,
]

EASY_TEXTS = re.compile(
    "|".join(
        DATES + sorted(WORDS + [word[::-1] for word in WORDS], key=len, reverse=True)
    )
)

DISGUISES = [str.maketrans("013457@$!|", f"o{x}eastas{x}{x}") for x in "il"]
"""`p4$$w0rd` is as easy to guess as `password`."""

PAIR_LIST = """
    th he in er an re on at en nd ti es or te of ed is it al ar st to nt ng se ha
    as ou io le ve co me de hi ri ro ic ne ea ra ce li ch ll be ma si om ur ca el
    ta la ns di fo ho pe ec pr no ct us ac ot il tr ly nc et ut ss so rs un lo wa
    ge ie wh ee wi em ad ol rt po we na ul ni ts mo ow pa im mi ai sh ir su id os
    iv ia am fi ci vi pl ig tu do da qu ue mu go ga cu lu sa my
"""
"""Letters that are together in many words, in English and Spanish."""

COMMON_PAIRS = set(PAIR_LIST.split())


def password_strength(password: str) -> int:
    """Strength from 0 (empty) to 5 (very strong): how hard it is to guess.

    It counts the length, the kinds of characters, and what makes it easy: known words,
    dates, `1234`, `qwerty` or the same characters many times.
    """
    if not password:
        return 0
    bits = _bits(_without_accents(password[:MAX_LENGTH]))
    return 1 + sum(bits >= level for level in LEVELS)


def _bits(password: str) -> float:
    """The guesses needed, as a power of 2."""
    text = "".join(char.lower()[0] for char in password)  # the same length, always
    easy = _easy_positions(text)
    counts = dict.fromkeys(KINDS, 0)
    bits = 0.0

    for position, char in enumerate(password):
        if position in easy:
            continue
        kind = _kind(char)
        counts[kind] += 1
        is_in_a_word = text[max(position - 1, 0) : position + 1] in COMMON_PAIRS
        bits += 1 if is_in_a_word else log2(KINDS[kind])

    # Mixing the kinds: the ways to put each one in its place
    ways = lgamma(sum(counts.values()) + 1) - sum(
        lgamma(n + 1) for n in counts.values()
    )
    return bits + ways / log(2)


def _easy_positions(text: str) -> set[int]:
    """Anything easy to guess counts only as its first two characters."""
    easy = _known_positions(text)
    for start in (0, 1):  # one yes and one no, like `1q2w3e4r` or `p.a.s.s`
        every_other = _known_positions(text[start::2])
        easy.update(start + 2 * position for position in every_other)

    times = Counter(text)
    seen: set[str] = set()
    for position, char in enumerate(text):
        if not char.isalnum() and times[char] >= 3 and char in seen:  # a separator
            easy.add(position)
        piece = text[max(position - 2, 0) : position + 1]
        if len(piece) == 3 and (
            piece in seen or piece[::-1] in seen or len(set(piece)) == 1
        ):
            easy.add(position)
        seen.update((char, piece))
    return easy


def _known_positions(text: str) -> set[int]:
    """Where there are words, dates, or characters in a row."""
    known: set[int] = set()
    for version in (text, *(text.translate(disguise) for disguise in DISGUISES)):
        for match in EASY_TEXTS.finditer(version):
            known.update(range(match.start() + 2, match.end()))

    for end in range(2, len(text)):
        piece = text[end - 2 : end + 1]
        if any(piece in row or piece[::-1] in row for row in ROWS):
            known.add(end)
    return known


def _without_accents(password: str) -> str:
    """Some programs write `ó` as one character, and others as two: `o` and the accent."""
    letters = (char for char in password if not combining(char))
    return "".join(normalize("NFD", letter)[0] for letter in letters)


def _kind(char: str) -> str:
    if not char.isascii():
        return "other"
    if char.islower():
        return "lower"
    if char.isupper():
        return "upper"
    return "digit" if char.isdigit() else "symbol"
