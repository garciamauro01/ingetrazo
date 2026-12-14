# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Marco Sumari Tellez and IngeTrazo contributors and Pair Programmer.
"""Tests for the pure divider-drag rules of the continuous wardrobe."""
from __future__ import annotations

import pytest

from trazomob.domain.wardrobe import BaySpec, WardrobeSpec, ZoneSpec
from trazomob.domain.wardrobe_drag import (
    divider_boundaries_mm,
    divider_handles_mm,
    resolve_divider_drag,
    snap_boundary_mm,
)


def _spec(count: int = 3, **bay_kwargs) -> WardrobeSpec:
    return WardrobeSpec(
        width_mm=2700.0,
        height_mm=2400.0,
        depth_mm=600.0,
        side_panel_mm=18.0,
        bays=[
            BaySpec(interior=[ZoneSpec("hanging")], **bay_kwargs)
            for _ in range(count)
        ],
        fronts="sliding",
    )


def test_boundaries_are_the_centres_of_the_shared_dividers():
    boundaries = divider_boundaries_mm(_spec())

    # usable = 2700 - 2*18 = 2664; minus two 18 mm dividers -> 876 per bay.
    assert boundaries == pytest.approx([903.0, 1797.0])


def test_dragging_a_divider_changes_only_the_two_adjacent_bays():
    result = resolve_divider_drag(_spec(), 0, 97.0)

    assert result is not None
    assert result.divider_index == 0
    assert result.boundary_mm == pytest.approx(1000.0)
    assert result.widths == pytest.approx([973.0, 779.0, 876.0])
    # The second divider is untouched by the first one moving.
    assert divider_boundaries_mm(result.spec) == pytest.approx([1000.0, 1797.0])
    # The run still closes on the same total width.
    assert sum(result.widths) + 2 * 18.0 == pytest.approx(2664.0)


def test_dragging_clamps_to_the_minimum_bay_width():
    result = resolve_divider_drag(_spec(), 0, -1000.0, min_bay_mm=350.0)

    assert result is not None
    assert result.clamped is True
    assert result.widths[0] == pytest.approx(350.0)
    assert result.widths[1] == pytest.approx(2700.0 - 36.0 - 2 * 18.0 - 350.0 - 876.0)
    assert min(result.widths) >= 350.0


def test_dragging_snaps_to_a_nearby_candidate():
    result = resolve_divider_drag(
        _spec(), 0, 100.0, candidates=[1000.0], tolerance_mm=12.0)

    assert result is not None
    assert result.boundary_mm == pytest.approx(1000.0)
    assert result.snapped_to == "candidate"


def test_snap_falls_back_to_the_centimetre_grid():
    assert snap_boundary_mm(1003.4) == (1000.0, "grid")
    assert snap_boundary_mm(1006.0) == (1010.0, "grid")
    assert snap_boundary_mm(999.0, step_mm=5.0) == (1000.0, "grid")


def test_no_movement_returns_none():
    assert resolve_divider_drag(_spec(), 0, 0.0) is None
    assert resolve_divider_drag(_spec(), 5, 100.0) is None


def test_handles_skip_boundaries_without_a_panel():
    spec = _spec()
    spec.bays[0].side_panel = "none"

    # First boundary is "none" (no panel), the second is still shared.
    assert divider_handles_mm(spec) == [(1, pytest.approx(1791.0))]


def test_own_boundary_still_has_a_handle():
    spec = _spec()
    spec.bays[1].side_panel = "own"

    handle_indexes = [index for index, _ in divider_handles_mm(spec)]
    assert handle_indexes == [0, 1]
    # An own boundary consumes two panels, so the bays are slightly narrower
    # and the first divider starts right after the left cladding + clear bay.
    boundaries = divider_boundaries_mm(spec)
    assert boundaries[0] == pytest.approx(900.0)
