"""Generate the model-based Stiebel Eltron heat pump modules from the CSV maps.

Each register block in ``api/*.csv`` becomes a ``modbus_connection.model``
``Component`` of typed fields; a controller groups its components behind one
``ComponentGroup``. Contiguous repeated sub-units (a WPM's heat-pump modules and
per-circuit room temperatures) are emitted as ``repeating_group`` sub-components.
The module text is rendered from ``scripts/templates/module.py.j2``. Run from the
repo root: ``python scripts/generate.py``.
"""

from __future__ import annotations

import csv
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

TEMPLATES = Path(__file__).parent / "templates"


@dataclass
class Columns:
    """Indices of the CSV columns we read, which differ between WPM and LWZ exports."""

    name_col: int
    min_col: int
    max_col: int
    data_type_col: int
    unit_col: int
    writable_col: int
    suffix_col: int


WPM_COLUMNS = Columns(name_col=1, min_col=6, max_col=7, data_type_col=8, unit_col=9, writable_col=10, suffix_col=11)
LWZ_COLUMNS = Columns(name_col=1, min_col=5, max_col=6, data_type_col=7, unit_col=8, writable_col=9, suffix_col=10)


@dataclass
class Repeat:
    """A contiguous run of identical sub-units sharing a numbered suffix.

    Rows whose suffix is ``prefix`` followed by an index (``HP1`` .. ``HP6``) become
    one ``component_class`` sub-component, exposed on the parent as a list attribute.
    """

    prefix: str  # suffix stem before the index, e.g. "HP" or "ROOM TEMP HC"
    attr: str  # the parent list attribute, e.g. "heat_pumps"
    class_suffix: str  # the sub-component class suffix, e.g. "HeatPumpModule"
    stride: int  # registers per instance (the address step between instances)


@dataclass
class Block:
    """One register block: a CSV file mapped to a Component."""

    name: str  # e.g. "System Values"
    path: str  # relative to api/
    space: str  # "input" or "holding"
    energy: bool = False  # apply the LOW/HI + day-and-total energy handling
    repeats: list[Repeat] = field(default_factory=list)  # sub-units to fold out
    # A block real machines are known to refuse: read on its own and dropped
    # when the controller answers it with illegal data address, rather than
    # failing the whole poll. See ControllerComponents.
    optional: bool = False


@dataclass
class Controller:
    """A controller's component layout plus per-type extras.

    ``type`` is the class prefix and module stem ("Wpm" / "Lwz"); an LWZ is a
    Luft-Wärme-Zentrale (a ventilation/heat central), not only a heat pump.
    """

    type: str  # "Wpm" / "Lwz"
    columns: Columns
    blocks: list[Block]
    operating_mode: bool = False  # emit the OperatingMode enum + helpers (LWZ)
    compressor_starts: bool = False  # emit the combined compressor_starts (LWZ)


WPM = Controller(
    type="Wpm",
    columns=WPM_COLUMNS,
    blocks=[
        Block(
            "System Values",
            "wpm_system_values.csv",
            "input",
            repeats=[
                Repeat("HP", "heat_pumps", "HeatPumpModule", stride=7),
                Repeat("ROOM TEMP HC", "room_temperatures", "RoomTemperature", stride=4),
                Repeat("ROOM TEMP COOLING", "room_temperatures_cooling", "RoomTemperatureCooling", stride=1),
            ],
        ),
        Block("System Parameters", "wpm_system_parameters.csv", "holding"),
        Block("System State", "wpm_system_state.csv", "input"),
        Block("Energy Data", "wpm_energy_data.csv", "input", energy=True),
        Block("Energy Management Settings", "wpm_energy_management_settings.csv", "holding"),
        Block("Energy System Information", "wpm_energy_system_information.csv", "input"),
        Block("Extended System Values", "wpm_extended_system_values.csv", "input", optional=True),
        Block("Extended System State", "wpm_extended_system_state.csv", "input", optional=True),
        Block("Extended System Parameters", "wpm_extended_system_parameters.csv", "holding", optional=True),
        Block("Extended Energy Data", "wpm_extended_energy_data.csv", "input", energy=True, optional=True),
        Block("Extended Energy Management Settings", "wpm_extended_energy_management_settings.csv", "holding", optional=True),
        Block("Extended Energy System Information", "wpm_extended_energy_system_information.csv", "input", optional=True),
        # Flow temperatures of heating circuits 4 and 5 (WPE extension module), not
        # in the manual. Kept apart from the HK 3 pair so that a controller refusing
        # them only drops this block.
        Block("Heating Circuit 4 5 Values", "wpm_heating_circuit_4_5_values.csv", "input", optional=True),
        # THZ 5.1/7.1 (ISG Connect) ventilation. Other WPM machines refuse it.
        Block("Ventilation Values", "wpm_ventilation_values.csv", "input", optional=True),
        Block("Ventilation Parameters", "wpm_ventilation_parameters.csv", "holding", optional=True),
    ],
)

WPM3 = Controller(
    type="Wpm3",
    columns=WPM_COLUMNS,
    blocks=[
        Block(
            "System Values",
            "wpm_system_values.csv",
            "input",
            repeats=[
                Repeat("HP", "heat_pumps", "HeatPumpModule", stride=7),
            ],
        ),
        Block("System Parameters", "wpm_system_parameters.csv", "holding"),
        Block("System State", "wpm_system_state.csv", "input"),
        Block("Energy Data", "wpm_energy_data.csv", "input", energy=True),
        Block("Energy Management Settings", "wpm_energy_management_settings.csv", "holding"),
        Block("Energy System Information", "wpm_energy_system_information.csv", "input"),
    ],
)

WPM3i = Controller(
    type="Wpm3i",
    columns=WPM_COLUMNS,
    blocks=[
        Block("System Values", "wpm_system_values.csv", "input"),
        Block("System Parameters", "wpm_system_parameters.csv", "holding"),
        Block("System State", "wpm_system_state.csv", "input"),
        Block("Energy Data", "wpm_energy_data.csv", "input", energy=True),
        Block("Energy Management Settings", "wpm_energy_management_settings.csv", "holding"),
        Block("Energy System Information", "wpm_energy_system_information.csv", "input"),
    ],
)

LWZ = Controller(
    type="Lwz",
    columns=LWZ_COLUMNS,
    blocks=[
        Block("System Values", "lwz_system_values.csv", "input"),
        Block("System Parameters", "lwz_system_parameters.csv", "holding"),
        Block("System State", "lwz_system_state.csv", "input"),
        Block("Energy Data", "lwz_energy_data.csv", "input", energy=True),
        Block("Energy Management Settings", "lwz_energy_management_settings.csv", "holding"),
        Block("Energy System Information", "lwz_energy_system_information.csv", "input"),
        Block("Extended Energy Data", "lwz_extended_energy_data.csv", "input", energy=True, optional=True),
        Block("Extended Energy Management Settings", "lwz_extended_energy_management_settings.csv", "holding", optional=True),
        Block("Extended Energy System Information", "lwz_extended_energy_system_information.csv", "input", optional=True),
    ],
    operating_mode=True,
    compressor_starts=True,
)

# Experimental, read-only: an ISG-connected WPM G (Genesis family) answers this
# separate FC04 map. Only System Values is required, so a firmware without the
# status or alarm blocks still yields the temperatures. A refused optional block
# leaves all of its fields unknown, never "off". Issue pail23/stiebel_eltron_isg_component#684.
WPMG = Controller(
    type="WpmG",
    columns=WPM_COLUMNS,
    blocks=[
        Block("System Values", "wpmg_system_values.csv", "input"),
        Block("System State", "wpmg_system_state.csv", "input", optional=True),
        Block("Alarms", "wpmg_alarms.csv", "input", optional=True),
    ],
)


def python_name(name: str, suffix: str = "") -> str:
    """A register's enum/attribute stem, suffix-disambiguated (pre-lowercasing)."""
    result = name.strip() if suffix == "" else name + "_" + suffix.strip()
    for c in "–- /":
        result = result.replace(c, "_")
    return result.replace(".", "")


def attr(name: str, suffix: str = "") -> str:
    """The snake_case attribute name for a register."""
    return python_name(name, suffix).lower()


def class_name(block_name: str) -> str:
    """The Component subclass suffix for a block (e.g. 'System Values' -> 'SystemValues')."""
    return block_name.replace(" ", "")


def field_attr(block_name: str) -> str:
    """The API attribute holding a block's component (e.g. 'system_values')."""
    return block_name.lower().replace(" ", "_")


def _number(text: str) -> float | int | None:
    """Parse a CSV min/max cell into a number, or None when blank."""
    text = text.strip()
    if not text:
        return None
    value = float(text)
    return int(value) if value.is_integer() else value


# What a register of each data type can hold: a gauge is a signed word at its
# scale, without the word the unavailable marker takes, and the others are an
# unsigned word. This bounds a write the manual gives no range for.
_REGISTER_RANGES: dict[str, tuple[float, float]] = {
    "2": (-3276.7, 3276.7),
    "7": (-327.67, 327.67),
    "6": (0, 65535),
    "8": (0, 65535),
}

# Not a Stiebel data type: an unsigned 32-bit counter over two words, high word
# first. The WPM G map uses it for its operating hours, whose word order was
# measured on two units in pail23/stiebel_eltron_isg_component#684 because the
# manual prints the words the other way round. The CSV row carries the high
# word's address; the low word follows it. An unserved counter answers 0x8000 in
# both words.
_WIDE_TYPES = {"U32": 2}


def _write_validator(data_type: str, low: float | None, high: float | None) -> str:
    """Render the validator of a writable row.

    The documented range guards the write. Where the manual gives none, the
    range the register can hold does: a setpoint of 4000 would otherwise be
    written as 40000 and read back as -2553.6. A data type that holds a whole
    number also refuses a fraction, which its field would cut off.
    """
    register_low, register_high = _REGISTER_RANGES[data_type]
    low = register_low if low is None else low
    high = register_high if high is None else high
    validator = "whole_in_range" if data_type in ("6", "8") else "in_range"
    return f"{validator}({low}, {high})"


def _field_factory(row: list[str], cols: Columns, *, writable: bool, nan: str = "UNAVAILABLE") -> str:
    """Render the field factory call for one register row."""
    name, data_type, unit = row[cols.name_col], row[cols.data_type_col], row[cols.unit_col]
    unit_arg = f', unit="{unit}"' if unit else ""
    low, high = _number(row[cols.min_col]), _number(row[cols.max_col])
    wire = int(row[0]) - 1
    if data_type == "U32":
        if writable:
            raise ValueError(f"{name!r}: 32-bit counters are read-only")
        return f"uint32({wire}, nan=0x80008000{unit_arg})"
    if data_type not in _REGISTER_RANGES:
        raise ValueError(f"unhandled data type {data_type!r} for {name!r}")
    writable_arg = f", writable={_write_validator(data_type, low, high)}" if writable else ""
    if data_type == "2":
        return f"gauge({wire}, 0.1, nan={nan}{unit_arg}{writable_arg})"
    if data_type == "7":
        return f"gauge({wire}, 0.01, nan={nan}{unit_arg}{writable_arg})"
    if data_type in ("6", "8"):
        # A documented 0..1 range is a flag, not a number worth comparing, and
        # boolean() also turns an out-of-spec code into None rather than a
        # value that reads as on. It takes no unit, and none of these carry one.
        # The range still guards writes: boolean() encodes whatever int() makes
        # of the value, so without the validator a 2 would reach the register.
        if (low, high) == (0, 1):
            return f"boolean({wire}, nan={nan}{writable_arg})"
    return f"integer({wire}, signed=False, nan={nan}{unit_arg}{writable_arg})"


@dataclass
class SubComponent:
    """A repeated sub-unit rendered as its own Component class."""

    class_name: str
    register_space: str
    fields: list[str] = field(default_factory=list)


@dataclass
class Component:
    """A rendered component: field/repeat/property source plus energy metadata."""

    class_name: str
    member: str  # the API attribute holding this component
    register_space: str
    ranges_const: str = ""
    addresses: set[int] = field(default_factory=set)  # wire addresses defined by the CSV rows
    fields: list[str] = field(default_factory=list)  # "attr = factory(...)"
    repeats: list[str] = field(default_factory=list)  # "attr = repeating_group(...)"
    compressor_starts: bool = False
    day_and_total: list[tuple[str, str, str]] = field(default_factory=list)
    optional: bool = False  # read on its own, and dropped when the controller refuses it


def _read_rows(api_path: Path, block: Block) -> list[list[str]]:
    with (api_path / block.path).open() as handle:
        return list(csv.reader(handle))[1:]


def _addresses(rows: list[list[str]], cols: Columns) -> set[int]:
    """Return the wire addresses represented by CSV rows, including repeats and both words of a wide value."""
    addresses: set[int] = set()
    wide: set[int] = set()  # words a multi-register value already claims
    for row in rows:
        width = _WIDE_TYPES.get(row[cols.data_type_col], 1)
        words = set(range(int(row[0]) - 1, int(row[0]) - 1 + width))
        if words & wide or (width > 1 and words & addresses):
            raise ValueError(f"row {row[0]} {row[cols.name_col]!r} overlaps the words of a 32-bit value")
        addresses |= words
        if width > 1:
            wide |= words
    return addresses


def _match_repeat(suffix: str, repeats: list[Repeat]) -> tuple[Repeat, int] | None:
    """Return the repeat a row's suffix belongs to (with its index), if any."""
    suffix = suffix.strip()
    for repeat in repeats:
        match = re.fullmatch(re.escape(repeat.prefix) + r"\s*(\d+)", suffix)
        if match:
            return repeat, int(match.group(1))
    return None


def _repeating_sub_component(repeat: Repeat, by_index: dict[int, list[list[str]]], controller: Controller, space: str) -> tuple[SubComponent, str]:
    """Build the sub-component class and the parent's ``repeating_group`` line."""
    indices = sorted(by_index)
    if indices != list(range(indices[0], indices[0] + len(indices))):
        raise ValueError(f"{repeat.prefix!r} instances are not consecutive: {indices}")
    instance_zero = sorted(by_index[indices[0]], key=lambda row: int(row[0]))
    base = int(instance_zero[0][0]) - 1
    # Every later instance must sit a whole ``stride`` past the first.
    for offset, index in enumerate(indices):
        start = min(int(row[0]) - 1 for row in by_index[index])
        if start != base + offset * repeat.stride:
            raise ValueError(f"{repeat.prefix}{index} starts at {start}, expected stride {repeat.stride}")

    sub_class = f"{controller.type}{repeat.class_suffix}"
    sub = SubComponent(sub_class, space)
    seen: set[str] = set()
    for row in instance_zero:
        attribute = attr(row[controller.columns.name_col])
        if attribute in seen:
            raise ValueError(f"duplicate attribute {attribute!r} in {sub_class}")
        seen.add(attribute)
        # A WPMsystem (controller 449) coming back from a power cut answered its
        # first poll with -40.0 (raw 0xFE70) as room temperature and relative
        # humidity of heating circuits 4 and 5 (served by its WPE extension),
        # before their room units had reported; the next poll a few minutes
        # later was normal. -40 % humidity is impossible and -40 C is no room
        # reading, so both read as unavailable. The instances share this class,
        # so the marker covers all five circuits. Measured on the WPM only.
        startup_placeholder = controller.type == "Wpm" and (space, int(row[0]) - 1) in {
            ("input", 583),  # actual_temperature
            ("input", 585),  # relative_humidity
        }
        nan = "(UNAVAILABLE, 0xFE70)" if startup_placeholder else "UNAVAILABLE"
        sub.fields.append(f"{attribute} = {_field_factory(row, controller.columns, writable=False, nan=nan)}")
    line = f"{repeat.attr} = repeating_group({len(indices)}, {sub_class}, stride={repeat.stride})"
    return sub, line


def _plain_component(block: Block, rows: list[list[str]], controller: Controller) -> tuple[Component, list[SubComponent]]:
    cols = controller.columns
    component = Component(
        f"{controller.type}{class_name(block.name)}",
        field_attr(block.name),
        block.space,
        addresses=_addresses(rows, cols),
    )
    groups: dict[str, dict[int, list[list[str]]]] = {repeat.attr: {} for repeat in block.repeats}
    seen: set[str] = set()
    for row in rows:
        hit = _match_repeat(row[cols.suffix_col], block.repeats)
        if hit is not None:
            repeat, index = hit
            groups[repeat.attr].setdefault(index, []).append(row)
            continue
        attribute = attr(row[cols.name_col], row[cols.suffix_col])
        if attribute in seen:
            raise ValueError(f"duplicate attribute {attribute!r} in {block.name}")
        seen.add(attribute)
        writable = "w" in row[cols.writable_col]
        # Issue #64: these WPM3i optional settings use 0x9000 when off.
        # Four views were measured off; min_source_temperature was measured
        # at -9 C and identified as switchable by the reported ISG metadata.
        # A WPMsystem (controller 449) was measured off on the same four views,
        # and its ISG web page shows "Off" for them (FIXED VALUE OPERATION,
        # LOWER APP LIMIT HZG/WW). Its min_source_temperature reads 0x8000, so
        # that one stays WPM3i only.
        # Do not extend this to other models merely sharing the CSV rows.
        # https://github.com/ThyMYthOS/python-stiebel-eltron/issues/64
        measured_off = {
            "Wpm3i": {
                ("input", 516),  # set_fixed_temperature
                ("input", 532),  # application_limit_hzg
                ("input", 533),  # application_limit_ww
                ("input", 536),  # min_source_temperature
                ("holding", 1507),  # fixed_value_operation
            },
            "Wpm": {
                ("input", 516),  # set_fixed_temperature
                ("input", 532),  # application_limit_hzg
                ("input", 533),  # application_limit_ww
                ("holding", 1507),  # fixed_value_operation
            },
        }
        switched_off = (block.space, int(row[0]) - 1) in measured_off.get(controller.type, set())
        nan = "(UNAVAILABLE, 0x9000)" if switched_off else "UNAVAILABLE"
        component.fields.append(f"{attribute} = {_field_factory(row, cols, writable=writable, nan=nan)}")

    sub_components: list[SubComponent] = []
    for repeat in block.repeats:
        sub, line = _repeating_sub_component(repeat, groups[repeat.attr], controller, block.space)
        sub_components.append(sub)
        component.repeats.append(line)

    component.compressor_starts = controller.compressor_starts and block.name == "System Values"
    return component, sub_components


def _following_word(rows: list[list[str]], index: int, block: Block, cols: Columns, prefix: str) -> list[str]:
    """The row after ``index``, which must carry the ``prefix`` word of the same counter.

    The energy CSVs spell a counter as adjacent rows: a DAY row is followed by
    its total's LOW word, and a LOW word by its HI word, each one address up.
    The generator pairs them by position, so a CSV that breaks the order fails
    here instead of silently pairing the wrong registers.
    """
    row = rows[index]
    expected = int(row[0]) + 1
    following = rows[index + 1] if index + 1 < len(rows) else None
    if following is None or not following[cols.suffix_col].startswith(prefix) or int(following[0]) != expected:
        raise ValueError(f"{block.name}: row {row[0]} {row[cols.name_col]!r} must be followed by its {prefix} word at {expected}")
    return following


def _energy_component(block: Block, rows: list[list[str]], controller: Controller) -> Component:
    """Energy block: LOW/HI pairs combine in a scaled_sum; DAY rows gain a running total."""
    cols = controller.columns
    component = Component(
        f"{controller.type}{class_name(block.name)}",
        field_attr(block.name),
        block.space,
        addresses=_addresses(rows, cols),
    )
    seen: set[str] = set()

    def add(attribute: str, source: str) -> None:
        if attribute in seen:
            raise ValueError(f"duplicate attribute {attribute!r} in {block.name}")
        seen.add(attribute)
        component.fields.append(f"{attribute} = {source}")

    for index, row in enumerate(rows):
        name, suffix = row[cols.name_col], row[cols.suffix_col]
        wire, unit = int(row[0]) - 1, row[cols.unit_col]
        if suffix[:2] == "HI":
            continue  # consumed by the preceding LOW row's scaled_sum
        if suffix[:3] == "LOW":
            # kWh (LOW) + MWh (HI) summed into a single counter, in kWh.
            _following_word(rows, index, block, cols, "HI")
            add(attr(name, suffix[3:].strip()), f'scaled_sum({wire}, (1, 1000), unit="{unit}")')
            continue
        add(attr(name, suffix), _field_factory(row, cols, writable=False))
        if name[-3:] == "DAY":
            following = _following_word(rows, index, block, cols, "LOW")
            total = attr(following[cols.name_col], following[cols.suffix_col][3:].strip())
            running = attr(name + "_AND_TOTAL", suffix)
            component.day_and_total.append((attr(name, suffix), total, running))
    return component


def _ranges_const(controller: Controller, space: str) -> str:
    """The module-level range-constant name for a controller's register space."""
    return f"{controller.type.upper()}_{space.upper()}_RANGES"


def _coalesce(spans: set[tuple[int, int]]) -> tuple[tuple[int, int], ...]:
    """Join spans that touch or overlap into the readable runs they describe.

    The CSVs are split the way the manual documents the registers, not the way
    the controller serves them: the energy block ending at 3642 and the
    extended one starting at 3643 have nothing between them, so they are one
    run. A gap in the emitted map is what stops a read from crossing it, so
    keeping the documentation's seam would forbid reads the device answers.
    """
    joined: list[tuple[int, int]] = []
    for low, high in sorted(spans):
        if joined and low <= joined[-1][1] + 1:
            joined[-1] = (joined[-1][0], max(joined[-1][1], high))
        else:
            joined.append((low, high))
    return tuple(joined)


def _ranges_by_space(components: list[Component]) -> dict[str, tuple[tuple[int, int], ...]]:
    """The device-wide readable ranges per space, split at unmapped addresses."""
    addresses: dict[str, set[int]] = {}
    for component in components:
        addresses.setdefault(component.register_space, set()).update(component.addresses)
    return {space: _coalesce({(address, address) for address in space_addresses}) for space, space_addresses in addresses.items()}


def _imports(controller: Controller, components: list[Component], sub_components: list[SubComponent]) -> list[str]:
    """The import lines the rendered module needs, given what it uses.

    Field lines of the repeated sub-components count too: a factory used only
    inside a repeating group still has to be imported.
    """
    lines = [line for component in components for line in component.fields] + [line for sub in sub_components for line in sub.fields]
    model = ["Component", "gauge", "integer", "Raw"]
    if any("boolean(" in line for line in lines):
        model.append("boolean")
    if any(component.repeats for component in components):
        model.append("repeating_group")
    if any("uint32(" in line for line in lines):
        model.append("uint32")
    local = ["UNAVAILABLE"]
    if any(block.energy for block in controller.blocks):
        local.append("scaled_sum")
    for validator in ("in_range", "whole_in_range"):
        if any(f"={validator}(" in line for line in lines):
            local.append(validator)

    lines = []
    if controller.operating_mode:
        lines += ["from enum import Enum", ""]
    lines.append("from modbus_connection import ModbusUnit")
    lines.append(f"from modbus_connection.model import {', '.join(sorted(model))}")
    lines.append("")
    lines.append(f"from . import {', '.join(sorted(local))}")
    lines.append("from ._components import ControllerComponents")
    if any(component.day_and_total for component in components):
        lines.append("from ._day_and_total import DayAndTotalCounter")
    return lines


def _filter_rows(rows: list[list[str]], filter_column: int) -> list[list[str]]:
    """Filter out rows where the specified column is not empty."""
    if filter_column < 0:
        return rows
    return [row for row in rows if len(row[filter_column]) > 0]


def build(controller: Controller, root: Path) -> dict[str, object]:
    """Assemble the render context for a controller module."""
    api_path = root / "api"
    components: list[Component] = []
    sub_components: list[SubComponent] = []
    filter_column = -1
    if controller.type == "Wpm3":
        filter_column = 3
    elif controller.type == "Wpm3i":
        filter_column = 4
    for block in controller.blocks:
        rows = _read_rows(api_path, block)
        rows = _filter_rows(rows, filter_column)
        if not rows:
            continue
        if block.energy:
            component = _energy_component(block, rows, controller)
        else:
            component, subs = _plain_component(block, rows, controller)
            sub_components += subs
        component.optional = block.optional
        components.append(component)

    ranges = _ranges_by_space(components)
    for component in components:
        component.ranges_const = _ranges_const(controller, component.register_space)

    return {
        "imports": _imports(controller, components, sub_components),
        "range_lines": [f"{_ranges_const(controller, space)} = {ranges[space]!r}" for space in sorted(ranges)],
        "operating_mode": controller.operating_mode,
        "lwz_helpers": controller.operating_mode,
        "sub_components": sub_components,
        "components": components,
        "api_class": f"{controller.type}StiebelEltronAPI",
        "members": [(component.member, component.class_name) for component in components],
        # The start retry re-reads a refused run from an earlier address, across
        # unmapped gaps. No WPM G has needed it, and its System State is all
        # flags, where a gap word answered as 0 would read as "off" instead of
        # unknown, so the WPM G drops a refused optional run instead.
        "retry_register_start": controller.type in {"Wpm", "Wpm3", "Wpm3i"},
        "required_members": [component.member for component in components if not component.optional],
        "optional_members": [component.member for component in components if component.optional],
        "holding_ranges_const": _ranges_const(controller, "holding"),
        "input_ranges_const": _ranges_const(controller, "input"),
    }


def generate(controller: Controller, root: Path, env: Environment) -> None:
    """Render and write a controller module."""
    output = env.get_template("module.py.j2").render(**build(controller, root))
    (root / f"pystiebeleltron/{controller.type.lower()}.py").write_text(output)


def main() -> None:
    """Generate every controller module, then format it with ruff."""
    root = Path.cwd()
    env = Environment(loader=FileSystemLoader(TEMPLATES), trim_blocks=True, lstrip_blocks=True, keep_trailing_newline=True)
    paths = []
    for controller in (WPM, WPM3, WPM3i, LWZ, WPMG):
        generate(controller, root, env)
        paths.append(str(root / f"pystiebeleltron/{controller.type.lower()}.py"))
    subprocess.run(["ruff", "format", *paths], check=True)
    subprocess.run(["ruff", "check", "--fix", "--quiet", *paths], check=True)
    print("Done!")


if __name__ == "__main__":
    main()
