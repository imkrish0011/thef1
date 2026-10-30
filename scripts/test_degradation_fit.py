import pandas as pd
import numpy as np

df = pd.read_parquet('data/processed/all_authentic_races_cleaned.parquet')
clean = df[df['is_clean_green_lap'] == True].copy()
print(f"Total clean laps: {len(clean)}")

stints = clean.groupby(['season', 'round', 'driver', 'stint'])
print(f"Total valid stints: {stints.ngroups}")

stint_stats = []
for (season, rnd, driver, stint), grp in stints:
    if len(grp) >= 5:
        comp = str(grp['compound'].iloc[0]).upper()
        if comp not in ['SOFT', 'MEDIUM', 'HARD', 'INTERMEDIATE', 'WET']:
            continue
        p0 = grp.head(3)['lap_time_s'].median()
        # 0.033s/lap fuel correction (approx 1.7kg fuel / lap * 0.02s/kg)
        corrected = grp['lap_time_s'] - p0 + 0.033 * (grp['tyre_life'] - 1)
        valid = (grp['tyre_life'] >= 1) & (grp['tyre_life'] <= 50) & (corrected >= -2.0) & (corrected <= 5.0)
        if valid.sum() >= 5:
            x = grp.loc[valid, 'tyre_life'].values
            y = corrected.loc[valid].values
            slope, intercept = np.polyfit(x, y, 1)
            event = grp['event_name'].iloc[0]
            stint_stats.append({
                'season': season,
                'round': rnd,
                'event': event,
                'driver': driver,
                'stint': stint,
                'compound': comp,
                'slope': slope,
                'n_laps': len(x)
            })

res_df = pd.DataFrame(stint_stats)
print(f"Valid fitted stints: {len(res_df)}")
print("Degradation slope by compound (s/lap):")
for comp, cdf in res_df.groupby('compound'):
    print(f"  {comp:12s}: count={len(cdf):4d}, mean={cdf['slope'].mean():.4f}, std={cdf['slope'].std():.4f}, median={cdf['slope'].median():.4f}")

print("\nCircuit sample severity (relative to mean wear):")
event_df = res_df.groupby('event')['slope'].agg(['count', 'mean']).sort_values('mean', ascending=False)
print(event_df.head(10))
