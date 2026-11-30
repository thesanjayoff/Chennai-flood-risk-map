"""Single-command reproducible pipeline entry point.

    python -m neer_nokku.cli all

runs the whole seed-to-export pipeline and writes GeoJSON/JSON into both
data/processed/ and app/public/data/, so the Next.js app has fresh data on
every run.
"""

from __future__ import annotations

import json
import time

import click

from neer_nokku.export import run_pipeline


@click.group()
def cli():
    """Neer Nokku geospatial pipeline."""


@cli.command()
def all():
    """Run the full pipeline: seed data -> terrain -> MCI -> ML eval -> uncertainty -> roll-up -> export."""
    start = time.time()
    outputs = run_pipeline()
    elapsed = time.time() - start
    n_cells = len(outputs["cells.geojson"]["features"])
    n_wards = len(outputs["wards.geojson"]["features"])
    click.echo(f"Done in {elapsed:.1f}s -- {n_cells} cells, {n_wards} wards, "
               f"{len(outputs['flood_events.geojson']['features'])} flood-extent cells, "
               f"{len(outputs['citizen_reports.geojson']['features'])} citizen reports.")
    click.echo("Wrote: data/processed/*.json and app/public/data/*.json "
                "(cells.geojson, wards.geojson, flood_events.geojson, citizen_reports.geojson, methodology.json, evaluation.json)")


@cli.command()
def evaluate():
    """Run the pipeline and print just the evaluation summary (AUC/PR-AUC/Brier/top-k, DEM comparison)."""
    outputs = run_pipeline()
    click.echo(json.dumps(outputs["evaluation.json"], indent=2))


if __name__ == "__main__":
    cli()
