"""Install a clean local copy of the skill. Python 3.10+, no network or packages."""
import argparse
from pathlib import Path
import sys

SOURCE = Path(__file__).resolve().parent / ".agents" / "skills" / "horror-reel"
FILES = (
    "SKILL.md",
    "agents/openai.yaml",
    "references/production.md",
    "references/resume.md",
    "scripts/studio.py",
    "scripts/check_export.py",
    "scripts/make_srt.py",
)
TARGETS = {"codex": ".agents", "claude": ".claude",
           "gemini": ".gemini", "copilot": ".github"}


def install(client, root, personal=False, preview=False):
    root = Path(root).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose an existing project directory.")
    folder = ".copilot" if personal and client == "copilot" else TARGETS[client]
    dest = root / folder / "skills" / SOURCE.name
    if dest.is_symlink():
        raise ValueError(f"Inspect the existing symlink at {dest} first.")
    data = {}
    for name in FILES:
        path = SOURCE / name
        if path.is_symlink() or not path.resolve().is_relative_to(SOURCE):
            raise ValueError(f"Unexpected source path {name}")
        data[name] = path.read_bytes().replace(b"\r\n", b"\n")
        if not data[name]:
            raise ValueError(f"Empty file {name}")
    if dest.exists():
        if all((dest / p).is_file() and (dest / p).read_bytes().replace(
                b"\r\n", b"\n") == data[p] for p in FILES):
            return f"Already installed at {dest}"
        raise ValueError(f"Existing copy differs at {dest}. Back it up and move it aside first.")
    if preview:
        return f"Would install at {dest}"
    dest.mkdir(parents=True, exist_ok=False)
    # Write the entry point last so incomplete installs are not discoverable.
    for name in reversed(FILES):
        path = dest / name
        path.parent.mkdir(exist_ok=True)
        with path.open("xb") as out:
            out.write(data[name])
    return f"Installed at {dest}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=TARGETS)
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--user", action="store_true", help="Install for the current user")
    scope.add_argument("--project", type=Path, help="Install in an existing project")
    parser.add_argument("--dry-run", action="store_true", help="Show the target without writing")
    args = parser.parse_args()
    try:
        print(install(args.client, Path.home() if args.user else args.project,
                      personal=args.user, preview=args.dry_run))
    except (OSError, ValueError) as exc:
        sys.exit(f"Install stopped: {exc}")


if __name__ == "__main__":
    main()
