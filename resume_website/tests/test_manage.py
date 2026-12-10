import pytest
from jinja2 import UndefinedError

import manage
from manage import BuildError, Project, check_content, load_project, load_projects, slugify

VALID = """---
title: Example Project
summary: A short summary.
stack: [Python, Flask]
---

## Overview

Body text.
"""


# The fields the templates require; every other section of site.yaml is optional.
MINIMAL_SITE = """name: Test Person
title: Student
description: A test site.
hero:
  headline: Hello.
  intro: Intro text.
"""


def write(path, text):
    path.write_text(text, encoding="utf-8")
    return path


# ─────────────────────────────── slugify ───────────────────────────────

@pytest.mark.parametrize(
    ("title", "slug"),
    [
        ("DevWorld", "devworld"),
        ("Linux Server Setup", "linux-server-setup"),
        ("Panik – IoT Emergency Alert!", "panik-iot-emergency-alert"),
        ("  C & C++ / Rust?  ", "c-c-rust"),
        ("", "project"),
        ("!!!", "project"),
    ],
)
def test_slugify(title, slug):
    assert slugify(title) == slug


# ───────────────────────────── load_project ─────────────────────────────

def test_load_project_valid(tmp_path):
    project = load_project(write(tmp_path / "example-project.md", VALID))
    assert project.slug == "example-project"
    assert project.title == "Example Project"
    assert project.summary == "A short summary."
    assert project.stack == ["Python", "Flask"]
    assert project.has_page
    assert "<h2>Overview</h2>" in project.body_html


def test_load_project_without_front_matter(tmp_path):
    with pytest.raises(ValueError, match="front matter"):
        load_project(write(tmp_path / "bad.md", "# Just a heading\n"))


@pytest.mark.parametrize("missing", ["title", "summary"])
def test_load_project_requires_title_and_summary(tmp_path, missing):
    text = VALID.replace(f"{missing}:", "unused_field:")
    with pytest.raises(ValueError, match=f"'{missing}' is required"):
        load_project(write(tmp_path / "bad.md", text))


def test_load_project_stack_as_comma_separated_string(tmp_path):
    text = VALID.replace("stack: [Python, Flask]", "stack: Python, Flask ,  SQLite,")
    project = load_project(write(tmp_path / "p.md", text))
    assert project.stack == ["Python", "Flask", "SQLite"]


def test_card_only_project_has_no_page(tmp_path):
    text = VALID[: VALID.index("## Overview")]
    assert not load_project(write(tmp_path / "card.md", text)).has_page


def test_load_projects_excludes_drafts(site_dirs):
    projects_dir = site_dirs / "content" / "projects"
    write(projects_dir / "public.md", VALID)
    write(projects_dir / "secret.md", VALID.replace("title: Example Project", "title: Secret\ndraft: true"))

    assert [p.slug for p in load_projects()] == ["public"]
    assert sorted(p.slug for p in load_projects(include_drafts=True)) == ["public", "secret"]


# ──────────────────────────── check_content ────────────────────────────

def make_project(**overrides) -> Project:
    fields = {"slug": "demo", "title": "Demo", "summary": "A real summary."}
    return Project(**{**fields, **overrides})


def test_check_content_clean(site_dirs):
    assert check_content({}, [make_project()]) == []


def test_check_content_detects_placeholder(site_dirs):
    warnings = check_content({}, [make_project(summary="TODO: one-sentence summary")])
    assert any("placeholder text 'TODO'" in w for w in warnings)


def test_check_content_detects_placeholder_in_site_yaml(site_dirs):
    write(site_dirs / "content" / "site.yaml", 'socials:\n  - { url: "https://linkedin.com/in/yourprofile" }\n')
    warnings = check_content({}, [])
    assert any("site.yaml:2" in w and "yourprofile" in w for w in warnings)


def test_check_content_detects_missing_asset(site_dirs):
    warnings = check_content({"hero": {"resume": "files/cv.pdf"}}, [make_project(image="images/x.png")])
    assert any("assets/files/cv.pdf does not exist" in w for w in warnings)
    assert any("assets/images/x.png does not exist" in w for w in warnings)


def test_check_content_existing_asset_is_fine(site_dirs):
    (site_dirs / "assets" / "images").mkdir()
    write(site_dirs / "assets" / "images" / "x.png", "png")
    assert check_content({}, [make_project(image="images/x.png", image_alt="A real description")]) == []


def test_check_content_detects_non_http_repo(site_dirs):
    warnings = check_content({}, [make_project(repo="github.com/me/repo")])
    assert any("repo must be a full http(s) URL" in w for w in warnings)


def test_check_content_detects_missing_markdown_body_image(site_dirs):
    body = '<p><img alt="health" src="../../assets/images/projects/missing.png" /></p>'
    warnings = check_content({}, [make_project(body_html=body)])
    assert any("body image '../../assets/images/projects/missing.png' does not exist" in w for w in warnings)


def test_check_content_body_image_present_or_external_is_fine(site_dirs):
    (site_dirs / "assets" / "images").mkdir()
    write(site_dirs / "assets" / "images" / "ok.png", "png")
    body = (
        '<img alt="a" src="../../assets/images/ok.png">'
        '<img alt="b" src="https://example.org/remote.png">'
    )
    assert check_content({}, [make_project(body_html=body)]) == []


def test_check_content_detects_bad_achievement_and_leadership_urls(site_dirs):
    site = {
        "achievements": [{"title": "Award", "url": "github.com/pr/1"}],
        "leadership": [{"role": "Secretary", "url": "ieee.org"}],
    }
    warnings = check_content(site, [])
    assert any("achievement 'Award': url must be a full http(s) URL" in w for w in warnings)
    assert any("leadership 'Secretary': url must be a full http(s) URL" in w for w in warnings)


# ──────────────────────────────── build ────────────────────────────────

def test_full_build_of_real_content(tmp_path, monkeypatch):
    """Build the real content, templates and assets into a temporary folder."""
    out = tmp_path / "_site"
    monkeypatch.setattr(manage, "OUTPUT", out)
    manage.build(quiet=True)

    for name in ("index.html", "404.html", "robots.txt", "sitemap.xml"):
        assert (out / name).is_file(), name
    assert (out / "assets" / "css" / "styles.css").is_file()
    assert "<h1>" in (out / "index.html").read_text(encoding="utf-8")
    assert not list(tmp_path.glob("_site.*")), "staging folders must be cleaned up"


def test_strict_build_fails_and_keeps_previous_output(site_dirs):
    out = site_dirs / "_site"
    out.mkdir()
    write(out / "index.html", "previous build")
    write(site_dirs / "content" / "site.yaml", MINIMAL_SITE)
    write(site_dirs / "content" / "projects" / "p.md", VALID.replace("A short summary.", "TODO summary"))

    with pytest.raises(BuildError):
        manage.build(quiet=True, strict=True)
    assert (out / "index.html").read_text(encoding="utf-8") == "previous build"
    assert not list(site_dirs.glob("_site.*"))


def test_strict_build_succeeds_on_clean_content(site_dirs):
    write(site_dirs / "content" / "site.yaml", MINIMAL_SITE)
    write(site_dirs / "content" / "projects" / "p.md", VALID)
    assert manage.build(quiet=True, strict=True) == []
    assert (site_dirs / "_site" / "projects" / "p" / "index.html").is_file()


def test_strict_templates_reject_undefined_variables():
    with pytest.raises(UndefinedError):
        manage.make_env(strict=True).from_string("{{ misspelled_variable }}").render()
    assert manage.make_env().from_string("{{ misspelled_variable }}").render() == ""
