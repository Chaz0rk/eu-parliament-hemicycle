from __future__ import annotations

import math

import numpy as np
import pandas as pd

from src.config import GROUP_VISUAL_ORDER


def build_hemicycle_layout(members_for_layout: pd.DataFrame) -> pd.DataFrame:
    """
    Build a stylized hemicycle layout.

    This is not the official seating chart. It is a readable analytical layout:
    MEPs are grouped by European political group and placed in a semicircle.
    """
    df = members_for_layout.copy()
    df["group_order"] = df["group_code"].map(GROUP_VISUAL_ORDER).fillna(999)
    df = df.sort_values(["group_order", "group_code", "country_code", "full_name", "member_id"]).reset_index(drop=True)

    n = len(df)
    if n == 0:
        raise ValueError("No members available for layout.")

    # Create rows from front to back. Capacities add up to >720 for current EP size.
    row_capacities = [28, 36, 44, 52, 60, 68, 76, 84, 92, 100, 108]
    seats = []

    for row_index, capacity in enumerate(row_capacities):
        radius = 1.0 + row_index * 0.42
        # Leave a bit of margin at both sides so the chart reads like an assembly chamber.
        angles = np.linspace(math.pi * 0.08, math.pi * 0.92, capacity)
        for seat_in_row, theta in enumerate(angles):
            seats.append(
                {
                    "layout_index": len(seats),
                    "row_index": row_index,
                    "seat_in_row": seat_in_row,
                    "x": radius * math.cos(theta),
                    "y": radius * math.sin(theta),
                }
            )
            if len(seats) >= n:
                break
        if len(seats) >= n:
            break

    if len(seats) < n:
        raise ValueError(f"Not enough generated seats for {n} members.")

    seat_df = pd.DataFrame(seats[:n])
    return pd.concat([df.reset_index(drop=True), seat_df.reset_index(drop=True)], axis=1)
