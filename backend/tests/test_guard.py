from app.guard import extract

def test_reads_limits_from_plain_words():
    x = extract("spicy under ₹300 in 30 minutes, no peanuts")
    assert x == {"allergens": ["peanut"], "max_total": 300, "max_minutes": 30}

def test_aliases_and_hinglish():
    assert extract("no nuts or milk")["allergens"] == ["dairy", "peanut", "tree_nut"]
    assert extract("bina doodh, gluten free")["allergens"] == ["dairy", "gluten"]

def test_minutes_are_not_money():
    assert extract("under 30 minutes")["max_total"] is None
