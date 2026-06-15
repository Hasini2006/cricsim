#!/usr/bin/env python3
"""
CricSim Data Pipeline — Preprocessing Script (v2)

Generates 4-level probability distributions from real IPL ball-by-ball data:
  1. global          — all balls (always available, highest N)
  2. venue           — per venue (used when >= MIN_SAMPLE_SIZE balls in that phase)
  3. team            — per batting team (always sufficient N for all 14 teams)
  4. venue_team      — per (venue, batting_team) pair (used when >= MIN_SAMPLE_SIZE)

Usage:
    python scripts/preprocess.py [--deliveries PATH] [--matches PATH]

Output:
    data/processed/probabilities.json   — runtime distributions (all 4 levels)
    data/versioned/model_v1.json        — versioned artifact with metadata
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict

import numpy as np
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = REPO_ROOT / "data" / "raw"
DATA_PROCESSED = REPO_ROOT / "data" / "processed"
DATA_VERSIONED = REPO_ROOT / "data" / "versioned"

OUTCOMES = ["0", "1", "2", "3", "4", "6", "W"]

# Minimum balls in a phase for a venue/team distribution to be used
# (instead of falling back to global)
MIN_SAMPLE_SIZE = 500

# Team name canonicalisation — fix the "Rising Pune Supergiant/s" split
TEAM_ALIASES: dict[str, str] = {
    "Rising Pune Supergiants": "Rising Pune Supergiant",
}

# ---------------------------------------------------------------------------
# Type definitions
# ---------------------------------------------------------------------------


class PhaseDistribution(TypedDict):
    """Outcome probability dict for one phase."""
    outcomes: list[str]
    weights: list[float]
    sample_size: int


class LevelDistributions(TypedDict):
    powerplay: dict
    middle: dict
    death: dict


# ---------------------------------------------------------------------------
# Outcome classification
# ---------------------------------------------------------------------------

def classify_outcome(batsman_runs: int, is_wicket: bool) -> str:
    """Map a delivery to one of the canonical OUTCOMES labels."""
    if is_wicket:
        return "W"
    if batsman_runs in (0, 1, 2, 3, 4, 6):
        return str(batsman_runs)
    # 5 is extremely rare (overthrow); treat as 4
    return "4"


def phase_of(over: int) -> str:
    """Map 1-indexed over number to phase name."""
    if over <= 6:
        return "powerplay"
    if over <= 15:
        return "middle"
    return "death"


# ---------------------------------------------------------------------------
# Distribution computation
# ---------------------------------------------------------------------------

def compute_distribution(df: pd.DataFrame) -> dict[str, dict]:
    """
    Given a subset of the deliveries DataFrame, compute phase-stratified
    outcome distributions.

    Returns:
        {
          "powerplay": {"0": 0.41, "1": 0.28, ..., "_sample_size": 4200},
          "middle":    {...},
          "death":     {...}
        }
    """
    result: dict[str, dict] = {}

    for phase in ("powerplay", "middle", "death"):
        phase_df = df[df["phase"] == phase]
        n = len(phase_df)

        if n == 0:
            result[phase] = None  # caller will use fallback
            continue

        counts: dict[str, int] = {o: 0 for o in OUTCOMES}
        for outcome in phase_df["outcome"]:
            counts[outcome] = counts.get(outcome, 0) + 1

        total = sum(counts.values())
        # Apply a small Laplace smoothing floor so no outcome has zero probability
        floor_count = max(1, int(total * 0.0001))
        for o in OUTCOMES:
            counts[o] = max(counts[o], floor_count)

        total_smoothed = sum(counts.values())
        dist = {o: round(counts[o] / total_smoothed, 6) for o in OUTCOMES}
        dist["_sample_size"] = n
        result[phase] = dist

    return result


def normalise(dist: dict) -> dict:
    """Ensure outcome probabilities sum to exactly 1.0 (fix floating-point drift)."""
    keys = OUTCOMES
    vals = [dist[k] for k in keys]
    total = sum(vals)
    return {k: round(v / total, 6) for k, v in zip(keys, vals)} | {
        "_sample_size": dist.get("_sample_size", 0)
    }


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def build_probabilities(deliveries_path: Path, matches_path: Path) -> dict:
    """
    Load, clean, join and compute all 4 levels of distributions.
    """
    log.info("Loading deliveries from %s", deliveries_path)
    raw_del = pd.read_csv(deliveries_path, low_memory=False)
    log.info("Loading matches from %s", matches_path)
    raw_mat = pd.read_csv(matches_path, low_memory=False)

    # ---- Clean deliveries -----------------------------------------------
    df = raw_del.copy()
    df.columns = df.columns.str.strip().str.lower().str.replace(" ", "_")

    # Remove super overs; keep only innings 1 and 2
    df = df[(df["is_super_over"] == 0) & (df["inning"].isin([1, 2]))]

    # Drop exact duplicates
    before = len(df)
    df = df.drop_duplicates()
    dropped = before - len(df)
    if dropped:
        log.warning("Dropped %d duplicate delivery rows", dropped)

    # Coerce numeric columns
    for col in ["over", "ball", "batsman_runs", "extra_runs", "total_runs",
                "wide_runs", "bye_runs", "legbye_runs", "noball_runs"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    # Validate over range
    df = df[df["over"].between(1, 20)]

    log.info("Deliveries after cleaning: %d", len(df))

    # ---- Clean matches --------------------------------------------------
    mat = raw_mat.copy()
    mat.columns = mat.columns.str.strip().str.lower().str.replace(" ", "_")

    # Fix team name alias
    for orig, canonical in TEAM_ALIASES.items():
        df["batting_team"] = df["batting_team"].replace(orig, canonical)
        df["bowling_team"] = df["bowling_team"].replace(orig, canonical)
        mat["team1"] = mat["team1"].replace(orig, canonical)
        mat["team2"] = mat["team2"].replace(orig, canonical)
        mat["toss_winner"] = mat["toss_winner"].replace(orig, canonical)
        mat["winner"] = mat["winner"].replace(orig, canonical)

    # ---- Join -----------------------------------------------------------
    merged = df.merge(
        mat[["id", "venue", "city", "season"]],
        left_on="match_id",
        right_on="id",
        how="inner",
    )
    log.info("After joining with matches: %d rows", len(merged))

    # ---- Feature engineering --------------------------------------------
    # Wicket flag: exclude run-outs (no credit to bowler, but batter leaves)
    merged["is_wicket"] = (
        merged["player_dismissed"].notna()
        & (merged["dismissal_kind"].fillna("") != "run out")
    ).astype(int)

    merged["outcome"] = merged.apply(
        lambda r: classify_outcome(r["batsman_runs"], bool(r["is_wicket"])),
        axis=1,
    )
    merged["phase"] = merged["over"].apply(phase_of)

    # ---- Compute distributions ------------------------------------------
    output: dict = {
        "version": "v1",
        "generated_at": datetime.now(tz=timezone.utc).isoformat(),
        "source": "data/raw/deliveries.csv",
        "total_deliveries": len(merged),
        "team_aliases_applied": TEAM_ALIASES,
        "min_sample_size": MIN_SAMPLE_SIZE,
    }

    # Level 1: Global
    log.info("Computing global distributions...")
    global_dist = compute_distribution(merged)
    output["global"] = {
        phase: normalise(d) for phase, d in global_dist.items() if d is not None
    }
    log.info(
        "Global: powerplay=%d middle=%d death=%d",
        output["global"]["powerplay"]["_sample_size"],
        output["global"]["middle"]["_sample_size"],
        output["global"]["death"]["_sample_size"],
    )

    # Level 2: Venue
    log.info("Computing venue distributions...")
    venue_dists: dict[str, dict] = {}
    venues = merged["venue"].dropna().unique()
    venue_counts = {"qualified": 0, "skipped": 0}
    for venue in venues:
        vdf = merged[merged["venue"] == venue]
        vd = compute_distribution(vdf)
        entry: dict = {}
        for phase in ("powerplay", "middle", "death"):
            if vd[phase] is not None and vd[phase]["_sample_size"] >= MIN_SAMPLE_SIZE:
                entry[phase] = normalise(vd[phase])
            else:
                entry[phase] = None  # engine will fall back to global
        if any(v is not None for v in entry.values()):
            venue_dists[venue] = entry
            venue_counts["qualified"] += 1
        else:
            venue_counts["skipped"] += 1
    output["venue"] = venue_dists
    log.info(
        "Venues: %d with sufficient data, %d skipped",
        venue_counts["qualified"],
        venue_counts["skipped"],
    )

    # Level 3: Team
    log.info("Computing team distributions...")
    team_dists: dict[str, dict] = {}
    teams = merged["batting_team"].dropna().unique()
    for team in sorted(teams):
        tdf = merged[merged["batting_team"] == team]
        td = compute_distribution(tdf)
        entry = {}
        for phase in ("powerplay", "middle", "death"):
            if td[phase] is not None:
                entry[phase] = normalise(td[phase])
            else:
                entry[phase] = None
        team_dists[team] = entry
    output["team"] = team_dists
    log.info("Teams computed: %d", len(team_dists))

    # Level 4: Venue × Team
    log.info("Computing venue×team distributions...")
    venue_team_dists: dict[str, dict] = {}
    vt_counts = {"qualified": 0, "sparse": 0}
    for venue in venues:
        vdf = merged[merged["venue"] == venue]
        for team in vdf["batting_team"].dropna().unique():
            vtdf = vdf[vdf["batting_team"] == team]
            vtd = compute_distribution(vtdf)
            entry = {}
            has_any = False
            for phase in ("powerplay", "middle", "death"):
                if vtd[phase] is not None and vtd[phase]["_sample_size"] >= MIN_SAMPLE_SIZE:
                    entry[phase] = normalise(vtd[phase])
                    has_any = True
                else:
                    entry[phase] = None
            key = f"{venue}||{team}"
            venue_team_dists[key] = entry
            if has_any:
                vt_counts["qualified"] += 1
            else:
                vt_counts["sparse"] += 1
    output["venue_team"] = venue_team_dists
    log.info(
        "Venue×Team: %d combinations, %d with data, %d sparse",
        len(venue_team_dists),
        vt_counts["qualified"],
        vt_counts["sparse"],
    )

    # Summary metadata
    output["available_venues"] = sorted(venue_dists.keys())
    output["available_teams"] = sorted(team_dists.keys())

    return output


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CricSim data preprocessing pipeline v2")
    parser.add_argument(
        "--deliveries",
        type=Path,
        default=DATA_RAW / "deliveries.csv",
        help="Path to IPL deliveries.csv",
    )
    parser.add_argument(
        "--matches",
        type=Path,
        default=DATA_RAW / "matches.csv",
        help="Path to IPL matches.csv",
    )
    return parser.parse_args()


def run(deliveries_path: Path, matches_path: Path) -> None:
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    DATA_VERSIONED.mkdir(parents=True, exist_ok=True)

    if not deliveries_path.exists():
        log.error("deliveries.csv not found at %s. Cannot proceed.", deliveries_path)
        sys.exit(1)
    if not matches_path.exists():
        log.error("matches.csv not found at %s. Cannot proceed.", matches_path)
        sys.exit(1)

    data = build_probabilities(deliveries_path, matches_path)

    # Write runtime probabilities
    probs_out = DATA_PROCESSED / "probabilities.json"
    with probs_out.open("w") as fh:
        json.dump(data, fh, indent=2)
    log.info("Written %s (%.1f KB)", probs_out, probs_out.stat().st_size / 1024)

    # Write versioned artifact
    versioned_out = DATA_VERSIONED / "model_v1.json"
    with versioned_out.open("w") as fh:
        json.dump(data, fh, indent=2)
    log.info("Written %s", versioned_out)

    log.info(
        "Pipeline complete. Distributions: global=3 phases | venues=%d | teams=%d | venue×team=%d",
        len(data["available_venues"]),
        len(data["available_teams"]),
        len(data["venue_team"]),
    )


if __name__ == "__main__":
    args = parse_args()
    try:
        run(args.deliveries, args.matches)
    except Exception as exc:
        log.error("Pipeline failed: %s", exc, exc_info=True)
        sys.exit(1)
