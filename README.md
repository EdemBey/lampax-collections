# lampax-collections

English Collections for LampaX: Trakt's 100 most popular public lists, rebuilt once a day by
`.github/workflows/build.yml` and served as static JSON by GitHub Pages from `docs/`.

- `docs/collections/<page>.json` — the lists, 20 a page: `{"results": [{"id", "title", "backdrop_path"}], "total_pages"}`; `backdrop_path` is the first item's Trakt fanart URL
- `docs/list/<id>/<page>.json` — a list's films and series as TMDB paths: `{"items": ["movie/278", "tv/1396"], "total_pages"}`

The Trakt Client ID is the repository secret `TRAKT_ID`; it is in no file here and never reaches the app.
To change it: Settings → Secrets and variables → Actions → `TRAKT_ID`, then run the workflow (Actions → build → Run).
