# Portfolio

My personal portfolio. A small Python static-site generator turns YAML and Markdown into
plain HTML that GitHub Pages hosts for free.

```
content/
  site.yaml          ← name, hero, about, skills, experience, education, contact…
  projects/*.md      ← one file per project
templates/           ← Jinja2 HTML templates
assets/              ← CSS, JS, images, files (copied as-is)
manage.py            ← build / serve / new / list
_site/               ← generated output (don't edit, it's rebuilt every time)
```

## Setup (once)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Everyday commands

```bash
python manage.py serve            # http://localhost:8000, rebuilds when you save a file
python manage.py new "My Project" # asks a few questions, creates content/projects/my-project.md
python manage.py list             # shows projects in the order they appear
python manage.py build            # writes the final site into _site/
python manage.py serve --drafts   # preview including projects marked draft: true
```

Each build prints `!` warnings for missing image/CV files and leftover placeholder text
(e.g. "Describe the problem", "yourprofile"). Fix them before deploying.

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
   order: 0                        # optional: higher numbers are listed earlier
   draft: false                    # true hides the project from the site
   ---
   ```

3. Anything you write below the second `---` (Markdown) becomes a **case-study page** at
   `/projects/<name>/`, linked from the card. Leave it empty and you get just the card.
   `new` scaffolds the standard sections (Overview, Problem or motivation, What I worked on,
   Technical implementation, Challenges and problem-solving, Lessons learned, Project status).
   Delete any you have nothing real to say in.

Screenshots look best at 16:9 (e.g. 1280×720).

## Editing everything else

Open `content/site.yaml`. Each section (about, skills, lessons, experience, education,
achievements, affiliations, learning, contact) is optional: delete it and it disappears from
the page and the nav. Lessons and achievements can point at projects by file name
(e.g. `projects: [devworld]`) and become links. The build warns if a name doesn't match.
Social links with an empty `url` are not shown.
Set `url:` to the live address (e.g. `https://ben-m-m.github.io/portfolio`) so the 404 page links
correctly, social previews get an image, and a `sitemap.xml` is generated.
To offer a CV download, put the PDF in `assets/files/` and set `hero.resume: files/YourCV.pdf`.

## Deploying to GitHub Pages

This folder sits inside the Git repository (`portfolio/resume_website/`). GitHub only runs
workflows from the repository root, so the workflow is at `portfolio/.github/workflows/deploy.yml`
and builds from this folder.

1. Push the repository (branch `main`).
2. On GitHub, open **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Every push to `main` builds the site and publishes `_site/`.
4. Once you know the public address, set `url:` in `content/site.yaml`.
