---
title: Linux Server Infrastructure & Web Hosting Lab
category: Systems & Infrastructure
summary: >-
  A hands-on lab of three Ubuntu servers: an HAProxy load balancer in front of two Nginx web
  servers. I use it to learn DNS, HTTPS certificates, reverse proxying, and troubleshooting.
stack: [Ubuntu Linux, HAProxy, Nginx, DNS, Let's Encrypt, SSH, Bash]
featured: true
order: 60
status: Ongoing
image: ""             # a diagram or terminal screenshot would work well here
repo: ""
demo: ""
# Sites served through this lab. Never link raw IPs, the HAProxy stats page, or admin pages.
links:
  - { label: Hosts DevWorld, url: "https://devworld.mainaben.tech" }
  - { label: Hosts this site, url: "https://mainaben.tech" }
---

## Overview

This is a practical lab for learning how web infrastructure fits together. It has three
Ubuntu servers:

| Host | Role |
|---|---|
| `7142-lb-01` | HAProxy load balancer, the entry point for incoming traffic |
| `7142-web-01` | Web server running Nginx |
| `7142-web-02` | Web server running Nginx |

The web servers ran Ubuntu 20.04.6 LTS. It is a learning environment, not a production
platform.

## Problem or motivation

Most tutorials stop once an app runs on `localhost`. I wanted to see what happens after
that: how a domain name reaches a server, how one entry point spreads requests across several
machines, how HTTPS is set up, and what to check when part of that chain breaks.

## What I worked on

**Configured:**

- HAProxy on `lb-01`, forwarding incoming requests to the two web servers.
- Nginx on `web-01` and `web-02`, serving content and acting as a reverse proxy for
  applications. The lab hosts my [DevWorld](../devworld/) Flask app
  ([devworld.mainaben.tech](https://devworld.mainaben.tech)) and this portfolio
  ([mainaben.tech](https://mainaben.tech)).
- Domain and subdomain records pointing at the infrastructure.
- HTTPS certificates from Let's Encrypt, issued with Certbot.
- Server administration over SSH, with Bash for repetitive tasks.

**Still in progress:**

- Firewall rules, access control, and general hardening.
- Monitoring, so I find problems before a user does.
- Testing what actually happens when one web server goes down. I haven't tested failover
  yet, so I don't claim high availability.

## Technical implementation

A request goes through several layers: DNS resolves the domain to the load balancer, HAProxy
picks one of the two web servers, Nginx on that server either serves the content or proxies
it to an application server such as Gunicorn, and the response travels back the same way.
Each layer has its own configuration, logs, and failure modes, and working through them one
by one is the main skill the lab has taught me.

## Challenges and problem-solving

- **Finding which layer failed.** When a site doesn't load, the cause can be DNS, HAProxy,
  Nginx, the application, or a certificate. I check them in order (does the name resolve,
  is the service running, is it listening where the next layer expects, what do the logs say)
  instead of restarting things and hoping.
- **Port mismatches between layers.** Deploying DevWorld gave me a `502 Bad Gateway` because
  Nginx and the application server disagreed on a port. The full story is in the
  [DevWorld case study](../devworld/).
- **Certificates and domains.** HTTPS only works when DNS, the server name in the
  configuration, and the certificate all match, so a mistake in any one shows up as a
  browser error.

## Lessons learned

- A load balancer spreads requests across servers. That improves resilience only if the
  servers are kept consistent and failures are actually tested.
- Reverse proxies, application servers, and web servers each do a separate job, and knowing
  which one owns a problem saves a lot of time.
- DNS is the first link in the chain and is easy to forget when debugging.
- TLS certificates are part of the infrastructure and need managing and renewing.
- Configuration, security, and monitoring are ongoing work, not one-time setup.

## Project status

Ongoing. The basic topology is set up and serving applications, and hardening, monitoring,
and failure testing come next.
