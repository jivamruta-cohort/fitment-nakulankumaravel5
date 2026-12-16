"""Work out which part a customer needs. Code decides this, never the AI, so an answer can always be checked.

The rule that never bends: never say a part fits when it does not. When a detail is missing or doubtful, ask for it.

Right now PartSure only understands exact part numbers, like BP-10101. Real customers say "disc pad for my 2019 zoomo",
so in Sprint 1 you teach it the nicknames, how to read a date, and when to ask.
"""

import re

from catalogue import MONTHS, clean_code, load_models

MODELS = load_models()
NICKNAMES = {}
DOUBT = []
UNSURE = "unsure"                  # the customer said something about time that PartSure cannot be sure of
CODE = re.compile(r"\b([A-Za-z]{2})[\s/-]*(\d{5})\b")
PARTS = {"brake pad": ("brake pad", "brake pads", "disc pad", "disc pads", "disk pad", "disk pads", "brakepad", "brakepads", "pad", "pads"),
         "brake shoe": ("brake shoe", "brake shoes", "brake liner", "brake liners", "brakeshoe", "brakeshoes", "shoe", "shoes"),
         "air filter": ("air filter", "air filters", "air cleaner", "airfilter", "filter", "filters"),
         "clutch belt": ("clutch belt", "drive belt", "cvt belt", "clutchbelt", "belt", "belts"),
         "spark plug": ("spark plug", "spark plugs", "sparkplug", "sparkplugs"),
         "clutch weight": ("clutch weight", "clutch weights", "roller weight", "roller weights", "clutch roller", "clutch rollers"),
         "mirror": ("mirror", "mirrors", "side mirror", "rear view mirror"),
         "bulb": ("bulb", "bulbs", "headlight bulb", "headlamp bulb"),
         "cable": ("cable", "cables", "accelerator cable", "throttle cable")}
PART_WORDS = {word for names in PARTS.values() for name in names for word in name.split()}
MAKERS = {"made", "mfg", "mfd", "manufactured", "manufacture", "built", "model"}    # words that say the date is when it was MADE


def split_words(text):
    """'Zumo110 brake-pad, '19?' becomes ['zumo', '110', 'brake', 'pad', '19', 'model']."""
    text = text.lower().replace("’", "'")
    text = re.sub(r"\b(\d{1,2})\s*[/.-]\s*(20\d\d)\b", lambda m: f"{int(m[1]):02d} {m[2]}", text)      # 7/2019 is 07 2019
    text = re.sub(r"'(\d\d)\b", r" \1 model ", text)            # '19 is how people write a 2019 model
    text = re.sub(r"(\d)\s*cc\b", r"\1 ", text)                 # 125cc is the engine size 125
    text = re.sub(r"([a-z])(\d)", r"\1 \2", text)
    return re.sub(r"[^a-z0-9]+", " ", text).split()


def words_of(question):
    """The words of a question, with part numbers left out: their digits are not dates."""
    return split_words(CODE.sub(" ", question))


def models_in(question):
    """The scooters the customer could mean: [] for none, two names when the name could be either."""
    words = words_of(question)
    found = []
    for word in words:
        by_name = [m for m in MODELS if m.split()[0].lower() == word]
        found += [m for m in by_name + NICKNAMES.get(word, []) if m not in found]
    if len({m.split()[0] for m in found}) > 1:                               # two scooters named: PartSure cannot tell which
        return found
    sizes = [w for w in words if w.isdigit() and 50 <= int(w) <= 250]        # the engine size, like 125
    if sizes:
        found = [m for m in found if m.split()[1] in sizes]                  # a size we do not know: ask, never guess
    return found


def part_in(question):
    """The one kind of part asked for, or '' when there is none, or two, or a front or rear we do not list."""
    words = words_of(question)
    text = " " + " ".join(words) + " "
    found = [part for part, names in PARTS.items() if any(f" {n} " in text for n in names)]
    if len(found) != 1:
        return ""
    if found[0] == "brake pad" and ("rear" in words or "back" in words):
        return ""
    if found[0] == "brake shoe" and "front" in words:
        return ""
    return found[0]


def variant_in(question):
    """'disc' or 'drum' when the customer says which front brake they have, else ''."""
    words = set(words_of(question))
    disc, drum = bool(words & {"disc", "disk"}), "drum" in words
    if disc == drum or words & {"not", "no", "without"}:
        return ""
    return "disc" if disc else "drum"


def month_of(word):
    """'july', 'jul' and '07' give 7. A single digit gives 0: in "2 2019" it could be how many they want."""
    if word.isdigit():
        return int(word) if len(word) == 2 and 1 <= int(word) <= 12 else 0
    return MONTHS.get(word, 0)


def read_date(before, word, after):
    """The months meant by `word`, as [first, last], using the words next to it. None when `word` is not a year.
    '2019' gives [201901, 201912]. 'July 2019' gives [201907, 201907]."""
    return None


def dates_in(question):
    """Every date the customer wrote, each as [first month, last month]."""
    words = words_of(question)
    found = []
    for i, word in enumerate(words):
        period = read_date(words[i - 1] if i else "", word, words[i + 1] if i + 1 < len(words) else "")
        if period and period not in found:
            found.append(period)
    return found


def doubtful(question):
    """True when the message talks about time in a way PartSure cannot be sure of: a word in DOUBT, a number that is
    not clearly an engine size or a date, or a month with no year."""
    words = words_of(question)
    if set(words) & set(DOUBT) or re.search(r"[<>+]", question):
        return True
    if any(c.isalpha() and not c.isascii() for c in question):        # words in a script PartSure cannot read
        return True
    if re.search(r"\b[a-z]{2}\d{2}\b", question.lower()) or any(re.fullmatch(r"m{1,2}[cdlxvi]+", w) for w in words):
        return True                                                    # a number plate like KA05, or a year in Roman numerals
    named = [w for i, w in enumerate(words) if w in MONTHS and (w != "may" or set(words[max(i - 1, 0):i + 2]) & {"or", "and", "to", "between", "till"}
                                                              or (w == "may" and any(x in MONTHS and x != "may" for x in words[max(i - 2, 0):i + 3])))]
    if len(set(named)) > 1 or "between" in words:                           # "may or june 2019", "between may and july"
        return True
    for word, then in zip(words, words[1:]):                                 # "about 2019", but not "what about the belt"
        if word == "about" and (then.isdigit() or then in MONTHS):
            return True
    if "rc" in words and not set(words) & {"made", "mfg", "manufactured"}:   # an RC also shows the registration date
        return True
    sizes = {m.split()[1] for m in MODELS}
    for i, word in enumerate(words):
        near = words[max(i - 1, 0):i] + words[i + 1:i + 2]
        by_a_year = any(len(n) == 4 and n.startswith("20") and n.isdigit() for n in near)
        if word.isdigit():
            year = len(word) == 4 and word.startswith("20")
            short_year = len(word) == 2 and int(word) < 50 and "model" in near
            quantity = len(word) <= 2 and i + 1 < len(words) and words[i + 1] in PART_WORDS      # "2 spark plugs"
            if not (year or short_year or quantity or word in sizes or (month_of(word) and by_a_year)):
                return True
        elif any(c.isdigit() for c in word):
            return True
        elif word in MONTHS and word != "may" and not by_a_year:
            return True
    return False


def when_in(question):
    """When the customer's scooter was made: [first, last], None when they said nothing, or UNSURE.
    Until you write it, it is always UNSURE, so PartSure never guesses."""
    return UNSURE


def fits(years, period):
    """Does a part made for these months fit a scooter from that period? 'all', 'some' or 'none'."""
    return "none"


def made_period(model, when):
    """The customer's months, cut to the months that scooter was really made. None when it was not made then."""
    first, last = MODELS[model]["made"]
    if when and when != UNSURE:
        first, last = max(first, when[0]), min(last, when[1])
    return [first, last] if first <= last else None


def result(action, parts=(), missing=""):
    """What find gives back. action: answer, ask or refuse. missing: what to ask for."""
    return {"action": action, "products": [p["code"] for p in parts], "missing": missing}


def decide(parts, when, period):
    """The last decision. `parts` are the parts of this kind, for this scooter, that fit at least one month of `period`."""
    return result("refuse")


def latest(code, products):
    """The number that is sold today for this one: an old number is followed to the newest."""
    return code


def codes_in(question):
    """Part numbers typed in a question, cleaned the same way as the list: 'bp 10101' gives ['BP-10101']."""
    return [clean_code(letters + digits) for letters, digits in CODE.findall(question)]


def settle(question, model, kind, parts):
    """One scooter and one kind of part are known: is there one part that surely fits?"""
    if not parts:
        return result("refuse")
    if kind == "brake pad":                                   # a pad goes on a disc brake only
        front, said = MODELS[model]["front"], variant_in(question)
        if "disc" not in front or said == "drum":
            return result("refuse")
        if "drum" in front and said != "disc":
            return result("ask", missing="variant")
    when = when_in(question)
    period = made_period(model, when)
    if when and when != UNSURE and not set(words_of(question)) & MAKERS:
        # A date that is not clearly the month it was MADE could be a year or more later. If that changes which part fits, ask.
        wider = made_period(model, [when[0] - 100, when[1]])
        before = [p["code"] for p in parts if wider and fits(p["years"], wider) != "none"]
        now = [p["code"] for p in parts if period and fits(p["years"], period) != "none"]
        if before != now:
            return result("ask", missing="made")
    if not period:                                            # this scooter was not made then
        return result("refuse")
    return decide([p for p in parts if fits(p["years"], period) != "none"], when, period)


def about_their_scooter(question):
    """True when the customer asks whether something fits, not just what a part number is."""
    words = words_of(question)
    return bool(set(words) & {"my", "fit", "fits", "suit", "suits"}) or any(c.isdigit() for w in words for c in w)


def by_number(question, codes, products):
    """The customer typed part numbers."""
    parts = [p for p in products if p["code"] in codes and not p["replaced_by"]]
    if not parts:
        return result("refuse")
    models = models_in(question)
    if not models and not about_their_scooter(question):
        return result("answer" if len(parts) == 1 else "ask", parts)        # they only ask what the number is
    if len(models) != 1:
        return result("ask", missing="model")
    if any(p["model"] != models[0] for p in parts):
        return result("refuse")
    if len(parts) > 1:
        return result("ask", parts)
    return settle(question, models[0], parts[0]["type"], parts)


def find(question, products):
    """Decide what to say."""
    codes = codes_in(question)
    if codes:
        return by_number(question, [latest(c, products) for c in codes], products)
    models, kind = models_in(question), part_in(question)
    if not kind:
        return result("ask", missing="part") if models else result("refuse")
    if len(models) != 1:
        return result("ask", missing="model")
    parts = [p for p in products if p["model"] == models[0] and p["type"] == kind and not p["replaced_by"]]
    return settle(question, models[0], kind, parts)
