---
title: CivicLens – Data Layer for a Civic Information Project
category: Data & Backend
summary: >-
  A team project that helps Rwandan citizens find the right government procedure from a
  plain-language question. My part was the data layer: collecting, normalising, and
  searching official procedure data.
stack: [Python, Flask, JSON, Web scraping, Unit testing]
featured: false
order: 20
status: Prototype
date: 2026-08-27
image: ""
repo: ""
demo: "https://civic-lens-1-hn09.onrender.com/index.html"
---

## Overview

CivicLens is a citizen-service navigator for Rwanda. Someone describes what they want to do
("I want to open a restaurant") and the app points them to the relevant official procedures,
documents, and laws. It is a guidance tool: it doesn't submit applications, and when no
procedure matches it says so. It reached the working-prototype stage in August 2026.

## Problem or motivation

Government procedures are spread across several portals and written in legal language. To
open a business, for example, you need to know that the Rwanda Development Board handles it
and then pick the right procedure out of more than a hundred. That only works if the
underlying data is complete, consistent, and searchable, which is the part I worked on.

## What I worked on

I contributed the **data layer** in a collaborative project. Other team members worked on
other parts of the application, including the front end.

- **Data collection.** A crawler script that pulls business-procedure records from the Rwanda
  Development Board's public procedures site and saves them as a local JSON dataset. The
  dataset covers 118 procedures, each with its steps, requirements, and related laws.
- **Normalisation.** Code that turns raw requirement and law entries into a consistent shape,
  so the rest of the app doesn't have to handle each source's quirks.
- **`RDBService`.** The service the application uses to load procedures, search them, and get
  a procedure's steps, requirements, laws, costs, timeframes, and contacts.
- **Query matching and tests.** I also worked on the service that matches a citizen's
  question to procedures from this dataset, and on its unit tests.

## Technical implementation

The data layer is plain Python with no database. The crawled dataset is a JSON file that
`RDBService` loads and searches. Keeping the data in one normalised form meant the matching
logic, the API routes, and the optional AI explanation layer all worked from the same records,
so AI output never replaced the official procedure data as the source of truth.

## Lessons learned

- The rest of the app depends on the data's structure, so getting that right early saves
  rework everywhere else.
- Data from real-world sources is inconsistent, and normalising it is most of the work.
- Owning one component of a team project means designing a clear interface that others can
  build on without knowing its internals.

## Project status

Working prototype from August 2026, hosted on Render. It runs on a free tier, so the first
load can take a little while as the app wakes up. My contribution covers the data layer and
related backend services, not the whole application.
