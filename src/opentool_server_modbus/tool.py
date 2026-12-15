from __future__ import annotations

from pathlib import Path
from typing import Any

from opentool_python.json_loader import OpenToolJsonLoader
from opentool_python.opentool_server import (
    CliTool,
    FunctionNotSupportedException,
    InvalidArgumentsException,
    OpenTool,
)

from .modbus_manager import ModbusManager, ModbusManagerError, SerialOptions, TcpOptions


class ModbusTool(CliTool):
    def __init__(self, manager: ModbusManager | None = None) -> None:
        self._manager = manager or ModbusManager()

    def init_args(self, args: dict[str, Any] | None) -> dict[str, Any] | None:
        if not isinstance(args, dict):
            return args
        default_timeout_s = _float_or_default(args.get("defaultTimeoutS"), 3.0)
        default_unit_id = _int_or_default(args.get("defaultUnitId"), 1)
        self._manager = ModbusManager(
            default_timeout_s=default_timeout_s,
            default_unit_id=default_unit_id,
        )
        return args

    def call(self, name: str, arguments: dict[str, Any] | None) -> dict[str, Any]:
        try:
            if name == "connectTcp":
                args = _require_args(arguments)
                return self._manager.connect_tcp(
                    TcpOptions(
                        host=_required_str(args, "host"),
                        port=_optional_int(args.get("port")) or 502,
                        timeout_s=_optional_float(args.get("timeoutS")),
                        unit_id=_optional_int(args.get("unitId")),
                    )
                )
            if name == "connectSerial":
                args = _require_args(arguments)
                return self._manager.connect_serial(
                    SerialOptions(
                        port=_required_str(args, "port"),
                        baudrate=_optional_int(args.get("baudrate")) or 9600,
                        bytesize=_optional_int(args.get("bytesize")) or 8,
                        parity=_optional_str(args.get("parity")) or "N",
                        stopbits=_optional_int(args.get("stopbits")) or 1,
                        timeout_s=_optional_float(args.get("timeoutS")),
                        unit_id=_optional_int(args.get("unitId")),
                        framer=_optional_str(args.get("framer")) or "rtu",
                    )
                )
            if name == "close":
                args = _require_args(arguments)
                return self._manager.close(_required_str(args, "handle"))
            if name == "readCoils":
                args = _require_args(arguments)
                return self._manager.read_coils(
                    _required_str(args, "handle"),
                    _required_int(args, "address"),
                    _required_int(args, "count"),
                    _optional_int(args.get("unitId")),
                )
            if name == "readDiscreteInputs":
                args = _require_args(arguments)
                return self._manager.read_discrete_inputs(
                    _required_str(args, "handle"),
                    _required_int(args, "address"),
                    _required_int(args, "count"),
                    _optional_int(args.get("unitId")),
                )
            if name == "readHoldingRegisters":
                args = _require_args(arguments)
                return self._manager.read_holding_registers(
                    _required_str(args, "handle"),
                    _required_int(args, "address"),
                    _required_int(args, "count"),
                    _optional_int(args.get("unitId")),
                )
            if name == "readInputRegisters":
                args = _require_args(arguments)
                return self._manager.read_input_registers(
                    _required_str(args, "handle"),
                    _required_int(args, "address"),
                    _required_int(args, "count"),
                    _optional_int(args.get("unitId")),
                )
            if name == "writeCoil":
                args = _require_args(arguments)
                return self._manager.write_coil(
                    _required_str(args, "handle"),
                    _required_int(args, "address"),
                    _required_bool(args, "value"),
                    _optional_int(args.get("unitId")),
                )
            if name == "writeRegister":
                args = _require_args(arguments)
                return self._manager.write_register(
                    _required_str(args, "handle"),
                    _required_int(args, "address"),
                    _required_int(args, "value"),
                    _optional_int(args.get("unitId")),
                )
            if name == "writeCoils":
                args = _require_args(arguments)
                return self._manager.write_coils(
                    _required_str(args, "handle"),
                    _required_int(args, "address"),
                    _required_bool_list(args, "values"),
                    _optional_int(args.get("unitId")),
                )
            if name == "writeRegisters":
                args = _require_args(arguments)
                return self._manager.write_registers(
                    _required_str(args, "handle"),
                    _required_int(args, "address"),
                    _required_int_list(args, "values"),
                    _optional_int(args.get("unitId")),
                )
            if name == "getInfo":
                args = _args_or_empty(arguments)
                return self._manager.get_info(_optional_str(args.get("handle")))
            if name == "closeAll":
                return self._manager.close_all()
        except (ValueError, TypeError) as exc:
            return {"code": 400, "message": str(exc)}
        except ModbusManagerError as exc:
            return exc.to_json()
        return FunctionNotSupportedException(function_name=name).to_json()

    def load(self) -> OpenTool | None:
        json_path = Path(__file__).parent / "modbus_tool.json"
        return OpenToolJsonLoader().load_from_file(str(json_path))

    def dispose(self) -> None:
        self._manager.dispose()


def _args_or_empty(arguments: dict[str, Any] | None) -> dict[str, Any]:
    if arguments is None:
        return {}
    if not isinstance(arguments, dict):
        raise ValueError(InvalidArgumentsException(arguments=arguments).message)
    return arguments


def _require_args(arguments: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(arguments, dict):
        raise ValueError(InvalidArgumentsException(arguments=arguments).message)
    return arguments


def _required_str(arguments: dict[str, Any], key: str) -> str:
    value = _optional_str(arguments.get(key))
    if value is None:
        raise ValueError(f"{key} is required")
    return value


def _required_int(arguments: dict[str, Any], key: str) -> int:
    value = _optional_int(arguments.get(key))
    if value is None:
        raise ValueError(f"{key} is required")
    return value


def _required_bool(arguments: dict[str, Any], key: str) -> bool:
    value = arguments.get(key)
    if not isinstance(value, bool):
        raise ValueError(f"{key} must be boolean")
    return value


def _required_bool_list(arguments: dict[str, Any], key: str) -> list[bool]:
    value = arguments.get(key)
    if not isinstance(value, list):
        raise ValueError(f"{key} must be an array")
    return [bool(item) for item in value]


def _required_int_list(arguments: dict[str, Any], key: str) -> list[int]:
    value = arguments.get(key)
    if not isinstance(value, list):
        raise ValueError(f"{key} must be an array")
    return [_int_value(item) for item in value]


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_int(value: Any) -> int | None:
    if value is None:
        return None
    return _int_value(value)


def _optional_float(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("number value cannot be boolean")
    return float(value)


def _int_or_default(value: Any, default: int) -> int:
    try:
        parsed = _optional_int(value)
    except (TypeError, ValueError):
        return default
    return default if parsed is None else parsed


def _float_or_default(value: Any, default: float) -> float:
    try:
        parsed = _optional_float(value)
    except (TypeError, ValueError):
        return default
    return default if parsed is None else parsed


def _int_value(value: Any) -> int:
    if isinstance(value, bool):
        raise ValueError("integer value cannot be boolean")
    return int(value)
