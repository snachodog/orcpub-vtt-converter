"""JSON output writer and conversion report generator."""

import json
import os
import re
from pathlib import Path


def _pack_slug(pack_name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", pack_name.lower()).strip("-")


def write_outputs(
    results: dict[str, list[dict]],
    output_dir: Path,
    split_packs: bool,
    source_file: str,
    pack_names: list[str],
    log_entries: list[dict],
    languages_found: list[str],
    selections_count: int,
    encounters_count: int,
    quiet: bool,
    verbose: bool,
):
    output_dir.mkdir(parents=True, exist_ok=True)

    if split_packs:
        _write_split(results, output_dir, quiet)
    else:
        _write_flat(results, output_dir, quiet)

    _write_report(
        output_dir, source_file, pack_names, results, log_entries,
        languages_found, selections_count, encounters_count,
    )


def _write_flat(results: dict[str, list], output_dir: Path, quiet: bool):
    for type_name, entities in results.items():
        path = output_dir / f"{type_name}.json"
        try:
            path.write_text(json.dumps(entities, indent=2, ensure_ascii=False), encoding="utf-8")
            if not quiet:
                print(f"  Wrote {len(entities):>4} {type_name} → {path}")
        except OSError as e:
            print(f"  ERROR writing {path}: {e}")


def _write_split(results: dict[str, list], output_dir: Path, quiet: bool):
    # Group by pack name using the flag
    by_pack: dict[str, dict[str, list]] = {}
    for type_name, entities in results.items():
        for entity in entities:
            pack = entity.get("flags", {}).get("orcbrew-import", {}).get("optionPack", "unknown")
            slug = _pack_slug(pack)
            by_pack.setdefault(slug, {}).setdefault(type_name, []).append(entity)

    for slug, types in by_pack.items():
        pack_dir = output_dir / slug
        pack_dir.mkdir(parents=True, exist_ok=True)
        for type_name, entities in types.items():
            path = pack_dir / f"{type_name}.json"
            try:
                path.write_text(json.dumps(entities, indent=2, ensure_ascii=False), encoding="utf-8")
                if not quiet:
                    print(f"  Wrote {len(entities):>4} {type_name} → {path}")
            except OSError as e:
                print(f"  ERROR writing {path}: {e}")


def _write_report(
    output_dir: Path,
    source_file: str,
    pack_names: list[str],
    results: dict[str, list],
    log_entries: list[dict],
    languages_found: list[str],
    selections_count: int,
    encounters_count: int,
):
    lines = [
        "orcbrew-to-foundry conversion report",
        "=====================================",
        f"Source file: {source_file}",
        f"Source packs: {len(pack_names)} packs found",
        "",
        "SUMMARY",
        "-------",
    ]

    for type_name, entities in results.items():
        errors = sum(1 for e in log_entries if e["level"] == "error" and e["type"] == type_name)
        converted = len(entities)
        lines.append(f"{type_name:<14} {converted} converted, {errors} errors")

    lines += ["", "SKIPPED", "-------"]
    if languages_found:
        lines.append(f"[languages]   {', '.join(languages_found)}")
    if selections_count:
        lines.append(f"[selections]  {selections_count} selections skipped (no Foundry equivalent)")
    if encounters_count:
        lines.append(f"[encounters]  {encounters_count} encounters skipped (no Foundry equivalent)")

    errors = [e for e in log_entries if e["level"] == "error"]
    if errors:
        lines += ["", "ERRORS", "------"]
        for e in errors:
            lines.append(f"[{e['type']}] {e['key']} — {e['message']}")

    warnings = [e for e in log_entries if e["level"] == "warning"]
    if warnings:
        lines += ["", "WARNINGS", "--------"]
        for w in warnings[:200]:  # cap at 200 to keep report readable
            lines.append(f"[{w['type']}] {w['key']} — {w['message']}")
        if len(warnings) > 200:
            lines.append(f"  ... and {len(warnings) - 200} more warnings")

    report_path = output_dir / "conversion-report.txt"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  Report → {report_path}")
