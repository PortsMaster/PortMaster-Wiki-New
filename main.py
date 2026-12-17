import hashlib
import json
import markdown
import os
import random
import re
import time
from pathlib import Path
from datetime import datetime, timedelta
import urllib.request
import urllib.error
import urllib.parse
import yaml
from pymdownx.slugs import slugify as _pymdownx_slugify

MARKDOWN_EXTENSIONS = ["tables", "fenced_code"]

# The current community challenge port, manually updated each month (also
# shown on the homepage). Kept as one shared constant so index.md and the
# games.md hero banner never drift out of sync with each other.
PORT_OF_THE_MONTH_KEY = "dragondragonfirefire.zip"

# Hero banner override: some ports are a near-duplicate of another slide
# already in the rotation (plain "2048" next to "2048 Plus" adds no
# variety), so they're excluded from hero candidacy entirely.
HERO_EXCLUDE_KEYS = {"2048.zip"}

# Set at the end of define_env(), read by on_post_build() to measure how
# long the actual mkdocs build phase (markdown->HTML, theme templating,
# search indexing) takes on top of define_env's own work.
_config_done_time = None

# FAST_BUILD=1 mkdocs build - skips the two slowest, data-only steps (the
# GitHub JSON downloads and the per-port markdown render into
# port_details.json) and reuses whatever's already on disk instead. Only
# useful for iterating on templates/CSS/JS, where port data hasn't
# changed - never use it for a build that's meant to ship, since it can
# silently serve stale port data.
FAST_BUILD = os.environ.get("FAST_BUILD") == "1"

# markdown.markdown() rebuilds the whole parser/extension pipeline from
# scratch on every call, which is wasteful when called thousands of times
# (desc + inst for every port). Reuse one Markdown instance instead and
# .reset() it between conversions.
_markdown_renderer = markdown.Markdown(extensions=MARKDOWN_EXTENSIONS)


def render_markdown_field(content):
    """Render a desc/inst markdown field to HTML at build time, so the
    standalone port page doesn't need to ship a markdown parser to the
    client just to show text that never changes without a rebuild."""
    content = (content or "").strip()
    if not content or content == "None":
        return ""
    # Some ports' desc_md/inst_md in the upstream ports.json mix real
    # newlines with literal backslash-n sequences (e.g. "Das Erbe"), which
    # Python-Markdown won't treat as line breaks. Normalize them to real
    # newlines first so lists/paragraphs render instead of showing "\n".
    content = content.replace("\\n", "\n")
    _markdown_renderer.reset()
    return _markdown_renderer.convert(content)

def download_github_json(url, local_path):
    """Download a JSON file from GitHub to local path"""
    try:
        print(f"Downloading {url}...", flush=True)
        with urllib.request.urlopen(url) as response:
            data = response.read()
            local_path.parent.mkdir(parents=True, exist_ok=True)
            with local_path.open('wb') as f:
                f.write(data)
        print(f"✓ Downloaded to {local_path}", flush=True)
        return True
    except urllib.error.URLError as e:
        print(f"✗ Failed to download {url}: {e}", flush=True)
        return False


# "Popular This Week": port_stats.json only holds all-time totals, but
# PortMaster-Info's git history keeps a copy for every update. The copy from
# about a week ago, subtracted from today's, gives each port's downloads over
# the last 7 days.
WEEKLY_STATS_DAYS = 7
WEEKLY_STATS_FILE = "port_stats_week_ago.json"


def download_week_old_stats(base_path):
    until = (datetime.utcnow() - timedelta(days=WEEKLY_STATS_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    api = ("https://api.github.com/repos/PortsMaster/PortMaster-Info/commits"
           f"?path=port_stats.json&until={until}&per_page=1")
    headers = {"User-Agent": "portmaster-wiki-build", "Accept": "application/vnd.github+json"}
    try:
        with urllib.request.urlopen(urllib.request.Request(api, headers=headers), timeout=20) as r:
            commits = json.load(r)
        if not commits:
            raise ValueError("no commit that old")
        sha = commits[0]["sha"]
        date = commits[0]["commit"]["committer"]["date"]
        raw = f"https://raw.githubusercontent.com/PortsMaster/PortMaster-Info/{sha}/port_stats.json"
        with urllib.request.urlopen(urllib.request.Request(raw, headers=headers), timeout=20) as r:
            old = json.load(r)
    except (urllib.error.URLError, ValueError, KeyError, json.JSONDecodeError) as e:
        # Keep whatever snapshot is already on disk; without one the row
        # just falls back to all-time downloads.
        print(f"✗ Week-old download stats unavailable ({e}); keeping the existing snapshot", flush=True)
        return
    with (base_path / WEEKLY_STATS_FILE).open("w", encoding="utf-8") as f:
        json.dump({"date": date, "ports": old.get("ports", {})}, f, separators=(",", ":"))
    print(f"✓ Week-old download stats from {date}", flush=True)

def download_portmaster_jsons(base_path):
    """Download all PortMaster JSON files from GitHub"""
    # Use latest releases
    github_release = "https://github.com/PortsMaster/PortMaster-New/releases/latest/download"
    github_mv_release = "https://github.com/PortsMaster-MV/PortMaster-MV-New/releases/latest/download"
    github_info = "https://raw.githubusercontent.com/PortsMaster/PortMaster-Info/refs/heads/main"

    files_to_download = {
        "ports.json": f"{github_release}/ports.json",
        "ports-MV.json": f"{github_mv_release}/ports.json",
        "port_stats.json": f"{github_info}/port_stats.json",
        "device_info.json": f"{github_info}/device_info.json",
        "porters.json": f"{github_info}/porters.json",
        "runtimes_zips.json": f"{github_release}/runtimes_zips.json",
        # The Discover shelves, published daily from discover_shelves.json
        # (see discover_shelf_rows below).
        "port_trends.json": f"{github_info}/port_trends.json",
    }

    success_count = 0
    for filename, url in files_to_download.items():
        local_path = base_path / filename
        if download_github_json(url, local_path):
            success_count += 1

    print(f"\nDownloaded {success_count}/{len(files_to_download)} files successfully", flush=True)
    return success_count > 0

MOSAIC_TILE_COUNT = 36
MOSAIC_CANDIDATE_LIMIT = 90

# Upstream store names are free text and inconsistently cased - the current
# ports.json carries Steam/steam/STEAM, itch.io/Itch.io/Itch/itch and
# GOG/GoG, which render as different-looking labels for the same storefront.
# Canonicalised by host where possible (the URL is reliable, the name isn't),
# falling back to the declared name for anything unrecognised.
STORE_NAMES_BY_HOST = {
    "store.steampowered.com": "Steam",
    "steampowered.com": "Steam",
    "itch.io": "itch.io",
    "gog.com": "GOG",
    "store.epicgames.com": "Epic Games",
    "epicgames.com": "Epic Games",
    "gamejolt.com": "Game Jolt",
    "github.com": "GitHub",
}


def normalize_store_name(name, url):
    """Canonical storefront label, preferring the URL host over the name."""
    host = urllib.parse.urlparse(url).netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    if host in STORE_NAMES_BY_HOST:
        return STORE_NAMES_BY_HOST[host]
    # itch.io games live on per-user subdomains (<user>.itch.io).
    if host.endswith(".itch.io"):
        return "itch.io"
    return (name or "").strip()


def _has_black_bars(image):
    """True if the image is letterboxed or pillarboxed.

    Samples the outer 10% of each edge and calls it a bar if nearly every
    sampled line there is essentially black. Checked as a pair (top AND
    bottom, or left AND right) so a game that's merely dark along one edge
    isn't mistaken for a bar.
    """
    image = image.convert("RGB")
    width, height = image.size
    band_h = max(1, height // 10)
    band_w = max(1, width // 10)

    def row_is_dark(y):
        step = max(1, width // 40)
        pixels = [image.getpixel((x, y)) for x in range(0, width, step)]
        return sum(sum(p) / 3 for p in pixels) / len(pixels) < 18

    def col_is_dark(x):
        step = max(1, height // 40)
        pixels = [image.getpixel((x, y)) for y in range(0, height, step)]
        return sum(sum(p) / 3 for p in pixels) / len(pixels) < 18

    top = sum(row_is_dark(y) for y in range(band_h))
    bottom = sum(row_is_dark(height - 1 - y) for y in range(band_h))
    left = sum(col_is_dark(x) for x in range(band_w))
    right = sum(col_is_dark(width - 1 - x) for x in range(band_w))

    letterboxed = top > band_h * 0.8 and bottom > band_h * 0.8
    pillarboxed = left > band_w * 0.8 and right > band_w * 0.8
    return letterboxed or pillarboxed


def build_mosaic_ports(base_path, port_details):
    """Pick screenshots for the homepage mosaic, skipping barred ones."""
    cache_path = base_path / "screenshot_bars.json"
    cache = {}
    if cache_path.exists():
        try:
            with cache_path.open(encoding="utf-8") as f:
                cache = json.load(f)
        except (json.JSONDecodeError, OSError):
            cache = {}

    try:
        import io
        from PIL import Image
    except ImportError:
        # No Pillow available - fall back to unfiltered, which is only a
        # cosmetic regression rather than a broken page.
        print("Pillow not available: mosaic screenshots won't be bar-filtered.", flush=True)
        Image = None

    candidates = sorted(
        ((pid, p) for pid, p in port_details.items() if p.get("screenshot")),
        key=lambda item: item[1].get("downloads", 0),
        reverse=True,
    )[:MOSAIC_CANDIDATE_LIMIT]

    chosen = []
    checked = 0
    for port_id, port in candidates:
        if len(chosen) >= MOSAIC_TILE_COUNT:
            break
        tile = {"id": port_id, "repo": port["repo"], "screenshot": port["screenshot"]}
        cache_key = f"{port_id}/{port['screenshot']}"

        if cache_key in cache:
            if not cache[cache_key]:
                chosen.append(tile)
            continue

        if Image is None or FAST_BUILD:
            chosen.append(tile)
            continue

        url = (
            f"https://raw.githubusercontent.com/{port['repo']}"
            f"/refs/heads/main/ports/{port_id}/{port['screenshot']}"
        )
        try:
            with urllib.request.urlopen(url, timeout=15) as response:
                image = Image.open(io.BytesIO(response.read()))
            barred = _has_black_bars(image)
            checked += 1
        except Exception:
            # Unreachable/undecodable - treat as usable rather than dropping
            # a port from the wall over a transient network blip.
            barred = False

        cache[cache_key] = barred
        if not barred:
            chosen.append(tile)

    if checked:
        print(f"Checked {checked} new screenshot(s) for black bars.", flush=True)
        try:
            with cache_path.open("w", encoding="utf-8") as f:
                json.dump(cache, f, indent=0, sort_keys=True)
        except OSError:
            pass

    return chosen


# Post URLs belong to the blog plugin, so instead of hardcoding them the
# homepage strip rebuilds them exactly the way the plugin does:
# <blog_dir>/<date>/<slugified title>/. Both the slugifier and the date
# layout below are the plugin's own defaults (material/plugins/blog/config.py),
# so this only needs revisiting if mkdocs.yml starts overriding them.
_POST_SLUGIFY = _pymdownx_slugify(case="lower")


def _plain_text(md_text):
    """Flatten inline markdown to bare text for a card excerpt."""
    md_text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", md_text)      # images
    md_text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md_text)  # links -> label
    md_text = re.sub(r":[a-z0-9_+-]+:", "", md_text)              # :emoji: shortcodes
    md_text = re.sub(r"[*_`]+", "", md_text)                      # emphasis / code
    return re.sub(r"\s+", " ", md_text).strip()


def load_blog_authors(authors_file):
    """Map author id -> display name / avatar, from the blog's .authors.yml."""
    try:
        data = yaml.safe_load(Path(authors_file).read_text(encoding="utf-8")) or {}
        return data.get("authors", {}) or {}
    except Exception as exc:  # noqa: BLE001
        print(f"latest_news: no authors ({exc})", flush=True)
        return {}


def load_latest_news(posts_dir, blog_dir="news", limit=3, authors=None):
    """Read the blog posts for the homepage 'Latest news' strip.

    Returns newest-first dicts of title/url/date/excerpt. Anything that fails
    to parse is skipped rather than breaking the build, since a malformed
    post should cost us one card, not the whole site.
    """
    posts = []
    for path in sorted(Path(posts_dir).glob("*.md")):
        try:
            raw = path.read_text(encoding="utf-8")
            match = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
            if not match:
                continue
            meta = yaml.safe_load(match.group(1)) or {}
            body = match.group(2)

            heading = re.search(r"^#\s+(.+?)\s*$", body, re.M)
            date = meta.get("date")
            if not heading or not date:
                continue
            if isinstance(date, datetime):
                date = date.date()

            title = heading.group(1).strip()

            # Prefer an explicit description; otherwise use the first
            # paragraph of the excerpt (the part above <!-- more -->).
            excerpt = (meta.get("description") or "").strip()
            if not excerpt:
                above_fold = re.sub(r"^#\s+.+?$", "", body, count=1, flags=re.M)
                above_fold = above_fold.split("<!-- more -->")[0]
                paragraphs = [p for p in above_fold.split("\n\n") if p.strip()]
                excerpt = paragraphs[0] if paragraphs else ""

            posts.append({
                "title": _plain_text(title),
                "url": f"{blog_dir}/{date:%Y/%m/%d}/{_POST_SLUGIFY(title, '-')}/",
                "date": date,
                "date_display": f"{date:%d %B %Y}".lstrip("0"),
                "excerpt": _plain_text(excerpt),
                "readtime": meta.get("readtime"),
                "authors": [
                    {
                        "name": (authors or {}).get(a, {}).get("name", a),
                        "avatar": (authors or {}).get(a, {}).get("avatar", ""),
                    }
                    for a in (meta.get("authors") or [])
                ],
            })
        except Exception as exc:  # noqa: BLE001 - one bad post shouldn't fail the build
            print(f"latest_news: skipping {path.name} ({exc})", flush=True)

    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts[:limit]


# ===== Discover shelves =====
# What PortMaster shows on a device for each shelf in port_trends.json, in
# "All" mode, the same as deviceShelves() in docs/javascripts/discover-shelves.js
# (and hm_featured.discover_shelves in PortMaster-GUI). Change one, change the
# others; tests/discover_shelves_test.py checks this one against the JS.
SHELF_LENGTH = 20
SHELF_MIN = 3
SHELF_DATE_FIELDS = {"added": "date_added", "updated": "date_updated"}
SHELF_RUNTIME_FILTERS = {
    "godot": "godot", "frt": "godot", "mono": "mono", "rlvm": "rlvm", "solarus": "solarus",
    "jdk11": "jre", "jre": "jre", "weston": "weston", "mesa": "mesa",
}


def shelf_filter_words(port):
    attr = port.get("attr") if isinstance(port, dict) else None
    attr = attr if isinstance(attr, dict) else {}
    words = set()
    runtimes = attr.get("runtime") or []
    if isinstance(runtimes, str):
        runtimes = [runtimes]
    for key, word in SHELF_RUNTIME_FILTERS.items():
        if any(isinstance(runtime, str) and key in runtime for runtime in runtimes):
            words.add(word)
    for genre in attr.get("genres") or []:
        words.add(str(genre).casefold())
    for porter in attr.get("porter") or []:
        words.add(str(porter).casefold())
    words.add("rtr" if attr.get("rtr") else "!rtr")
    if attr.get("exp"):
        words.add("exp")
    return words


def discover_shelf_rows(shelves, trend_numbers, ports):
    """The shelves with enough ports to show: [{id, name, description, field, filters, ports}].

    A ranked shelf (one with a "field") takes the best SHELF_LENGTH ports by
    that number from port_trends.json, or for a date field by the port's own
    date, newest first. A hand-made one ("ports") keeps its order. Either
    keeps only the ports that exist and match its "filters", and is left out
    with fewer than SHELF_MIN ports.
    """
    words = {}

    def matches(name, filters):
        if not isinstance(name, str) or name not in ports:
            return False
        if name not in words:
            words[name] = shelf_filter_words(ports[name])
        return all(str(f).casefold() in words[name] for f in filters)

    rows = []
    for shelf in shelves:
        if not isinstance(shelf, dict):
            continue
        filters = shelf.get("filters") if isinstance(shelf.get("filters"), list) else []
        field = shelf.get("field")
        if isinstance(shelf.get("ports"), list):
            keys = [name for name in shelf["ports"] if matches(name, filters)]
        elif field in SHELF_DATE_FIELDS:
            date_key = SHELF_DATE_FIELDS[field]
            dated = []
            for name, port in ports.items():
                source = port.get("source") if isinstance(port.get("source"), dict) else {}
                if source.get(date_key) and matches(name, filters):
                    dated.append((str(source[date_key]), name))
            dated.sort(key=lambda item: item[1])
            dated.sort(key=lambda item: item[0], reverse=True)
            keys = [name for _, name in dated[:SHELF_LENGTH]]
        else:
            scored = []
            for name, numbers in trend_numbers.items():
                value = numbers.get(field, 0) if isinstance(numbers, dict) else 0
                if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0 \
                        and matches(name, filters):
                    scored.append((-value, name))
            scored.sort()
            keys = [name for _, name in scored[:SHELF_LENGTH]]
        if len(keys) >= SHELF_MIN:
            rows.append({
                "id": str(shelf.get("id") or ""),
                "name": str(shelf.get("name") or ""),
                "description": str(shelf.get("description") or ""),
                "field": field if isinstance(field, str) else "",
                "filters": [str(f).casefold() for f in filters],
                "ports": keys,
            })
    return rows


def define_env(env):
    base_path = Path(__file__).parent / "docs" / "assets" / "json"

    # Download JSONs from GitHub (comment out if you want to use local files only)
    if FAST_BUILD:
        print("FAST_BUILD=1: skipping GitHub JSON downloads, using local files as-is.", flush=True)
    else:
        download_portmaster_jsons(base_path)
        download_week_old_stats(base_path)

    ports_files = [
        base_path / "ports.json",
        base_path / "ports-MV.json",
    ]
    merged_ports = {"ports": {}, "utils": {}}

    for path in ports_files:
        if not path.exists():
            continue
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
            # merge ports dict
            if "ports" in data:
                for key, value in data["ports"].items():
                    merged_ports["ports"][key] = value
            # merge utils dict
            if "utils" in data:
                for key, value in data["utils"].items():
                    merged_ports["utils"][key] = value

    env.variables["ports"] = merged_ports
    env.variables["port_of_the_month_key"] = PORT_OF_THE_MONTH_KEY

    # Build a lookup of description/instruction markdown text, keyed by port_id.
    # This is deliberately NOT embedded as HTML attributes on the card divs:
    # values can contain code fences, newlines, brackets and quotes, and
    # Python-Markdown's fenced-code preprocessor will mangle those if they sit
    # inside a raw HTML tag's attributes (it runs before/independently of raw
    # HTML block detection). Instead we ship one JSON blob in a <script> tag
    # and let JS look values up by port_id.
    port_text = {}
    for key, port in merged_ports["ports"].items():
        port_id = key.replace(".zip", "")
        attr = port.get("attr") or {}
        port_text[port_id] = {
            "desc": attr.get("desc") or "",
            "descMd": attr.get("desc_md") or "",
            "inst": attr.get("inst") or "",
            "instMd": attr.get("inst_md") or "",
        }

    # ensure_ascii keeps the output plain-ASCII (safe inside a <script> tag
    # regardless of the page's declared encoding), and escaping "</" prevents
    # a description containing the literal text "</script>" from closing the
    # tag early.
    ports_text_json = json.dumps(port_text, ensure_ascii=True).replace("</", "<\\/")
    env.variables["ports_text_json"] = ports_text_json

    # Add now() function for templates
    env.variables["now"] = datetime.now

    # Total port count for immediate display
    env.variables["total_port_count"] = len(merged_ports["ports"])

    # Marketing copy says "1400+", not "1478+", so it only needs to be right to
    # the hundred. Rounded down, never to nearest: a "+" has to stay true. This
    # is separate from total_port_count on purpose - games.md uses that for
    # exact counters ("Showing 1-100 of N") that must not be rounded.
    env.variables["port_count_rounded"] = len(merged_ports["ports"]) // 100 * 100

    # Latest blog posts for the homepage strip
    news_dir = Path(__file__).parent / "docs" / "news"
    env.variables["latest_news"] = load_latest_news(
        news_dir / "posts",
        authors=load_blog_authors(news_dir / ".authors.yml"),
    )

    # Build a runtime arch lookup: runtime_name -> [available archs]
    runtime_archs = {}
    for runtime_key, runtime_data in merged_ports.get("utils", {}).items():
        runtime_name = runtime_data.get("runtime_name", runtime_key)
        arch = runtime_data.get("runtime_arch", "")
        if runtime_name not in runtime_archs:
            runtime_archs[runtime_name] = []
        if arch and arch not in runtime_archs[runtime_name]:
            runtime_archs[runtime_name].append(arch)

    env.variables["runtime_archs"] = runtime_archs

    # Also ship it as a static file so the standalone port page can do the
    # same device-compatibility check as /all-games/ without re-embedding
    # this data inline on every single port page.
    with (base_path / "runtime_archs.json").open("w", encoding="utf-8") as f:
        json.dump(runtime_archs, f, ensure_ascii=True, separators=(",", ":"))

    # Load port stats (download counts)
    port_stats_path = base_path / "port_stats.json"
    port_stats = {"ports": {}, "total_downloads": 0}

    if port_stats_path.exists():
        with port_stats_path.open(encoding="utf-8") as f:
            port_stats = json.load(f)

    env.variables["port_stats"] = port_stats

    # Downloads over the last week, per port (see download_week_old_stats).
    # A port missing from the old snapshot is new this week, so all of its
    # downloads count. Negative differences (the totals occasionally jump
    # back) count as zero. None when no snapshot exists.
    weekly_downloads = None
    week_old_path = base_path / WEEKLY_STATS_FILE
    if week_old_path.exists():
        with week_old_path.open(encoding="utf-8") as f:
            week_old = json.load(f).get("ports", {})
        weekly_downloads = {
            key: max(0, total - week_old.get(key, 0))
            for key, total in port_stats.get("ports", {}).items()
        }
    env.variables["weekly_downloads"] = weekly_downloads

    # Build a lean per-port data file for the standalone port page
    # (/port/#<id>). This intentionally ships far less than ports.json
    # (which is 2MB+ and includes fields like items/store/md5 that the page
    # never uses) so a port page load only needs one small, cacheable
    # fetch instead of pulling in the whole /all-games/ dataset. desc/inst
    # markdown is pre-rendered to HTML here too, so the client only needs a
    # markdown parser for the live-fetched README, not for this data.
    port_details_path = base_path / "port_details.json"

    if FAST_BUILD and port_details_path.exists():
        print(f"FAST_BUILD=1: reusing existing {port_details_path.name} as-is (skipping the per-port markdown render).", flush=True)
        with port_details_path.open(encoding="utf-8") as f:
            port_details = json.load(f)
    else:
        port_details = {}
        total_ports = len(merged_ports["ports"])
        print(f"Rendering port_details.json for {total_ports} ports (this involves a markdown render per port, and can take a couple of minutes)...", flush=True)
        for i, (key, port) in enumerate(merged_ports["ports"].items(), start=1):
            if i % 200 == 0 or i == total_ports:
                print(f"  ...{i}/{total_ports} ports rendered", flush=True)
            port_id = key.replace(".zip", "")
            attr = port.get("attr") or {}
            source = port.get("source") or {}
            source_url = source.get("url") or ""
            is_mv = "PortMaster-MV" in source_url or "MV-New" in source_url
            repo = "PortsMaster-MV/PortMaster-MV-New" if is_mv else "PortsMaster/PortMaster-New"

            def normalize_store_url(raw_url):
                # Some upstream ports.json entries have a bare "gameurl" with no
                # scheme (e.g. "store.epicgames.com/..."), which browsers treat
                # as a relative link on our own site instead of an absolute one.
                raw_url = raw_url.strip()
                if raw_url and not re.match(r"^https?://", raw_url, re.IGNORECASE):
                    raw_url = f"https://{raw_url}"
                return raw_url

            # Almost every entry is {"name": ..., "gameurl": ...}, but at
            # least one upstream port (arcanumce.zip) ships store as a
            # list of bare URL strings instead - handle both shapes
            # rather than assuming every entry is a dict.
            store = []
            steam_app_id = ""
            for s in attr.get("store") or []:
                if isinstance(s, str):
                    url = s
                    name = ""
                else:
                    url = s.get("gameurl") or ""
                    name = s.get("name") or ""
                if url:
                    url = normalize_store_url(url)
                    store.append({"name": normalize_store_name(name, url), "url": url})
                    # Join key for the Steam library filter: the appid from
                    # the storefront URL is matched against the appids the
                    # Worker returns for a visitor's account. Taken from the
                    # URL rather than the name field, which is free text.
                    if not steam_app_id:
                        match = re.search(
                            r"store\.steampowered\.com/app/(\d+)", url, re.IGNORECASE
                        )
                        if match:
                            steam_app_id = match.group(1)

            port_details[port_id] = {
                "title": attr.get("title") or port_id,
                "repo": repo,
                "screenshot": (attr.get("image") or {}).get("screenshot") or "",
                "descHtml": render_markdown_field(attr.get("desc_md") or attr.get("desc")),
                "instHtml": render_markdown_field(attr.get("inst_md") or attr.get("inst")),
                "genres": attr.get("genres") or [],
                "reqs": attr.get("reqs") or [],
                "porter": attr.get("porter") or [],
                "runtime": attr.get("runtime") or [],
                "arch": attr.get("arch") or [],
                "rtr": bool(attr.get("rtr")),
                "downloads": port_stats.get("ports", {}).get(key, 0),
                # Left out entirely (not 0) when there's no week-old
                # snapshot, so the page can tell "no data" from "no downloads".
                **({"weeklyDownloads": weekly_downloads.get(key, 0)} if weekly_downloads is not None else {}),
                "dateAdded": source.get("date_added") or "",
                "dateUpdated": source.get("date_updated") or "",
                "url": source_url,
                "store": store,
                "steamAppId": steam_app_id,
            }

        with port_details_path.open("w", encoding="utf-8") as f:
            json.dump(port_details, f, ensure_ascii=True, separators=(",", ":"))

    # Homepage screenshot mosaic: the most-downloaded ports whose screenshot
    # isn't letterboxed/pillarboxed, so the wall reads as game art rather
    # than a grid of black bars. Verdicts are cached in screenshot_bars.json
    # (keyed by port id + screenshot filename, so a re-shot screenshot is
    # re-checked) - only uncached entries hit the network.
    env.variables["mosaic_ports"] = build_mosaic_ports(base_path, port_details)

    # Load device info
    device_info_path = base_path / "device_info.json"
    device_info = {}

    if device_info_path.exists():
        with device_info_path.open(encoding="utf-8") as f:
            device_info = json.load(f)

    env.variables["device_info"] = device_info

    # Load porters info
    porters_path = base_path / "porters.json"
    porters = {}

    if porters_path.exists():
        with porters_path.open(encoding="utf-8") as f:
            porters = json.load(f)

    # Calculate port count and total downloads per porter
    porter_stats = {}
    for port_key, port_data in merged_ports.get("ports", {}).items():
        attr = port_data.get("attr", {})
        port_porters = attr.get("porter", [])
        downloads = port_stats.get("ports", {}).get(port_key, 0)

        for porter_name in port_porters:
            if porter_name not in porter_stats:
                porter_stats[porter_name] = {"port_count": 0, "total_downloads": 0, "ports": []}
            porter_stats[porter_name]["port_count"] += 1
            porter_stats[porter_name]["total_downloads"] += downloads
            porter_stats[porter_name]["ports"].append(port_key)

    # Merge porter info with stats
    for porter_name, stats in porter_stats.items():
        if porter_name in porters:
            porters[porter_name]["port_count"] = stats["port_count"]
            porters[porter_name]["total_downloads"] = stats["total_downloads"]
            porters[porter_name]["ports"] = stats["ports"]
        else:
            # Porter not in porters.json, create basic entry
            porters[porter_name] = {
                "name": porter_name,
                "bio": "",
                "social": "",
                "support": "",
                "webpage": "",
                "image": "",
                "port_count": stats["port_count"],
                "total_downloads": stats["total_downloads"],
                "ports": stats["ports"]
            }

    # Sort porters by port count (descending)
    sorted_porters = dict(sorted(porters.items(), key=lambda x: x[1].get("port_count", 0), reverse=True))

    env.variables["porters"] = sorted_porters

    # Build a lean per-porter data file for the standalone porter page
    # (/porter/?name=<id>), same reasoning as port_details.json above: one
    # small cacheable fetch instead of embedding every porter's full bio +
    # port list (with each port's title/repo/screenshot resolved) inline
    # in porters.md's own HTML, which is what made that page ~2MB.
    # Reuses port_details (already built above) for each port's display
    # fields instead of re-deriving them from merged_ports/port_stats again.
    porter_details = {}
    for porter_id, porter in sorted_porters.items():
        porter_ports = []
        for port_key in porter.get("ports", []):
            port_id = port_key.replace(".zip", "")
            pd = port_details.get(port_id)
            if pd:
                porter_ports.append({
                    "id": port_id,
                    "title": pd["title"],
                    "repo": pd["repo"],
                    "screenshot": pd["screenshot"],
                    "downloads": pd["downloads"],
                    "dateAdded": pd["dateAdded"],
                })
        porter_details[porter_id] = {
            "name": porter.get("name") or porter_id,
            "bio": porter.get("bio") or "",
            "social": porter.get("social") or "",
            "support": porter.get("support") or "",
            "webpage": porter.get("webpage") or "",
            "image": porter.get("image") or "",
            "portCount": porter.get("port_count", 0),
            "totalDownloads": porter.get("total_downloads", 0),
            "ports": porter_ports,
        }

    with (base_path / "porter_details.json").open("w", encoding="utf-8") as f:
        json.dump(porter_details, f, ensure_ascii=True, separators=(",", ":"))

    # Load packaged runtimes
    runtimes_zips_path = base_path / "runtimes_zips.json"
    runtimes_zips = []

    if runtimes_zips_path.exists():
        with runtimes_zips_path.open(encoding="utf-8") as f:
            runtimes_zips = json.load(f)

    env.variables["runtimes_zips"] = runtimes_zips

    # The Discover rows: the shelves PortMaster-Info publishes in
    # port_trends.json (made daily from discover_shelves.json, which the
    # Discover Shelf Editor at tools/discover-shelves/ edits), shown the way
    # PortMaster's own Discover screen shows them.
    port_trends_path = base_path / "port_trends.json"
    port_trends = {}

    if port_trends_path.exists():
        with port_trends_path.open(encoding="utf-8") as f:
            port_trends = json.load(f)

    trend_numbers = port_trends.get("ports") if isinstance(port_trends.get("ports"), dict) else {}
    env.variables["discover_shelves"] = discover_shelf_rows(
        port_trends.get("shelves") or [], trend_numbers, merged_ports["ports"])
    env.variables["trend_numbers"] = trend_numbers

    # Pre-sort port keys for different sort orders
    port_keys = list(merged_ports["ports"].keys())

    def get_title(key):
        port = merged_ports["ports"].get(key, {})
        attr = port.get("attr", {})
        return (attr.get("title") or "").lower()

    def get_downloads(key):
        return port_stats.get("ports", {}).get(key, 0)

    def get_date_added(key):
        port = merged_ports["ports"].get(key, {})
        source = port.get("source", {})
        return source.get("date_added") or "0000-00-00"

    def get_date_updated(key):
        port = merged_ports["ports"].get(key, {})
        source = port.get("source", {})
        return source.get("date_updated") or "0000-00-00"

    # Create sorted lists of port keys
    sorted_orders = {
        "az": sorted(port_keys, key=get_title),
        "za": sorted(port_keys, key=get_title, reverse=True),
        "downloads": sorted(port_keys, key=get_downloads, reverse=True),
        # Most downloads in the last week, all-time downloads as tie-break;
        # just all-time when there's no week-old snapshot.
        "trending": sorted(
            port_keys,
            key=lambda k: ((weekly_downloads or {}).get(k, 0), get_downloads(k)),
            reverse=True,
        ),
        "date-added": sorted(port_keys, key=get_date_added, reverse=True),
        "date-updated": sorted(port_keys, key=get_date_updated, reverse=True),
    }

    env.variables["sorted_orders"] = sorted_orders

    # ===== Discover hero banner =====
    # Preferred: whichever ports have a hand-supplied 21:9 image dropped in
    # docs/assets/images/hero/<port_id>.{jpg,png,webp} - screenshots/cover
    # art don't crop well into a wide hero card. The image filename (minus
    # extension) is the port id, so dropping/removing a file is all that's
    # needed to add/remove a hero slide - no JSON list to keep in sync.
    # Falls back to an auto-computed set (still true if no hero images exist
    # yet) so the banner never just breaks.
    HERO_DESC_MAX_LEN = 110
    # The banner only has room for five: .hero-main is locked to 21:9 while
    # .hero-sidebar is an uncapped column, so a sixth pill grows the sidebar
    # taller than the image beside it. Past that many images, draw a random
    # five each build so the extras still get screen time; the scheduled
    # rebuilds are what make it rotate.
    HERO_MAX_SLIDES = 5
    HERO_IMAGE_DIR = base_path.parent / "images" / "hero"
    HERO_IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp"]
    today = datetime.now()
    ninety_days_ago_str = (today - timedelta(days=90)).strftime("%Y-%m-%d")

    def is_rtr_key(key):
        attr = merged_ports["ports"].get(key, {}).get("attr") or {}
        return bool(attr.get("rtr"))

    def find_hero_custom_image(port_id):
        for ext in HERO_IMAGE_EXTENSIONS:
            if (HERO_IMAGE_DIR / f"{port_id}{ext}").exists():
                return f"../assets/images/hero/{port_id}{ext}"
        return None

    def build_hero_slide(key):
        port = merged_ports["ports"][key]
        attr = port.get("attr") or {}
        source = port.get("source") or {}
        source_url = source.get("url") or ""
        is_mv = "PortMaster-MV" in source_url or "MV-New" in source_url
        repo = "PortsMaster-MV/PortMaster-MV-New" if is_mv else "PortsMaster/PortMaster-New"
        port_id = key.replace(".zip", "")
        desc = (attr.get("desc_md") or attr.get("desc") or "").replace("\\n", " ").strip()
        if len(desc) > HERO_DESC_MAX_LEN:
            desc = desc[:HERO_DESC_MAX_LEN].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
        image = attr.get("image") or {}
        return {
            "port_id": port_id,
            "title": attr.get("title") or port_id,
            "repo": repo,
            "screenshot": image.get("screenshot") or "",
            "custom_image_url": find_hero_custom_image(port_id),
            "desc": desc,
            "downloads": port_stats.get("ports", {}).get(key, 0),
            "rtr": bool(attr.get("rtr")),
            "url": source_url,
        }

    hero_used = set(HERO_EXCLUDE_KEYS)
    hero_slides = []

    if HERO_IMAGE_DIR.exists():
        image_port_ids = sorted({
            f.stem for f in HERO_IMAGE_DIR.iterdir()
            if f.is_file() and f.suffix.lower() in HERO_IMAGE_EXTENSIONS
        })
        # Whittle down to the ports that can actually become a slide before
        # drawing, not after: sampling first and filtering second would
        # quietly return fewer than five whenever an image outlives its port
        # or names one on the exclude list.
        hero_candidates = [
            port_id for port_id in image_port_ids
            if f"{port_id}.zip" in merged_ports["ports"] and f"{port_id}.zip" not in hero_used
        ]
        if len(hero_candidates) > HERO_MAX_SLIDES:
            # Unsorted on purpose - the draw decides the running order too,
            # so the slide that greets a visitor first changes as well.
            hero_candidates = random.sample(hero_candidates, HERO_MAX_SLIDES)

        for port_id in hero_candidates:
            key = f"{port_id}.zip"
            hero_used.add(key)
            hero_slides.append(build_hero_slide(key))

    if not hero_slides:
        def pick_top_excluding(candidate_keys):
            for key in candidate_keys:
                if key not in hero_used:
                    hero_used.add(key)
                    return key
            return None

        recent_90_keys = sorted(
            (k for k in port_keys if get_date_added(k) >= ninety_days_ago_str),
            key=get_downloads, reverse=True,
        )
        rtr_all_keys = sorted((k for k in port_keys if is_rtr_key(k)), key=get_downloads, reverse=True)
        rtr_recent_90_keys = [k for k in rtr_all_keys if get_date_added(k) >= ninety_days_ago_str]

        # Slide 1 is the same manually-set community-challenge port shown on
        # the homepage, not an auto-computed pick - the other four are.
        if PORT_OF_THE_MONTH_KEY in merged_ports["ports"]:
            hero_used.add(PORT_OF_THE_MONTH_KEY)
            hero_slides.append(build_hero_slide(PORT_OF_THE_MONTH_KEY))

        # Most downloaded, trending, top ready-to-run, trending ready-to-run.
        hero_slide_candidates = [
            sorted_orders["downloads"],
            recent_90_keys,
            rtr_all_keys,
            rtr_recent_90_keys,
        ]

        for candidates in hero_slide_candidates:
            key = pick_top_excluding(candidates)
            if key:
                hero_slides.append(build_hero_slide(key))

    env.variables["hero_slides"] = hero_slides

    # Process device info for handhelds page
    processed_devices = {}
    for device_name, cfw_data in device_info.items():
        if device_name not in processed_devices:
            # Get manufacturer and resolution from first CFW entry
            first_cfw = next(iter(cfw_data.values()))
            manufacturer = first_cfw.get("manufacturer", "Unknown")
            resolution = first_cfw.get("resolution", [0, 0])
            cpu = first_cfw.get("cpu", "Unknown")
            ram = first_cfw.get("ram", 0)
            analogsticks = first_cfw.get("analogsticks", 0)

            # Determine aspect ratio from capabilities
            aspect_ratio = "4:3"  # default
            for cap in first_cfw.get("capabilities", []):
                if ":" in cap and any(c.isdigit() for c in cap):
                    aspect_ratio = cap
                    break

            # Check if device has unusual aspect ratio
            has_aspect_note = aspect_ratio not in ["4:3", "16:9"]

            processed_devices[device_name] = {
                "name": device_name,
                "manufacturer": manufacturer,
                "resolution": f"{resolution[0]}x{resolution[1]}",
                # Raw dimensions as well as the display string: the handhelds
                # page draws each device's screen to its real aspect ratio.
                "res_w": resolution[0],
                "res_h": resolution[1],
                "aspect_ratio": aspect_ratio,
                "cpu": cpu,
                "ram_mb": ram,
                "ram_gb": round(ram / 1024, 1) if ram >= 1024 else None,
                "analogsticks": analogsticks,
                "cfw_list": sorted(cfw_data.keys()),
                "has_aspect_note": has_aspect_note,
                "cfw_count": len(cfw_data)
            }

    # Sort devices by manufacturer, then by name
    sorted_devices = dict(sorted(processed_devices.items(),
                                 key=lambda x: (x[1]["manufacturer"], x[1]["name"])))

    env.variables["devices"] = sorted_devices

    # Get unique manufacturers and CFW for filtering
    manufacturers = sorted(set(d["manufacturer"] for d in sorted_devices.values()))
    all_cfw = sorted(set(cfw for d in sorted_devices.values() for cfw in d["cfw_list"]))

    env.variables["manufacturers"] = manufacturers
    env.variables["all_cfw"] = all_cfw

    global _config_done_time
    _config_done_time = time.time()
    print("define_env finished, handing off to mkdocs for page rendering...", flush=True)


# mkdocs-macros calls these two around every single page's Jinja render.
# The main build phase after define_env gives zero console output by
# default, which is indistinguishable from a hang on a large site - this
# prints which page is being rendered and flags any that take a while,
# so a slow page (e.g. all-games.md's 1372-card loop) is visible instead
# of a silent multi-minute wait.
_page_render_start = {}


def on_pre_page_macros(env):
    _page_render_start[env.page.file.src_path] = time.time()
    print(f"  Rendering {env.page.file.src_path}...", flush=True)


def on_post_page_macros(env):
    start = _page_render_start.pop(env.page.file.src_path, None)
    if start is not None:
        elapsed = time.time() - start
        if elapsed > 0.5:
            print(f"    -> {env.page.file.src_path} took {elapsed:.1f}s", flush=True)


# Our own stylesheets and scripts keep the same file name from build to
# build (unlike the theme's hashed bundles), so browsers kept serving stale
# copies after a change - e.g. the header Donate button showing unstyled.
# After the build, every reference to one of them in the generated HTML gets
# ?v=<hash of the file>, which only changes when the file itself does.
CACHE_BUSTED_DIRS = ("assets/stylesheets", "javascripts")


def add_cache_busting(site_dir):
    site_dir = Path(site_dir)
    versions = {}
    for folder in CACHE_BUSTED_DIRS:
        for f in (site_dir / folder).glob("*"):
            if f.suffix in (".css", ".js"):
                digest = hashlib.md5(f.read_bytes()).hexdigest()[:10]
                versions[f"{folder}/{f.name}"] = digest
    if not versions:
        return

    pattern = re.compile(
        r'((?:href|src)="(?:[^"]*/)?)(' + "|".join(re.escape(k) for k in versions) + r')"'
    )
    changed = 0
    for page in site_dir.rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        new_text = pattern.sub(lambda m: f'{m.group(1)}{m.group(2)}?v={versions[m.group(2)]}"', text)
        if new_text != text:
            page.write_text(new_text, encoding="utf-8")
            changed += 1
    print(f"cache busting: versioned {len(versions)} assets in {changed} pages", flush=True)


# Ports in the site search. The theme's search box only knows about built
# pages, and every port shares the one /port/ page, so after the build one
# entry per port is appended to the theme's own search index. The search UI
# is untouched: a port shows up as a normal result linking to its port page.
PORT_SEARCH_BOOST = 1.5      # docs entries default to 1, so ports rank first
PORT_SEARCH_DESC_LEN = 200


def add_ports_to_search(site_dir):
    site_dir = Path(site_dir)
    index_path = site_dir / "search" / "search_index.json"
    details_path = site_dir / "assets" / "json" / "port_details.json"
    if not index_path.exists() or not details_path.exists():
        return

    index = json.loads(index_path.read_text(encoding="utf-8"))
    details = json.loads(details_path.read_text(encoding="utf-8"))

    entries = []
    for port_id, port in details.items():
        desc = _plain_text(re.sub(r"<[^>]+>", " ", port.get("descHtml") or ""))
        if len(desc) > PORT_SEARCH_DESC_LEN:
            desc = desc[:PORT_SEARCH_DESC_LEN].rsplit(" ", 1)[0] + "…"
        meta = ["Port"]
        meta += [g.title() if g != "fps" else "FPS" for g in (port.get("genres") or [])]
        meta.append("Ready to Run" if port.get("rtr") else "Files required")
        porters = port.get("porter") or []
        if porters:
            meta.append("by " + ", ".join(porters))
        entries.append({
            "location": f"port/?name={port_id}",
            "title": port.get("title") or port_id,
            # One paragraph: the theme only shows the paragraphs of a result
            # that contain the search term, so a separate label line got
            # dropped from most results.
            "text": f"<p>{' · '.join(meta)}. {desc}</p>",
            "boost": PORT_SEARCH_BOOST,
        })

    index["docs"].extend(entries)
    index_path.write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"search: added {len(entries)} ports to the search index", flush=True)


# Pages of the previous portmaster.games site, so old links and bookmarks
# (and the PortMaster app, which links installation.html) land on the new
# equivalent. old file -> (new path, query parameters to rename). The query
# string is kept, e.g. detail.html?name=retrobowl -> port/?name=retrobowl.
OLD_URL_REDIRECTS = {
    "detail.html":             ("port/", {}),
    "porter-profile.html":     ("porter/", {"porter": "name"}),
    "games.html":              ("games/", {}),
    "games_fuse.html":         ("games/", {}),
    "installation.html":       ("installation/installing-portmaster/", {}),
    "supported-devices.html":  ("installation/supported-handhelds/", {}),
    "runtimes.html":           ("installation/runtimes/", {}),
    "faq.html":                ("faq/", {}),
    "porting.html":            ("contribute/", {}),
    "port-tools.html":         ("contribute/", {}),
    "packaging.html":          ("contribute/porting/packaging/", {}),
    "build-environments.html": ("contribute/porting/build-environments/", {}),
    "developer-details.html":  ("contribute/porting/developer-details/", {}),
    "port-json.html":          ("tools/json-generator/", {}),
    "port-markdown.html":      ("tools/markdown-generator/", {}),
    "metadata-editor.html":    ("tools/gameinfo-generator/", {}),
    "themes.html":             ("contribute/gui/theme-engine/", {}),
}

_REDIRECT_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Redirecting…</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{target}">
<script>
(function () {{
  var params = new URLSearchParams(location.search);
  var renames = {renames};
  Object.keys(renames).forEach(function (from) {{
    if (params.has(from)) {{ params.set(renames[from], params.get(from)); params.delete(from); }}
  }});
  var query = params.toString();
  location.replace("{target}" + (query ? "?" + query : "") + location.hash);
}})();
</script>
<noscript><meta http-equiv="refresh" content="0; url={target}"></noscript>
</head>
<body><p>This page has moved to <a href="{target}">{target}</a>.</p></body>
</html>
"""


def write_old_url_redirects(site_dir):
    site_dir = Path(site_dir)
    for old, (target, renames) in OLD_URL_REDIRECTS.items():
        # Never overwrite a real page the site itself built at that path.
        if (site_dir / old).exists():
            continue
        (site_dir / old).write_text(
            _REDIRECT_PAGE.format(target=target, renames=json.dumps(renames)),
            encoding="utf-8",
        )
    print(f"redirects: wrote {len(OLD_URL_REDIRECTS)} old-site redirect pages", flush=True)


def on_post_build(env):
    write_old_url_redirects(env.conf["site_dir"])
    add_ports_to_search(env.conf["site_dir"])
    add_cache_busting(env.conf["site_dir"])
    if _config_done_time is not None:
        print(f"on_post_build reached {time.time() - _config_done_time:.1f}s after define_env finished (covers markdown->HTML + theme templating + search indexing for every page)", flush=True)
