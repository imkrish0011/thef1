"""Manifest management for data acquisition tracking and provenance."""
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from ml.src.f1_strategy.config import MANIFESTS_DIR

MANIFEST_FILE = MANIFESTS_DIR / "download_manifest.json"

class DownloadManifest:
    def __init__(self, filepath: Path = MANIFEST_FILE):
        self.filepath = filepath
        self.data: Dict[str, Any] = self._load()

    def _load(self) -> Dict[str, Any]:
        if self.filepath.exists():
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {
            "version": "1.0",
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "events": {},
            "sources": {
                "fastf1": {"status": "initialized", "events_count": 0},
                "openf1": {"status": "initialized", "events_count": 0},
                "jolpica": {"status": "initialized", "events_count": 0},
                "openmeteo": {"status": "initialized", "events_count": 0}
            }
        }

    def save(self) -> None:
        self.data["last_updated"] = datetime.now(timezone.utc).isoformat()
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    def record_event(
        self,
        source: str,
        season: int,
        round_number: int,
        event_name: str,
        status: str,
        records_count: int = 0,
        details: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None
    ) -> None:
        key = f"{source}_{season}_R{round_number:02d}"
        self.data["events"][key] = {
            "source": source,
            "season": season,
            "round": round_number,
            "event_name": event_name,
            "status": status,
            "records_count": records_count,
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "details": details or {},
            "error": error_message
        }
        
        # update source counter
        source_success = sum(1 for e in self.data["events"].values() if e.get("source") == source and e.get("status") == "success")
        if source in self.data["sources"]:
            self.data["sources"][source]["events_count"] = source_success
            self.data["sources"][source]["status"] = "active"

        self.save()

    def is_event_downloaded(self, source: str, season: int, round_number: int) -> bool:
        key = f"{source}_{season}_R{round_number:02d}"
        entry = self.data["events"].get(key)
        return bool(entry and entry.get("status") == "success")

    def get_summary(self) -> Dict[str, Any]:
        return {
            "total_events_recorded": len(self.data["events"]),
            "successful_events": sum(1 for e in self.data["events"].values() if e.get("status") == "success"),
            "failed_events": sum(1 for e in self.data["events"].values() if e.get("status") == "failed"),
            "sources": self.data.get("sources", {}),
            "last_updated": self.data.get("last_updated")
        }
