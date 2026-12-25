"""Clause boundaries shared by the two candidate science adapters."""
import re
from collections.abc import Iterator

NEGATED = re.compile(r"\b(?:not|never|no|isn't|cannot|can't|nahi|nahin|mat)\b|नहीं|मत\b", re.I)
_QUESTION = re.compile(
    r"^(?:which|what|is|are|does|do|how|kaun\w*|kya|ya|or)\b|^(?:क्या|कौन|या\s)", re.I
)


def claims(text: str) -> Iterator[tuple[str, bool]]:
    # Keep decimal points and grouped digits intact, including unsupported numeric forms.
    for sentence in re.split(r"\.(?!\d)|[;!।\n]+|(?<=\?)", text):
        for part in re.split(r"(?<!\d),|,(?!\d)|\b(?:but|however|lekin|parantu|and|aur)\b|लेकिन|और", sentence, flags=re.I):
            clause = " ".join(part.split()).strip(" ()")
            if not clause or _QUESTION.search(clause) or clause.endswith("?"):
                continue
            yield clause, bool(NEGATED.search(clause))


def assertions(text: str) -> Iterator[str]:
    return (clause for clause, negated in claims(text) if not negated)
