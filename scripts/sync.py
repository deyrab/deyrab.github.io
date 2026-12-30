"""Adds new ORCID works to Publications, and Bluesky posts tagged #labnews to News.

Runs every day on GitHub (see .github/workflows/publish.yml). It only ever adds
entries: anything you edit, hide or delete stays that way, because everything
already handled is remembered in data/imported.json.
"""
import difflib, html, json, pathlib, re, unicodedata, urllib.parse, urllib.request

ORCID = "0000-0003-0851-4084"
BLUESKY = "bastien-s-lemaire.bsky.social"
HASHTAG = "labnews"

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG = ROOT / "data" / "imported.json"
PUBS = ROOT / "content" / "publications"
NEWS = ROOT / "content" / "news"
IMAGES = ROOT / "assets" / "images"
KINDS = {"journal-article": "article", "review": "article", "book-chapter": "article", "book": "article",
         "preprint": "preprint", "working-paper": "preprint",
         "conference-paper": "conference", "conference-poster": "conference", "conference-abstract": "conference"}


def get(url, as_json=True):
    req = urllib.request.Request(url, headers={"Accept": "application/json" if as_json else "*/*",
                                               "User-Agent": "bastien-s-lemaire.com website"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read()
    return json.loads(data) if as_json else data


def slug(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:70].strip("-")


def tidy(text):
    text = re.sub(r"<[^>]+>", "", html.unescape(text or "")).replace("\u2010", "-")
    return " ".join(text.split())


def write(path, fields, body=""):
    lines = [f"{k}: {v if k in ('date', 'category') else json.dumps(v, ensure_ascii=False)}" for k, v in fields.items()]
    path.write_text("---\n" + "\n".join(lines) + "\n---\n" + (f"\n{body}\n" if body else ""), encoding="utf-8")


def field(text, name):
    m = re.search(rf"^{name}:[ \t]*(.*)$", text, re.M)
    return m[1].strip().strip("\"'") if m else ""


def similar(a, b):
    return difflib.SequenceMatcher(None, slug(tidy(a)), slug(tidy(b))).ratio() > 0.85


def initials(given):
    return "".join(p[0].upper() for p in re.split(r"[\s.\-\u2010]+", given or "") if p)


def sync_publications(log):
    existing = [(p, p.read_text(encoding="utf-8")) for p in PUBS.glob("*.md") if p.name != "_index.md"]
    listed = {field(t, "link").lower().split("doi.org/")[-1] for _, t in existing if "doi.org/" in field(t, "link")}
    log["doi"] = sorted(set(log["doi"]) | listed)  # so that deleting an entry later does not bring it back
    known = set(log["doi"])
    for group in get(f"https://pub.orcid.org/v3.0/{ORCID}/works")["group"]:
        for work in group["work-summary"]:
            kind = KINDS.get(work["type"])
            ids = [i for i in (work.get("external-ids") or {}).get("external-id", [])
                   if i["external-id-type"] == "doi" and i.get("external-id-relationship") == "self"]
            if not kind or not ids:
                continue
            doi = ((ids[0].get("external-id-normalized") or {}).get("value") or ids[0]["external-id-value"]).lower()
            if doi in known:
                continue
            title = tidy(work["title"]["title"]["value"])
            published = [t for _, t in existing if field(t, "category") != "preprint"]
            if kind == "preprint" and any(similar(title, field(t, "title")) for t in published):
                known.add(doi); log["doi"].append(doi)  # the final paper is already listed
                continue
            try:
                m = get("https://api.crossref.org/works/" + urllib.parse.quote(doi))["message"]
            except Exception as e:
                print(f"::warning::{doi} skipped for now ({e})")
                continue
            authors = ", ".join(f"{tidy(a['family'])} {initials(a.get('given'))}".strip() for a in m.get("author", []) if a.get("family"))
            date = work.get("publication-date") or {}
            year = int((date.get("year") or {}).get("value") or m["issued"]["date-parts"][0][0])
            details = m.get("volume", "") + (f"({m['issue']})" if m.get("issue") else "")
            pages = m.get("page") or m.get("article-number") or ""
            details = ", ".join(x for x in (details, pages.replace("-", "–")) if x)
            journal = tidy((m.get("container-title") or [""])[0]) or tidy((work.get("journal-title") or {}).get("value")) \
                or ((m.get("institution") or [{}])[0].get("name", ""))
            path = PUBS / f"{year}-{slug(title)}.md"
            write(path, {"title": title, "authors": authors, "journal": journal, "year": year, "details": details,
                         "link": "https://doi.org/" + doi, "category": kind})
            if kind != "preprint":  # hide the preprint once the paper is out
                for p, t in existing:
                    if field(t, "category") == "preprint" and similar(title, field(t, "title")):
                        t = re.sub(r"^draft:.*\n", "", t, flags=re.M).replace("---\n", "---\ndraft: true\n", 1)
                        p.write_text(t, encoding="utf-8")
            existing.append((path, path.read_text(encoding="utf-8")))
            known.add(doi); log["doi"].append(doi)
            print("Added publication:", title)


def post_to_markdown(record):
    raw = record["text"].encode("utf-8")
    out, pos = [], 0
    esc = lambda b: re.sub(r"([*_\[\]<>`])", r"\\\1", b.decode("utf-8"))
    for f in sorted(record.get("facets") or [], key=lambda f: f["index"]["byteStart"]):
        a, b, feat = f["index"]["byteStart"], f["index"]["byteEnd"], f["features"][0]
        out.append(esc(raw[pos:a]))
        if "uri" in feat:
            out.append(f"[{esc(raw[a:b])}]({feat['uri']})")
        elif feat.get("tag", "").lower() != HASHTAG:
            out.append(esc(raw[a:b]))
        pos = b
    out.append(esc(raw[pos:]))
    lines = [" ".join(l.split()) for l in "".join(out).split("\n")]
    return [l for l in lines if l]


def sync_news(log):
    feed = get("https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?limit=50&filter=posts_no_replies&actor=" + BLUESKY)
    for item in feed["feed"]:
        post, record = item["post"], item["post"]["record"]
        key = post["uri"].rsplit("/", 1)[-1]
        tags = {ft.get("tag", "").lower() for f in record.get("facets") or [] for ft in f["features"]}
        if item.get("reason") or post["author"]["handle"] != BLUESKY or HASHTAG not in tags or key in log["bluesky"]:
            continue
        lines = post_to_markdown(record) or ["News"]
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", lines[0]).replace("\\", "")
        if len(plain) <= 80:
            title, body = plain, lines[1:]
        else:
            title, body = plain[:70].rsplit(" ", 1)[0] + "…", lines
        url = f"https://bsky.app/profile/{BLUESKY}/post/{key}"
        body.append(f"[See the post on Bluesky]({url})")
        embed = post.get("embed") or {}
        images = embed.get("images") or (embed.get("media") or {}).get("images") or []
        image = ""
        if images:
            data = get(images[0]["fullsize"], as_json=False)
            ext = "png" if data[:4] == b"\x89PNG" else "webp" if data[8:12] == b"WEBP" else "jpg"
            image = f"/images/bluesky-{key}.{ext}"
            (IMAGES / f"bluesky-{key}.{ext}").write_bytes(data)
        date = record["createdAt"][:10]
        write(NEWS / f"{date}-{slug(title) or key}.md",
              {"title": title.rstrip(":"), "date": date, "image": image, "image_alt": images[0].get("alt", "") if images else "",
               "draft": False, "bluesky": url}, "\n\n".join(body))
        log["bluesky"].append(key)
        print("Added news:", title)


if __name__ == "__main__":
    log = json.loads(LOG.read_text())
    for step in (sync_publications, sync_news):
        try:
            step(log)
        except Exception as e:  # a service being down must never stop the site from publishing
            print(f"::warning::{step.__name__} failed: {e!r}")
    LOG.write_text(json.dumps(log, indent=1) + "\n")
