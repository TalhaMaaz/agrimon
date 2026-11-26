"""List the Sentinel-2 passes of a tile and year, one per acquisition."""
import re

import pandas as pd


def dedupe(ids):
    """Keep the newest processing of each acquisition.

    Item ids look like S2B_MSIL2A_<acquisition>[_N<baseline>]_R<orbit>_T<tile>_<processing time>; the same acquisition is
    sometimes published twice (reprocessing), and the later processing time wins.
    """
    best = {}
    for i in ids:
        # Earth Engine's PRODUCT_ID also holds the baseline (N0511); drop it so versions compare as one date
        key = "_".join(x for x in i.split("_")[:-1] if not re.fullmatch(r"N\d{4}", x))
        if key not in best or i > best[key]:
            best[key] = i
    return sorted(best.values())


def list_passes(catalog, collection, tile, year, bbox_lonlat):
    """STAC items of `tile` in `year`, deduplicated; returns (items by id, passes table)."""
    items = {i.id: i for i in catalog.search(collections=[collection], bbox=list(bbox_lonlat),
                                             datetime=f"{year}-01-01/{year}-12-31").items()
             if i.properties["s2:mgrs_tile"] == tile}
    keep = dedupe(items)
    rows = [dict(pass_id=i, tile_group=tile, date=pd.Timestamp(items[i].datetime).tz_localize(None).normalize(),
                 year=year, processing_version=items[i].properties["s2:processing_baseline"],
                 platform=items[i].properties.get("platform")) for i in keep]
    return {i: items[i] for i in keep}, pd.DataFrame(rows)
