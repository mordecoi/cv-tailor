from __future__ import annotations

import shutil
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import sys


HTML_EXTENSIONS = {".html", ".htm"}
PDF_EXTENSION = ".pdf"


def month_folder_name(path: Path) -> str:
	modified = datetime.fromtimestamp(path.stat().st_mtime)
	return f"{modified.month:02d}-{modified.year:04d}"


def organize_files(root: Path, dry_run: bool = False) -> None:
	moved_by_folder: dict[Path, int] = defaultdict(int)

	for file_path in root.iterdir():
		if not file_path.is_file():
			continue

		if file_path.name == Path(__file__).name:
			continue

		suffix = file_path.suffix.lower()
		if suffix not in HTML_EXTENSIONS and suffix != PDF_EXTENSION:
			continue

		month_folder = month_folder_name(file_path)
		destination_dir = root / month_folder
		destination_path = destination_dir / file_path.name

		if destination_path.exists():
			stem = destination_path.stem
			extension = destination_path.suffix
			counter = 1
			while destination_path.exists():
				destination_path = destination_dir / f"{stem}_{counter}{extension}"
				counter += 1

		if dry_run:
			print(f"MOVERIA: {file_path.name} -> {destination_path.relative_to(root)}")
		else:
			destination_dir.mkdir(parents=True, exist_ok=True)
			shutil.move(str(file_path), str(destination_path))
			moved_by_folder[destination_dir] += 1
			print(f"MOVIDO: {file_path.name} -> {destination_path.relative_to(root)}")

	if not dry_run and moved_by_folder:
		print("\nResumen:")
		for folder, count in sorted(moved_by_folder.items()):
			print(f"{folder.relative_to(root)}: {count} archivo(s)")


def main() -> int:
	root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd()
	dry_run = len(sys.argv) > 2 and sys.argv[2].lower() in {"--dry-run", "dry-run", "-n"}

	if not root.exists() or not root.is_dir():
		print(f"La ruta no es valida: {root}")
		return 1

	organize_files(root, dry_run=dry_run)
	return 0


if __name__ == "__main__":
	raise SystemExit(main())
