> **WPM-2 development branch:** [register corrections, scope and validation](#wpm-2--wpl-18-cool-development-support). The upstream release badges below do not describe this branch.

<p align=center>
    <img src="https://www.stiebel-eltron.de/content/dam/ste/logo-stiebel-eltron.svg"/>
</p>
<p align=center>
    <a href="https://pypi.org/project/pystiebeleltron/"><img src="https://img.shields.io/pypi/v/pystiebeleltron.svg"/></a>
    <a href="https://github.com/ThyMYthOS/python-stiebel-eltron/actions/workflows/test-python-package.yml"><img src="https://github.com/ThyMYthOS/python-stiebel-eltron/actions/workflows/test-python-package.yml/badge.svg"/></a>
    <!--a href='https://coveralls.io/github/fucm/python-stiebel-eltron?branch=master'><img src='https://coveralls.io/repos/github/fucm/python-stiebel-eltron/badge.svg?branch=master' alt='Coverage Status' /></a>
  <img src="https://img.shields.io/github/license/ThyMYthOS/python-stiebel-eltron.svg"/></a Maybe use https://github.com/marketplace/actions/coverage-badge-->
</p>

# python-stiebel-eltron
Python API for interacting with the STIEBEL ELTRON ISG web gateway via modbus for controlling integral ventilation units and heat pumps.

This module is based on the STIEBEL ELTRON [modbus user manual](https://www.stiebel-eltron.ch/content/dam/ste/ch/de/downloads/kundenservice/smart-home/Modbus/Modbus%20Bedienungsanleitung.pdf), but is not official, developed, supported or endorsed by Stiebel Eltron GmbH & Co. KG. For questions and other inquiries, use the issue tracker in this repo please.

## Requirements
You need to have [Python](https://www.python.org) installed.

* STIEBEL ELTRON Internet-Service Gateway [ISG WEB](https://www.stiebel-eltron.com/en/home/products-solutions/renewables/controller_energymanagement/internet_servicegateway/isg_web.html) with enabled [modbus module](https://www.stiebel-eltron.ch/de/home/service/smart-home/modbus.html)
  * You can call the STIEBEL ELTRON support, if your ISG does not have the modbus module enabled. They upgraded mine for free.
* STIEBEL ELTRON heatpumpt (compatible). Successfully used devices:
  * LWZ504e
  * LWZ304
  * Tecalor THZ 7.1 IBC Topline with ISG Connect (reported as `LWZ_R290`, WPM register map). Ventilation registers (`WpmVentilationValues`, `WpmVentilationParameters`) read only so far; writing the ventilation stages is untested
  * STIEBEL ELTRON WPL-A 13.2 Plus HK 400 with WPMsystem (controller identification 449, software 19.0.5; reported as `WPMsystem`) and WPE extension module (software 503) for heating circuits 4 and 5, ISG WEB 1.6.6
* Network connection to the ISG WEB

## Installation
The package is available in the [Python Package Index](https://pypi.python.org/).

Base install:

```bash
    $ pip install pystiebeleltron
```

Install with the optional `tmodbus` backend used in the example below:

```bash
    $ pip install "pystiebeleltron[tmodbus]"
```

## Example usage of the module
The [`examples/`](examples/) directory contains runnable examples for WPM and LWZ heat pumps. They use the optional `tmodbus` backend, so install `pystiebeleltron[tmodbus]` first.

The API takes a [`ModbusUnit`](https://github.com/home-assistant-libs/modbus-connection). You own the connection: build it, hand a unit to the API, and close it when done. Building it performs no I/O — the first read establishes the link, and a link that drops later is re-established on the next request, over the same unit handle. Each register block is a component exposed on the API, and values are read as typed attributes (`None` when the register is unavailable).

Pass the IP address of the ISG gateway to the selected example:

```bash
./examples/wpm-example.py 192.168.1.10
./examples/lwz-example.py 192.168.1.10
```

The WPM example also demonstrates writing and restoring the DHW comfort temperature. The LWZ example reads room and outside temperatures and the current operating mode.

For a read-only WPM library check outside Home Assistant, use `examples/wpm-readonly-check.py` in a separate virtual environment. Select `--family wpm`, `wpm3` or `wpm3i`, and pass `--confirm-read-only`. It performs one poll by default (`--polls` accepts at most three); `--raw` exercises raw reads without printing register values. The output contains package versions, a retry-module fingerprint and request outcomes, excluding host addresses and register values. The wrapper permits only input and holding reads and rejects all write operations. This checks the library, not Home Assistant compatibility.

WPM API polls retry an illegal-address input or holding read at most once from a lower start answered directly in the same register space and poll, when the expanded read fits within 125 registers. Healthy reads and writes are unchanged; LWZ does not opt in. A rejected block costs one failed original request and at most one additional read on every poll. A successful retry does not establish that the target registers exist; unavailable words still decode as `None`.

## Errors a caller sees

- `get_controller_model` raises `StiebelEltronModbusError` when the identification register cannot be read or comes back empty, and `UnknownControllerModelError` (with `.model_id`) for an id this library does not know.
- `async_update` and `async_read_raw` raise the `modbus_connection` errors unchanged: `ModbusError` and its subclasses such as `ModbusConnectionError`, `ModbusTimeoutError` or an `IllegalDataAddressError` naming the refused block. The one exception is an optional block a controller refuses with illegal data address before it ever answered it; that block is dropped and the poll goes on, as described above.
- `write` raises `ValueError` from the field's validator for a value outside its documented range, `AttributeError` for an unknown or read-only field, and the `modbus_connection` errors for a failed transfer.

## License

``python-stiebel-eltron`` is licensed under MIT, for more details check LICENSE.

## WPM-2 / WPL 18 cool development support

**Reviewer summary: model 165 needs a dedicated register profile, not just an
extra enum value.** This library adds `ControllerModel.WPM_2 = 165`,
`Wpm2StiebelEltronAPI` and model routing in `scripts/query.py`. It supplies
register access and decoding; HA entities, translations and buttons belong
to the separate integration repository.

### Register-reading changes to review

All addresses below are **zero-based Modbus INPUT/PDU addresses**, not
one-based manual labels. These are model-specific overrides, not corrections
to the maps used by other supported controllers. Upstream previously rejected
model 165; the generic column shows what merely allowing that model through
the generic WPM client would select.

| Reading | Generic WPM mapping | WPM-2 / model 165 mapping |
|---|---|---|
| HC1 actual temperature | 507, x0.1 °C | **515, x0.1 °C** |
| Heat-pump return temperature | 515, x0.1 °C | **541, x0.1 °C**; 515 is HC1 on this controller |
| Hot-gas temperature | 538, x0.1 °C | **543, x0.1 °C** |
| High pressure | 539, x0.1 bar | **546, x0.01 bar** |
| Low pressure | 540, x0.1 bar | **544, x0.01 bar** |
| CAN bus status | 2504, unsigned | **2504, signed**; 0xFFFF becomes -1, not 65535 |
| Produced heat, heating: day / total | 3500 / 3501–3502 | **3522 / 3523–3524** |
| Produced heat, DHW: day / total | 3503 / 3504–3505 | **3525 / 3526–3527** |
| Booster heat, heating / DHW totals | 3506–3507 / 3508–3509 | **3528–3529 / 3530–3531** |
| Consumed electricity, heating: day / total | 3510 / 3511–3512 | **3532 / 3533–3534** |
| Consumed electricity, DHW: day / total | 3513 / 3514–3515 | **3535 / 3536–3537** |
| Compressor runtime: heating / DHW / cooling | 3516 / 3517 / 3518 | **3539 / 3542 / 3544** |
| Booster runtime: stage 1 / stage 2 / combined | 3519 / 3520 / 3521 | **3545 / 3546 / 3547** |

Energy totals retain the existing `first word + 1000 * second word` kWh
decoding. Daily energy is in whole kWh; runtime is in hours. The change binds
the common API fields to the existing **heat-pump 1 block** and preserves the
existing day/total handling. The unavailable marker 0x8000 still decodes to
`None`, never a fabricated zero.

### Polling scope and compatibility

The WPM-2 client keeps the six required WPM component groups and adds optional
physical SG inputs at 5002/5003. It replaces the generic optional WPMsystem,
heating-circuit 4/5 and ventilation polling list with the WPM-2 list. This does
not remove inherited fields or narrow every required component's read range.
Other controller API classes retain their existing mappings and polling lists.

`retry_register_start=True` reuses the already-existing illegal-address retry
behavior. **This branch does not introduce a new Modbus transport/retry fix.**
It also does not enable Modbus on the ISG, install firmware or add an NTP client.

### Using this library with Home Assistant

This branch is the modified `pystiebeleltron` package itself and replaces the
unmodified PyPI 0.11.0 package; those are not two packages to install together.
The [matching HA integration](https://github.com/fredmoro/stiebel_eltron_isg_component/tree/codex/wpm2-165) selects this API for model 165.
Installing only that HA source with the unmodified PyPI package is insufficient.
The integration's bundled beta includes the matching library. A future upstream
library release can replace that development dependency after maintainer review.

The library exposes raw status word 2502; the HA integration assigns its WPM-2
bit meanings and blocks the unsupported generic reset action. Those UI/action
policies are not enforced by this library's low-level API.

### Register sources and provenance

Sources reviewed on 7 December 2026:

1. [EasyModbus: Stiebel Eltron ISG / WPM register map](https://easymodbus.com/modbus-register-maps/stiebel-eltron/isg-modbus-wpm-heat-pumps)
   was the public comparison reference supplied during development. It lists
   WPMsystem, WPM 3 and WPM 3i, **not WPM-2**. It is a secondary transcription,
   not proof that all listed registers or meanings apply to model 165.
2. [STIEBEL ELTRON: Software extension for Internet Service Gateway — Modbus TCP/IP](https://www.heizungsdiscount24.de/pdf/Stiebel-Eltron-Internet-Service-Gateway-ISG-Connect-Software-Dokumentation.pdf),
   the manufacturer-authored document linked by that map (hosted here as a
   third-party copy). Sections 4–6 describe types, addressing and WPM registers;
   section 8 covers shared registers. The document uses one-based numbering;
   the code and comparison table here use zero-based PDU addresses. The PDF
   is a reference for the standard interface, not a WPM-2 certification.
3. **Local ISG 12.2.3 firmware analysis** supplied the model-specific evidence:
   `rel_a/etc/config/WPM-isg-modbus.csv`, object databases
   `WPM_2_IWS_EEV_isg_objects.db`, `IWS_2_EEV_isg_objects.db`,
   `isg_core_objects.db`, `EXT_SGReady_isg_objects.db`, and menu definition
   `WPM_2_IWS_EEV_1_config.json.template` under the configuration tree.
   Register-to-object mappings were compared with the WPM-2/IWS object types
   and meanings, local ISG display values and read-only Modbus observations.
   The offline image already contained local modifications; it is not an
   authenticated pristine manufacturer image. These files are not redistributed.

| Claim in this change | Provenance / limit |
|---|---|
| Generic WPM column and standard energy layout | Existing upstream library, compared with the public map and manufacturer document |
| Model 165 identification; WPM-2 temperature/pressure overrides, HP1 selection, status/CAN interpretation and SG inputs | Local firmware/object analysis and observations on one installation; not established by the public WPM 3 map alone |
| Input 9000–9021 and holding 9000–9005 | Addresses allocated for this project's local firmware extension; **not manufacturer-standard registers** |
| Calendar helpers, HA timezone selection and write guards | Implementation decisions in the library/integration, not behavior specified by the public register map |

Synthetic tests make the selected mappings reproducible, but are not an
independent source or proof of hardware behavior. The sources above have
different scopes; where local mappings differ from the public map, the WPM-2
choice remains a model-specific compatibility finding requiring wider validation.

### Evidence and limits

Development observations came from one WPL 18 cool with WPM-2 firmware 28,
IWS-2-EEV firmware 9 and ISG 12.2.3. That installation also used a locally
modified ISG image. The base profile uses standard-map addresses and needs
no 9000-series extension, but this is **not independent validation on pristine
factory firmware or every WPM-2 model**. Unsupported readings remain unavailable.
The upstream-based branches have not been deployed to that live device.
No vendor firmware, object database, credentials or private diagnostics are
distributed in these repositories.

### Validation

The base branch's full library suite passed 227 tests; the experimental branch
passed 229. `test/test_wpm2.py` covers model detection, mapped readings, pressure
scaling, signed CAN status, total-energy composition, unavailable values,
generic-profile isolation and absence of 9000-series polling by default.
These are synthetic Modbus tests, not additional hardware installations.
