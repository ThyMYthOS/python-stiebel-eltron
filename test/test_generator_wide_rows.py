"""The generator's read-only 32-bit counter type and its import detection."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("generate_script_wide", Path(__file__).parents[1] / "scripts/generate.py")
assert spec is not None and spec.loader is not None
generate = importlib.util.module_from_spec(spec)
# The script's dataclasses resolve their postponed annotations through sys.modules.
sys.modules[spec.name] = generate
spec.loader.exec_module(generate)

BLOCK = generate.Block("System Values", "unused.csv", "input")


def _row(address: int, name: str, data_type: str = "6", unit: str = "", writable: str = "r", suffix: str = "") -> list[str]:
    """A WPM-layout row: documentation address, name, blanks, comment, no range, type, unit, access, suffix."""
    return [str(address), name, "", "", "", "", "", "", data_type, unit, writable, suffix]


def test_u32_row_reads_two_words_high_word_first() -> None:
    component, _ = generate._plain_component(BLOCK, [_row(6050, "OPERATING HOURS COMPRESSOR", "U32", "h")], generate.WPMG)

    assert component.fields == ['operating_hours_compressor = uint32(6049, nan=0x80008000, unit="h")']
    assert component.addresses == {6049, 6050}


def test_writable_u32_row_is_refused() -> None:
    with pytest.raises(ValueError, match="read-only"):
        generate._plain_component(BLOCK, [_row(6050, "OPERATING HOURS COMPRESSOR", "U32", "h", "r/w")], generate.WPMG)


@pytest.mark.parametrize(
    "rows",
    [
        pytest.param([_row(6050, "HOURS", "U32", "h"), _row(6051, "ON THE LOW WORD")], id="row-on-the-low-word"),
        pytest.param([_row(6051, "BEFORE"), _row(6050, "HOURS", "U32", "h")], id="u32-over-an-earlier-row"),
        pytest.param([_row(6050, "HOURS", "U32", "h"), _row(6051, "MORE HOURS", "U32", "h")], id="two-u32-overlapping"),
    ],
)
def test_rows_overlapping_a_u32_are_refused(rows: list[list[str]]) -> None:
    with pytest.raises(ValueError, match="overlaps"):
        generate._addresses(rows, generate.WPM_COLUMNS)


def test_imports_cover_factories_used_only_in_repeated_sub_components() -> None:
    sub = generate.SubComponent("WpmGThing", "input", ['hours = uint32(0, nan=0x80008000, unit="h")', "flag = boolean(2, nan=UNAVAILABLE)"])

    imports = generate._imports(generate.WPMG, [], [sub])

    model_line = next(line for line in imports if line.startswith("from modbus_connection.model import"))
    assert "uint32" in model_line
    assert "boolean" in model_line
