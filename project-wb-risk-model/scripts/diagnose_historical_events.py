"""
diagnose_historical_events.py

Interactive chronological backtest / prediction tool
for the West Bengal flood model.

Usage:
    python scripts/diagnose_historical_events.py

The script asks for:
    1. District
    2. Year
    3. Month

Chronological logic:

    Selected year = Y

    Training data:
        all labelled rows where year < Y

    Target:
        selected district + selected year

    Monthly prediction:
        June, July, August, September, October

    Final year-level probability:
        maximum probability across June-October

Important:
    The entered month is used to display that month's probability,
    but the final flood probability is always the maximum across
    June-October.

Supported prediction years:
    2019-2025

Supported months:
    June-October (6-10)

2018 cannot be backtested because there is no labelled training
year before 2018.

2025:
    2025 is not present in the historical training CSV.
    Therefore, 2025 target rows are generated using the same
    production HistoricalWBModel._get_2025_target_rows() method.

This script is intended for terminal research/testing.
It does not create additional CSV/report files.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd


# =====================================================================
# PROJECT IMPORT SETUP
# =====================================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from backend import config
from backend.historical_model import HistoricalWBModel


# =====================================================================
# CONFIGURATION
# =====================================================================

MIN_YEAR = 2019
MAX_YEAR = 2025

MONSOON_MONTHS = [6, 7, 8, 9, 10]

MONTH_NAMES = {
    6: "June",
    7: "July",
    8: "August",
    9: "September",
    10: "October",
}

# Keep the current production decision threshold unchanged.
#
# This is only the classification threshold.
# The probability itself is NOT modified.
#
# If later you decide to change the production threshold,
# change it centrally in the production model/API rather than
# silently changing it in this research script.
DECISION_THRESHOLD = 0.15


# =====================================================================
# HISTORICAL EVENT REFERENCE
# =====================================================================
#
# This list is ONLY used to tell the user whether the selected
# district/year/month corresponds to one of the documented events
# used in the research backtest.
#
# It DOES NOT enter the ML prediction.
#
# It does NOT affect the model probability.
#
# It does NOT become a feature.
#
# It is simply an evaluation/reference label.
#
# Format:
#     (year, district, month)
#
# Duplicate historical records from the previous research dataset
# are intentionally not needed here because the user is entering
# one district/year/month at a time.
# =====================================================================

HISTORICAL_EVENTS = {
    # 2018
    (2018, "Alipurduar", 7),
    (2018, "Cooch Behar", 7),

    # 2019
    (2019, "Malda", 7),
    (2019, "Murshidabad", 7),

    # 2020
    (2020, "Hooghly", 8),
    (2020, "Howrah", 8),
    (2020, "Murshidabad", 8),
    (2020, "Paschim Medinipur", 8),
    (2020, "Purba Medinipur", 8),

    # 2021
    (2021, "Hooghly", 9),
    (2021, "Howrah", 9),
    (2021, "Paschim Medinipur", 9),
    (2021, "Purba Medinipur", 9),

    # 2022
    (2022, "Paschim Medinipur", 9),
    (2022, "Purba Medinipur", 9),

    # 2023
    (2023, "Alipurduar", 10),
    (2023, "Cooch Behar", 10),
    (2023, "Jalpaiguri", 10),

    # 2024
    (2024, "Hooghly", 9),
    (2024, "Howrah", 9),
    (2024, "Paschim Medinipur", 9),
    (2024, "Purba Bardhaman", 9),
    (2024, "Purba Medinipur", 9),

    # 2025
    (2025, "Darjeeling", 10),
    (2025, "Jalpaiguri", 10),
    (2025, "Alipurduar", 10),
    (2025, "Cooch Behar", 10),
}


# =====================================================================
# INPUT HELPERS
# =====================================================================

def get_integer_input(prompt: str) -> int:
    """
    Repeatedly ask for an integer until the user provides a valid one.
    """

    while True:
        value = input(prompt).strip()

        try:
            return int(value)

        except ValueError:
            print("Please enter a valid integer.")


def get_year() -> int:
    """
    Ask for and validate the target year.
    """

    while True:

        year = get_integer_input(
            f"Enter year ({MIN_YEAR}-{MAX_YEAR}): "
        )

        if year < MIN_YEAR or year > MAX_YEAR:
            print(
                f"Invalid year. "
                f"Please enter a year from {MIN_YEAR} to {MAX_YEAR}."
            )
            continue

        return year


def get_month() -> int:
    """
    Ask for and validate the target month.
    """

    print()
    print("Available prediction months:")

    for month in MONSOON_MONTHS:
        print(
            f"  {month} - {MONTH_NAMES[month]}"
        )

    print()

    while True:

        month = get_integer_input(
            "Enter month (6-10): "
        )

        if month not in MONSOON_MONTHS:
            print(
                "Invalid month. "
                "Please enter one of: 6, 7, 8, 9, 10."
            )
            continue

        return month


def get_district(service: HistoricalWBModel) -> str:
    """
    Ask for a district and validate it against the production
    DistrictLookup list.
    """

    available_districts = service.get_districts()

    # Create case-insensitive lookup.
    district_lookup = {
        district.strip().lower(): district
        for district in available_districts
    }

    print()
    print("Available districts:")
    print()

    for index, district in enumerate(
        available_districts,
        start=1,
    ):
        print(
            f"  {index:2d}. {district}"
        )

    print()

    while True:

        district_input = input(
            "Enter district name: "
        ).strip()

        if not district_input:
            print("District cannot be empty.")
            continue

        canonical_district = district_lookup.get(
            district_input.lower()
        )

        if canonical_district is not None:
            return canonical_district

        print()
        print(
            f"District '{district_input}' was not found."
        )
        print(
            "Please enter one of the districts shown above."
        )
        print()


# =====================================================================
# TARGET ROW GENERATION
# =====================================================================

def get_target_rows(
    service: HistoricalWBModel,
    district: str,
    year: int,
) -> pd.DataFrame:
    """
    Generate the target rows using the same target construction
    used by the production HistoricalWBModel.

    For 2019-2024:
        use the historical labelled target rows.

    For 2025:
        generate target rows using the production 2025 logic.

    The function must return exactly the five monsoon months:
        June, July, August, September, October.
    """

    if year <= 2024:

        target_df = service._get_historical_target_rows(
            district,
            year,
        )

    elif year == 2025:

        target_df = service._get_2025_target_rows(
            district,
        )

    else:

        raise ValueError(
            f"Unsupported target year: {year}"
        )

    if target_df is None or target_df.empty:

        raise ValueError(
            f"No target rows were generated for "
            f"{district} {year}."
        )

    if "month" not in target_df.columns:

        raise ValueError(
            "Generated target data does not contain "
            "the required 'month' column."
        )

    actual_months = sorted(
        int(month)
        for month in target_df["month"].tolist()
    )

    expected_months = sorted(
        MONSOON_MONTHS
    )

    if actual_months != expected_months:

        raise ValueError(
            f"Unexpected target months for "
            f"{district} {year}.\n"
            f"Expected: {expected_months}\n"
            f"Found: {actual_months}"
        )

    return target_df.copy()


# =====================================================================
# CHRONOLOGICAL MODEL PREDICTION
# =====================================================================

def predict_for_selection(
    service: HistoricalWBModel,
    district: str,
    year: int,
    selected_month: int,
):
    """
    Perform chronological prediction for one district/year.

    Training:
        years < selected year

    Prediction:
        June-October

    Final probability:
        maximum June-October probability

    Returns a dictionary containing all useful terminal output.
    """

    # ---------------------------------------------------------------
    # Train chronological model.
    #
    # HistoricalWBModel._train_for_year(year) is responsible for
    # selecting only rows from years before the target year.
    # ---------------------------------------------------------------

    model_info = service._train_for_year(
        year
    )

    if not isinstance(model_info, dict):

        raise TypeError(
            "HistoricalWBModel._train_for_year() returned an "
            "unexpected value. Expected a dictionary."
        )

    if "model" not in model_info:

        raise KeyError(
            "The chronological model information does not contain "
            "the trained 'model'."
        )

    model = model_info["model"]

    # ---------------------------------------------------------------
    # Generate target rows.
    # ---------------------------------------------------------------

    target_df = get_target_rows(
        service,
        district,
        year,
    )

    # ---------------------------------------------------------------
    # Verify required model features.
    # ---------------------------------------------------------------

    missing_features = [
        feature
        for feature in config.FEATURE_COLUMNS
        if feature not in target_df.columns
    ]

    if missing_features:

        raise ValueError(
            "Target data is missing required model features:\n"
            f"{missing_features}"
        )

    # ---------------------------------------------------------------
    # Select features in the exact production order.
    # ---------------------------------------------------------------

    X_target = target_df[
        config.FEATURE_COLUMNS
    ].copy()

    # ---------------------------------------------------------------
    # Generate raw flood probabilities.
    #
    # IMPORTANT:
    # No threshold is applied here.
    # The model probability remains untouched.
    # ---------------------------------------------------------------

    probabilities = model.predict_proba(
        X_target
    )[:, 1]

    target_df = target_df.copy()

    target_df["flood_probability"] = probabilities

    # ---------------------------------------------------------------
    # Find the requested month's probability.
    # ---------------------------------------------------------------

    selected_rows = target_df[
        target_df["month"].astype(int)
        == selected_month
    ]

    if selected_rows.empty:

        raise ValueError(
            f"No prediction was generated for "
            f"month {selected_month}."
        )

    selected_probability = float(
        selected_rows.iloc[0][
            "flood_probability"
        ]
    )

    # ---------------------------------------------------------------
    # Find maximum June-October probability.
    #
    # THIS is the final year-level flood probability.
    # ---------------------------------------------------------------

    max_index = int(
        probabilities.argmax()
    )

    maximum_probability = float(
        probabilities[max_index]
    )

    maximum_probability_month = int(
        target_df.iloc[max_index]["month"]
    )

    # ---------------------------------------------------------------
    # Classification.
    #
    # Current production threshold = 50%.
    # ---------------------------------------------------------------

    flood_predicted = (
        maximum_probability
        >= DECISION_THRESHOLD
    )

    # ---------------------------------------------------------------
    # Training information.
    # ---------------------------------------------------------------

    training_start = model_info.get(
        "training_start"
    )

    training_end = model_info.get(
        "training_end"
    )

    training_rows = model_info.get(
        "training_rows"
    )

    training_positive_rows = model_info.get(
        "training_positive_rows"
    )

    if (
        training_start is not None
        and training_end is not None
    ):

        training_period = (
            f"{training_start}-{training_end}"
        )

    else:

        training_period = (
            "years before selected year"
        )

    return {
        "district": district,
        "year": year,
        "selected_month": selected_month,
        "selected_month_probability": selected_probability,
        "maximum_probability": maximum_probability,
        "maximum_probability_month": maximum_probability_month,
        "flood_predicted": flood_predicted,
        "decision_threshold": DECISION_THRESHOLD,
        "training_period": training_period,
        "training_start": training_start,
        "training_end": training_end,
        "training_rows": training_rows,
        "training_positive_rows": training_positive_rows,
        "target_df": target_df,
    }


# =====================================================================
# TERMINAL OUTPUT
# =====================================================================

def print_result(result: dict):
    """
    Display the prediction in a clean terminal format.
    """

    district = result["district"]
    year = result["year"]
    selected_month = result["selected_month"]

    selected_probability = (
        result["selected_month_probability"]
    )

    maximum_probability = (
        result["maximum_probability"]
    )

    maximum_probability_month = (
        result["maximum_probability_month"]
    )

    flood_predicted = (
        result["flood_predicted"]
    )

    threshold = (
        result["decision_threshold"]
    )

    target_df = result["target_df"]

    print()
    print("=" * 70)
    print("WEST BENGAL FLOOD CHRONOLOGICAL BACKTEST")
    print("=" * 70)

    print()
    print("INPUT")
    print("-" * 70)

    print(
        f"District : {district}"
    )

    print(
        f"Year     : {year}"
    )

    print(
        f"Month    : {selected_month} "
        f"({MONTH_NAMES[selected_month]})"
    )

    print()
    print("CHRONOLOGICAL TRAINING")
    print("-" * 70)

    print(
        f"Training period       : "
        f"{result['training_period']}"
    )

    print(
        f"Training rows         : "
        f"{result['training_rows']}"
    )

    print(
        f"Training positive rows: "
        f"{result['training_positive_rows']}"
    )

    print()
    print("MONTHLY MODEL PROBABILITIES")
    print("-" * 70)

    for _, row in target_df.sort_values(
        "month"
    ).iterrows():

        month = int(
            row["month"]
        )

        probability = float(
            row["flood_probability"]
        )

        marker = ""

        if month == selected_month:
            marker += "  <-- selected month"

        if month == maximum_probability_month:
            marker += "  <-- maximum"

        print(
            f"{MONTH_NAMES[month]:10s} : "
            f"{probability * 100:.6f}%"
            f"{marker}"
        )

    print()
    print("FINAL RESULT")
    print("-" * 70)

    print(
        f"Selected month probability : "
        f"{selected_probability * 100:.6f}%"
    )

    print(
        f"Final year-level probability: "
        f"{maximum_probability * 100:.6f}%"
    )

    print(
        f"Maximum probability month  : "
        f"{MONTH_NAMES[maximum_probability_month]}"
    )

    print(
        f"Decision threshold         : "
        f"{threshold * 100:.2f}%"
    )

    if flood_predicted:

        print(
            "Model decision             : "
            "FLOOD PREDICTED"
        )

    else:

        print(
            "Model decision             : "
            "NO FLOOD PREDICTED"
        )

    print()
    print("HISTORICAL EVENT REFERENCE")
    print("-" * 70)

    event_key = (
        year,
        district,
        selected_month,
    )

    if event_key in HISTORICAL_EVENTS:

        print(
            "Documented event reference : "
            "YES"
        )

        print(
            "This district/year/month is "
            "present in the research event list."
        )

    else:

        print(
            "Documented event reference : "
            "NO"
        )

        print(
            "This does NOT mean that no flood occurred."
        )

        print(
            "It only means that this exact "
            "district/year/month is not in the "
            "current curated event list."
        )

    print()
    print("=" * 70)
    print("BACKTEST COMPLETE")
    print("=" * 70)


# =====================================================================
# MAIN
# =====================================================================

def main():

    print()
    print("=" * 70)
    print("WEST BENGAL FLOOD MODEL")
    print("INTERACTIVE CHRONOLOGICAL BACKTEST")
    print("=" * 70)

    print()
    print(
        "Training rule:"
    )

    print(
        "Only years BEFORE the selected year are used for training."
    )

    print()
    print(
        "Final probability:"
    )

    print(
        "Maximum probability across June-October."
    )

    print()
    print(
        "Supported years:"
        f" {MIN_YEAR}-{MAX_YEAR}"
    )

    print(
        "Supported months:"
        " June-October"
    )

    print()

    # ---------------------------------------------------------------
    # Initialize production model.
    # ---------------------------------------------------------------

    try:

        service = HistoricalWBModel()

    except Exception as exc:

        print()
        print(
            "ERROR: Could not initialize HistoricalWBModel."
        )

        print(
            f"{type(exc).__name__}: {exc}"
        )

        return

    # ---------------------------------------------------------------
    # Get user input.
    # ---------------------------------------------------------------

    try:

        district = get_district(
            service
        )

        print()

        year = get_year()

        month = get_month()

    except KeyboardInterrupt:

        print()
        print(
            "Input cancelled by user."
        )

        return

    # ---------------------------------------------------------------
    # Perform prediction.
    # ---------------------------------------------------------------

    print()
    print(
        "Running chronological backtest..."
    )

    print(
        f"Target: {district} | "
        f"{year} | "
        f"{MONTH_NAMES[month]}"
    )

    print()

    try:

        result = predict_for_selection(
            service,
            district,
            year,
            month,
        )

    except Exception as exc:

        print()
        print("=" * 70)
        print("BACKTEST FAILED")
        print("=" * 70)

        print()
        print(
            f"Error type: {type(exc).__name__}"
        )

        print(
            f"Error     : {exc}"
        )

        print()
        print(
            "No prediction was produced."
        )

        return

    # ---------------------------------------------------------------
    # Display result.
    # ---------------------------------------------------------------

    print_result(
        result
    )


if __name__ == "__main__":
    main()