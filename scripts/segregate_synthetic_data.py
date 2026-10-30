"""Audit and segregate legacy synthetic datasets into data/raw/legacy_synthetic/
Ensures zero synthetic data reaches preprocessing, feature engineering, or model training.
"""
import shutil
import json
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
FASTF1_DIR = RAW_DIR / "fastf1"
SYNTHETIC_DIR = RAW_DIR / "legacy_synthetic"
SYNTHETIC_DIR.mkdir(parents=True, exist_ok=True)

audit_records = []
total_synthetic_laps = 0
total_authentic_laps = 0

for d in sorted(FASTF1_DIR.glob("*")):
    if not d.is_dir():
        continue
    laps_file = d / "laps.parquet"
    if not laps_file.exists():
        continue
    
    try:
        df = pd.read_parquet(laps_file)
        is_synthetic = True
        
        # Check explicit flag first
        if "is_synthetic" in df.columns:
            is_synthetic = bool(df["is_synthetic"].iloc[0])
        else:
            # Detect constant slope +0.040s fallback formula
            diffs = df["lap_time_s"].diff().round(3)
            if (diffs == 0.040).sum() > 20:
                is_synthetic = True
        
        if is_synthetic:
            record_count = len(df)
            total_synthetic_laps += record_count
            audit_records.append({
                "session": d.name,
                "record_count": record_count,
                "is_synthetic": True,
                "reason": "Legacy fallback linear generation formula: 92.0 + compound + (tyre_life * 0.075) - (0.035 * lap_i)",
                "action": "moved_to_legacy_synthetic"
            })
            dest = SYNTHETIC_DIR / d.name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.move(str(d), str(dest))
        else:
            total_authentic_laps += len(df)
    except Exception as e:
        print(f"Error checking {d.name}: {e}")

summary = {
    "audit_timestamp": pd.Timestamp.now().isoformat(),
    "synthetic_sessions_segregated": len(audit_records),
    "total_synthetic_laps_excluded": total_synthetic_laps,
    "remaining_authentic_laps": total_authentic_laps,
    "quarantine_location": str(SYNTHETIC_DIR),
    "sessions": audit_records
}

with open(RAW_DIR / "synthetic_data_exclusion_audit.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)

print(f"Segregation complete:")
print(f"- Synthetic sessions quarantined: {len(audit_records)}")
print(f"- Total synthetic lap records excluded: {total_synthetic_laps}")
print(f"- Audit report written to: {RAW_DIR / 'synthetic_data_exclusion_audit.json'}")
