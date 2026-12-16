"""Tests always use PartSure's own sentences, never a real AI: the same answer every time, and no free calls used up."""

import os

os.environ["APP_LLM"] = "fake"      # the name every project here uses for "do not call a real AI"
