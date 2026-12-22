"""
flood_label.py

Canonical flood-label calculation for the WB flood model.

The flood fraction is calculated as:

    flood_pixels inside district
    --------------------------------
    valid raster pixels inside district

This avoids using the cropped bounding-box size as the denominator.

The implementation uses:
- rasterio.mask.mask()
- crop=True
- filled=False
- all_touched=False

`filled=False` is important because pixels outside the district polygon
are kept masked rather than being filled with 0 and included in the
denominator.
"""

from __future__ import annotations

from typing import Any, Dict

from rasterio.mask import mask as rio_mask

from backend import config


def district_flood_stats(
    tif_dataset: Any,
    geometry: Any,
) -> Dict[str, float | int]:
    """
    Calculate flood coverage for a single district polygon.

    Parameters
    ----------
    tif_dataset:
        An opened rasterio dataset containing the binary flood raster.

    geometry:
        District polygon geometry in the same CRS as the raster.

    Returns
    -------
    dict
        Contains:
        - flood_pixels
        - valid_pixels
        - flood_fraction
        - flood_percent

    Notes
    -----
    Only pixels inside the district polygon are included in the
    denominator.

    `all_touched=False` means raster pixels are included when their
    center falls inside the polygon. This matches the existing
    center-pixel diagnostic methodology and minimizes unintended
    changes to the current pipeline.
    """

    try:
        out_image, _ = rio_mask(
            tif_dataset,
            [geometry],
            crop=True,
            filled=False,
            all_touched=False,
        )
    except ValueError:
        # Geometry does not overlap the raster.
        return {
            "flood_pixels": 0,
            "valid_pixels": 0,
            "flood_fraction": 0.0,
            "flood_percent": 0.0,
        }

    band = out_image[0]

    # `band` is a masked array because filled=False.
    valid_mask = ~band.mask

    valid_pixels = int(valid_mask.sum())

    if valid_pixels == 0:
        return {
            "flood_pixels": 0,
            "valid_pixels": 0,
            "flood_fraction": 0.0,
            "flood_percent": 0.0,
        }

    flood_pixels = int(
        ((band.data == config.FLOOD_PIXEL_VALUE) & valid_mask).sum()
    )

    flood_fraction = float(flood_pixels) / float(valid_pixels)

    return {
        "flood_pixels": flood_pixels,
        "valid_pixels": valid_pixels,
        "flood_fraction": flood_fraction,
        "flood_percent": flood_fraction * 100.0,
    }


def district_flood_fraction(
    tif_dataset: Any,
    geometry: Any,
) -> float:
    """
    Return the flood fraction for a district.

    This is the simple production-facing helper.
    """

    stats = district_flood_stats(
        tif_dataset,
        geometry,
    )

    return float(stats["flood_fraction"])


def district_is_flooded(
    tif_dataset: Any,
    geometry: Any,
    threshold: float | None = None,
) -> bool:
    """
    Determine whether a district crosses the configured flood threshold.

    Parameters
    ----------
    tif_dataset:
        Opened flood raster.

    geometry:
        District polygon.

    threshold:
        Flood fraction threshold. If omitted, uses
        config.FLOOD_PIXEL_THRESHOLD.
    """

    if threshold is None:
        threshold = config.FLOOD_PIXEL_THRESHOLD

    flood_fraction = district_flood_fraction(
        tif_dataset,
        geometry,
    )

    return flood_fraction >= threshold