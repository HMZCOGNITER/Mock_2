# California Water Trust — Refined Brief

## The Problem (in plain English)

California's tap water is, on paper, among the safest in the world. But that fact doesn't reach the people who need it most.

In rural and underserved communities — especially across the **Central Valley** (Fresno, Bakersfield, Tulare, Kern County) — many residents simply don't trust what comes out of their tap. The reasons are real:

- **History of contamination.** Some Central Valley wells genuinely have had nitrate, arsenic, or pesticide issues. Trust, once broken, is slow to return.
- **Information is buried.** Water districts publish "Consumer Confidence Reports" (CCRs), but they're long PDFs full of jargon like *"MCL exceedance for TTHM at 0.082 mg/L."* Almost no one reads them.
- **No real-time signal.** If a pipe breaks or a contaminant spikes today, residents usually find out days later, if at all.

**The cost of this trust gap is concrete:** families spend **$500–$1,500 per year** on bottled water — a regressive tax on the households that can least afford it, while also generating plastic waste.

## The Challenge

Build a tool that **closes the trust gap** by turning dense municipal water data into something a normal person can act on in 5 seconds.

The core idea: a user types in their **California ZIP code** and gets back a simple, real-time **Safety Score** for their tap water — plus a plain-language explanation of what's in it and whether they should be concerned.

## What "good" looks like

A working MVP should answer three questions for any California ZIP:

1. **Is my water safe right now?** → A single Safety Score (e.g., 0–100, or a green / yellow / red signal).
2. **Why that score?** → A short, human-readable breakdown: which contaminants were tested, which are within limits, which (if any) are not.
3. **What should I do?** → A clear recommendation: drink normally, use a filter, or boil/avoid.

## Suggested data sources

- **EPA Safe Drinking Water Information System (SDWIS)** — violation history per water system.
- **California State Water Resources Control Board** — CCR data and water system boundaries.
- **USGS Water Quality Portal** — sampling data.
- **ZIP → water system mapping** — needed because water districts don't align cleanly with ZIPs.

(For the hackathon, mocked or cached data is fine — the demo matters more than live API plumbing.)

## Stretch goals (only if time allows)

- **Bottled-water savings calculator:** "Switching to filtered tap saves your household ~$X/year."
- **Historical trend:** has this ZIP's score been improving or declining?
- **Alerts:** notify when a new violation is reported for the user's water system.
- **Spanish-language UI** (large share of Central Valley residents are Spanish-speaking).

## Why this matters

This isn't just a data-viz project — it's a public-health and environmental-justice tool. The communities most affected by water distrust are the same ones with the least time to read 40-page PDFs. A working Safety Score app turns a bureaucratic data dump into something that actually changes behavior.
