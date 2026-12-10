#!/usr/bin/env python3
"""Portfolio site generator.

Usage:
    python manage.py build [--strict] Render the site into ./_site (--strict: fail on any
                                      content warning or undefined template variable)
    python manage.py serve [--port N] [--drafts]
                                      Build, serve on localhost, rebuild on changes
    python manage.py new "Title"      Create a new project file (prompts for details)
    python manage.py list             Show all projects and their order
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import http.server
import os
import re
import shutil
import sys
import threading
import time
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from urllib.parse import urljoin, urlparse

import markdown
import yaml
from jinja2 import (
    ChainableUndefined,
    Environment,
    FileSystemLoader,
    StrictUndefined,
    TemplateError,
    select_autoescape,
)

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
PROJECTS_DIR = CONTENT / "projects"
TEMPLATES = ROOT / "templates"
ASSETS = ROOT / "assets"
OUTPUT = ROOT / "_site"

FRONT_MATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.DOTALL)

IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif"}
IMG_SRC = re.compile(r"""<img\b[^>]*\bsrc=["']([^"']+)["']""", re.IGNORECASE)


class BuildError(Exception):
    """The build finished rendering but must not replace the live output (strict mode)."""

# Text from the scaffolding templates that should never reach the live site.
PLACEHOLDERS = (
    "TODO",
    "Describe the problem",
    "Write a few sentences",
    "yourprofile",
    "<your-handle>",
    "example.com",
)


# ─────────────────────────────── content model ───────────────────────────────

@dataclass
class Project:
    slug: str
    title: str
    summary: str
    category: str = ""
    stack: list[str] = field(default_factory=list)
    featured: bool = False
    status: str = ""
    date: dt.date | None = None
    image: str = ""
    image_alt: str = ""
    repo: str = ""
    demo: str = ""
    links: list[dict] = field(default_factory=list)  # extra labelled links: [{label, url}]
    order: int = 0
    draft: bool = False
    body_html: str = ""

    @property
    def has_page(self) -> bool:
        """Only projects with a written body get their own detail page."""
        return bool(self.body_html.strip())

    @property
    def year(self) -> str:
        return str(self.date.year) if self.date else ""


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "project"


def parse_date(value) -> dt.date | None:
    if value in (None, ""):
        return None
    if isinstance(value, dt.date):
        return value
    return dt.date.fromisoformat(str(value))


def load_project(path: Path) -> Project:
    raw = path.read_text(encoding="utf-8")
    match = FRONT_MATTER.match(raw)
    if not match:
        raise ValueError(f"{path.name}: missing '---' front matter block at top of file")
    meta = yaml.safe_load(match.group(1)) or {}
    body = match.group(2)

    for required in ("title", "summary"):
        if not meta.get(required):
            raise ValueError(f"{path.name}: '{required}' is required")

    known = Project.__dataclass_fields__.keys()
    unknown = set(meta) - set(known)
    if unknown:
        print(f"  ! {path.name}: ignoring unknown field(s): {', '.join(sorted(unknown))}")

    stack = meta.get("stack") or []
    if isinstance(stack, str):
        stack = [s.strip() for s in stack.split(",") if s.strip()]

    return Project(
        slug=meta.get("slug") or slugify(path.stem),
        title=str(meta["title"]),
        summary=str(meta["summary"]).strip(),
        category=str(meta.get("category") or ""),
        stack=[str(s) for s in stack],
        featured=bool(meta.get("featured", False)),
        status=str(meta.get("status") or ""),
        date=parse_date(meta.get("date")),
        image=str(meta.get("image") or ""),
        image_alt=str(meta.get("image_alt") or "").strip(),
        repo=str(meta.get("repo") or ""),
        demo=str(meta.get("demo") or ""),
        links=[
            {"label": str(link.get("label") or "").strip(), "url": str(link.get("url") or "").strip()}
            for link in (meta.get("links") or []) if isinstance(link, dict)
        ],
        order=int(meta.get("order") or 0),
        draft=bool(meta.get("draft", False)),
        body_html=markdown.markdown(body, extensions=["fenced_code", "tables", "sane_lists"]),
    )


def load_projects(include_drafts: bool = False) -> list[Project]:
    projects = [load_project(p) for p in sorted(PROJECTS_DIR.glob("*.md"))]
    if not include_drafts:
        projects = [p for p in projects if not p.draft]
    # Featured first, then explicit `order` (higher first), then newest date.
    projects.sort(key=lambda p: (not p.featured, -p.order, -(p.date or dt.date.min).toordinal()))
    return projects


def load_site() -> dict:
    return yaml.safe_load((CONTENT / "site.yaml").read_text(encoding="utf-8")) or {}


# ─────────────────────────────────── build ───────────────────────────────────

def make_env(strict: bool = False) -> Environment:
    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=select_autoescape(["html"]),
        # Strict mode turns a mistyped variable into an error instead of an empty string.
        undefined=StrictUndefined if strict else ChainableUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.globals["now"] = dt.date.today()
    return env


def check_content(site: dict, projects: list[Project]) -> list[str]:
    """Return warnings about missing files and leftover placeholder text."""
    warnings = []

    def asset_missing(rel: str, where: str) -> None:
        if rel and not rel.startswith(("http://", "https://")) and not (ASSETS / rel).is_file():
            warnings.append(f"{where}: assets/{rel} does not exist")

    def not_http(url: str) -> bool:
        return bool(url) and not url.startswith(("https://", "http://"))

    hero = site.get("hero") or {}
    asset_missing(hero.get("photo") or "", "site.yaml hero.photo")
    asset_missing(hero.get("resume") or "", "site.yaml hero.resume")
    for cert in (site.get("education") or {}).get("certifications") or []:
        asset_missing(cert.get("url") or "", f"site.yaml certification '{cert.get('name')}'")

    site_text = (CONTENT / "site.yaml").read_text(encoding="utf-8")
    for line_no, line in enumerate(site_text.splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        for marker in PLACEHOLDERS:
            if marker in line:
                warnings.append(f"site.yaml:{line_no}: placeholder text '{marker}'")

    slugs = {p.slug for p in projects}
    for lesson in (site.get("lessons") or {}).get("items") or []:
        for ref in lesson.get("projects") or []:
            if ref not in slugs:
                warnings.append(f"site.yaml lesson '{lesson.get('title')}': no published project '{ref}'")
    for ach in site.get("achievements") or []:
        ref = ach.get("project")
        if ref and ref not in slugs:
            warnings.append(f"site.yaml achievement '{ach.get('title')}': no published project '{ref}'")
        if not_http(str(ach.get("url") or "")):
            warnings.append(f"site.yaml achievement '{ach.get('title')}': url must be a full http(s) URL")
    for item in site.get("leadership") or []:
        if not_http(str(item.get("url") or "")):
            warnings.append(f"site.yaml leadership '{item.get('role')}': url must be a full http(s) URL")
    for s in site.get("socials") or []:
        if not s.get("url"):
            warnings.append(f"site.yaml social '{s.get('label')}' has no url (it will be skipped)")

    for p in projects:
        asset_missing(p.image, f"{p.slug}.md image")
        for field_name, value in [("repo", p.repo), ("demo", p.demo)] + [
            (f"links '{link['label']}'", link["url"]) for link in p.links
        ]:
            if not_http(value):
                warnings.append(f"{p.slug}.md: {field_name} must be a full http(s) URL: {value}")
        for link in p.links:
            if not (link["label"] and link["url"]):
                warnings.append(f"{p.slug}.md: each entry in links needs both a label and a url")
        # Images inside the Markdown body are resolved from the project's page URL.
        for src in IMG_SRC.findall(p.body_html):
            target = urlparse(urljoin(f"http://site/projects/{p.slug}/", src))
            if target.netloc != "site":
                continue  # external image
            path = target.path.lstrip("/")
            if not path.startswith("assets/") or not (ASSETS / path.removeprefix("assets/")).is_file():
                warnings.append(f"{p.slug}.md: body image '{src}' does not exist (expected under assets/)")
        if p.image and Path(p.image).suffix.lower() not in IMAGE_TYPES:
            warnings.append(f"{p.slug}.md: image '{p.image}' is not a web image ({', '.join(sorted(IMAGE_TYPES))})")
        if p.image and not p.image_alt:
            warnings.append(f"{p.slug}.md: image has no image_alt (a generic description will be used)")
        text = f"{p.summary}\n{p.body_html}"
        for marker in PLACEHOLDERS:
            if marker in text:
                warnings.append(f"{p.slug}.md: placeholder text '{marker}'")
    return warnings


def build(quiet: bool = False, drafts: bool = False, strict: bool = False) -> list[str]:
    """Render the site and return the content warnings.

    The site is rendered into a temporary folder next to OUTPUT, which only replaces OUTPUT
    once everything succeeded, so a failed build never leaves a half-written or empty site.
    In strict mode any warning (or undefined template variable) fails the build.
    """
    started = time.perf_counter()
    site = load_site()
    projects = load_projects(include_drafts=drafts)
    warnings = check_content(site, projects)

    staging = OUTPUT.with_name(f"{OUTPUT.name}.tmp-{os.getpid()}")
    if staging.exists():
        shutil.rmtree(staging)
    try:
        render_site(staging, site, projects, make_env(strict=strict))
        if strict and warnings:
            raise BuildError(f"{len(warnings)} warning(s) in strict mode; {OUTPUT.name}/ left unchanged")
        _replace_dir(staging, OUTPUT)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        for warning in warnings:
            print(f"  ! {warning}")
        raise

    for warning in warnings:
        print(f"  ! {warning}")
    if not quiet:
        pages = sum(p.has_page for p in projects)
        ms = (time.perf_counter() - started) * 1000
        print(f"✔ Built {len(projects)} projects ({pages} detail pages) → {OUTPUT.name}/ in {ms:.0f} ms")
    return warnings


def _replace_dir(new: Path, target: Path) -> None:
    """Swap `new` into place at `target` with two renames, then delete the old copy."""
    old = target.with_name(f"{target.name}.old-{os.getpid()}")
    if target.exists():
        target.rename(old)
    new.rename(target)
    if old.exists():
        shutil.rmtree(old)


def render_site(out: Path, site: dict, projects: list[Project], env: Environment) -> None:
    shutil.copytree(ASSETS, out / "assets")

    categories = sorted({p.category for p in projects if p.category})
    # A filter only helps when at least one category holds more than one project.
    if len(categories) >= len([p for p in projects if p.category]):
        categories = []
    base_url = str(site.get("url") or "").rstrip("/")
    ctx = {
        "site": site,
        "projects": projects,
        "projects_by_slug": {p.slug: p for p in projects},
        "categories": categories,
        "base_url": base_url,
        "og_image": "",
    }

    (out / "index.html").write_text(
        env.get_template("index.html").render(**ctx, root="", page_path=""), encoding="utf-8"
    )

    project_tpl = env.get_template("project.html")
    for project in projects:
        if not project.has_page:
            continue
        page_dir = out / "projects" / project.slug
        page_dir.mkdir(parents=True, exist_ok=True)
        others = [p for p in projects if p is not project]
        page_ctx = {**ctx, "og_image": project.image}
        (page_dir / "index.html").write_text(
            project_tpl.render(**page_ctx, project=project, more=others[:3], root="../../",
                               page_path=f"projects/{project.slug}/"),
            encoding="utf-8",
        )

    # 404 is served at whatever URL was missed, so its links must be absolute.
    (out / "404.html").write_text(
        env.get_template("404.html").render(
            **ctx, root=urlparse(base_url).path.rstrip("/") + "/", page_path=None
        ),
        encoding="utf-8",
    )
    write_seo_files(out, base_url, projects)


def write_seo_files(out: Path, base_url: str, projects: list[Project]) -> None:
    """robots.txt always; sitemap.xml only once site.url is known (it needs absolute URLs)."""
    robots = "User-agent: *\nAllow: /\n"
    if base_url:
        urls = [f"{base_url}/"] + [f"{base_url}/projects/{p.slug}/" for p in projects if p.has_page]
        entries = "".join(f"  <url><loc>{escape(u)}</loc></url>\n" for u in urls)
        (out / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{entries}</urlset>\n",
            encoding="utf-8",
        )
        robots += f"Sitemap: {base_url}/sitemap.xml\n"
    (out / "robots.txt").write_text(robots, encoding="utf-8")


# ─────────────────────────────────── serve ───────────────────────────────────

def _snapshot() -> dict[Path, float]:
    watched = [CONTENT, TEMPLATES, ASSETS]
    return {p: p.stat().st_mtime for d in watched for p in d.rglob("*") if p.is_file()}


def _watch(drafts: bool, interval: float = 0.75) -> None:
    last = _snapshot()
    while True:
        time.sleep(interval)
        current = _snapshot()
        if current != last:
            last = current
            try:
                build(quiet=True, drafts=drafts)
                print(f"↻ Rebuilt at {dt.datetime.now():%H:%M:%S}")
            except Exception as exc:  # keep serving even if a file is mid-edit
                print(f"✘ Build failed: {exc}")


def serve(port: int, drafts: bool = False) -> None:
    build(drafts=drafts)
    if drafts:
        print("  (draft projects included — `build` for the real site leaves them out)")
    threading.Thread(target=_watch, args=(drafts,), daemon=True).start()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):  # keep the console quiet
            pass

    handler = functools.partial(Handler, directory=str(OUTPUT))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        print(f"→ Serving at http://localhost:{port}  (watching for changes, Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


# ──────────────────────────────── new project ────────────────────────────────

def _ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    try:
        answer = input(f"  {prompt}{suffix}: ").strip()
    except EOFError:
        answer = ""
    return answer or default


def new_project(title: str | None, interactive: bool) -> None:
    title = title or _ask("Title")
    if not title:
        sys.exit("A title is required.")
    slug = slugify(title)
    path = PROJECTS_DIR / f"{slug}.md"
    if path.exists():
        sys.exit(f"{path.relative_to(ROOT)} already exists.")

    data = {"category": "", "summary": "", "stack": "", "featured": "n", "repo": "", "demo": ""}
    if interactive:
        print(f"New project: {title}  (press Enter to skip any field)")
        data["category"] = _ask("Category (e.g. Backend Engineering)")
        data["summary"] = _ask("One-sentence summary")
        data["stack"] = _ask("Tech stack, comma separated")
        data["featured"] = _ask("Featured on the homepage? (y/n)", "n")
        data["repo"] = _ask("Repository URL")
        data["demo"] = _ask("Live demo URL")

    meta = {
        "title": title,
        "category": data["category"],
        "summary": data["summary"] or "TODO: one-sentence summary shown on the card.",
        "stack": [s.strip() for s in data["stack"].split(",") if s.strip()],
        "featured": data["featured"].lower().startswith("y"),
        "status": "",
        "date": dt.date.today(),
        "order": 0,
        "image": "",
        "image_alt": "",
        "repo": data["repo"],
        "demo": data["demo"],
    }
    front = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, default_flow_style=None)
    sections = [
        ("Overview", "TODO: what the project is, in two or three sentences."),
        ("Problem or motivation", "TODO: the problem it addresses and why it mattered to you."),
        ("What I worked on", "TODO: your own contribution. Say clearly if it was team work."),
        ("Technical implementation", "TODO: how it works; architecture and key decisions."),
        ("Challenges and problem-solving", "TODO: a real problem you hit and how you approached it."),
        ("Lessons learned", "TODO: what you would do differently or now understand better."),
        ("Project status", "TODO: finished, prototype, ongoing? Anything not yet verified?"),
    ]
    body = "".join(f"## {heading}\n\n{hint}\n\n" for heading, hint in sections)
    body += "<!-- Delete any section you have nothing real to say in. Empty body = card only. -->\n"
    path.write_text(f"---\n{front}---\n\n{body}", encoding="utf-8")
    print(f"✔ Created {path.relative_to(ROOT)}")
    print(f"  Add a screenshot at assets/images/projects/{slug}.png and set `image:` to "
          f"images/projects/{slug}.png")


def list_projects() -> None:
    projects = load_projects(include_drafts=True)
    tw = max((len(p.title) for p in projects), default=0)
    cw = max((len(p.category) for p in projects), default=0)
    for i, p in enumerate(projects, 1):
        flags = " ".join(f for f, on in [("★", p.featured), ("draft", p.draft), ("page", p.has_page)] if on)
        print(f"{i:>2}. {p.title:<{tw}}  {p.category:<{cw}}  {p.year:<4}  {flags}")


# ──────────────────────────────────── cli ────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Portfolio site generator")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="render the site into _site/")
    b.add_argument("--strict", action="store_true",
                   help="fail (exit 1) on any content warning or undefined template variable")
    s = sub.add_parser("serve", help="build, serve locally, and rebuild on changes")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--drafts", action="store_true", help="also show projects marked draft: true")
    n = sub.add_parser("new", help="create a new project file")
    n.add_argument("title", nargs="?")
    n.add_argument("-y", "--yes", action="store_true", help="skip the questions, just scaffold")
    sub.add_parser("list", help="list projects in display order")

    args = parser.parse_args()
    try:
        if args.command == "build":
            build(strict=args.strict)
        elif args.command == "serve":
            serve(args.port, drafts=args.drafts)
        elif args.command == "new":
            new_project(args.title, interactive=not args.yes)
        elif args.command == "list":
            list_projects()
    except (ValueError, BuildError) as exc:
        sys.exit(f"✘ {exc}")
    except TemplateError as exc:
        sys.exit(f"✘ Template error: {exc}")


if __name__ == "__main__":
    main()
