"""
Generate synthetic California water-quality data for the Safety Score MVP.

Outputs to ./data/:
  - water_systems.csv     one row per water utility
  - zip_to_system.csv     ZIP -> system_id (a ZIP can map to multiple systems)
  - contaminants.csv      reference table: MCL, units, plain-English health effect
  - samples.csv           24 months of monthly sample readings per system+contaminant
  - violations.csv        SDWIS-style violation events

Realism notes (loosely modeled on real CA patterns):
  - Central Valley groundwater systems trend high on nitrate and arsenic.
  - Bakersfield/Kern systems have 1,2,3-TCP legacy issues.
  - Coastal/large-utility systems (SF, LA, SD) are mostly clean, occasional TTHM.
"""

from __future__ import annotations

import os
from datetime import date
from dataclasses import dataclass

import numpy as np
import pandas as pd

OUT_DIR = os.path.join(os.path.dirname(__file__), "data")
RNG = np.random.default_rng(42)


# ---------- reference: contaminants and their MCLs ----------
# MCL = federal/state Maximum Contaminant Level. Units vary; we keep the unit
# column explicit so the app can display them correctly.
CONTAMINANTS = [
    # name,         mcl,       unit,    category,         plain-English health effect
    ("Nitrate",      10.0,    "mg/L",   "Agricultural",
     "High levels are dangerous for infants (blue-baby syndrome) and pregnant women."),
    ("Arsenic",       0.010,  "mg/L",   "Naturally occurring",
     "Long-term exposure raises cancer and cardiovascular risk."),
    ("Lead",          0.015,  "mg/L",   "Plumbing",
     "No safe level for children; affects brain development."),
    ("TTHM",          0.080,  "mg/L",   "Disinfection byproduct",
     "Formed when chlorine reacts with organics; long-term cancer risk."),
    ("HAA5",          0.060,  "mg/L",   "Disinfection byproduct",
     "Disinfection byproduct linked to long-term cancer risk."),
    ("1,2,3-TCP",     0.000005, "mg/L", "Industrial/agricultural",
     "Legacy soil fumigant; classified as a likely human carcinogen."),
    ("Uranium",      30.0,    "ug/L",   "Naturally occurring",
     "Long-term exposure can damage kidneys; also a low-level radiation source."),
    ("Chromium-6",    0.010,  "mg/L",   "Industrial",
     "Linked to cancer when ingested over many years."),
]

CONTAMINANT_NAMES = [c[0] for c in CONTAMINANTS]


# ---------- water systems ----------
@dataclass
class System:
    system_id: str
    name: str
    county: str
    population: int
    source_type: str    # 'Groundwater' or 'Surface water'
    risk_profile: str   # 'central_valley_high', 'central_valley_moderate', 'urban_clean'


SYSTEMS: list[System] = [
    # Central Valley — higher-risk groundwater systems
    System("CA1010001", "City of Fresno Water Division",      "Fresno",  540000, "Groundwater",   "central_valley_high"),
    System("CA1010002", "Clovis Public Utilities",             "Fresno",  120000, "Groundwater",   "central_valley_moderate"),
    System("CA1010003", "Selma Water Department",              "Fresno",   25000, "Groundwater",   "central_valley_high"),
    System("CA1510001", "City of Bakersfield Water Resources", "Kern",    400000, "Groundwater",   "central_valley_high"),
    System("CA1510002", "California Water Service - Bakersfield","Kern",  170000, "Groundwater",   "central_valley_high"),
    System("CA1510003", "Arvin Community Services District",   "Kern",    20000, "Groundwater",   "central_valley_high"),
    System("CA5410001", "City of Visalia Water",               "Tulare",  140000, "Groundwater",   "central_valley_moderate"),
    System("CA5410002", "City of Tulare Public Works",         "Tulare",   70000, "Groundwater",   "central_valley_high"),
    System("CA5410003", "Porterville Water Department",        "Tulare",   62000, "Groundwater",   "central_valley_moderate"),
    System("CA5010001", "Modesto Irrigation District (Domestic)","Stanislaus", 220000, "Surface water", "central_valley_moderate"),
    # Urban / surface-water systems — generally cleaner
    System("CA3810001", "San Francisco PUC (Hetch Hetchy)",    "San Francisco", 880000, "Surface water", "urban_clean"),
    System("CA1910001", "LADWP",                                "Los Angeles",   4000000, "Surface water", "urban_clean"),
    System("CA3710001", "City of San Diego Public Utilities",  "San Diego", 1380000, "Surface water", "urban_clean"),
]


# ZIP -> system_id mapping (a ZIP can hit more than one).
ZIP_MAP = [
    # Fresno area
    ("93701", "CA1010001"), ("93702", "CA1010001"), ("93703", "CA1010001"),
    ("93706", "CA1010001"), ("93710", "CA1010001"), ("93720", "CA1010001"),
    ("93611", "CA1010002"), ("93612", "CA1010002"), ("93619", "CA1010002"),
    ("93662", "CA1010003"),
    # Bakersfield / Kern
    ("93301", "CA1510001"), ("93304", "CA1510001"), ("93305", "CA1510001"),
    ("93306", "CA1510002"), ("93308", "CA1510002"), ("93309", "CA1510001"),
    ("93311", "CA1510002"), ("93313", "CA1510002"),
    ("93203", "CA1510003"),
    # Tulare county
    ("93291", "CA5410001"), ("93292", "CA5410001"),
    ("93274", "CA5410002"), ("93275", "CA5410002"),
    ("93257", "CA5410003"),
    # Stanislaus
    ("95350", "CA5010001"), ("95351", "CA5010001"), ("95354", "CA5010001"),
    # SF
    ("94102", "CA3810001"), ("94103", "CA3810001"), ("94110", "CA3810001"),
    # LA
    ("90001", "CA1910001"), ("90012", "CA1910001"), ("90028", "CA1910001"),
    ("90210", "CA1910001"),
    # SD
    ("92101", "CA3710001"), ("92103", "CA3710001"), ("92113", "CA3710001"),
]


# Per-risk-profile, per-contaminant sampling parameters.
# Each entry is (mean_fraction_of_mcl, noise_sigma_fraction, breach_prob_per_month).
# - mean is expressed as a fraction of the MCL so values stay realistic
# - breach_prob is the chance any given monthly sample exceeds the MCL
PROFILES = {
    "central_valley_high": {
        "Nitrate":     (0.85, 0.25, 0.20),
        "Arsenic":     (0.70, 0.30, 0.15),
        "Lead":        (0.20, 0.15, 0.02),
        "TTHM":        (0.55, 0.20, 0.05),
        "HAA5":        (0.50, 0.20, 0.04),
        "1,2,3-TCP":   (1.20, 0.50, 0.30),  # legacy contamination, often above MCL
        "Uranium":     (0.40, 0.20, 0.03),
        "Chromium-6":  (0.30, 0.20, 0.02),
    },
    "central_valley_moderate": {
        "Nitrate":     (0.55, 0.20, 0.04),
        "Arsenic":     (0.45, 0.20, 0.03),
        "Lead":        (0.15, 0.10, 0.01),
        "TTHM":        (0.45, 0.15, 0.02),
        "HAA5":        (0.40, 0.15, 0.02),
        "1,2,3-TCP":   (0.30, 0.30, 0.02),
        "Uranium":     (0.25, 0.15, 0.01),
        "Chromium-6":  (0.20, 0.15, 0.01),
    },
    "urban_clean": {
        "Nitrate":     (0.10, 0.05, 0.00),
        "Arsenic":     (0.15, 0.10, 0.00),
        "Lead":        (0.10, 0.10, 0.01),
        "TTHM":        (0.55, 0.20, 0.04),  # surface-water systems still have DBPs
        "HAA5":        (0.45, 0.20, 0.02),
        "1,2,3-TCP":   (0.05, 0.05, 0.00),
        "Uranium":     (0.10, 0.05, 0.00),
        "Chromium-6":  (0.10, 0.05, 0.00),
    },
}


def generate_samples() -> pd.DataFrame:
    """24 months of monthly samples per (system, contaminant)."""
    months = pd.date_range(end=pd.Timestamp(date(2026, 4, 1)), periods=24, freq="MS")
    mcl_lookup = {c[0]: c[1] for c in CONTAMINANTS}
    unit_lookup = {c[0]: c[2] for c in CONTAMINANTS}

    rows = []
    for sys in SYSTEMS:
        params = PROFILES[sys.risk_profile]
        for contaminant, (mean_frac, sigma_frac, breach_p) in params.items():
            mcl = mcl_lookup[contaminant]
            unit = unit_lookup[contaminant]
            # Slow drift over 24 months so trends look real, not flat noise.
            drift = RNG.normal(0, mean_frac * 0.05, size=len(months)).cumsum()
            base = np.clip(mean_frac + drift, 0.01, None)
            noise = RNG.normal(0, sigma_frac, size=len(months))
            values_frac = np.clip(base + noise, 0.0, None)

            # Inject occasional MCL breaches.
            breaches = RNG.random(len(months)) < breach_p
            values_frac[breaches] = np.maximum(
                values_frac[breaches],
                RNG.uniform(1.05, 1.8, size=breaches.sum()),
            )

            values = values_frac * mcl
            for m, v in zip(months, values):
                rows.append({
                    "system_id": sys.system_id,
                    "contaminant": contaminant,
                    "sample_date": m.date().isoformat(),
                    "value": round(float(v), 6),
                    "unit": unit,
                    "mcl": mcl,
                    "exceeds_mcl": bool(v > mcl),
                })
    return pd.DataFrame(rows)


def generate_violations(samples: pd.DataFrame) -> pd.DataFrame:
    """Promote a subset of MCL exceedances into formal violation events."""
    breaches = samples[samples["exceeds_mcl"]].copy()
    # Sample roughly 35% of breaches as formal violations (real ones require
    # confirmation samples + averaging windows).
    keep = RNG.random(len(breaches)) < 0.35
    v = breaches[keep].copy().reset_index(drop=True)

    severities = RNG.choice(
        ["Tier 1 - Acute", "Tier 2 - Non-acute", "Tier 3 - Monitoring"],
        size=len(v),
        p=[0.10, 0.55, 0.35],
    )
    statuses = RNG.choice(["Open", "Resolved", "Returned to Compliance"], size=len(v), p=[0.20, 0.55, 0.25])

    v["severity"] = severities
    v["status"] = statuses
    v["violation_date"] = v["sample_date"]
    v["description"] = [
        f"{row.contaminant} measured at {row.value} {row.unit} (MCL {row.mcl} {row.unit})."
        for row in v.itertuples()
    ]
    return v[["system_id", "violation_date", "contaminant", "severity", "status", "description"]]


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    systems_df = pd.DataFrame([s.__dict__ for s in SYSTEMS])
    systems_df.to_csv(os.path.join(OUT_DIR, "water_systems.csv"), index=False)

    zip_df = pd.DataFrame(ZIP_MAP, columns=["zip_code", "system_id"])
    zip_df = zip_df.merge(systems_df[["system_id", "county"]], on="system_id")
    zip_df.to_csv(os.path.join(OUT_DIR, "zip_to_system.csv"), index=False)

    contaminants_df = pd.DataFrame(
        CONTAMINANTS,
        columns=["contaminant", "mcl", "unit", "category", "health_effect"],
    )
    contaminants_df.to_csv(os.path.join(OUT_DIR, "contaminants.csv"), index=False)

    samples_df = generate_samples()
    samples_df.to_csv(os.path.join(OUT_DIR, "samples.csv"), index=False)

    violations_df = generate_violations(samples_df)
    violations_df.to_csv(os.path.join(OUT_DIR, "violations.csv"), index=False)

    print(f"Wrote {len(systems_df)} systems, {len(zip_df)} ZIP rows, "
          f"{len(samples_df)} samples, {len(violations_df)} violations "
          f"to {OUT_DIR}")


if __name__ == "__main__":
    main()
