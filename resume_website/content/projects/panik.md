---
title: Panik – IoT Emergency Alert Prototype
category: IoT & Embedded Systems
summary: >-
  A discreet panic button for drivers: an ESP8266 device that sends a silent alert to a
  Flask server and a live police console. Co-developed in a two-person team over five weeks,
  it won the Research Showcase at the IEEE Africa Research Paper Workshop in November 2026.
stack: [ESP8266, Arduino C++, Python, Flask, SQLite, JavaScript, Leaflet]
featured: true
order: 50
status: Prototype
date: 2026-11-13
image: ""            # no photo: permission to publish the prototype photos has not been given
repo: ""             # the team repo is private; when it is public, set: https://github.com/Nzizadenilson/Panik
demo: ""
---

## Overview

Panik is a working prototype of a discreet emergency button for taxi and e-hailing drivers.
One press silently sends the vehicle's identifier and location to a police console over
Wi-Fi. Pressing again raises the urgency level, and holding the button for five seconds
sends only a *cancel request*: the alert stays open until the police confirm the driver is
safe, so a driver forced to cancel is still protected.

It was a two-person team project with Denilson Nziza, supervised by Julius Kanneh, built
over about five weeks. It is a prototype built for a research showcase, not a deployed emergency service.

## Problem or motivation

During a robbery or carjacking, a driver can't safely reach for a phone and call for help.
Vehicle trackers show where a car is, but not that the driver is in danger. We designed
Panik around one requirement: raising the alarm must not be visible to the attacker.

## The system (team effort)

This section, *Technical implementation*, and *Challenges* below describe what the team
built together. They are not a list of things I built on my own. The system has four parts:

- **Device firmware** for a NodeMCU ESP8266, handling button presses, alert levels, the
  cancel hold, heartbeats, and Wi-Fi reconnection.
- **A Flask server with SQLite** that receives alerts, tracks each incident's state, and
  serves the web pages.
- **A browser-based police console** with a live map, tabs for active, dispatched, cancelled,
  and closed incidents, alert sounds, and a "lost contact" warning when a device goes silent.
- **A field-officer tracking page** opened through a shareable link, plus a phone-based
  backup button.

## My contribution

I worked alongside my teammate, Denilson Nziza, throughout the development of Panik. Our
shared work included:

- developing the ESP8266 firmware,
- working on the Flask server and its API,
- testing the hardware and troubleshooting connectivity problems, and
- integrating the device, server, and police console into one working system.

These were shared efforts, and I don't claim sole ownership of any individual component.

## Technical implementation

The ESP8266 posts JSON to the Flask API. The server validates each request, stores state in
SQLite, and the console polls it every two seconds. An incident moves through
*new → accepted → dispatched → closed*, and only the police console can close it. Maps use
Leaflet with OpenStreetMap tiles, and routes are snapped to roads with the public OSRM
service.

## Challenges and problem-solving

As a team, most of our engineering went into working around constraints:

- **No budget, borrowed hardware.** All parts came from the ALU Robotics Club, so the design
  had to fit what the club had: an ESP8266 instead of the planned ESP32, mounted on a Menya
  IoT kit with fixed button and LED modules. The firmware detects at start-up whether the
  button reads HIGH or LOW when idle, so either wiring works.
- **No GPS module.** The kits didn't include one and we couldn't buy one. The laptop running
  the server became a location beacon: a browser page sends its position, or a point set by
  hand on the map, and the server attaches it to the device's alerts. That's only accurate to
  about 1.5 km, and we say so in the report. The firmware keeps a hook for a real GPS module.
- **Unreliable hostel Wi-Fi.** The board sometimes got a `169.254.x.x` address, meaning the
  router never assigned it an IP, and couldn't reach the server. The firmware treats that as
  "not connected" and retries, can fall back to a phone hotspot, and picks the right server
  address for whichever network it joins.
- **Browser location rules.** Phone GPS only works on HTTPS or `localhost`, so the beacon
  page runs on the laptop itself, and Firefox was needed because Chromium-based browsers on
  Linux usually couldn't determine a location.

## Lessons learned

- Hardware and software have to be designed as one system. A pin map, an IP address, or a
  missing module changes the software design.
- In IoT work, connectivity is something to design for, not something to assume.
- Being honest about limits (1.5 km accuracy, no GPS, local network only) made the demo more
  credible.
- With two people and five weeks, coordinating tasks closely and keeping the interface
  between the device and the server stable mattered as much as the code.

## Recognition

Panik won the **Research Showcase at the IEEE Africa Research Paper Workshop** in November 2026. It received the highest evaluations
in Problem Definition and in Demo & Presentation, and one judge awarded the demonstration a
Distinction.

## Project status

Prototype. Next steps would be a real GPS module, hosting with HTTPS, and a pilot. The team
studied the problem in Kenya and would like to pilot there.
