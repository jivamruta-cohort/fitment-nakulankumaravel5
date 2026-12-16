# PartSure

The phone and online order desk of **SparkWheel Spares**, a shop that sells spare parts for scooters. Garages and owners in
other towns order by message, so nobody at the shop sees the scooter. They type things like
"disc pad for my 2019 zoomo" and PartSure says which part fits, or asks for the one detail it still needs.

**The rule that never bends: PartSure never says a part fits when it does not.** Code decides every fact. The AI only
words a sure answer.

## Start here

1. Press **Ctrl+Shift+B** in VS Code. Madhu starts in the terminal.
2. Click the link Madhu prints. Madhu opens beside your code.
3. Do what Madhu says, one small step at a time. Save with **Ctrl+S**, and Madhu checks your work.

If Ctrl+Shift+B does nothing, open a terminal and type `python madhu.py`.

Each task starts in the portal. Madhu helps you here, in your code.

## Run it on your laptop

```
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8001
```

Then open http://127.0.0.1:8001

## The files

| File | What it does |
|---|---|
| `main.py` | The web app: the chat page, `/api/ask` and `/healthz` |
| `answer.py` | How a reply is made: understand, find, decide, then word it |
| `catalogue.py` | Reads the three suppliers' lists and makes one clean list |
| `search.py` | Works out the scooter, the part and the month, and decides |
| `ai.py` | Words a sure answer, with a real AI or PartSure's own sentences |
| `config.py` | Every setting, read from `.env` on your laptop or Render's Environment page |
| `partsure.json` | Your assistant's name and greeting |
| `data/models.csv` | The scooters SparkWheel knows: the months each was made, and its front brake |
| `data/suppliers/` | Three suppliers' part lists, each written its own way |

All brands, scooters, part numbers and prices are invented practice data.
