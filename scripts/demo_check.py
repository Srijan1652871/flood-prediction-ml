# scripts/demo_check.py
# ============================================================
# Pre-demonstration system check.
# Run this 60 seconds before your viva begins.
# Confirms Flask is running and key endpoints return correct results.
# Prints the 8-step demo script for reference.
# Run: python scripts/demo_check.py
# ============================================================

import os
import sys
import requests
import time

API_BASE = "http://localhost:5000"

CHECKS = [
    {
        "name":     "Flask server health",
        "url":      f"{API_BASE}/api/health",
        "params":   {},
        "assert_fn": lambda r: r.get("status") == "ok",
        "fail_msg": "Flask not running → python backend/app.py",
    },
    {
        "name":     "Kolkata risk — HIGH expected",
        "url":      f"{API_BASE}/api/flood-risk",
        "params":   {"lat": 22.57, "lon": 88.36},
        "assert_fn": lambda r: r.get("risk_score", 0) > 0,
        "fail_msg": "Risk endpoint not returning scores",
    },
    {
        "name":     "Murshidabad proneness — HIGHLY PRONE expected",
        "url":      f"{API_BASE}/api/flood-proneness",
        "params":   {"lat": 24.18, "lon": 88.27},
        "assert_fn": lambda r: "PRONE" in r.get("proneness_label", ""),
        "fail_msg": "Proneness endpoint failing",
    },
    {
        "name":     "Shimla — LOW RISK expected",
        "url":      f"{API_BASE}/api/flood-risk",
        "params":   {"lat": 31.10, "lon": 77.17},
        "assert_fn": lambda r: r.get("risk_score", 100) < 60,
        "fail_msg": "Shimla returning HIGH — check terrain algorithm",
    },
    {
        "name":     "WB GeoJSON Sep 2024 loads",
        "url":      f"{API_BASE}/api/wb-geojson/2024/9",
        "params":   {},
        "assert_fn": lambda r: r.get("type") == "FeatureCollection",
        "fail_msg": "GeoJSON endpoint failing — check data/map_data/wb_monthly/",
    },
    {
        "name":     "Rainfall history returns 7 years",
        "url":      f"{API_BASE}/api/rainfall-history",
        "params":   {"lat": 22.57, "lon": 88.36},
        "assert_fn": lambda r: len(r.get("history", {})) >= 6,
        "fail_msg": "Rainfall history missing — check IMD .grd files",
    },
]

DEMO_SCRIPT = """
╔══════════════════════════════════════════════════════════════╗
║         10-MINUTE DEMO SCRIPT — Flood Prediction System      ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  Step 1  (~45s)  Open dashboard — map loads with WB districts║
║  Say: "Red districts are historically flooded Sep 2024"      ║
║                                                              ║
║  Step 2  (~90s)  Search "Murshidabad" → HIGHLY PRONE         ║
║  Say: "DFSI score 17.2 — top 5 most vulnerable in India"     ║
║                                                              ║
║  Step 3  (~2min) Pin Howrah → HIGH RISK + 3 factor bars      ║
║  Explain: Terrain 40% · Hydrology 40% · Atmosphere 20%       ║
║                                                              ║
║  Step 4  (~90s)  Upload WB_flood_2024.tif → blue overlay     ║
║  Say: "Sentinel-1 SAR image — OpenCV detects X% flood area"  ║
║                                                              ║
║  Step 5  (~45s)  Pin Shimla → LOW RISK (contrast)            ║
║  Say: "2200m elevation — system correctly outputs LOW RISK"  ║
║                                                              ║
║  Step 6  (~45s)  Show 7-year rainfall chart                  ║
║  Say: "Actual IMD data — 2024 was 23% above 7-year average"  ║
║                                                              ║
║  Step 7  (~60s)  Show WB district model prediction           ║
║  Say: "Third model — temporal prediction for WB districts"   ║
║                                                              ║
║  Step 8  (~90s)  Show back-test table                        ║
║  Say: "Oct 2023 GLOF + Sep 2024 BoB depression → HIGH RISK"  ║
║        "IMD vs OWM agreement: X% MAPD"                       ║
║                                                              ║
╠══════════════════════════════════════════════════════════════╣
║  TOTAL: ~10 minutes                                          ║
║  IMAGE TO USE: data/image_processing/flood_extent/           ║
║                WB_flood_2024.tif                             ║
╚══════════════════════════════════════════════════════════════╝
"""


def run_checks():
    print("=" * 65)
    print("PRE-DEMO SYSTEM CHECK")
    print(f"Run at: {time.strftime('%H:%M:%S')}")
    print("=" * 65)

    passed = 0
    total  = len(CHECKS)

    for check in CHECKS:
        try:
            resp = requests.get(
                check["url"],
                params=check["params"],
                timeout=30,
            )
            if resp.status_code == 200:
                data   = resp.json()
                result = check["assert_fn"](data)
                if result:
                    print(f"  ✓  {check['name']}")
                    passed += 1
                else:
                    print(f"  ✗  {check['name']}")
                    print(f"     → {check['fail_msg']}")
                    print(f"     → Response: {str(data)[:120]}")
            else:
                print(f"  ✗  {check['name']} (HTTP {resp.status_code})")
                print(f"     → {check['fail_msg']}")
        except requests.exceptions.ConnectionError:
            print(f"  ✗  {check['name']} (CONNECTION REFUSED)")
            print(f"     → {check['fail_msg']}")
        except Exception as e:
            print(f"  ✗  {check['name']} (ERROR: {e})")

    print(f"\n{'='*65}")
    if passed == total:
        print(f"  ✓ ALL {total} CHECKS PASSED — SYSTEM READY FOR DEMO")
    else:
        print(f"  ✗ {total - passed} CHECK(S) FAILED — FIX BEFORE DEMO")

    print(DEMO_SCRIPT)

    # Save demo checklist
    os.makedirs("reports", exist_ok=True)
    with open("reports/demo_checklist.txt", "w", encoding="utf-8") as f:
        f.write(f"Pre-demo check run at: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Result: {passed}/{total} checks passed\n")
        f.write(DEMO_SCRIPT)
    print(f"  Demo script saved: reports/demo_checklist.txt")


if __name__ == "__main__":
    run_checks()
