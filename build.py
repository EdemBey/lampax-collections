#!/usr/bin/env python3
"""LampaX's English Collections: Trakt's popular public lists as static JSON for GitHub Pages.

The Trakt Client ID stays in this repository's secrets (TRAKT_ID); the app reads only the files in docs/:

  docs/collections/<page>.json   {"results": [{"id", "title", "backdrop_path": null}], "total_pages"}  (CUB's shape)
  docs/list/<id>/<page>.json     {"items": ["movie/278", "tv/1396", ...], "total_pages"}               (TMDB paths)

Python's standard library only. Run: TRAKT_ID=... python3 build.py
"""
import json
import os
import shutil
import sys
import time
import urllib.request

API = "https://api.trakt.tv"
LISTS = 100      # the most popular lists, 20 a page in the app
LIST_PAGES = 5   # up to 100 films and series a list
PER_PAGE = 20
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")


def get(path):
    """Trakt's answer and its page count; a pause keeps far under 1000 GETs per 5 minutes."""
    req = urllib.request.Request(API + path, headers={
        "trakt-api-version": "2",
        "trakt-api-key": os.environ["TRAKT_ID"].strip(),
        "Content-Type": "application/json",
        "User-Agent": "lampax-collections",
    })
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(0.35)
                return json.load(r), int(r.headers.get("X-Pagination-Page-Count") or 1)
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(int(e.headers.get("Retry-After") or 10))
                continue
            raise
    raise RuntimeError("Trakt kept failing: " + path)


def fanart(answer):
    """The first item's wide picture (Trakt's fanart, 1280x720) as the collection card's, as CUB's backdrop is."""
    for it in answer:
        pics = ((it.get(it.get("type") or "") or {}).get("images") or {}).get("fanart") or []
        if pics and isinstance(pics[0], str):
            return pics[0] if pics[0].startswith("http") else "https://" + pics[0]
    return None


def items(answer):
    """A list's items as TMDB paths; one without a TMDB id is left out."""
    out = []
    for it in answer:
        kind = it.get("type")
        if kind not in ("movie", "show"):
            continue
        tmdb = ((it.get(kind) or {}).get("ids") or {}).get("tmdb")
        if isinstance(tmdb, int) and tmdb > 0:
            out.append(("movie/" if kind == "movie" else "tv/") + str(tmdb))
    return out


def write(path, data):
    path = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))


def main():
    if not os.environ.get("TRAKT_ID", "").strip():
        sys.exit("TRAKT_ID is not set")
    lists = []
    for page in range(1, LISTS // PER_PAGE + 1):
        answer, _ = get(f"/lists/popular?page={page}&limit={PER_PAGE}")
        for x in answer:
            l = x.get("list") or {}
            lid, name = (l.get("ids") or {}).get("trakt"), (l.get("name") or "").strip()
            # two users' lists of one name (1001 Movies You Must See Before You Die): the more popular, listed first
            if isinstance(lid, int) and lid > 0 and name and name.casefold() not in [k["title"].casefold() for k in lists]:
                lists.append({"id": lid, "title": name, "backdrop_path": None})
    pages = {}
    kept = []
    for l in lists:
        got, total = [], 1
        for page in range(1, LIST_PAGES + 1):
            try:
                images = "&extended=images" if page == 1 else ""
                answer, total = get(f"/lists/{l['id']}/items/movie,show?page={page}&limit={PER_PAGE}{images}")
                if page == 1:
                    l["backdrop_path"] = fanart(answer)
            except urllib.error.HTTPError as e:
                print("skip list", l["id"], e.code, file=sys.stderr)
                break
            got.append(items(answer))
            if page >= total:
                break
        got = [p for p in got if p]
        if got:
            pages[l["id"]] = got
            kept.append(l)
    # a fresh docs/: a list that left the top goes with it
    shutil.rmtree(os.path.join(OUT, "collections"), ignore_errors=True)
    shutil.rmtree(os.path.join(OUT, "list"), ignore_errors=True)
    n = max(1, -(-len(kept) // PER_PAGE))
    for i in range(n):
        write(f"collections/{i + 1}.json", {"results": kept[i * PER_PAGE:(i + 1) * PER_PAGE], "total_pages": n})
    # the app reads pages until an empty one, as CUB's list ends
    write(f"collections/{n + 1}.json", {"results": [], "total_pages": n})
    for lid, got in pages.items():
        for i, p in enumerate(got):
            write(f"list/{lid}/{i + 1}.json", {"items": p, "total_pages": len(got)})
    print(len(kept), "lists,", sum(len(g) for g in pages.values()), "pages")


if __name__ == "__main__":
    main()
