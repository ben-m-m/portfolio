---
title: DevWorld – GitHub Analytics Web App
category: Backend Development
summary: >-
  A Flask application that turns a public GitHub profile into a repository analytics
  dashboard with optional AI-written repository reviews. I built it and deployed it on
  Ubuntu behind Nginx and Gunicorn.
stack: [Python, Flask, GitHub REST API, Chart.js, Gunicorn, Nginx, Ubuntu]
featured: true
order: 70
status: ""            # set to "Live" once a public link is added below
date: 2026-08-02
image: ""             # add a real screenshot at assets/images/projects/devworld.png
repo: ""
demo: ""
---

## Overview

DevWorld takes a GitHub username and builds a dashboard from that account's public data:
profile details, repository counts, stars, forks, language distribution, and the most active
and largest repositories. Each repository can also be sent for an AI-generated engineering
review. I built it on my own for ALU's *Playing Around With APIs* assessment in July and
August 2026.

## Problem or motivation

GitHub shows a list of repositories, but it doesn't summarise them. I wanted a way to see
what a profile adds up to (languages, activity, which projects are maintained), and I wanted
a project that made me work with an external API, process its data on the server, and then
deploy the result properly.

## What I worked on

All of it: the Flask application, the services that call external APIs, the dashboard front
end, and the deployment.

- **GitHub service.** A small wrapper around the GitHub REST API using a shared
  `requests.Session`, with timeouts and error handling so a bad username or a failed request
  shows a message instead of crashing the page.
- **Analytics service.** Aggregates repository data into totals, language breakdowns,
  rankings, and activity figures that the templates and charts use.
- **Dashboard.** Jinja templates with Chart.js charts, plus client-side search, language
  filtering, and twelve sort orders.
- **AI review.** Sends a repository's metadata to a model through the Groq API and renders the
  returned review as Markdown. I first used Google's Gemini API and switched to Groq during
  development. The analytics still work when the AI service is unavailable.
- **Structure.** Flask blueprints separate the GitHub routes from the AI routes, and
  configuration comes from environment variables rather than being hard-coded.

## Technical implementation

The app runs under **Gunicorn** on **Ubuntu**, with **Nginx** in front as a reverse proxy.
Nginx accepts incoming HTTP requests and forwards them to Gunicorn on a local port, and
Gunicorn runs the Flask application. It was deployed on the servers in my
[Linux infrastructure lab](../linux-infrastructure-lab/).

## Challenges and problem-solving

**502 Bad Gateway after deployment.** Once deployed, the site returned `502 Bad Gateway`. A
502 comes from the proxy: Nginx was running, but it couldn't get a valid response from the
application behind it. The Flask code wasn't the problem. Nginx was forwarding to one port
while Gunicorn was listening on another.

Finding it meant checking each layer in turn instead of changing application code:

1. Is the application process running?
2. Which port is it actually listening on (a tool such as `ss -tlnp` shows this)?
3. Which port does the Nginx reverse-proxy configuration forward to?

Once the two ports matched, the site responded normally.

**Known limitation.** The GitHub service fetches up to 100 repositories per user and doesn't
paginate, so very large accounts are only partly analysed.

## Lessons learned

- An application server and a reverse proxy are separate processes that have to agree on how
  they reach each other. A 502 usually means that agreement is broken.
- Logs, listening ports, and configuration files tell you more than the error page does.
- Code that works with `flask run` on a laptop still has to be configured as a service before
  it runs reliably on a server.
- External APIs fail and rate-limit, so timeouts and fallbacks are part of the feature.

## Project status

Built and deployed in August 2026. I haven't added a public link here yet.
