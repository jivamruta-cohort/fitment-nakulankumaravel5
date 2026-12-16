"""How PartSure replies, in four steps: understand the question, find the part, decide what to do, then word it.

Code does the first three, so every answer can be checked. The AI (or PartSure's own sentences) only does the last one.
"""

import json
from pathlib import Path

import ai
from catalogue import years_text
from search import MODELS, codes_in, find

HERE = Path(__file__).parent
GREETINGS = ("hi", "hello", "hey", "good morning", "good evening", "namaste", "vanakkam")
ONE_MESSAGE = " Please send the scooter, the part and the month it was made in one message."


def profile():
    """Your assistant's name and greeting, from partsure.json."""
    return json.loads((HERE / "partsure.json").read_text(encoding="utf-8"))


def is_greeting(question):
    q = " ".join(question.lower().replace("?", " ").replace("!", " ").replace(",", " ").split())
    return q in GREETINGS or q.startswith(("hi ", "hello ", "hey ")) and len(q.split()) < 4 or "who are you" in q


def money(rupees):
    """1500 becomes '₹1,500', the way people read prices."""
    return f"₹{rupees:,}"


def facts_of(codes, products):
    """The facts about the parts found: the only things a reply may say. The buying cost is never one of them."""
    by_code = {p["code"]: p for p in products}
    return [{"code": c, "name": by_code[c]["name"], "model": f"{MODELS.get(by_code[c]['model'], {}).get('brand', '')} {by_code[c]['model']}".strip(),
             "years": years_text(by_code[c]["years"]), "price": money(by_code[c]["price"])} for c in codes if c in by_code]


def reply(question, products):
    """{answer, action, products, needs, model, resting}: what PartSure says, and what it decided."""
    if is_greeting(question):
        return {"answer": profile()["greeting"], "action": "greet", "products": [], "needs": "", "model": "none", "resting": False}
    found = find(question, products)
    action, codes = found["action"], found["products"]
    facts = facts_of(codes, products)
    old = [c for c in codes_in(question) if c not in codes]
    if action == "answer" and old:
        facts[0]["replaces"] = old[0]
    text, model, resting = ai.write(question, action, facts, found["missing"])
    if found["missing"]:
        text += ONE_MESSAGE
    return {"answer": text, "action": action, "products": codes[:10], "needs": found["missing"], "model": model, "resting": resting}
