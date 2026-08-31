"""Phonetic rhyme detection.

Assignment 1's ``score_poem`` contained a term it called ``rhyme_score``::

    for i in range(len(poem.split("\n")) - 1):
        if syllables[i] == syllables[i + 1]:
            rhyme_score += 1

``syllables`` there was a list of 0/1 flags for "line is within the syllable
cap", so the term rewarded *adjacent lines both passing the length check* and
had nothing to do with rhyme. Because nearly every line passed that check, the
term was close to constant and contributed no ranking signal at all.

All three rappers surveyed for Assignment 3 independently rated rhyme the
weakest property of the generated verse (5/10, 5/10, 6/10). This module is the
fix: rhyme judged on the CMU Pronouncing Dictionary's phonemes, from the last
stressed vowel to the end of the word -- the standard definition of a perfect
rhyme.
"""

from __future__ import annotations

import re
from functools import lru_cache

import pronouncing

_VOWEL = re.compile(r"^[AEIOU]")


def _bare(phoneme: str) -> str:
    """A phoneme with its stress digit removed: ``OW2`` -> ``OW``."""
    return phoneme.rstrip("012")


def _nucleus_and_coda(part: str) -> tuple[str, str]:
    """Split a rhyming part into its last vowel and the consonants after it.

    ``AA1 R OW0`` -> ``("OW", "")``;  ``IY1 G AH0 L`` -> ``("AH", "L")``.
    """
    phones = [_bare(p) for p in part.split()]
    for i in range(len(phones) - 1, -1, -1):
        if _VOWEL.match(phones[i]):
            return phones[i], " ".join(phones[i + 1:])
    return "", " ".join(phones)


def last_word(line: str) -> str:
    """The final word of a line, stripped of punctuation."""
    words = re.findall(r"[A-Za-z']+", line)
    return words[-1].lower() if words else ""


@lru_cache(maxsize=8192)
def rhyme_part(word: str) -> str:
    """The rhyming tail of a word: last stressed vowel through the end.

    ``night`` -> ``AY1 T``, so it rhymes with ``fight`` but not ``knife``.
    Falls back to the final three letters when the word is not in CMUdict,
    which keeps slang and coinages usable.

    Note that CMUdict's stress marking is not always consistent between related
    words (``sorrow`` yields ``AA1 R OW0`` but ``tomorrow`` yields ``OW2``), so
    perfect-rhyme equality alone misses some true rhymes. :func:`score` absorbs
    that with its slant-rhyme tier.
    """
    word = word.lower().strip(".:;?!,\"()[]")
    if not word:
        return ""

    phones = pronouncing.phones_for_word(word)
    if not phones:
        return word[-3:]

    return pronouncing.rhyming_part(phones[0])


def is_rhyme(a: str, b: str) -> bool:
    """True when two words form a perfect rhyme (and are not the same word)."""
    wa, wb = a.lower().strip(".:;?!,"), b.lower().strip(".:;?!,")
    if not wa or not wb or wa == wb:
        return False
    return rhyme_part(wa) == rhyme_part(wb)


def score(line: str, target_word: str) -> float:
    """How well ``line`` rhymes with ``target_word``, in 0..1.

    1.0   perfect rhyme (identical rhyming part)
    0.6   slant rhyme (final vowel-plus-consonant agrees)
    0.0   no rhyme, or the line simply repeats the target word

    Repeating the target scores 0 deliberately: end-word repetition is the
    failure mode the original generator fell into most often, which is why it
    capped ``last_words.count(last_word) < 3``.
    """
    word = last_word(line)
    if not word or not target_word:
        return 0.0
    if word == target_word.lower():
        return 0.0

    a, b = rhyme_part(word), rhyme_part(target_word)
    if a == b:
        return 1.0
    # Slant rhyme: the final vowel *and* the consonants after it must agree,
    # with stress markers discarded -- CMUdict assigns stress inconsistently
    # across related words, which would otherwise reject rhymes a listener
    # hears as perfectly good ("sorrow" / "tomorrow").
    #
    # Requiring the vowel, not just the final phoneme, matters: comparing only
    # the last phoneme makes any two words ending in the same consonant
    # "rhyme", which paired "will" with "illegal".
    if a and b:
        va, ca = _nucleus_and_coda(a)
        vb, cb = _nucleus_and_coda(b)
        if va and va == vb and ca == cb:
            return 0.6
    return 0.0


def rhymes_for(word: str, limit: int = 40) -> list[str]:
    """Words that rhyme with ``word``, for suggesting to a human collaborator."""
    return pronouncing.rhymes(word.lower())[:limit]
