import re

CLASS_NAMES = ["Nursery", "Prep"] + ["Class %d" % i for i in range(1, 11)]
_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
          "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10}


def normalize(name):
    raw = (name or "").strip()
    key = re.sub(r"[\s._-]+", " ", raw.lower())
    key = re.sub(r"\b(class|grade|std|standard)\b", " ", key)
    key = re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", key).strip()
    if key in ("nursery", "nur"):
        return "Nursery"
    if key in ("prep", "preparatory", "kg", "kindergarten"):
        return "Prep"
    if key.isdigit() and 1 <= int(key) <= 10:
        return "Class %d" % int(key)
    if key in _WORDS:
        return "Class %d" % _WORDS[key]
    return raw


def all_classes(existing=()):
    result = list(CLASS_NAMES)
    for name in sorted({normalize(x) for x in existing}):
        if name and name not in result:
            result.append(name)
    return result
