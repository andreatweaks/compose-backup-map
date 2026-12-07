# Compose Backup Map

**[Try the browser demo](https://compose-backup-map.harmoniouspineapple6.chatgpt.site/)**

Before you move a Docker Compose stack, find the named volumes and host paths that would be easy to forget. This is a read-only checklist, not a backup tool.

```sh
python3 backup_map.py example.json
docker compose config --format json | python3 backup_map.py -
```

The example photo stack has a bind mount for photos **and a separate external volume for PostgreSQL**. Copying only the photo folder would not preserve the database contents. The report identifies both, along with a temporary mount that is not persistent.

- Reads resolved Compose JSON from a file or stdin. Python 3.9+, no third-party Python packages.
- Makes no network requests, does not use the Docker socket, never reads mount contents, and does not start or change containers.
- Host paths are replaced with stable labels in a single report unless you pass `--show-host-paths`; it never echoes environment values or secret contents. Other Compose names can be sensitive too, so review output before sharing it. Do not upload your full resolved Compose config.
- Reports named (including external), anonymous, and bind mounts, and identifies temporary mounts. Use `--json` for scripting.
- Warns about recognizable database images, inherited mounts, missing explicit mounts, and referenced configs or secrets. Database detection is a heuristic, not a guarantee.

A Compose model does not capture image-defined or runtime-created volumes, databases managed elsewhere, backup integrity, or whether a restore succeeds. Review those separately and test restores into a disposable environment. Docker’s [Compose config](https://docs.docker.com/reference/cli/docker/compose/config/) and [volume documentation](https://docs.docker.com/reference/compose-file/volumes/) explain the underlying model.

Run tests with `python3 -m unittest -v`. File a bug with a minimal **synthetic** example and the Compose version rather than sharing your live config.
