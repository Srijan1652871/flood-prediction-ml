# scripts/backtest.py
# ============================================================
# Back-tests the system against 5 real historical flood events.
# Calls the live Flask API for each event's coordinates.
# Saves: reports/backtest_results.csv
# Run:   python scripts/backtest.py
#        (Flask server must be running: python backend/app.py)
# ============================================================

import os
import json
import time
import requests
import pandas as pd
from datetime import datetime

os.makedirs("reports/backtest_screenshots", exist_ok=True)

API_BASE = "http://localhost:5000"

# ── Back-test event definitions ────────────────────────────────
# Corrected from original roadmap:
# WB events use Model 3 (temporal) — primary validation
# Non-WB events use Model 1+2 (global) — clearly noted in report
EVENTS = [
    {
        "id":           "WB_2023_OCT",
        "name":         "October 2023 — Sikkim GLOF → Jalpaiguri, WB",
        "date":         "2023-10-05",
        "lat":          26.54,
        "lon":          88.72,
        "location":     "Jalpaiguri, West Bengal",
        "model_used":   "Model 3 (WB temporal) + Model 1 (regression)",
        "scope":        "WEST_BENGAL",
        "expected_risk": "HIGH",
        "expected_prone": "HIGHLY PRONE",
        "notes":         "Teesta flash flood; 62 WB deaths; north Bengal worst affected",
    },
    {
        "id":           "WB_2024_SEP",
        "name":         "September 2024 — BoB depression → 13 WB districts",
        "date":         "2024-09-18",
        "lat":          22.58,
        "lon":          88.31,
        "location":     "Howrah, West Bengal",
        "model_used":   "Model 3 (WB temporal) + Model 1 (regression)",
        "scope":        "WEST_BENGAL",
        "expected_risk": "HIGH",
        "expected_prone": "HIGHLY PRONE",
        "notes":         "BoB depression Sep 14; DVC release; Howrah worst affected",
    },
    {
        "id":           "KERALA_2018",
        "name":         "Kerala floods 2018 — Ernakulam district",
        "date":         "2018-08-16",
        "lat":          9.98,
        "lon":          76.98,
        "location":     "Ernakulam, Kerala",
        "model_used":   "Model 1 (global regression) + Model 2 (India classifier)",
        "scope":        "INDIA_GLOBAL",
        "expected_risk": "HIGH",
        "expected_prone": "HIGHLY PRONE",
        "notes":         "Worst Kerala flood in century; low elevation coastal location",
    },
    {
        "id":           "ASSAM_2020",
        "name":         "Assam Brahmaputra floods 2020 — Kamrup",
        "date":         "2020-07-14",
        "lat":          26.14,
        "lon":          91.74,
        "location":     "Kamrup, Assam",
        "model_used":   "Model 1 (global regression) + Model 2 (India classifier)",
        "scope":        "INDIA_GLOBAL",
        "expected_risk": "HIGH",
        "expected_prone": "HIGHLY PRONE",
        "notes":         "Brahmaputra breach; 55 deaths; 2.1M affected in Assam",
    },
    {
        "id":           "WAYANAD_2024",
        "name":         "Wayanad landslide-flood 2024 — Kerala",
        "date":         "2024-07-30",
        "lat":          11.60,
        "lon":          76.08,
        "location":     "Wayanad, Kerala",
        "model_used":   "Model 1 (global regression) + Model 2 (India classifier)",
        "scope":        "INDIA_GLOBAL",
        "expected_risk": "HIGH",
        "expected_prone": "HIGHLY PRONE",
        "notes":         "Landslide-triggered flood; terrain HIGH due to steep slope",
    },
]

# Contrast case (should return LOW — proves discrimination)
CONTRAST_CASE = {
    "id":           "SHIMLA_DRY",
    "name":         "Shimla hill station — LOW RISK contrast",
    "date":         "2024-09-18",
    "lat":          31.10,
    "lon":          77.17,
    "location":     "Shimla, Himachal Pradesh",
    "model_used":   "Model 1 (global regression)",
    "scope":        "CONTRAST",
    "expected_risk": "LOW",
    "expected_prone": "LOW PRONE",
    "notes":         "2200m elevation; hill station; low historical flood frequency",
}


def check_server():
    """Confirm Flask is running before starting tests."""
    try:
        r = requests.get(f"{API_BASE}/api/health", timeout=5)
        if r.status_code == 200:
            data = r.json()
            print(f"✓ Server online — {data.get('status', 'ok')}")
            return True
    except Exception:
        pass
    print("✗ Flask server not reachable.")
    print("  Run: python backend/app.py")
    return False


def run_event(event: dict) -> dict:
    """Call both Flask endpoints for one event and return results."""
    lat = event["lat"]
    lon = event["lon"]

    result = {
        "event_id":       event["id"],
        "event_name":     event["name"],
        "date":           event["date"],
        "lat":            lat,
        "lon":            lon,
        "location":       event["location"],
        "model_used":     event["model_used"],
        "scope":          event["scope"],
        "expected_risk":  event["expected_risk"],
        "expected_prone": event["expected_prone"],
        "notes":          event["notes"],
        "tested_at":      datetime.now().isoformat(),
    }

    # ── Risk endpoint ─────────────────────────────────────────
    try:
        r = requests.get(
            f"{API_BASE}/api/flood-risk",
            params={"lat": lat, "lon": lon},
            timeout=15,
        )
        if r.status_code == 200:
            risk = r.json()
            result["risk_score"]     = risk.get("risk_score", 0)
            result["risk_label"]     = risk.get("risk_label", "UNKNOWN")
            result["terrain_score"]  = risk.get("terrain_score", 0)
            result["hydro_score"]    = risk.get("hydro_score", 0)
            result["atm_score"]      = risk.get("atm_score", 0)
            result["district"]       = risk.get("district", "—")
            result["state"]          = risk.get("state", "—")
            result["elevation_m"]    = risk.get("elevation_m", 0)
            result["current_rain"]   = risk.get("current_rain_mm", 0)
            result["data_source"]    = risk.get("data_source", "—")

            # WB sub-model result
            wb = risk.get("wb_district_prediction")
            if wb:
                result["wb_flood_predicted"] = wb.get("flood_predicted", None)
                result["wb_probability"]      = wb.get("flood_probability", None)
            else:
                result["wb_flood_predicted"] = None
                result["wb_probability"]      = None
        else:
            result["risk_label"] = f"API_ERROR_{r.status_code}"
            result["risk_score"] = -1
    except Exception as e:
        result["risk_label"] = f"NETWORK_ERROR"
        result["risk_score"] = -1
        print(f"  Risk API error: {e}")

    # ── Proneness endpoint ────────────────────────────────────
    try:
        p = requests.get(
            f"{API_BASE}/api/flood-proneness",
            params={"lat": lat, "lon": lon},
            timeout=15,
        )
        if p.status_code == 200:
            pron = p.json()
            result["proneness_label"]   = pron.get("proneness_label", "UNKNOWN")
            result["dfsi_score"]        = pron.get("dfsi_score", None)
            result["historical_events"] = pron.get("historical_flood_events_in_state", 0)
            result["total_fatalities"]  = pron.get("total_fatalities", 0)
        else:
            result["proneness_label"] = f"API_ERROR_{p.status_code}"
    except Exception as e:
        result["proneness_label"] = "NETWORK_ERROR"
        print(f"  Proneness API error: {e}")

    # ── Pass/fail ─────────────────────────────────────────────
    risk_pass  = result.get("risk_label") == event["expected_risk"]
    prone_pass = result.get("proneness_label") == event["expected_prone"]

    result["risk_pass"]   = risk_pass
    result["prone_pass"]  = prone_pass
    result["overall_pass"] = risk_pass and prone_pass

    return result


def print_event_result(r: dict):
    """Pretty print results for one event."""
    passed = r["overall_pass"]
    symbol = "✓" if passed else "✗"

    print(f"\n  [{symbol}] {r['event_name']}")
    print(f"       Location   : {r['location']} ({r['lat']}, {r['lon']})")
    print(f"       Risk score : {r.get('risk_score', '—')} → {r.get('risk_label', '—')}"
          f"  (expected: {r['expected_risk']})  {'✓' if r['risk_pass'] else '✗'}")
    print(f"       Proneness  : {r.get('proneness_label', '—')}"
          f"  (expected: {r['expected_prone']})  {'✓' if r['prone_pass'] else '✗'}")
    print(f"       Terrain/Hydro/Atm: "
          f"{r.get('terrain_score','—')}/{r.get('hydro_score','—')}/{r.get('atm_score','—')}")
    print(f"       District   : {r.get('district','—')}, {r.get('state','—')}")
    print(f"       Elevation  : {r.get('elevation_m','—')}m  Rain: {r.get('current_rain','—')}mm")
    if r.get("wb_flood_predicted") is not None:
        wb_label = "Flood predicted" if r["wb_flood_predicted"] else "No flood predicted"
        print(f"       WB model   : {wb_label} (prob: {r.get('wb_probability','—'):.3f})")
    print(f"       Model used : {r['model_used']}")
    print(f"       Note       : {r['notes']}")


def main():
    print("=" * 65)
    print("PHASE 5 · TASK A — Back-Test Validation")
    print("=" * 65)
    print("\nNote: WB events use Model 3. Non-WB events use Model 1+2.")
    print("      This is by design — clearly documented in report.\n")

    if not check_server():
        return

    all_events = EVENTS + [CONTRAST_CASE]
    results    = []

    for event in all_events:
        print(f"\nTesting: {event['name']}")
        r = run_event(event)
        results.append(r)
        print_event_result(r)
        time.sleep(1)   # polite pause between API calls

    # ── Summary ───────────────────────────────────────────────
    passed = sum(1 for r in results if r["overall_pass"])
    total  = len(results)

    print(f"\n{'='*65}")
    print(f"BACK-TEST SUMMARY: {passed}/{total} events passed")
    print(f"{'='*65}")

    wb_results   = [r for r in results if r["scope"] == "WEST_BENGAL"]
    glob_results = [r for r in results if r["scope"] == "INDIA_GLOBAL"]
    contrast     = [r for r in results if r["scope"] == "CONTRAST"]

    print(f"\nWB temporal model events (Model 3):")
    for r in wb_results:
        print(f"  {'✓' if r['overall_pass'] else '✗'}  {r['event_name'][:50]}")

    print(f"\nGlobal regression events (Model 1+2):")
    for r in glob_results:
        print(f"  {'✓' if r['overall_pass'] else '✗'}  {r['event_name'][:50]}")

    print(f"\nContrast case:")
    for r in contrast:
        print(f"  {'✓' if r['overall_pass'] else '✗'}  {r['event_name'][:50]}")

    if passed < total:
        print(f"\n⚠ {total - passed} event(s) failed.")
        print("  Check: algorithm thresholds, API data quality, model accuracy")
    else:
        print("\n✓ All events passed. System validated.")

    # ── Save CSV ──────────────────────────────────────────────
    df = pd.DataFrame(results)
    csv_path = "reports/backtest_results.csv"
    df.to_csv(csv_path, index=False)
    print(f"\n✓ Results saved: {csv_path}")
    print(f"\nNEXT STEP: Take manual screenshots of each event in the")
    print(f"dashboard and save to reports/backtest_screenshots/")
    print(f"Naming: WB_2023_OCT.png, WB_2024_SEP.png, KERALA_2018.png, ...")


if __name__ == "__main__":
    main()
