# OpenTool Modbus Server

基于 `pymodbus` 的 OpenTool Modbus TCP 与串口客户端封装。

## 函数

| 函数 | 说明 | 参数 | 返回 |
| --- | --- | --- | --- |
| `connectTcp` | 打开 Modbus TCP 连接，并返回后续调用使用的 handle。 | `host: string` 必填；`port: integer` 可选，默认 `502`；`unitId: integer` 可选；`timeoutS: number` 可选。 | `ConnectionResult` |
| `connectSerial` | 打开 Modbus RTU/ASCII 串口连接，并返回后续调用使用的 handle。 | `port: string` 必填；`baudrate: integer` 可选，默认 `9600`；`bytesize: integer` 可选，默认 `8`；`parity: string` 可选，可选值 `N`、`E`、`O`；`stopbits: integer` 可选，默认 `1`；`framer: string` 可选，可选值 `rtu`、`ascii`；`unitId: integer` 可选；`timeoutS: number` 可选。 | `ConnectionResult` |
| `close` | 关闭一个已打开的连接。 | `handle: string` 必填。 | `CloseResult` |
| `readCoils` | 读取 Modbus coils。 | `handle: string` 必填；`address: integer` 必填；`count: integer` 必填；`unitId: integer` 可选。 | `BitReadResult` |
| `readDiscreteInputs` | 读取 Modbus discrete inputs。 | `handle: string` 必填；`address: integer` 必填；`count: integer` 必填；`unitId: integer` 可选。 | `BitReadResult` |
| `readHoldingRegisters` | 读取 Modbus holding registers。 | `handle: string` 必填；`address: integer` 必填；`count: integer` 必填；`unitId: integer` 可选。 | `RegisterReadResult` |
| `readInputRegisters` | 读取 Modbus input registers。 | `handle: string` 必填；`address: integer` 必填；`count: integer` 必填；`unitId: integer` 可选。 | `RegisterReadResult` |
| `writeCoil` | 写入单个 Modbus coil。 | `handle: string` 必填；`address: integer` 必填；`value: boolean` 必填；`unitId: integer` 可选。 | `WriteResult` |
| `writeRegister` | 写入单个 Modbus holding register。 | `handle: string` 必填；`address: integer` 必填；`value: integer` 必填，范围 `0` 到 `65535`；`unitId: integer` 可选。 | `WriteResult` |
| `writeCoils` | 写入多个 Modbus coils。 | `handle: string` 必填；`address: integer` 必填；`values: boolean[]` 必填；`unitId: integer` 可选。 | `WriteResult` |
| `writeRegisters` | 写入多个 Modbus holding registers。 | `handle: string` 必填；`address: integer` 必填；`values: integer[]` 必填，每个值范围 `0` 到 `65535`；`unitId: integer` 可选。 | `WriteResult` |
| `getInfo` | 查看 server 默认信息或单个连接信息。 | `handle: string` 可选。 | `InfoResult` |
| `closeAll` | 关闭全部已打开连接。 | 无。 | `CloseAllResult` |

## Schema

| Schema | 字段 |
| --- | --- |
| `ConnectionResult` | `handle: string`；`transport: string`；`target: string`；`unitId: integer`；`timeoutS: number` |
| `CloseResult` | `handle: string`；`closed: boolean` |
| `BitReadResult` | `handle: string`；`unitId: integer`；`address: integer`；`count: integer`；`values: boolean[]` |
| `RegisterReadResult` | `handle: string`；`unitId: integer`；`address: integer`；`count: integer`；`values: integer[]` |
| `WriteResult` | `handle: string`；`unitId: integer`；`address: integer`；`count: integer`；`written: boolean` |
| `InfoResult` | 查询单个 handle 时包含：`handle`、`transport`、`target`、`unitId`、`timeoutS`。查询 server 默认信息时包含：`defaultUnitId`、`defaultTimeoutS`、`handles: string[]`、`count`。 |
| `CloseAllResult` | `closed: integer`；`errors: string[]` |
| `BooleanArray` | `boolean[]` |
| `IntegerArray` | `integer[]` |
| `StringArray` | `string[]` |

## 开发

```bash
python -m venv .venv
.venv/bin/python -m pip install -e .
PYTHONPATH=src .venv/bin/python -m unittest discover -s test
```

本地运行：

```bash
opentool-server-modbus --host 0.0.0.0 --port 17002
```

daemon 运行打包后的 server 时，会自动附加 OpenTool 运行参数，例如 host、port 和 API keys。

## 构建

```bash
opentool build -t opentool-server-modbus:0.1.0
```

默认 `Opentoolfile` 适合本地开发。正式发布构建时，建议使用平台专用文件：

- macOS：`Opentoolfile.macos`
- Windows：`Opentoolfile.windows`

Windows 文件会通过 Python launcher 构建 `opentool-server-modbus.exe`。
