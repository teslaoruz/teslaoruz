"""Run: python3 src/test_update.py"""
from build import fit
from update import APPS, changes

assert fit((100, 50), 10, 20, 200, 100) == (10, 20, 200)  # same shape fills its place
assert fit((100, 100), 0, 0, 200, 100) == (50, 0, 100)  # a taller one is centred and stays inside

answers = {"cove/releases/latest": {"tag_name": "v2.0"}, "cove/contents/assets/screenshot.png": {"sha": "new", "download_url": "address"}}
seen = {"versions": {"cove": "1.0"}, "pictures": {"cove": "old", "mizan": "gone from its repo"}}
assert changes(seen, answers.get) == ({"cove": "2.0"}, {"cove": "address"}, {"cove"})
assert seen["versions"]["cove"] == "2.0" and seen["pictures"] == {"cove": "new", "mizan": "gone from its repo"}
assert changes(seen, answers.get) == ({}, {}, set())  # nothing new the second time

try:
    changes({"versions": {}, "pictures": {}}, {f"{repo}/releases/latest": {"tag_name": "<script>"} for repo, _ in APPS.values()}.get)
except AssertionError:
    print("ok")
else:
    raise SystemExit("a strange version got through")
