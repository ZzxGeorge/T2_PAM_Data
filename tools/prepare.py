"""Verify a PAM delivery and unpack a fresh copy, including on Windows."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import shutil
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def unpack(archive, dest):
    checksum = archive.with_suffix(".zip.sha256")
    recorded, name = checksum.read_text(encoding="ascii").strip().split()
    if name != archive.name:
        raise ValueError(f"Unexpected file name in {checksum}")
    digest = hashlib.sha256()
    with archive.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != recorded:
        raise ValueError(f"SHA-256 mismatch for {archive}")
    print(f"SHA-256 OK  {archive.name}  {recorded}", flush=True)
    folder = dest / archive.stem
    if folder.exists():
        raise FileExistsError(f"Output exists: {folder}. Use a new --out directory.")
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest) as tmp, zipfile.ZipFile(archive) as z:
        for entry in z.infolist():
            name = entry.filename
            parts = PurePosixPath(name).parts
            if (not parts or parts[0] != archive.stem or ".." in parts
                    or "\\" in name or ":" in name or name.startswith("/")):
                raise ValueError(f"Unexpected member: {name}")
            if entry.is_dir():
                continue
            dst = Path(tmp).joinpath(*parts)
            dst.parent.mkdir(parents=True, exist_ok=True)
            with z.open(entry) as src, dst.open("xb") as output:
                shutil.copyfileobj(src, output)
        (Path(tmp) / archive.stem).rename(folder)
    print(f"Extracted to {folder}")
    print(f'Next: python -B "{folder / "verify.py"}"')


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", nargs="?", type=Path, help="Optional path to the ZIP file")
    cli.add_argument("--out", type=Path, default=ROOT / "work")
    args = cli.parse_args()
    if args.archive is None:
        archives = sorted((ROOT / "data").glob("*.zip"))
        if len(archives) != 1:
            cli.error("Give the path to one delivery ZIP file with its adjacent .zip.sha256")
        args.archive = archives[0]
    unpack(args.archive, args.out)
