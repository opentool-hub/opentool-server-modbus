# OpenTool Modbus Server

OpenTool wrapper for Modbus TCP and serial clients, powered by `pymodbus`.

## Functions

| Function | Description | Parameters | Return |
| --- | --- | --- | --- |
| `connectTcp` | Open a Modbus TCP connection and return a handle. | `host: string` required; `port: integer` optional, default `502`; `unitId: integer` optional; `timeoutS: number` optional. | `ConnectionResult` |
| `connectSerial` | Open a Modbus RTU/ASCII serial connection and return a handle. | `port: string` required; `baudrate: integer` optional, default `9600`; `bytesize: integer` optional, default `8`; `parity: string` optional, one of `N`, `E`, `O`; `stopbits: integer` optional, default `1`; `framer: string` optional, one of `rtu`, `ascii`; `unitId: integer` optional; `timeoutS: number` optional. | `ConnectionResult` |
| `close` | Close one open connection. | `handle: string` required. | `CloseResult` |
| `readCoils` | Read Modbus coils. | `handle: string` required; `address: integer` required; `count: integer` required; `unitId: integer` optional. | `BitReadResult` |
| `readDiscreteInputs` | Read Modbus discrete inputs. | `handle: string` required; `address: integer` required; `count: integer` required; `unitId: integer` optional. | `BitReadResult` |
| `readHoldingRegisters` | Read Modbus holding registers. | `handle: string` required; `address: integer` required; `count: integer` required; `unitId: integer` optional. | `RegisterReadResult` |
| `readInputRegisters` | Read Modbus input registers. | `handle: string` required; `address: integer` required; `count: integer` required; `unitId: integer` optional. | `RegisterReadResult` |
| `writeCoil` | Write one Modbus coil. | `handle: string` required; `address: integer` required; `value: boolean` required; `unitId: integer` optional. | `WriteResult` |
| `writeRegister` | Write one Modbus holding register. | `handle: string` required; `address: integer` required; `value: integer` required, range `0` to `65535`; `unitId: integer` optional. | `WriteResult` |
| `writeCoils` | Write multiple Modbus coils. | `handle: string` required; `address: integer` required; `values: boolean[]` required; `unitId: integer` optional. | `WriteResult` |
| `writeRegisters` | Write multiple Modbus holding registers. | `handle: string` required; `address: integer` required; `values: integer[]` required, each value range `0` to `65535`; `unitId: integer` optional. | `WriteResult` |
| `getInfo` | Inspect server defaults or one open handle. | `handle: string` optional. | `InfoResult` |
| `closeAll` | Close every open connection. | None. | `CloseAllResult` |

## Schemas

| Schema | Fields |
| --- | --- |
| `ConnectionResult` | `handle: string`; `transport: string`; `target: string`; `unitId: integer`; `timeoutS: number` |
| `CloseResult` | `handle: string`; `closed: boolean` |
| `BitReadResult` | `handle: string`; `unitId: integer`; `address: integer`; `count: integer`; `values: boolean[]` |
| `RegisterReadResult` | `handle: string`; `unitId: integer`; `address: integer`; `count: integer`; `values: integer[]` |
| `WriteResult` | `handle: string`; `unitId: integer`; `address: integer`; `count: integer`; `written: boolean` |
| `InfoResult` | For one handle: `handle`, `transport`, `target`, `unitId`, `timeoutS`. For server defaults: `defaultUnitId`, `defaultTimeoutS`, `handles: string[]`, `count`. |
| `CloseAllResult` | `closed: integer`; `errors: string[]` |
| `BooleanArray` | `boolean[]` |
| `IntegerArray` | `integer[]` |
| `StringArray` | `string[]` |

## Development

```bash
python -m venv .venv
.venv/bin/python -m pip install -e .
PYTHONPATH=src .venv/bin/python -m unittest discover -s test
```

Run locally:

```bash
opentool-server-modbus --host 0.0.0.0 --port 17002
```

The daemon appends OpenTool runtime arguments such as host, port, and API keys when running a packaged server.

## Build

```bash
opentool build -t opentool-server-modbus:0.1.0
```

The default `Opentoolfile` is portable enough for local development. For release builds, use the platform-specific files:

- macOS: `Opentoolfile.macos`
- Windows: `Opentoolfile.windows`

The Windows file builds `opentool-server-modbus.exe` with the Python launcher.
