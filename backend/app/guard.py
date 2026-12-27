"""Limits stated in chat are read by code, so safety never depends on the model."""
import re

ALIAS = {"peanut": ["peanut"], "groundnut": ["peanut"], "tree nut": ["tree_nut"], "nut": ["peanut", "tree_nut"],
         "dairy": ["dairy"], "milk": ["dairy"], "lactose": ["dairy"], "doodh": ["dairy"], "gluten": ["gluten"],
         "wheat": ["gluten"], "soy": ["soy"], "soya": ["soy"], "egg": ["egg"], "shellfish": ["shellfish"],
         "prawn": ["shellfish"], "shrimp": ["shellfish"], "seafood": ["shellfish"]}
W = r"(?:tree[ _-]?nut|peanut|groundnut|nut|dairy|milk|lactose|doodh|gluten|wheat|soya|soy|egg|shellfish|prawn|shrimp|seafood)s?\b"
LIST = rf"{W}(?:\s*(?:,|and|or|&)\s*{W})*"
PATTERNS = [rf"\b(?:no|without|avoid|bina|allergic to|allergy to)\s+({LIST})",
            rf"\b({LIST})[ -](?:free|allergy|nahi)\b"]

def canon(word):
    w = re.sub(r"[_-]", " ", word.lower().strip())
    w = "tree nut" if w.startswith("treenut") else w
    return ALIAS.get(w) or ALIAS.get(w.removesuffix("s"))

def extract(text):
    t = text.lower()
    found = {a for p in PATTERNS for m in re.findall(p, t) for w in re.findall(W, m) for a in canon(w)}
    money = re.search(r"\b(?:under|below|within|less than|max|budget(?: of| is)?)\s*(?:₹|rs\.?|inr)?\s*(\d{2,6})(?!\d|[\s-]*min|\s*m\b)", t)
    mins = re.search(r"\b(?:in|within|under)\s*(\d{1,3})\s*min", t)
    return {"allergens": sorted(found), "max_total": money and int(money[1]), "max_minutes": mins and int(mins[1])}
