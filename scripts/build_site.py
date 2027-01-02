#!/usr/bin/env python3
"""
Auto-Updating SEO & AI-SEO Episode Watch Hub Builder — THE BIGGER PICTURE.

Pure Python stdlib (zero pip dependencies). Fetches the official public YouTube
Atom feed for UCzl8K84nE-2MjR6FpxbpQbg, merges live public videos & Shorts with
`data/catalog.json`, and builds:
  - `index.html` (charcoal & gold Episode Watch Hub with pillar filters)
  - `episodes/<video_id>.html` (VideoObject + FAQPage JSON-LD SEO pages)
  - `sitemap.xml`, `robots.txt`, and `rss.xml`

Leaves `privacy.html` completely untouched.
"""

from __future__ import annotations

import html
import json
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "data" / "catalog.json"
SITE_URL = "https://sankarkarthik290-wq.github.io/the-bigger-picture-site"
FEED_URL = "https://www.youtube.com/feeds/videos.xml?channel_id=UCzl8K84nE-2MjR6FpxbpQbg"

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}

BASE_CSS = """
:root {
  --bg: #0b0d10;
  --surface: #12161c;
  --surface-alt: #171c25;
  --border: #232a34;
  --text: #f4f1ea;
  --muted: #a6adb8;
  --accent: #c5a059;
  --accent-bright: #f5d78a;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  background: var(--bg); color: var(--text); line-height: 1.65;
  min-height: 100vh; display: flex; flex-direction: column;
}
.wrap { width: 100%; max-width: 1120px; margin: 0 auto; padding: 0 24px; }
header { border-bottom: 1px solid var(--border); padding: 20px 0; position: sticky; top: 0; background: rgba(11,13,16,0.95); backdrop-filter: blur(8px); z-index: 20; }
.brand { display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
.wordmark { font-family: Georgia, "Times New Roman", serif; letter-spacing: 0.14em; font-size: 1rem; font-weight: 700; color: var(--text); text-decoration: none; }
.wordmark span { color: var(--accent); margin-right: 10px; border: 1.5px solid var(--accent); padding: 2px 6px; font-size: 0.85rem; }
nav { display: flex; gap: 20px; align-items: center; flex-wrap: wrap; }
nav a { color: var(--muted); text-decoration: none; font-size: 0.9rem; }
nav a:hover { color: var(--accent-bright); }
.btn-cta { background: var(--accent); color: #0b0d10 !important; font-weight: 700; padding: 8px 16px; border-radius: 3px; }
.btn-cta:hover { background: var(--accent-bright); }
main { flex: 1; padding: 48px 0 64px; }
.kicker { font-size: 0.75rem; letter-spacing: 0.2em; text-transform: uppercase; color: var(--accent); margin-bottom: 12px; font-weight: 700; }
h1 { font-family: Georgia, "Times New Roman", serif; font-size: clamp(2rem, 4.2vw, 3.2rem); font-weight: 700; line-height: 1.15; margin-bottom: 16px; }
h2 { font-family: Georgia, "Times New Roman", serif; font-size: 1.5rem; margin-bottom: 16px; }
.lead { font-size: 1.08rem; color: var(--muted); max-width: 720px; margin-bottom: 28px; }
.hero-grid { display: grid; grid-template-columns: 1.25fr 1fr; gap: 28px; align-items: center; margin-bottom: 52px; }
@media (max-width: 860px) { .hero-grid { grid-template-columns: 1fr; } }
.embed-box { position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden; background: #000; border: 1px solid var(--border); border-radius: 4px; }
.embed-box iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; }
.filters { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 22px; }
.filter-btn { background: var(--surface); color: var(--muted); border: 1px solid var(--border); padding: 8px 14px; border-radius: 3px; cursor: pointer; font-size: 0.85rem; font-weight: 600; }
.filter-btn.active, .filter-btn:hover { border-color: var(--accent); color: var(--accent-bright); background: var(--surface-alt); }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(290px, 1fr)); gap: 20px; margin-bottom: 48px; }
.card { background: var(--surface); border: 1px solid var(--border); border-top: 2px solid var(--accent); padding: 20px; border-radius: 3px; display: flex; flex-direction: column; gap: 10px; }
.card img.thumb { width: 100%; aspect-ratio: 16/9; object-fit: cover; border-radius: 2px; background: #000; }
.badge { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.14em; color: var(--accent); font-weight: 700; }
.badge.upcoming { color: var(--muted); }
.card h3 { font-family: Georgia, "Times New Roman", serif; font-size: 1.12rem; line-height: 1.3; }
.card h3 a { color: var(--text); text-decoration: none; }
.card h3 a:hover { color: var(--accent-bright); }
.card p { font-size: 0.9rem; color: var(--muted); flex: 1; }
.card-links { display: flex; gap: 14px; font-size: 0.85rem; margin-top: 6px; }
.card-links a { color: var(--accent); text-decoration: none; font-weight: 600; }
.shorts-strip { display: grid; grid-template-columns: repeat(auto-fill, minmax(210px, 1fr)); gap: 16px; margin-bottom: 48px; }
.short-card { background: var(--surface); border: 1px solid var(--border); padding: 14px; border-radius: 3px; text-decoration: none; color: var(--text); display: flex; flex-direction: column; gap: 8px; }
.short-card:hover { border-color: var(--accent); }
.short-card img { width: 100%; aspect-ratio: 16/9; object-fit: cover; border-radius: 2px; }
.panel { background: var(--surface); border: 1px solid var(--border); padding: 24px; border-radius: 3px; margin-bottom: 24px; }
.panel ul, .panel ol { margin-left: 20px; color: var(--muted); }
.panel li { margin-bottom: 8px; }
.panel a { color: var(--accent); text-decoration: none; }
.faq-q { color: var(--text); font-weight: 700; margin-top: 12px; }
.faq-a { color: var(--muted); font-size: 0.95rem; margin-top: 4px; }
footer { border-top: 1px solid var(--border); padding: 24px 0; font-size: 0.85rem; color: var(--muted); }
footer .row { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; align-items: center; }
footer a { color: var(--muted); text-decoration: none; }
footer a:hover { color: var(--accent); }
"""


def _parse_iso_utc(value: Any) -> datetime | None:
    s = str(value or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        return dt.astimezone(UTC) if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError:
        return None


def _is_published_by_time(item: dict[str, Any], now_utc: datetime) -> bool:
    pub_dt = _parse_iso_utc(item.get("publish_at"))
    return pub_dt is not None and pub_dt <= now_utc


def fetch_feed_entries(url: str = FEED_URL, timeout_s: int = 12) -> list[dict[str, Any]]:
    xml_bytes: bytes | None = None
    last_exc: Exception | None = None
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "BiggerPictureMediaSiteBot/1.1",
            "Accept": "application/atom+xml, application/xml;q=0.9, */*;q=0.1",
        },
    )
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:  # nosec B310
                xml_bytes = resp.read()
            if xml_bytes:
                break
        except Exception as exc:
            last_exc = exc
            if attempt == 0:
                time.sleep(2)
    if not xml_bytes:
        print(f"WARN: YouTube Atom feed fetch skipped ({last_exc}); using catalog.json baseline.")
        return []
    try:
        root = ET.fromstring(xml_bytes)  # nosec B314
    except Exception as exc:
        print(f"WARN: YouTube Atom feed parse skipped ({exc}); using catalog.json baseline.")
        return []

    entries: list[dict[str, Any]] = []
    for entry in root.findall("atom:entry", NS):
        vid = entry.findtext("yt:videoId", default="", namespaces=NS).strip()
        title = entry.findtext("atom:title", default="", namespaces=NS).strip()
        published = entry.findtext("atom:published", default="", namespaces=NS).strip()
        link_el = entry.find("atom:link[@rel='alternate']", NS)
        href = link_el.attrib.get("href", "") if link_el is not None else ""
        desc = entry.findtext("media:group/media:description", default="", namespaces=NS).strip()
        if not vid:
            continue
        is_short = "/shorts/" in href or "#Shorts" in desc
        entries.append(
            {
                "video_id": vid,
                "title": title,
                "published": published,
                "url": href or (f"https://www.youtube.com/shorts/{vid}" if is_short else f"https://www.youtube.com/watch?v={vid}"),
                "description": desc,
                "is_short": is_short,
                "thumbnail": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
            }
        )
    return entries


def _esc(val: Any) -> str:
    return html.escape(str(val or ""), quote=True)


def render_header(prefix: str = "./") -> str:
    return f"""
<header>
  <div class="wrap brand">
    <a class="wordmark" href="{prefix}"><span>BP</span>THE BIGGER PICTURE</a>
    <nav aria-label="Primary">
      <a href="{prefix}#episodes">Documentaries</a>
      <a href="{prefix}#shorts">Shorts</a>
      <a href="{prefix}privacy.html">Privacy Policy</a>
      <a class="btn-cta" href="https://www.youtube.com/@biggerpicturemedia-u4o" target="_blank" rel="noopener">Subscribe on YouTube</a>
    </nav>
  </div>
</header>"""


def render_footer(prefix: str = "./") -> str:
    return f"""
<footer>
  <div class="wrap row">
    <span>&copy; 2026–2027 Bigger Picture Media &middot; Independent Editorial Documentaries</span>
    <span>
      <a href="{prefix}rss.xml">RSS</a> &middot;
      <a href="{prefix}sitemap.xml">Sitemap</a> &middot;
      <a href="{prefix}privacy.html">Privacy Policy &amp; Google API Disclosure</a>
    </span>
  </div>
</footer>"""


def build_episode_page(ep: dict[str, Any], related: list[dict[str, Any]]) -> str:
    vid = ep["video_id"]
    page_url = f"{SITE_URL}/episodes/{vid}.html"
    thumb = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
    pub_date = (ep.get("publish_at") or datetime.now(UTC).isoformat())[:10]

    json_ld_video = {
        "@context": "https://schema.org",
        "@type": "VideoObject",
        "name": ep["title"],
        "description": ep["summary"],
        "thumbnailUrl": [thumb],
        "uploadDate": pub_date,
        "embedUrl": f"https://www.youtube-nocookie.com/embed/{vid}",
        "contentUrl": f"https://www.youtube.com/watch?v={vid}",
        "publisher": {"@type": "Organization", "name": "THE BIGGER PICTURE", "url": SITE_URL},
    }
    ld_blocks = [f'<script type="application/ld+json">{json.dumps(json_ld_video, ensure_ascii=False)}</script>']
    if ep.get("faqs"):
        faq_ld = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": [
                {
                    "@type": "Question",
                    "name": f["q"],
                    "acceptedAnswer": {"@type": "Answer", "text": f["a"]},
                }
                for f in ep["faqs"]
            ],
        }
        ld_blocks.append(f'<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>')

    chapters_html = ""
    if ep.get("chapters"):
        items = "".join(f"<li>{_esc(c['title'])}</li>" for c in ep["chapters"])
        chapters_html = f'<section class="panel"><h2>Chapters</h2><ol>{items}</ol></section>'

    sources_html = ""
    if ep.get("sources"):
        items = "".join(
            f'<li><strong><a href="{_esc(s["url"])}" target="_blank" rel="noopener">{_esc(s["title"])}</a></strong> '
            f'&mdash; {_esc(s["publisher"])} ({_esc(s["date"])}). {_esc(s["facts"])}</li>'
            for s in ep["sources"]
        )
        sources_html = f'<section class="panel"><h2>Primary Sources &amp; Verified Data</h2><ul>{items}</ul></section>'

    faq_html = ""
    if ep.get("faqs"):
        items = "".join(
            f'<div class="faq-q">{_esc(f["q"])}</div><div class="faq-a">{_esc(f["a"])}</div>'
            for f in ep["faqs"]
        )
        faq_html = f'<section class="panel"><h2>Key Questions Answered</h2>{items}</section>'

    rel_cards = "".join(
        f'<article class="card"><span class="badge">{_esc(r["pillar_label"])}</span>'
        f'<h3><a href="./{_esc(r["video_id"])}.html">{_esc(r["title"])}</a></h3>'
        f'<p>{_esc(r["summary"][:140])}…</p></article>'
        for r in related[:3]
        if r.get("video_id")
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{_esc(ep['title'])} | THE BIGGER PICTURE</title>
  <meta name="description" content="{_esc(ep['summary'][:155])}" />
  <link rel="canonical" href="{_esc(page_url)}" />
  <meta property="og:type" content="video.other" />
  <meta property="og:title" content="{_esc(ep['title'])}" />
  <meta property="og:description" content="{_esc(ep['summary'][:200])}" />
  <meta property="og:image" content="{_esc(thumb)}" />
  <meta property="og:url" content="{_esc(page_url)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{_esc(ep['title'])}" />
  <meta name="twitter:description" content="{_esc(ep['summary'][:200])}" />
  <meta name="twitter:image" content="{_esc(thumb)}" />
  {''.join(ld_blocks)}
  <style>{BASE_CSS}</style>
</head>
<body>
  {render_header("../")}
  <main>
    <div class="wrap">
      <p class="kicker">{_esc(ep['pillar_label'])}</p>
      <h1>{_esc(ep['title'])}</h1>
      <p class="lead">{_esc(ep['summary'])}</p>
      <div class="embed-box" style="margin-bottom:32px;">
        <iframe src="https://www.youtube-nocookie.com/embed/{_esc(vid)}" title="{_esc(ep['title'])}" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen loading="lazy"></iframe>
      </div>
      {chapters_html}
      {faq_html}
      {sources_html}
      {f'<section><h2>Watch Next</h2><div class="grid">{rel_cards}</div></section>' if rel_cards else ''}
    </div>
  </main>
  {render_footer("../")}
</body>
</html>
"""


def build_site(feed_entries: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    if feed_entries is None:
        feed_entries = fetch_feed_entries()

    feed_by_id = {e["video_id"]: e for e in feed_entries}
    episodes = catalog.get("episodes", [])
    known_doc_ids = {e["video_id"] for e in episodes if e.get("video_id")}

    # Merge any newly live documentary from Atom feed not yet in catalog.json
    for fe in feed_entries:
        if not fe["is_short"] and fe["video_id"] not in known_doc_ids:
            episodes.insert(
                0,
                {
                    "slug": fe["video_id"],
                    "video_id": fe["video_id"],
                    "title": fe["title"],
                    "pillar": "business",
                    "pillar_label": "DOCUMENTARY",
                    "summary": fe["description"].splitlines()[0][:240] if fe["description"] else fe["title"],
                    "publish_at": fe["published"],
                    "privacy_status": "public",
                    "chapters": [],
                    "sources": [],
                    "faqs": [],
                    "shorts": [],
                },
            )
            known_doc_ids.add(fe["video_id"])

    now_utc = datetime.now(UTC)
    live_docs = [
        e
        for e in episodes
        if e.get("video_id")
        and (
            e.get("privacy_status") == "public"
            or e["video_id"] in feed_by_id
            or _is_published_by_time(e, now_utc)
        )
    ]
    upcoming_docs = [e for e in episodes if e not in live_docs]

    shorts_by_id: dict[str, dict[str, Any]] = {}
    for fe in feed_entries:
        if fe["is_short"]:
            shorts_by_id[fe["video_id"]] = {
                "video_id": fe["video_id"],
                "title": fe["title"],
                "published": fe.get("published") or "",
                "url": fe["url"],
                "thumbnail": fe["thumbnail"],
            }
    for e in episodes:
        for sh in e.get("shorts", []):
            sid = sh.get("video_id")
            if not sid or sid in shorts_by_id:
                continue
            if sh.get("privacy_status") == "public" or _is_published_by_time(sh, now_utc):
                shorts_by_id[sid] = {
                    "video_id": sid,
                    "title": sh["title"],
                    "published": sh.get("publish_at") or "2026-12-27T15:12:45Z",
                    "url": f"https://www.youtube.com/shorts/{sid}",
                    "thumbnail": f"https://i.ytimg.com/vi/{sid}/hqdefault.jpg",
                }
    live_shorts = sorted(
        shorts_by_id.values(),
        key=lambda x: str(x.get("published") or ""),
        reverse=True,
    )

    ep_dir = ROOT / "episodes"
    ep_dir.mkdir(parents=True, exist_ok=True)
    sitemap_urls = [f"{SITE_URL}/", f"{SITE_URL}/privacy.html"]
    for idx, ep in enumerate(live_docs):
        rel = [x for i, x in enumerate(live_docs) if i != idx] + [x for x in upcoming_docs if x.get("video_id")]
        page_html = build_episode_page(ep, rel)
        (ep_dir / f"{ep['video_id']}.html").write_text(page_html, encoding="utf-8")
        sitemap_urls.append(f"{SITE_URL}/episodes/{ep['video_id']}.html")

    featured = live_docs[0] if live_docs else (episodes[0] if episodes else None)
    hero_embed = ""
    if featured and featured.get("video_id"):
        hero_embed = (
            f'<div class="embed-box"><iframe src="https://www.youtube-nocookie.com/embed/{_esc(featured["video_id"])}" '
            f'title="{_esc(featured["title"])}" allowfullscreen loading="lazy"></iframe></div>'
        )

    cards_html = []
    for ep in live_docs + upcoming_docs:
        vid = ep.get("video_id")
        is_live = ep in live_docs
        badge_cls = "badge" if is_live else "badge upcoming"
        badge_txt = ep["pillar_label"] if is_live else f"{ep['pillar_label']} · UPCOMING"
        thumb_html = (
            f'<img class="thumb" src="https://i.ytimg.com/vi/{_esc(vid)}/hqdefault.jpg" alt="{_esc(ep["title"])}" loading="lazy" />'
            if vid and is_live
            else ""
        )
        title_html = (
            f'<a href="./episodes/{_esc(vid)}.html">{_esc(ep["title"])}</a>'
            if vid and is_live
            else _esc(ep["title"])
        )
        links = ""
        if vid and is_live:
            links = (
                f'<div class="card-links">'
                f'<a href="./episodes/{_esc(vid)}.html">Read Dossier &amp; Sources</a>'
                f'<a href="https://www.youtube.com/watch?v={_esc(vid)}" target="_blank" rel="noopener">Watch on YouTube &rarr;</a>'
                f'</div>'
            )
        cards_html.append(
            f'<article class="card" data-pillar="{_esc(ep["pillar"])}">'
            f'{thumb_html}<span class="{badge_cls}">{_esc(badge_txt)}</span>'
            f'<h3>{title_html}</h3><p>{_esc(ep["summary"][:165])}</p>{links}</article>'
        )

    shorts_html = "".join(
        f'<a class="short-card" href="{_esc(sh["url"])}" target="_blank" rel="noopener">'
        f'<img src="{_esc(sh["thumbnail"])}" alt="{_esc(sh["title"])}" loading="lazy" />'
        f'<span class="badge">YouTube Short</span><strong>{_esc(sh["title"])}</strong></a>'
        for sh in live_shorts[:12]
    )

    index_html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>THE BIGGER PICTURE — Editorial Documentaries on Money, Power, Cities &amp; Technology</title>
  <meta name="description" content="Watch researched editorial documentaries on how Rolex, Singapore, IKEA, luxury houses, supertall skyscrapers, and reusable rockets actually work." />
  <link rel="canonical" href="{SITE_URL}/" />
  <link rel="alternate" type="application/rss+xml" title="THE BIGGER PICTURE" href="{SITE_URL}/rss.xml" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="THE BIGGER PICTURE — Editorial Documentaries" />
  <meta property="og:description" content="The stories behind money, power, design, business, technology, and ambition." />
  <meta property="og:url" content="{SITE_URL}/" />
  <style>{BASE_CSS}</style>
</head>
<body>
  {render_header("./")}
  <main>
    <div class="wrap">
      <section class="hero-grid">
        <div>
          <p class="kicker">Independent Documentary Media Brand</p>
          <h1>The stories behind money, power, design, and ambition.</h1>
          <p class="lead">Researched motion-graphics documentaries breaking down how extraordinary companies, cities, luxury brands, and engineering systems actually work.</p>
          <a class="btn-cta" style="display:inline-block;text-decoration:none;" href="https://www.youtube.com/@biggerpicturemedia-u4o" target="_blank" rel="noopener">Watch &amp; Subscribe on YouTube</a>
        </div>
        <div>{hero_embed}</div>
      </section>

      <section id="episodes">
        <h2>Documentaries &amp; Research Dossiers</h2>
        <div class="filters" role="group" aria-label="Filter by pillar">
          <button class="filter-btn active" data-filter="all">All</button>
          <button class="filter-btn" data-filter="business">Business &amp; Money</button>
          <button class="filter-btn" data-filter="architecture">Architecture &amp; Cities</button>
          <button class="filter-btn" data-filter="luxury">Luxury &amp; Design</button>
          <button class="filter-btn" data-filter="technology">Technology &amp; Ambition</button>
        </div>
        <div class="grid">{''.join(cards_html)}</div>
      </section>

      {f'<section id="shorts"><h2>Latest Vertical Shorts</h2><div class="shorts-strip">{shorts_html}</div></section>' if shorts_html else ''}

      <section class="panel">
        <strong>Publishing Tool Disclosure:</strong> This hub also hosts the public information page and privacy policy for <strong>The Bigger Picture Publisher</strong>, a private single-owner publishing and analytics integration for our YouTube channel. Read our <a href="./privacy.html">Privacy Policy</a>.
      </section>
    </div>
  </main>
  {render_footer("./")}
  <script>
    document.querySelectorAll('.filter-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const f = btn.dataset.filter;
        document.querySelectorAll('#episodes .card').forEach(card => {{
          card.style.display = (f === 'all' || card.dataset.pillar === f) ? 'flex' : 'none';
        }});
      }});
    }});
  </script>
</body>
</html>
"""
    (ROOT / "index.html").write_text(index_html, encoding="utf-8")

    today = datetime.now(UTC).strftime("%Y-%m-%d")
    sm_entries = "".join(
        f"<url><loc>{_esc(u)}</loc><lastmod>{today}</lastmod><changefreq>daily</changefreq></url>\n"
        for u in sitemap_urls
    )
    (ROOT / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{sm_entries}</urlset>\n',
        encoding="utf-8",
    )
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )
    rss_items = "".join(
        f"<item><title>{_esc(ep['title'])}</title>"
        f"<link>{_esc(SITE_URL + '/episodes/' + ep['video_id'] + '.html')}</link>"
        f"<description>{_esc(ep['summary'])}</description>"
        f"<guid>{_esc(ep['video_id'])}</guid></item>\n"
        for ep in live_docs
    )
    (ROOT / "rss.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
        f'<title>THE BIGGER PICTURE</title><link>{SITE_URL}/</link>'
        f'<description>Editorial documentaries on money, power, design, and ambition.</description>'
        f'{rss_items}</channel></rss>\n',
        encoding="utf-8",
    )
    return {"live_docs": len(live_docs), "upcoming_docs": len(upcoming_docs), "live_shorts": len(live_shorts)}


if __name__ == "__main__":
    summary = build_site()
    print(json.dumps(summary, indent=2))
    sys.exit(0)
