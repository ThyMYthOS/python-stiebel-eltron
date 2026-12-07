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

This branch adds controller model 165, observed with WPM-2 firmware 28,
IWS-2-EEV firmware 9 and ISG 12.2.3. Evidence is from one WPL 18 cool;
other WPM-2 installations still need independent validation.

The controller uses the first heat-pump energy block (3522–3537), heating/DHW
runtime 3539/3542 and booster runtime 3545–3547. HC1 temperature is read at
515, HP return at 541, hot gas at 543, low/high pressure at 544/546. Status
2502 has compressor bit 0, buffer-pump bit 6 and booster bits 12/13; CAN
status 2504 is signed. SG physical inputs are 5002/5003. All addresses are
zero-based PDU addresses. The unsupported generic reset is not offered.

This base change does not install firmware, enable Modbus, probe custom
9000-series registers, or synchronize clocks. Missing factory values remain
unavailable. The local installation's custom map and clock feature are a
separate experimental extension, not evidence that factory firmware serves
those addresses. Existing entity history is not deleted.

This branch contains the modified `pystiebeleltron` library itself, including
model 165 support. It replaces the unmodified PyPI 0.11.0 package; it does not
require that package alongside it.

For Home Assistant, the matching
[Stiebel ISG integration branch](https://github.com/fredmoro/stiebel_eltron_isg_component/tree/codex/wpm2-165)
requires this modified library. The warning about using the unmodified PyPI
0.11.0 library applies to installing that HA integration, not to installing
this library branch. Use the integration's bundled beta package, which includes
the matching library. A future upstream library release will allow the
integration to depend on a published package instead.

Public evidence consists of register addresses, representative scalar values
and synthetic tests. No vendor firmware, object databases, credentials,
full diagnostics, or private network configuration are included.
