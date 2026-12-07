#!/usr/bin/env python3
"""List backup candidates in the normalized JSON output of Docker Compose."""
import argparse
import json
import sys
from pathlib import Path

LIMIT = 8 * 1024 * 1024
DB_NAMES = {"postgres", "postgresql", "mysql", "mariadb", "mongo", "redis",
            "valkey", "mssql-server", "couchdb"}

def container_image(image):
    if not isinstance(image, str):
        return ""
    return image.split("@", 1)[0].rsplit("/", 1)[-1].split(":", 1)[0].lower()

def scan(doc, show_paths=False):
    if not isinstance(doc, dict) or not isinstance(doc.get("services"), dict):
        raise ValueError("Expected a Compose model with a services mapping.")
    catalog = doc.get("volumes") or {}
    if not isinstance(catalog, dict):
        raise ValueError("Expected volumes to be a mapping.")
    services, notes = [], []
    path_ids = {}
    def source_label(source):
        if show_paths:
            return source
        if source not in path_ids:
            path_ids[source] = f"[host path {len(path_ids)+1}]"
        return path_ids[source]
    for name, svc in sorted(doc["services"].items()):
        if not isinstance(svc, dict):
            raise ValueError(f"Invalid service definition: {name!r}")
        entries = []
        mounts = svc.get("volumes") or []
        if not isinstance(mounts, list):
            raise ValueError(f"Invalid volume list for service {name!r}")
        for idx, m in enumerate(mounts, 1):
            if not isinstance(m, dict):
                notes.append(f"{name} mount {idx}: not normalized; use docker compose config --format json.")
                continue
            kind = m.get("type")
            source = m.get("source")
            target = m.get("target")
            if not isinstance(target, str):
                notes.append(f"{name} mount {idx}: missing target; check manually.")
                continue
            detail = ""
            if kind == "bind" and isinstance(source, str) and source:
                display = source_label(source)
                detail = "Host path; include it if it holds config or durable data. Read-only does not mean disposable."
            elif kind == "volume" and isinstance(source, str) and source:
                meta = catalog.get(source) or {}
                if not isinstance(meta, dict):
                    raise ValueError(f"Invalid volume metadata for service {name!r}")
                display = meta.get("name") or source
                detail = ("External volume; locate its independent backup before moving." if meta.get("external")
                          else "Named volume; plan how to back up and restore its contents.")
                if meta.get("driver_opts"):
                    detail += " Driver options may point to storage outside Docker. Check them locally."
            elif kind == "volume":
                display = None
                detail = "Anonymous volume; identify its runtime name and decide how to restore it."
            elif kind == "tmpfs":
                display = None
                detail = "Temporary memory mount; contents are not persisted."
            else:
                display = None
                detail = "Unsupported or incomplete mount; inspect manually."
            entries.append({"type": kind or "unknown", "source": display, "target": target,
                            "read_only": m.get("read_only") is True, "note": detail})
        if svc.get("volumes_from"):
            notes.append(f"{name}: inherited mounts are not resolved; review volumes_from separately.")
        if svc.get("configs") or svc.get("secrets") or svc.get("env_file"):
            notes.append(f"{name}: separately account for referenced configs, secrets, and environment files.")
        if not entries:
            notes.append(f"{name}: no modeled mounts; check image-defined volumes and any data in the container layer.")
        db = container_image(svc.get("image")) in DB_NAMES
        if db:
            notes.append(f"{name}: database image detected. Follow the database's consistent-backup guidance; a live file copy may not restore.")
        services.append({"service": name, "mounts": entries, "database_hint": db})
    return {"services": services, "notes": notes}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", help="normalized Compose JSON file, or - for standard input")
    p.add_argument("--json", action="store_true")
    p.add_argument("--show-host-paths", action="store_true")
    args = p.parse_args(argv)
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(LIMIT+1)
        else:
            with Path(args.file).open("rb") as f:
                raw = f.read(LIMIT+1)
        if len(raw) > LIMIT:
            raise ValueError("Input exceeds 8 MiB.")
        result = scan(json.loads(raw), args.show_host_paths)
    except (OSError, ValueError, RecursionError) as e:
        message = ("Could not read valid Compose JSON." if isinstance(e, (json.JSONDecodeError, UnicodeError))
                   else "Could not read the input file." if isinstance(e, OSError) else str(e))
        print(f"Error: {message}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for service in result["services"]:
            print(repr(service["service"]) + ":")
            for m in service["mounts"]:
                print(f"  {m['type']}: {m['source']!r} to {m['target']!r} — {m['note']}")
        for note in result["notes"]:
            print("Review:", note)
        print("Inventory only: no backup was verified.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
