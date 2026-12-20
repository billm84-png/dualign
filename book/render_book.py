#!/usr/bin/env python3
"""Render every Lead with Both placement on dualign.io from book/availability.json.

One maintained source (book/availability.json) drives the announcement strip on
all public pages, the retailer button and date wording, the Book JSON-LD offer,
and the book lines in llms.txt / llms-full.txt. The output is static HTML: pages
work without JavaScript and nothing is fetched at runtime.

Usage:
    python3 book/render_book.py                    # render the stage in availability.json
    python3 book/render_book.py --stage available  # temporary override for testing
    python3 book/render_book.py --check            # exit 1 if any page is out of date
    python3 book/render_book.py --refresh-from PATH  # validate a shared settings file,
                                                     # copy it in, render the whole site
    python3 book/render_book.py --refresh-from PATH --check  # compare pages to PATH, write nothing

Every run validates the settings before anything is written, and renders every
page in memory first, so a bad file or a missing marker leaves the site untouched.

The stage never changes on a timer. Switching it is a deliberate edit of
availability.json (activeStage), then a render, then Bill's approval to publish.
Stdlib only.
"""
import argparse
import datetime
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = ROOT / "book" / "availability.json"

PAGES = ["index.html", "about.html", "services.html", "framework.html",
         "contact.html", "insights.html", "privacy.html", "terms.html", "book.html"]
BOOK_PAGE = "book.html"
LLMS = ["llms.txt", "llms-full.txt"]

SUBTITLE = ("Five Principles for Executives Who Refuse to Choose Between "
            "People and Performance")
PUBLISHER = "Advantage Books"
AUTHOR_ID = "https://dualign.io/about.html#william-j-maggio"
BOOK_ID = "https://dualign.io/book.html#book"


REQUIRED_STAGES = ("preorder", "available", "evergreen")
OFFER_VALUES = {"https://schema.org/PreOrder", "https://schema.org/InStock",
                "https://schema.org/OutOfStock", "https://schema.org/Discontinued",
                "https://schema.org/BackOrder", "https://schema.org/LimitedAvailability"}


class SettingsError(Exception):
    pass


def _text(v):
    return isinstance(v, str) and v.strip() != "" and "\n" not in v and len(v) <= 120


def validate(cfg):
    """Return a list of problems; empty means the settings are safe to render."""
    errs = []
    if not isinstance(cfg, dict):
        return ["top level must be a JSON object"]
    if not isinstance(cfg.get("version"), int) or isinstance(cfg.get("version"), bool):
        errs.append("version must be an integer")
    for k in ("title", "author"):
        if not _text(cfg.get(k)):
            errs.append(f"{k} must be a non-empty single-line string")
    try:
        datetime.date.fromisoformat(str(cfg.get("publicationDate")))
    except ValueError:
        errs.append("publicationDate must be an ISO date, YYYY-MM-DD")
    for k in ("bookUrl", "retailerUrl"):
        u = cfg.get(k)
        if not (isinstance(u, str) and re.fullmatch(r"https://[^\s\"'<>]+", u)):
            errs.append(f"{k} must be an https URL")
    stages = cfg.get("stages")
    if not isinstance(stages, dict):
        return errs + ["stages must be an object"]
    for name in REQUIRED_STAGES:
        if name not in stages:
            errs.append(f"stages.{name} is missing")
    for name, st in stages.items():
        where = f"stages.{name}"
        if not isinstance(st, dict):
            errs.append(f"{where} must be an object")
            continue
        if not isinstance(st.get("showStrip"), bool):
            errs.append(f"{where}.showStrip must be true or false")
        if st.get("showStrip") and not _text(st.get("stripLabel")):
            errs.append(f"{where}.stripLabel is required when showStrip is true")
        for k in ("retailerLabel", "dateLabel"):
            if not _text(st.get(k)):
                errs.append(f"{where}.{k} must be a non-empty single-line string")
        if st.get("offerAvailability") not in OFFER_VALUES:
            errs.append(f"{where}.offerAvailability must be a schema.org availability URL")
    if cfg.get("activeStage") not in stages:
        errs.append("activeStage must name one of the stages")
    return errs


def load(path=SETTINGS):
    """Read, parse and validate a settings file. Raises SettingsError, writes nothing."""
    try:
        raw = Path(path).read_bytes()
    except OSError as e:
        raise SettingsError(f"cannot read {path}: {e}")
    try:
        cfg = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise SettingsError(f"{path} is not valid JSON: {e}")
    errs = validate(cfg)
    if errs:
        raise SettingsError(f"{path} failed validation:\n  - " + "\n  - ".join(errs))
    return cfg, hashlib.sha256(raw).hexdigest(), raw


def esc(s):
    return html.escape(s, quote=True)


def strip_html(cfg, st, page):
    """The announcement strip, or nothing when the stage hides it."""
    if not st["showStrip"]:
        return ""
    if page == BOOK_PAGE:
        href = esc(cfg["retailerUrl"])
        label = esc(st["retailerLabel"])
        extra = ' target="_blank" rel="noopener noreferrer" data-book-place="strip"'
        arrow = '<span aria-hidden="true">&#8599;</span><span class="visually-hidden"> (opens in a new tab)</span>'
    else:
        href = "book.html"
        label = esc(st["stripLabel"])
        extra = ' data-book-place="strip"'
        arrow = '<span aria-hidden="true">&rarr;</span>'
    return (
        '<aside class="ribbon overlap angle enlarged" aria-label="Book announcement">'
        f'<a href="{href}"{extra}>'
        '<img src="book-cover-3d-strip.webp" alt="" width="68" height="75">'
        f'<span class="bookname"><strong>{esc(cfg["title"])}</strong>'
        f'<span class="by"> by {esc(cfg["author"])}</span></span>'
        f'<span class="availability">{label} {arrow}</span>'
        '</a></aside>'
    )


def nav_html(cfg, st, page):
    """The Book item in the main menu: "Book" on desktop, a featured item in the phone menu."""
    active = ' class="active" aria-current="page"' if page == BOOK_PAGE else ""
    label = st.get("stripLabel") or ""
    label_html = f'<span class="nb-label">{esc(label)}</span>' if label else ""
    return (
        '<li class="nav-book">'
        f'<a href="book.html" data-book-place="menu"{active}>'
        '<img class="nb-cover" src="book-cover-3d-strip.webp" alt="" width="34" height="38" loading="lazy">'
        '<span class="nb-short">Book</span>'
        f'<span class="nb-long"><span class="nb-title">{esc(cfg["title"])}</span>{label_html}</span>'
        '</a></li>'
    )


def book_jsonld(cfg, st):
    data = {
        "@context": "https://schema.org",
        "@type": "Book",
        "@id": BOOK_ID,
        "name": cfg["title"],
        "alternativeHeadline": SUBTITLE,
        "author": {"@type": "Person", "@id": AUTHOR_ID, "name": cfg["author"]},
        "publisher": {"@type": "Organization", "name": PUBLISHER},
        "datePublished": cfg["publicationDate"],
        "url": cfg["bookUrl"],
        "image": "https://dualign.io/book-cover.jpg",
        "inLanguage": "en",
        "offers": {
            "@type": "Offer",
            "url": cfg["retailerUrl"],
            "availability": st["offerAvailability"],
            "seller": {"@type": "Organization", "name": "Amazon"},
        },
    }
    body = json.dumps(data, indent=4, ensure_ascii=False)
    return '<script type="application/ld+json">\n' + body + '\n    </script>'


def llms_block(cfg, st):
    return (
        f"## Book: {cfg['title']}\n\n"
        f"{cfg['title']}: {SUBTITLE}, by {cfg['author']} ({PUBLISHER}). "
        f"{st['dateLabel']}. Part memoir, part playbook: each of the five principles "
        "pairs a real decision with a practical framework and questions for the reader.\n\n"
        f"- Book page: {cfg['bookUrl']}\n"
        f"- {st['retailerLabel']}: {cfg['retailerUrl']}\n"
    )


def replace_region(text, start, end, new, name):
    pat = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if len(pat.findall(text)) != 1:
        raise SystemExit(f"{name}: expected exactly one {start} region")
    return pat.sub(lambda m: start + new + end, text)


def render_page(page, text, cfg, st):
    s = strip_html(cfg, st, page)
    text = replace_region(text, "<!-- BOOK-STRIP:START -->", "<!-- BOOK-STRIP:END -->",
                          ("\n" + s + "\n") if s else "\n", page)
    text = replace_region(text, "<!-- BOOK-NAV:START -->", "<!-- BOOK-NAV:END -->",
                          nav_html(cfg, st, page), page)
    text = re.sub(r'(<span data-book="order">)[^<]*(</span>)',
                  lambda m: m.group(1) + esc(st["retailerLabel"]) + m.group(2), text)
    text = re.sub(r'(<span data-book="date">)[^<]*(</span>)',
                  lambda m: m.group(1) + esc(st["dateLabel"]) + m.group(2), text)
    text = re.sub(r'(<a\b[^>]*\bdata-book-href="retailer"[^>]*\bhref=")[^"]*(")',
                  lambda m: m.group(1) + esc(cfg["retailerUrl"]) + m.group(2), text)
    if page == BOOK_PAGE:
        text = re.sub(r'(<meta property="book:release_date" content=")[^"]*(")',
                      lambda m: m.group(1) + esc(cfg["publicationDate"]) + m.group(2), text)
        text = replace_region(text, "<!-- BOOK-JSONLD:START -->", "<!-- BOOK-JSONLD:END -->",
                              "\n    " + book_jsonld(cfg, st) + "\n    ", page)
    return text


def render_all(cfg, stage, check=False):
    """Render every output in memory, then write only if all of them succeeded."""
    st = cfg["stages"][stage]
    planned = []
    for page in PAGES:
        p = ROOT / page
        old = p.read_text(encoding="utf-8")
        planned.append((p, old, render_page(page, old, cfg, st)))
    for name in LLMS:
        p = ROOT / name
        old = p.read_text(encoding="utf-8")
        planned.append((p, old, replace_region(old, "<!-- book:start -->", "<!-- book:end -->",
                                               "\n" + llms_block(cfg, st), name)))
    stale = [p.name for p, old, new in planned if new != old]
    if not check:
        for p, old, new in planned:
            if new != old:
                p.write_text(new, encoding="utf-8")
    return stale


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--stage", help="temporary override: preorder, available or evergreen")
    ap.add_argument("--check", action="store_true", help="report pages out of date, change nothing")
    ap.add_argument("--refresh-from", type=Path, help="copy a new shared settings file into book/")
    a = ap.parse_args()

    try:
        cfg, digest, raw = load(a.refresh_from or SETTINGS)
    except SettingsError as e:
        print(f"settings rejected, nothing written: {e}", file=sys.stderr)
        sys.exit(2)
    stage = a.stage or cfg["activeStage"]
    if stage not in cfg["stages"]:
        print(f"unknown stage {stage!r}, nothing written", file=sys.stderr)
        sys.exit(2)
    source = a.refresh_from or SETTINGS.relative_to(ROOT)
    print(f"settings {source}: v{cfg['version']} sha256 {digest} stage {stage}"
          + (" (override)" if a.stage else ""))
    try:
        stale = render_all(cfg, stage, check=a.check)
    except SystemExit as e:
        print(f"render failed, nothing written: {e}", file=sys.stderr)
        sys.exit(2)
    if a.check:
        print("out of date: " + ", ".join(stale) if stale else "all placements up to date")
        sys.exit(1 if stale else 0)
    if a.refresh_from and SETTINGS.read_bytes() != raw:
        SETTINGS.write_bytes(raw)
        print(f"copied {a.refresh_from} to {SETTINGS.relative_to(ROOT)}")
    print("rendered: " + (", ".join(stale) if stale else "no changes"))


if __name__ == "__main__":
    main()
