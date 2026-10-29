import httpx

client = httpx.Client(timeout=10)

for season in [2021, 2022, 2023, 2024, 2025, 2026]:
    try:
        r = client.get(f"https://api.jolpi.ca/ergast/f1/{season}.json")
        if r.status_code == 200:
            data = r.json()
            races = data.get("MRData", {}).get("RaceTable", {}).get("Races", [])
            print(f"Season {season}: {len(races)} races found on Jolpica")
            if races:
                print(f"   First: {races[0].get('raceName')} | Last: {races[-1].get('raceName')}")
        else:
            print(f"Season {season}: HTTP {r.status_code}")
    except Exception as e:
        print(f"Season {season} error: {e}")

# Check OpenF1 for sessions
for season in [2021, 2023, 2024]:
    try:
        r = client.get(f"https://api.openf1.org/v1/sessions?year={season}&session_name=Race")
        if r.status_code == 200:
            sessions = r.json()
            print(f"OpenF1 Season {season}: {len(sessions)} Race sessions")
        else:
            print(f"OpenF1 Season {season}: HTTP {r.status_code}")
    except Exception as e:
        print(f"OpenF1 Season {season} error: {e}")
