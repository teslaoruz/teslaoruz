"""Looks at the app repos and redraws the tiles of the apps that changed. GitHub runs it by itself, see .github/workflows/update.yml.

A tile gets the version of the app's latest release, and a new screenshot when the file named in APPS changes in the app's repo.
What was used last is in seen.json. `update.py links` only checks that no link on the page is dead.
"""
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from io import BytesIO

from PIL import Image

import build

SEEN = build.SRC / "seen.json"
# tile: the repo with its releases, and for each picture in shots/ the file it follows. A file that does not exist yet is fine.
APPS = {
    "baaaar": ("baaaar", {"baaaar": "baaaar/docs/launcher-dark.png"}),
    "bloom": ("bloom-bar", {"bloom": "bloom-bar/docs/panel.png"}),
    "lexika": ("lexika-releases", {"lexika-word": "lexika-releases/docs/word.png", "lexika-packs": "lexika-releases/docs/packs.png"}),
    "cove": ("cove", {"cove": "cove/assets/screenshot.png"}),
    "mizan": ("mizan-releases", {"mizan": "mzn.af/static/img/en-home.webp"}),
    "emba": ("emba", {"emba-ask": "emba/docs/ask.png", "emba-list": "emba/docs/list.png"}),
    "bounce": ("bounce-saver", {"bounce": "bounce-saver/docs/screenshot.png"}),
    "gidro": ("gidroatlas", {"gidro": "gidroatlas/docs/screenshots/map.png"}),
}


def get(url):
    """The answer, or None if there is no such thing. Any other problem stops the run, and nothing is published."""
    headers = {"User-Agent": "profile-update"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as answer:
            return answer.read()
    except urllib.error.HTTPError as error:
        if error.code in (404, 410):
            return None
        raise


def api(path):
    answer = get("https://api.github.com/repos/teslaoruz/" + path)
    return answer and json.loads(answer)


def changes(seen, api):
    """What is new since `seen`, which is brought up to date: {tile: version}, {picture: address}, and the tiles to redraw."""
    versions, pictures, tiles = {}, {}, set()
    for tile, (repo, files) in APPS.items():
        release = api(f"{repo}/releases/latest")
        version = release["tag_name"].removeprefix("v") if release else ""
        assert re.fullmatch(r"[\w.+-]{0,20}", version), f"odd version of {repo}: {version!r}"
        if version != seen["versions"].get(tile, ""):
            seen["versions"][tile] = versions[tile] = version
            tiles.add(tile)
        for name, place in files.items():
            repo_of_file, _, path = place.partition("/")
            file = api(f"{repo_of_file}/contents/{path}")
            if file and file["sha"] != seen["pictures"].get(name):
                seen["pictures"][name], pictures[name] = file["sha"], file["download_url"]
                tiles.add(tile)
    return versions, pictures, tiles


def main():
    seen = json.loads(SEEN.read_text())
    versions, pictures, tiles = changes(seen, api)
    if not tiles:
        return
    for name, address in pictures.items():
        picture = Image.open(BytesIO(get(address)))
        picture = picture.convert("RGBA" if picture.has_transparency_data else "RGB")
        picture.thumbnail((1800, 1800))
        picture.save(build.SRC / f"shots/{name}.webp", quality=90, method=6)
    SEEN.write_text(json.dumps(seen, indent=1, sort_keys=True) + "\n")
    # A new process, because build.py reads the pictures and versions when it starts.
    subprocess.run([sys.executable, build.SRC / "build.py", *sorted(tiles)], check=True)
    print("Update " + ", ".join(sorted(f"{build.TILES[t][0]} {versions.get(t, '')}".strip() for t in tiles)))


def links():
    dead = []
    for name, *_, link in build.TILES.values():
        try:
            if get(link) is None:
                dead.append(f"{name}: {link}")
        except OSError as error:  # the site is busy or refuses robots, which says nothing about the link
            print(f"could not check {link}: {error}")
    sys.exit("Dead links on the profile:\n" + "\n".join(dead) if dead else 0)


if __name__ == "__main__":
    links() if sys.argv[1:] == ["links"] else main()
