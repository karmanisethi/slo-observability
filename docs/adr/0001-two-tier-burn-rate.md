# 0001: Two-tier burn-rate alerting

**Status:** Accepted, built (26 Sep 2026)

## Context
The SLO is 99.9% availability over 28 days. The Google SRE workbook suggests three alert tiers (fast, medium, slow). I wanted an alert setup I can explain fully and defend, without tiers I can't justify for one small service.

## Decision
Two tiers, each needing a long AND a short window to be over the threshold:
- **Fast burn (page):** error ratio over 14.4x budget on 1h and 5m, `for: 2m`. At 14.4x, about 2% of the 28-day budget is gone in one hour.
- **Slow burn (ticket):** over 1x budget on 3d and 6h, `for: 1h`. On track to use the whole budget in 28 days.
- **Latency (page):** P95 over 0.5s for 5m.

The medium tier (6x on 6h) was dropped.

## Consequences
- Fewer rules to reason about.
- A medium-speed burn is caught later by the slow ticket, not by a page.
- The short window lets alerts clear quickly after recovery. The long window stops short spikes from paging.

## Evidence
- Fast burn: alert after 3m27s, cleared 5m31s after the fault stopped (28 Nov).
- Slow burn: ticket after 1h21m46s, no page (8 Dec).
- During the slow burn the 5m line touched about 14.7x while the 1h line stayed at or under 10x, so nothing paged. A 5m-only rule would have paged on noise (P2-fault-05b).
