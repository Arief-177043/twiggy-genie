import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parents[2] / "evaluations"))

def test_grading(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    from run_eval import grade
    d = {"name": "x", "veg_type": "nonveg", "jain_friendly": False, "allergens": ["peanut"]}
    p = {"diet": "veg", "allergens": ["peanut"]}
    assert len(grade({"max_total": 100}, p, [d], 200, "", [], [])) == 3
    assert grade({"asks_clarifying_question": True}, p, [], 0, "Which cuisine?", [], []) == []
