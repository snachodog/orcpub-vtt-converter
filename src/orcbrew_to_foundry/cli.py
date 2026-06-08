"""CLI entry point for orcbrew-to-foundry."""

import sys
from pathlib import Path

import click

from .parser.edn import parse_file, ParseError
from .converters.spells import convert_spells
from .converters.races import convert_races, convert_subraces
from .converters.backgrounds import convert_backgrounds
from .converters.feats import convert_feats, convert_invocations
from .converters.monsters import convert_monsters
from .converters.classes import convert_classes, convert_subclasses
from .output.writer import write_outputs

ALL_TYPES = ["spells", "races", "subraces", "backgrounds", "feats", "monsters",
             "classes", "subclasses", "invocations"]

TYPE_NS_MAP = {
    "spells":      "orcpub.dnd.e5/spells",
    "races":       "orcpub.dnd.e5/races",
    "subraces":    "orcpub.dnd.e5/subraces",
    "backgrounds": "orcpub.dnd.e5/backgrounds",
    "feats":       "orcpub.dnd.e5/feats",
    "monsters":    "orcpub.dnd.e5/monsters",
    "classes":     "orcpub.dnd.e5/classes",
    "subclasses":  "orcpub.dnd.e5/subclasses",
    "invocations": "orcpub.dnd.e5/invocations",
    "languages":   "orcpub.dnd.e5/languages",
    "selections":  "orcpub.dnd.e5/selections",
    "encounters":  "orcpub.dnd.e5/encounters",
}

CONVERTERS = {
    "spells":      convert_spells,
    "races":       convert_races,
    "subraces":    convert_subraces,
    "backgrounds": convert_backgrounds,
    "feats":       convert_feats,
    "monsters":    convert_monsters,
    "classes":     convert_classes,
    "subclasses":  convert_subclasses,
    "invocations": convert_invocations,
}


@click.command()
@click.argument("input_file", type=click.Path(exists=True, dir_okay=False))
@click.option("-o", "--output", "output_dir", default="./foundry-import", show_default=True,
              help="Output directory")
@click.option("--types", default=None,
              help="Comma-separated list of types to convert (default: all)")
@click.option("--pack", default=None,
              help="Filter to a specific pack name (substring match)")
@click.option("--split-packs", is_flag=True, default=False,
              help="Write one file per source pack per type")
@click.option("--dry-run", is_flag=True, default=False,
              help="Parse and report without writing output")
@click.option("-v", "--verbose", is_flag=True, default=False,
              help="Show per-entity conversion details")
@click.option("-q", "--quiet", is_flag=True, default=False,
              help="Suppress all output except errors")
def main(input_file, output_dir, types, pack, split_packs, dry_run, verbose, quiet):
    """Convert an OrcPub2 .orcbrew file to FoundryVTT-importable JSON."""

    requested_types = [t.strip() for t in types.split(",")] if types else ALL_TYPES

    # --- Parse ---
    if not quiet:
        print(f"Parsing {input_file} ...")
    try:
        data = parse_file(input_file)
    except ParseError as e:
        click.echo(f"ERROR: Parse failed: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"ERROR: {e}", err=True)
        sys.exit(1)

    if not isinstance(data, dict):
        click.echo("ERROR: Top-level EDN value is not a map.", err=True)
        sys.exit(1)

    # Filter packs
    pack_names = list(data.keys())
    if pack:
        pack_names = [p for p in pack_names if pack.lower() in p.lower()]
        if not quiet:
            print(f"Filtered to {len(pack_names)} pack(s) matching {pack!r}")

    if not quiet:
        print(f"Found {len(pack_names)} pack(s): {', '.join(pack_names[:5])}"
              + (" ..." if len(pack_names) > 5 else ""))

    # --- Collect ---
    log_entries: list[dict] = []

    def log(level: str, type_name: str, key, message: str):
        log_entries.append({"level": level, "type": type_name, "key": str(key), "message": message})
        if verbose and not quiet:
            print(f"  [{level.upper()}] [{type_name}] {key}: {message}")

    results: dict[str, list] = {t: [] for t in requested_types}
    languages_found: list[str] = []
    selections_count = 0
    encounters_count = 0

    for pack_name in pack_names:
        pack_data = data[pack_name]
        if not isinstance(pack_data, dict):
            log("warning", "parser", pack_name, "Pack data is not a map — skipping")
            continue

        for type_name in requested_types:
            ns_key = TYPE_NS_MAP[type_name]
            type_data = pack_data.get(ns_key, {}) or {}
            if not type_data:
                continue

            converter = CONVERTERS[type_name]
            entities = converter(pack_name, type_data, log)
            results[type_name].extend(entities)
            if verbose and not quiet:
                print(f"  [{pack_name}] {type_name}: {len(entities)} converted")

        # Languages: log names, skip
        lang_ns = TYPE_NS_MAP["languages"]
        lang_data = pack_data.get(lang_ns, {}) or {}
        for k, v in (lang_data.items() if isinstance(lang_data, dict) else []):
            lang_name = v.get("name", str(k)) if isinstance(v, dict) else str(k)
            languages_found.append(lang_name)

        # Selections / encounters: count and skip
        sel_data = pack_data.get(TYPE_NS_MAP["selections"], {}) or {}
        selections_count += len(sel_data) if isinstance(sel_data, dict) else 0
        enc_data = pack_data.get(TYPE_NS_MAP["encounters"], {}) or {}
        encounters_count += len(enc_data) if isinstance(enc_data, dict) else 0

    # --- Summary ---
    if not quiet:
        print("\nConversion summary:")
        for type_name, entities in results.items():
            errs = sum(1 for e in log_entries if e["level"] == "error" and e["type"] == type_name)
            print(f"  {type_name:<14} {len(entities):>5} converted  {errs:>4} errors")
        if languages_found:
            print(f"  languages      {len(languages_found):>5} found (skipped)")

    if dry_run:
        if not quiet:
            print("\n[dry-run] No files written.")
        return

    # --- Write ---
    out_path = Path(output_dir)
    try:
        out_path.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        click.echo(f"ERROR: Cannot create output directory {out_path}: {e}", err=True)
        sys.exit(1)

    if not quiet:
        print(f"\nWriting to {out_path} ...")

    write_outputs(
        results=results,
        output_dir=out_path,
        split_packs=split_packs,
        source_file=str(input_file),
        pack_names=pack_names,
        log_entries=log_entries,
        languages_found=languages_found,
        selections_count=selections_count,
        encounters_count=encounters_count,
        quiet=quiet,
        verbose=verbose,
    )

    if not quiet:
        print("Done.")
