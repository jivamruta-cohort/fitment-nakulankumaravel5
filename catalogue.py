"""SparkWheel's part list: read the three suppliers' lists in data/suppliers and make them one clean list.

Each supplier writes it their own way: part numbers many ways, one scooter spelled three ways, the months a part fits
written every way there is. Some rows are empty or repeated, and sometimes two lists disagree about the months.
"""

import csv
import re
from pathlib import Path

DATA = Path(__file__).parent / "data"
SUPPLIERS = DATA / "suppliers"
FIRST_LISTS = ("nandi", "kaveri", "deccan")      # Nandi is the main distributor: its price is the one SparkWheel charges
BRANDS = {"veltra", "kordo", "aranya", "meghna", "tarang"}
MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
          "january": 1, "february": 2, "march": 3, "april": 4, "june": 6, "july": 7, "august": 8, "september": 9, "sept": 9,
          "october": 10, "november": 11, "december": 12}
OPEN = 999912                      # "still being made": later than every real month


def read_supplier(path):
    """One supplier's rows, with the same column names whichever supplier it is. The values stay as messy as they came."""
    with open(path, encoding="utf-8", newline="") as f:
        first = f.readline()
        f.seek(0)
        rows = list(csv.DictReader(f, delimiter=";" if ";" in first else ","))
    out = []
    for r in rows:
        if "code" in r:                                  # Kaveri gives two columns, from and to
            fits = f"{r['from']} to {r['to']}" if r["to"] else (f"{r['from']} onwards" if r["from"] else "")
            out.append({"part_no": r["code"], "name": r["item"], "type": r["kind"], "model": r["vehicle"], "fits": fits,
                        "price": r["mrp"], "replaced_by": r["new_code"], "cost": r.get("our_cost", "")})
        elif "PartNo" in r:                              # Deccan
            out.append({"part_no": r["PartNo"], "name": r["Desc"], "type": r["Group"], "model": r["Application"],
                        "fits": r["Months"], "price": r["Rate"], "replaced_by": r["ReplacedBy"], "cost": r.get("our_cost", "")})
        else:                                            # Nandi
            out.append({**r, "cost": r.get("our_cost", "")})
    return out


def tidy(text):
    """'  Front   brake  pad ' becomes 'Front brake pad': no spaces at the ends, one space between words."""
    return " ".join((text or "").split())


def one_date(text, month):
    """One date as a number: 'May 2019', '05/2019' and '2019-05' give 201905. A year alone takes the month you pass."""
    parts = text.replace("/", " ").replace("-", " ").split()
    if not parts:
        return 0
    if len(parts) == 1:
        return int(parts[0]) * 100 + month
    if len(parts[0]) == 4:                               # 2019-05: the year is first
        return int(parts[0]) * 100 + int(parts[1])
    month = MONTHS.get(parts[0].lower()) or int(parts[0])
    return int(parts[1]) * 100 + month


def clean_price(text):
    """'₹ 340', 'Rs. 340/-' and '340.00' all become 340. An old, replaced part has no price: 0."""
    text = text or ""
    for junk in ["₹", "Rs.", "Rs", "/-", ","]:
        text = text.replace(junk, "")
    return int(float(text.strip())) if text.strip() else 0


def clean_code(text):
    """'bp-10101', 'BP10101', 'bp/10101' and ' BP 10101 ' must all become 'BP-10101'."""
    return tidy(text)


def clean_model(text):
    """'Veltra Zumo 110', 'ZUMO-110', 'Zumo110 Disc (Veltra)' and 'Zumo110 [Veltra]' must all become 'Zumo 110'."""
    return tidy(text)


def clean_years(text):
    """'Mar 2016 to May 2019' must become [201603, 201905]: the first and last month the part fits.
    Until you write this, a part fits no month at all, so PartSure can never promise a wrong fit."""
    return [0, 0]


def merge(parts):
    """Every part once. Where two lists disagree about the months, keep only the months they all agree on."""
    return parts


def years_text(years):
    """[201603, 201905] becomes 'Mar 2016 to May 2019', the way people read it."""
    first, last = years
    if not first:
        return "(months not confirmed)"
    names = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

    def say(n):
        return f"{names[n % 100 - 1]} {n // 100}"

    return f"{say(first)} onwards" if last == OPEN else f"{say(first)} to {say(last)}"


def load_models(path=DATA / "models.csv"):
    """The shop's own list of scooters: {'Zumo 110': {'brand': 'Veltra', 'made': [201603, 202312], 'front': ['drum', 'disc']}}.
    This list is already clean."""
    with open(path, encoding="utf-8", newline="") as f:
        return {r["model"]: {"brand": r["brand"], "made": [int(r["made_from"]), int(r["made_to"] or OPEN)],
                             "front": r["front"].split("/")} for r in csv.DictReader(f)}


def product_from(row):
    """One row of a list as one clean part."""
    return {
        "code": clean_code(row["part_no"]),
        "name": tidy(row["name"]).capitalize(),
        "type": tidy(row["type"]).lower(),
        "model": clean_model(row["model"]),
        "years": clean_years(row["fits"]),
        "price": clean_price(row["price"]),
        "replaced_by": clean_code(row["replaced_by"]),
        "cost": clean_price(row.get("cost", "")),        # what SparkWheel paid: never told to a customer
    }


def load_catalogue(folder=SUPPLIERS):
    """Every part in the three lists, cleaned and merged."""
    rows = [row for name in FIRST_LISTS for row in read_supplier(Path(folder) / f"{name}.csv")]
    return merge([product_from(row) for row in rows])
