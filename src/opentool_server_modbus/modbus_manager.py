from __future__ import annotations

import importlib
import inspect
import threading
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Protocol


class ModbusManagerError(Exception):
    def __init__(self, message: str, *, code: int = 500) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def to_json(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message}


class ModbusClient(Protocol):
    def connect(self) -> Any:
        ...

    def close(self) -> Any:
        ...


ClientFactory = Callable[..., ModbusClient]


@dataclass
class TcpOptions:
    host: str
    port: int = 502
    timeout_s: float | None = None
    unit_id: int | None = None


@dataclass
class SerialOptions:
    port: str
    baudrate: int = 9600
    bytesize: int = 8
    parity: str = "N"
    stopbits: int = 1
    timeout_s: float | None = None
    unit_id: int | None = None
    framer: str = "rtu"


@dataclass
class ManagedClient:
    client: ModbusClient
    transport: str
    target: str
    unit_id: int
    timeout_s: float


class ModbusManager:
    def __init__(
        self,
        *,
        default_timeout_s: float = 3.0,
        default_unit_id: int = 1,
        tcp_client_factory: ClientFactory | None = None,
        serial_client_factory: ClientFactory | None = None,
    ) -> None:
        self.default_timeout_s = default_timeout_s
        self.default_unit_id = default_unit_id
        self._tcp_client_factory = tcp_client_factory
        self._serial_client_factory = serial_client_factory
        self._clients: dict[str, ManagedClient] = {}
        self._lock = threading.RLock()

    def connect_tcp(self, options: TcpOptions) -> dict[str, Any]:
        if options.port <= 0:
            raise ModbusManagerError("port must be greater than 0", code=400)
        timeout_s = self._timeout(options.timeout_s)
        unit_id = self._unit_id(options.unit_id)
        factory = self._tcp_factory()
        kwargs = _supported_kwargs(factory, {"port": options.port, "timeout": timeout_s})
        return self._connect(
            factory(options.host, **kwargs),
            transport="tcp",
            target=f"{options.host}:{options.port}",
            unit_id=unit_id,
            timeout_s=timeout_s,
        )

    def connect_serial(self, options: SerialOptions) -> dict[str, Any]:
        if options.baudrate <= 0:
            raise ModbusManagerError("baudrate must be greater than 0", code=400)
        if options.bytesize not in (5, 6, 7, 8):
            raise ModbusManagerError("bytesize must be one of 5, 6, 7, or 8", code=400)
        if options.stopbits not in (1, 2):
            raise ModbusManagerError("stopbits must be 1 or 2", code=400)
        parity = options.parity.upper()
        if parity not in ("N", "E", "O"):
            raise ModbusManagerError("parity must be N, E, or O", code=400)

        timeout_s = self._timeout(options.timeout_s)
        unit_id = self._unit_id(options.unit_id)
        factory = self._serial_factory()
        raw_kwargs: dict[str, Any] = {
            "baudrate": options.baudrate,
            "bytesize": options.bytesize,
            "parity": parity,
            "stopbits": options.stopbits,
            "timeout": timeout_s,
            "method": options.framer.lower(),
            "framer": _framer_type(options.framer),
        }
        kwargs = _supported_kwargs(factory, raw_kwargs)
        return self._connect(
            factory(options.port, **kwargs),
            transport="serial",
            target=options.port,
            unit_id=unit_id,
            timeout_s=timeout_s,
        )

    def close(self, handle: str) -> dict[str, Any]:
        managed = self._pop_client(handle)
        try:
            managed.client.close()
        except Exception as exc:
            raise _manager_error("close failed", exc) from exc
        return {"handle": handle, "closed": True}

    def read_coils(self, handle: str, address: int, count: int, unit_id: int | None = None) -> dict[str, Any]:
        response = self._call_modbus(handle, "read_coils", address, count, unit_id=unit_id)
        return self._bit_result(handle, address, count, self._unit_id_for_handle(handle, unit_id), response)

    def read_discrete_inputs(self, handle: str, address: int, count: int, unit_id: int | None = None) -> dict[str, Any]:
        response = self._call_modbus(handle, "read_discrete_inputs", address, count, unit_id=unit_id)
        return self._bit_result(handle, address, count, self._unit_id_for_handle(handle, unit_id), response)

    def read_holding_registers(self, handle: str, address: int, count: int, unit_id: int | None = None) -> dict[str, Any]:
        response = self._call_modbus(handle, "read_holding_registers", address, count, unit_id=unit_id)
        return self._register_result(handle, address, count, self._unit_id_for_handle(handle, unit_id), response)

    def read_input_registers(self, handle: str, address: int, count: int, unit_id: int | None = None) -> dict[str, Any]:
        response = self._call_modbus(handle, "read_input_registers", address, count, unit_id=unit_id)
        return self._register_result(handle, address, count, self._unit_id_for_handle(handle, unit_id), response)

    def write_coil(self, handle: str, address: int, value: bool, unit_id: int | None = None) -> dict[str, Any]:
        response = self._call_modbus(handle, "write_coil", address, bool(value), unit_id=unit_id)
        _raise_on_error(response)
        return self._write_result(handle, address, 1, self._unit_id_for_handle(handle, unit_id))

    def write_register(self, handle: str, address: int, value: int, unit_id: int | None = None) -> dict[str, Any]:
        _validate_register_value(value)
        response = self._call_modbus(handle, "write_register", address, int(value), unit_id=unit_id)
        _raise_on_error(response)
        return self._write_result(handle, address, 1, self._unit_id_for_handle(handle, unit_id))

    def write_coils(self, handle: str, address: int, values: list[bool], unit_id: int | None = None) -> dict[str, Any]:
        if not values:
            raise ModbusManagerError("values must not be empty", code=400)
        response = self._call_modbus(handle, "write_coils", address, [bool(value) for value in values], unit_id=unit_id)
        _raise_on_error(response)
        return self._write_result(handle, address, len(values), self._unit_id_for_handle(handle, unit_id))

    def write_registers(self, handle: str, address: int, values: list[int], unit_id: int | None = None) -> dict[str, Any]:
        if not values:
            raise ModbusManagerError("values must not be empty", code=400)
        for value in values:
            _validate_register_value(value)
        response = self._call_modbus(handle, "write_registers", address, [int(value) for value in values], unit_id=unit_id)
        _raise_on_error(response)
        return self._write_result(handle, address, len(values), self._unit_id_for_handle(handle, unit_id))

    def get_info(self, handle: str | None = None) -> dict[str, Any]:
        if handle:
            managed = self._get_client(handle)
            return {
                "handle": handle,
                "transport": managed.transport,
                "target": managed.target,
                "unitId": managed.unit_id,
                "timeoutS": managed.timeout_s,
            }
        with self._lock:
            handles = sorted(self._clients)
        return {
            "defaultUnitId": self.default_unit_id,
            "defaultTimeoutS": self.default_timeout_s,
            "handles": handles,
            "count": len(handles),
        }

    def close_all(self) -> dict[str, Any]:
        with self._lock:
            clients = self._clients
            self._clients = {}
        closed = 0
        errors: list[str] = []
        for handle, managed in clients.items():
            try:
                managed.client.close()
                closed += 1
            except Exception as exc:
                errors.append(f"{handle}: {exc}")
        return {"closed": closed, "errors": errors}

    def dispose(self) -> None:
        self.close_all()

    def _connect(
        self,
        client: ModbusClient,
        *,
        transport: str,
        target: str,
        unit_id: int,
        timeout_s: float,
    ) -> dict[str, Any]:
        try:
            connected = client.connect()
        except Exception as exc:
            raise _manager_error("connect failed", exc) from exc
        if connected is False:
            raise ModbusManagerError("connect failed: client returned false")

        handle = self._new_handle()
        with self._lock:
            self._clients[handle] = ManagedClient(
                client=client,
                transport=transport,
                target=target,
                unit_id=unit_id,
                timeout_s=timeout_s,
            )
        return {
            "handle": handle,
            "transport": transport,
            "target": target,
            "unitId": unit_id,
            "timeoutS": timeout_s,
        }

    def _call_modbus(
        self,
        handle: str,
        method_name: str,
        address: int,
        value_or_count: Any,
        *,
        unit_id: int | None = None,
    ) -> Any:
        _validate_address(address)
        if method_name.startswith("read_"):
            _validate_count(value_or_count)
        managed = self._get_client(handle)
        method = getattr(managed.client, method_name, None)
        if not callable(method):
            raise ModbusManagerError(f"client does not support {method_name}", code=400)

        slave_id = self._unit_id_for_handle(handle, unit_id)
        try:
            try:
                response = method(address, value_or_count, slave=slave_id)
            except TypeError:
                response = method(address, value_or_count, unit=slave_id)
        except Exception as exc:
            raise _manager_error(f"{method_name} failed", exc) from exc
        _raise_on_error(response)
        return response

    def _bit_result(self, handle: str, address: int, count: int, unit_id: int, response: Any) -> dict[str, Any]:
        bits = list(getattr(response, "bits", []))[:count]
        return {
            "handle": handle,
            "unitId": unit_id,
            "address": address,
            "count": count,
            "values": [bool(value) for value in bits],
        }

    def _register_result(self, handle: str, address: int, count: int, unit_id: int, response: Any) -> dict[str, Any]:
        registers = list(getattr(response, "registers", []))[:count]
        return {
            "handle": handle,
            "unitId": unit_id,
            "address": address,
            "count": count,
            "values": [int(value) for value in registers],
        }

    def _write_result(self, handle: str, address: int, count: int, unit_id: int) -> dict[str, Any]:
        return {
            "handle": handle,
            "unitId": unit_id,
            "address": address,
            "count": count,
            "written": True,
        }

    def _timeout(self, value: float | None) -> float:
        timeout_s = self.default_timeout_s if value is None else float(value)
        if timeout_s <= 0:
            raise ModbusManagerError("timeoutS must be greater than 0", code=400)
        return timeout_s

    def _unit_id(self, value: int | None) -> int:
        unit_id = self.default_unit_id if value is None else int(value)
        if unit_id < 0 or unit_id > 247:
            raise ModbusManagerError("unitId must be between 0 and 247", code=400)
        return unit_id

    def _unit_id_for_handle(self, handle: str, value: int | None) -> int:
        if value is not None:
            return self._unit_id(value)
        return self._get_client(handle).unit_id

    def _tcp_factory(self) -> ClientFactory:
        if self._tcp_client_factory is None:
            try:
                module = importlib.import_module("pymodbus.client")
                self._tcp_client_factory = module.ModbusTcpClient
            except Exception as exc:
                raise _manager_error("pymodbus TCP client unavailable", exc) from exc
        return self._tcp_client_factory

    def _serial_factory(self) -> ClientFactory:
        if self._serial_client_factory is None:
            try:
                module = importlib.import_module("pymodbus.client")
                self._serial_client_factory = module.ModbusSerialClient
            except Exception as exc:
                raise _manager_error("pymodbus serial client unavailable", exc) from exc
        return self._serial_client_factory

    def _get_client(self, handle: str) -> ManagedClient:
        with self._lock:
            managed = self._clients.get(handle)
        if managed is None:
            raise ModbusManagerError(f"unknown handle: {handle}", code=404)
        return managed

    def _pop_client(self, handle: str) -> ManagedClient:
        with self._lock:
            managed = self._clients.pop(handle, None)
        if managed is None:
            raise ModbusManagerError(f"unknown handle: {handle}", code=404)
        return managed

    def _new_handle(self) -> str:
        while True:
            handle = uuid.uuid4().hex[:12]
            with self._lock:
                if handle not in self._clients:
                    return handle


def _supported_kwargs(factory: ClientFactory, values: dict[str, Any]) -> dict[str, Any]:
    try:
        signature = inspect.signature(factory)
    except (TypeError, ValueError):
        return {key: value for key, value in values.items() if value is not None}
    if any(parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in signature.parameters.values()):
        return {key: value for key, value in values.items() if value is not None}
    return {
        key: value
        for key, value in values.items()
        if value is not None and key in signature.parameters
    }


def _framer_type(value: str) -> Any:
    name = value.strip().upper()
    if not name:
        return None
    try:
        module = importlib.import_module("pymodbus")
        framer_type = getattr(module, "FramerType", None)
        return getattr(framer_type, name) if framer_type is not None else None
    except Exception:
        return None


def _validate_address(address: int) -> None:
    if int(address) < 0:
        raise ModbusManagerError("address must be greater than or equal to 0", code=400)


def _validate_count(count: int) -> None:
    if int(count) <= 0:
        raise ModbusManagerError("count must be greater than 0", code=400)


def _validate_register_value(value: int) -> None:
    value = int(value)
    if value < 0 or value > 65535:
        raise ModbusManagerError("register values must be between 0 and 65535", code=400)


def _raise_on_error(response: Any) -> None:
    if response is None:
        raise ModbusManagerError("empty Modbus response")
    is_error = getattr(response, "isError", None)
    if callable(is_error) and is_error():
        raise ModbusManagerError(f"Modbus exception response: {response}")


def _manager_error(prefix: str, exc: Exception) -> ModbusManagerError:
    if isinstance(exc, ModbusManagerError):
        return exc
    return ModbusManagerError(f"{prefix}: {exc}")
