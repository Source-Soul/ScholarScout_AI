"""Portable zero-cost database backup/export utility (streams rows in batches).

Usage (from backend/):
    .\\.venv\\Scripts\\python.exe scripts/backup_db.py
    .\\.venv\\Scripts\\python.exe scripts/backup_db.py --include-embeddings
"""

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.models import (  # noqa: E402
    ApplicationDeadline,
    ApplicationTracking,
    EligibilityRequirement,
    JobRunLog,
    SavedScholarship,
    Scholarship,
    ScholarshipEmbedding,
    ScholarshipSource,
    UserProfile,
    VerificationHistory,
)
from app.db.session import get_session_factory  # noqa: E402

CORE_MODELS = [
    ("user_profiles", UserProfile),
    ("scholarship_sources", ScholarshipSource),
    ("scholarships", Scholarship),
    ("eligibility_requirements", EligibilityRequirement),
    ("application_deadlines", ApplicationDeadline),
    ("verification_history", VerificationHistory),
    ("saved_scholarships", SavedScholarship),
    ("application_tracking", ApplicationTracking),
    ("job_run_logs", JobRunLog),
]


def _json_default(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    raise TypeError(f"Unsupported type for JSON export: {type(value).__name__}")


def export_backup(
    output_root: Path,
    include_embeddings: bool = False,
    batch_size: int = 250,
) -> Path:
    factory = get_session_factory()
    if factory is None:
        raise RuntimeError(
            "DATABASE_URL is not configured. Set it in backend/.env before running a backup."
        )

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_dir = output_root / timestamp
    backup_dir.mkdir(parents=True, exist_ok=True)

    models = list(CORE_MODELS)
    if include_embeddings:
        models.append(("scholarship_embeddings", ScholarshipEmbedding))

    manifest: dict[str, Any] = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "include_embeddings": include_embeddings,
        "tables": {},
    }

    with factory() as session:
        for table_name, model in models:
            out_file = backup_dir / f"{table_name}.jsonl"
            hasher = hashlib.sha256()
            row_count = 0

            # Stream in batches so low-RAM machines never load whole tables into memory.
            stmt = select(model).execution_options(yield_per=batch_size)
            with out_file.open("w", encoding="utf-8") as handle:
                for row in session.scalars(stmt):
                    payload = {
                        col.name: getattr(row, col.name)
                        for col in model.__table__.columns
                    }
                    line = json.dumps(payload, default=_json_default, ensure_ascii=False) + "\n"
                    handle.write(line)
                    hasher.update(line.encode("utf-8"))
                    row_count += 1

            manifest["tables"][table_name] = {
                "file": out_file.name,
                "rows": row_count,
                "sha256": hasher.hexdigest(),
            }

    manifest_path = backup_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return backup_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Export ScholarScout AI database to JSONL backup.")
    parser.add_argument(
        "--out",
        type=Path,
        default=BACKEND_DIR.parent / "backups",
        help="Root directory for timestamped backups.",
    )
    parser.add_argument(
        "--include-embeddings",
        action="store_true",
        help="Also export scholarship_embeddings vector chunks (larger output).",
    )
    parser.add_argument("--batch-size", type=int, default=250)
    args = parser.parse_args()

    settings = get_settings()
    if not settings.database_configured:
        print("Error: DATABASE_URL is not configured in backend/.env.", file=sys.stderr)
        return 1

    backup_dir = export_backup(
        output_root=args.out,
        include_embeddings=args.include_embeddings,
        batch_size=args.batch_size,
    )
    print(f"Backup written to {backup_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
