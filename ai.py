"""How PartSure words its reply.

Code has already decided what to say: which part, or which detail to ask for, or no. The AI only makes a sure answer
sound natural. With no key, or when the AI is busy, PartSure uses its own sentences, and the answer is just as right.
Then the chat page says the AI helper is resting.
"""

import datetime
import re
import time

import httpx

import config
from catalogue import clean_code
from search import CODE, MODELS

_resting_until = {}               # provider -> the time it may be tried again after it failed
_today = {"day": "", "calls": 0}  # real AI calls today, so a stranger cannot use up your free key


ASK = {
    "model": "Which scooter is it? Tell me its name and engine size, like Veltra Zumo 110.",
    "part": "Which part do you need: brake pad, brake shoe, air filter, clutch belt or spark plug?",
    "variant": "Is your front brake a disc or a drum? Only a disc brake takes pads.",
    "year": "I can only be sure with the year your scooter was made. Which year is it? Your RC shows the month and year.",
    "month": "For that year I need the month too. Which month was your scooter made? Your RC shows it.",
    "made": ("I can only be sure with the month and year your scooter was made, not when it was bought or registered. "
             "Write it like this: made 07/2019."),
}


def fake_reply(action, facts, missing=""):
    """PartSure's own sentence for each decision. Always right, never fancy. A question never names a part."""
    if action == "answer":
        f = facts[0]
        old = f"{f['replaces']} has been replaced by {f['code']}. " if f.get("replaces") else ""
        return f"{old}{f['code']}: {f['name'].lower()} for the {f['model']}, made {f['years']}. Price {f['price']}."
    if action == "ask" and missing:
        return ASK[missing]
    if action == "ask":
        return "Did you mean " + " or ".join(f"{f['code']} ({f['price']})" for f in facts[:3]) + "?"
    return f"Sorry, {config.COMPANY} has no part I am sure of for that. Please send the number stamped on the old part."


def build_request(messages, model, key, base_url):
    """The request to send to the AI: where, who you are, and what to write. You build this in Sprint 1."""
    return {}


def read_reply(data):
    """The AI's sentence, taken out of the answer it sends back. You write this in Sprint 1."""
    return ""


def keeps_facts(text, facts):
    """Code checks the AI's sentence before a customer sees it. Until you write it, nothing from the AI is shown."""
    return False


def instructions(action, facts):
    return (f"You are the order assistant of {config.COMPANY}, a scooter spare parts shop. Write one short, friendly reply. "
            f"Tell the customer we have the part, with its price and the months it is made for. Use ONLY these facts, and "
            f"copy every part number, month and price exactly. Never say a part fits any other scooter or month. Facts: {facts}")


def providers():
    """The AIs you have a key for, in the order to try them."""
    found = [("groq", config.GROQ_URL, config.GROQ_KEY, config.GROQ_MODEL), ("gemini", config.GEMINI_URL, config.GEMINI_KEY, config.GEMINI_MODEL)]
    return [p for p in found if p[2]] if config.AI_MODE != "fake" else []


def _budget_left():
    day = datetime.date.today().isoformat()
    if _today["day"] != day:
        _today.update(day=day, calls=0)
    return _today["calls"] < config.DAILY_AI_CALLS


def real_reply(question, action, facts):
    """(the AI's sentence, the model) or (None, '') if no AI could write a good one right now."""
    messages = [{"role": "system", "content": instructions(action, facts)}, {"role": "user", "content": question}]
    for name, url, key, model in providers():
        req = build_request(messages, model, key, url)
        if not req or time.time() < _resting_until.get(name, 0) or not _budget_left():
            continue
        _today["calls"] += 1
        try:
            if "gpt-oss" in model:
                req["json"]["reasoning_effort"] = "low"  # think briefly, so the words fit in the reply
            r = httpx.post(req["url"], headers=req["headers"], json=req["json"], timeout=10)
            r.raise_for_status()
            text = read_reply(r.json())
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError):
            _resting_until[name] = time.time() + 60      # rest for a minute, then try again
            continue
        if text and keeps_facts(text, facts):
            return text, model
    return None, ""


def write(question, action, facts, missing=""):
    """(the reply, which model wrote it, whether the AI helper is resting). Only a sure answer goes to the AI: a
    question back, or a no, is always PartSure's own sentence, so no AI can slip in a promise."""
    template = fake_reply(action, facts, missing)
    if action != "answer" or not providers():
        return template, "fake", False
    text, model = real_reply(question, action, facts)
    return (text, model, False) if text else (template, "fake", True)


def status():
    return {"mode": "fake" if not providers() else "real", "groq": bool(config.GROQ_KEY), "gemini": bool(config.GEMINI_KEY),
            "resting": any(t > time.time() for t in _resting_until.values())}
