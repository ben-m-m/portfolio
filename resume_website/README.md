# Portfolio

My personal portfolio. A small Python static-site generator turns YAML and Markdown into
plain HTML. It is live at https://mainaben.tech, served by Nginx on my own lab servers
(two web servers behind HAProxy).

```
content/
  site.yaml          ← name, hero, about, skills, experience, education, contact…
  projects/*.md      ← one file per project
templates/           ← Jinja2 HTML templates
assets/              ← CSS, JS, fonts, images, files (copied as-is)
manage.py            ← build / serve / new / list
tests/               ← pytest tests for manage.py
_site/               ← generated output (don't edit, it's rebuilt every time)
```

## Setup (once)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # site dependencies plus pytest and ruff
```

`requirements.txt` holds only what the build needs; `requirements-dev.txt` adds the test and
lint tools.

## Everyday commands

```bash
python manage.py serve            # http://localhost:8000, rebuilds when you save a file
python manage.py new "My Project" # asks a few questions, creates content/projects/my-project.md
python manage.py list             # shows projects in the order they appear
python manage.py build            # writes the final site into _site/
python manage.py build --strict   # same, but fails on any warning (used in CI)
python manage.py serve --drafts   # preview including projects marked draft: true
```

Each build prints `!` warnings for missing image/CV files and leftover placeholder text
(e.g. "Describe the problem", "yourprofile"), non-http(s) links, and images referenced in a
project page that don't exist under `assets/`. Fix them before deploying.

`--strict` turns every warning into an error and also makes templates fail on undefined
variables. The build writes into a temporary folder and only replaces `_site/` when it succeeds,
so a failed build never leaves a half-written site.

## Tests and linting

```bash
python -m pytest     # tests in tests/
ruff check .         # lint (settings in pyproject.toml)
```

## Adding a project

1. Run `python manage.py new "Project Name"`, or copy any file in `content/projects/`.
2. Fill in the front matter:

   ```yaml
   ---
   title: Project Name
   category: Backend Engineering   # used for the filter buttons
   summary: One sentence shown on the card.
   stack: [Python, Flask, PostgreSQL]
   featured: true                  # featured projects are listed first and get a badge
   status: Ongoing                 # optional badge
   date: 2026-01-15                # newer projects are listed first
   image: images/projects/project-name.png   # put the file in assets/images/projects/
   image_alt: What the image actually shows   # used as alt text
   repo: https://github.com/…
   demo: https://…
   links:                          # optional extra labelled links
     - label: Hosts this site
       url: https://…
   order: 0                        # optional: higher numbers are listed earlier
   draft: false                    # true hides the project from the site
   ---
   ```

3. Anything you write below the second `---` (Markdown) becomes a **case-study page** at
   `/projects/<name>/`, linked from the card. Leave it empty and you get just the card.
   `new` scaffolds the standard sections (Overview, Problem or motivation, What I worked on,
   Technical implementation, Challenges and problem-solving, Lessons learned, Project status).
   Delete any you have nothing real to say in.

Screenshots look best at 16:9 (e.g. 1280×720). To show an image inside a case study, put it
in `assets/images/projects/` and reference it relative to the page:
`![Alt text](../../assets/images/projects/name.png)`. The build warns if the file is missing.

## Editing everything else

Open `content/site.yaml`. Each section (about, skills, lessons, experience, education,
certifications, achievements, leadership, affiliations, learning, contact) is optional: delete it and it disappears from
the page and the nav. Lessons and achievements can point at projects by file name
(e.g. `projects: [devworld]`) and become links. The build warns if a name doesn't match.
An achievement can also take a `url:` (e.g. a merged pull request), which makes its title a link.
`leadership:` is a list of entries with `role`, `organization`, `location`, `dates` and
`points`.
Social links with an empty `url` are not shown.
Set `url:` to the live address (`https://mainaben.tech`) so the 404 page links
correctly, social previews get an image, and a `sitemap.xml` is generated.
To offer a CV download, put the PDF in `assets/files/` and set `hero.resume: files/YourCV.pdf`.

## Fonts

Inter and Space Grotesk are self-hosted from `assets/fonts/` (variable WOFF2, Latin subset,
declared in `assets/css/fonts.css`), so pages make no requests to Google Fonts. Their SIL Open
Font Licences sit next to the files.

## Deploying

This folder sits inside the Git repository (`portfolio/resume_website/`). GitHub only runs
workflows from the repository root, so the workflow is at `portfolio/.github/workflows/deploy.yml`.

1. **test** (GitHub-hosted runner, on every push, pull request and manual run): installs
   `requirements-dev.txt`, runs `ruff check .`, `python -m pytest` and
   `python manage.py build --strict`, then uploads `_site/` as an artifact.
2. **deploy** (my self-hosted runner, only on `main`, only if **test** passed): downloads that
   artifact and copies it with `rsync` over SSH to both web servers, into `/var/www/portfolio`.

The deploy job expects, on the self-hosted runner:

- the private key at `~/.ssh/portfolio_deploy` (its public key in the `portfolio-deploy` user's
  `authorized_keys` on each web server);
- both servers' host keys in `~/.ssh/known_hosts` (host key checking is strict);
- `/var/www/portfolio` writable by `portfolio-deploy` on each server.

The deploy user, path and hosts are set in the `env:` block of the deploy job. Because the
build is strict, a missing image or CV file blocks deployment until it is fixed.
