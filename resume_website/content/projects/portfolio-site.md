---
title: Personal Portfolio – Python Static-Site Generator
category: Web Development
summary: >-
  This website. A small Python generator turns YAML and Markdown into static HTML with
  Jinja2 templates and checks the content for mistakes before it goes live.
stack: [Python, Jinja2, YAML, Markdown, HTML, CSS, JavaScript, GitHub Actions]
featured: false
order: 30
status: Ongoing
date: 2026-12-05
image: ""
repo: "https://github.com/ben-m-m/portfolio"
demo: "https://mainaben.tech"
---

## Overview

Instead of hand-editing HTML, this site is generated. Site-wide information (introduction,
skills, lessons, education) lives in one YAML file, each project is a Markdown file with a
short metadata header, and Jinja2 templates turn both into plain HTML. The output is a
folder of static files that any web server can host.

## Problem or motivation

A hand-written portfolio gets out of date because every change means editing HTML in several
places. I wanted adding a project to be as simple as writing one Markdown file, and I wanted
to keep the site light: no framework, no database, nothing to run on a server.

## What I worked on

All of it: the generator, the templates, the styling, and the content.

- **Generator (`manage.py`).** Loads and validates content, renders the home page, a page for
  each project with a written case study, and a 404 page, and copies static assets.
- **Command-line interface.** `build`, `serve` (a local server that rebuilds when files
  change, with a `--drafts` option to preview unpublished projects), `new` (scaffolds a
  project file), and `list`.
- **Content checks.** Each build warns about missing images or files, leftover template text,
  and malformed links, so unfinished content doesn't go live by accident. `build --strict`
  turns those warnings into a failed build and also fails on mistyped template variables.
- **Tests and linting.** A pytest suite covers the content loader, the checks, and a full
  build in a temporary folder, and ruff lints the code.
- **SEO files.** `robots.txt` is always generated. `sitemap.xml`, canonical links, and social
  preview tags are added once the site's public URL is set.
- **Deployment.** The site is served by Nginx on the web servers of my
  [Linux infrastructure lab](../linux-infrastructure-lab/), behind HAProxy. A GitHub Actions
  workflow lints and tests the code, builds the site in strict mode, and then copies the
  output to those servers over SSH.

## Challenges and problem-solving

- **Content disappearing without JavaScript.** Sections faded in on scroll by starting
  invisible and letting JavaScript reveal them, so if the script failed, the page looked
  empty. Now a class marks that JavaScript is running, and content is only hidden for the
  animation when that class is present.
- **A 2.2 MB profile photo.** It was the largest file on the page by far. Resized to 840 px
  and saved as a JPEG, it is about 97 KB.
- **Accessibility.** The project filters and the theme toggle now report their on/off state
  to screen readers (`aria-pressed`), focus outlines are visible, and animations are switched
  off for visitors who prefer reduced motion.
- **The workflow file in the wrong place.** The site sits in a subfolder of its Git
  repository, but GitHub only runs workflows from `.github/workflows/` at the repository
  root. The workflow now lives at the root and builds from the subfolder.

## Lessons learned

- Keeping content separate from presentation is what makes a site maintainable.
- Static generation is enough for a site like this and removes a whole category of hosting
  problems.
- Cheap checks at build time catch mistakes that are easy to miss when reading a page.
- Large performance and accessibility gains often come from small changes.
- CI/CD depends on details like repository layout, not just on the workflow file.

## Project status

Ongoing. The site is live at [mainaben.tech](https://mainaben.tech), served from my
[Linux infrastructure lab](../linux-infrastructure-lab/). The GitHub Actions workflow that
tests the site and deploys it to those servers over SSH is configured but hasn't run yet.
