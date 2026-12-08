"""Slug helpers: Ukrainian transliteration (Cabinet of Ministers Resolution No. 55, 2010)."""
from django.utils.text import slugify

_TABLE = {
    "а": "a", "б": "b", "в": "v", "г": "h", "ґ": "g", "д": "d", "е": "e", "є": "ie",
    "ж": "zh", "з": "z", "и": "y", "і": "i", "ї": "i", "й": "i", "к": "k", "л": "l",
    "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch", "ь": "",
    "ю": "iu", "я": "ia",
    # Letters outside the Ukrainian alphabet that may still appear in names.
    "ё": "io", "ы": "y", "э": "e", "ъ": "",
}
# At the beginning of a word these letters are rendered differently.
_INITIAL = {"є": "ye", "ї": "yi", "й": "y", "ю": "yu", "я": "ya"}
_APOSTROPHES = {"'", "’", "ʼ", "`", "‘"}


def transliterate(text: str) -> str:
    """Transliterate Ukrainian Cyrillic to Latin; other characters are kept as is."""
    out = []
    in_word = False
    prev = ""
    for ch in text:
        low = ch.lower()
        if low in _APOSTROPHES:
            # Apostrophe is dropped and does not start a new word.
            continue
        if low in _TABLE:
            if not in_word and low in _INITIAL:
                latin = _INITIAL[low]
            elif low == "г" and prev == "з":
                latin = "gh"  # «зг» → «zgh», to distinguish from «ж» (zh)
            else:
                latin = _TABLE[low]
            out.append(latin.capitalize() if ch.isupper() else latin)
            in_word = True
        else:
            out.append(ch)
            in_word = ch.isalnum()
        prev = low
    return "".join(out)


def make_slug(value: str, max_length: int = 120) -> str:
    return slugify(transliterate(value or ""))[:max_length].strip("-")


def unique_slug(instance, value: str, field: str = "slug") -> str:
    """Build a slug from ``value`` that is unique for the instance's model (adds -2, -3…)."""
    max_length = instance._meta.get_field(field).max_length
    base = make_slug(value, max_length) or "item"
    qs = type(instance)._default_manager.all()
    if instance.pk:
        qs = qs.exclude(pk=instance.pk)
    candidate, n = base, 2
    while qs.filter(**{field: candidate}).exists():
        suffix = f"-{n}"
        candidate = base[: max_length - len(suffix)].rstrip("-") + suffix
        n += 1
    return candidate
