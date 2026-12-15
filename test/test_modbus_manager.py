from __future__ import annotations

import unittest
from typing import Any

from opentool_server_modbus.modbus_manager import ModbusManager, ModbusManagerError, TcpOptions
from opentool_server_modbus.tool import ModbusTool


class FakeResponse:
    def __init__(
        self,
        *,
        bits: list[bool] | None = None,
        registers: list[int] | None = None,
        error: bool = False,
    ) -> None:
        self.bits = bits or []
        self.registers = registers or []
        self._error = error

    def isError(self) -> bool:  # noqa: N802
        return self._error


class FakeClient:
    instances: list["FakeClient"] = []

    def __init__(self, host: str, *, port: int = 502, timeout: float = 3.0) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self.closed = False
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []
        FakeClient.instances.append(self)

    def connect(self) -> bool:
        return True

    def close(self) -> None:
        self.closed = True

    def read_coils(self, address: int, count: int, *, slave: int) -> FakeResponse:
        self.calls.append(("read_coils", (address, count), {"slave": slave}))
        return FakeResponse(bits=[True, False, True, True])

    def read_holding_registers(self, address: int, count: int, *, slave: int) -> FakeResponse:
        self.calls.append(("read_holding_registers", (address, count), {"slave": slave}))
        return FakeResponse(registers=[10, 20, 30])

    def write_registers(self, address: int, values: list[int], *, slave: int) -> FakeResponse:
        self.calls.append(("write_registers", (address, values), {"slave": slave}))
        return FakeResponse()


class ModbusManagerTest(unittest.TestCase):
    def setUp(self) -> None:
        FakeClient.instances = []

    def test_connect_tcp_and_read_values(self) -> None:
        manager = ModbusManager(
            default_unit_id=7,
            tcp_client_factory=FakeClient,
        )

        opened = manager.connect_tcp(TcpOptions(host="127.0.0.1", port=1502, timeout_s=1.5))
        handle = opened["handle"]

        self.assertEqual(opened["target"], "127.0.0.1:1502")
        self.assertEqual(opened["unitId"], 7)
        self.assertEqual(FakeClient.instances[0].port, 1502)

        coils = manager.read_coils(handle, 0, 3)
        self.assertEqual(coils["values"], [True, False, True])
        self.assertEqual(FakeClient.instances[0].calls[-1], ("read_coils", (0, 3), {"slave": 7}))

        registers = manager.read_holding_registers(handle, 4, 2, unit_id=9)
        self.assertEqual(registers["values"], [10, 20])
        self.assertEqual(FakeClient.instances[0].calls[-1], ("read_holding_registers", (4, 2), {"slave": 9}))

    def test_write_registers_validates_values(self) -> None:
        manager = ModbusManager(tcp_client_factory=FakeClient)
        handle = manager.connect_tcp(TcpOptions(host="localhost"))["handle"]

        result = manager.write_registers(handle, 12, [1, 2, 65535])

        self.assertIs(result["written"], True)
        self.assertEqual(result["count"], 3)
        self.assertEqual(
            FakeClient.instances[0].calls[-1],
            ("write_registers", (12, [1, 2, 65535]), {"slave": 1}),
        )

        with self.assertRaisesRegex(ModbusManagerError, "register values"):
            manager.write_registers(handle, 12, [65536])

    def test_close_and_unknown_handle(self) -> None:
        manager = ModbusManager(tcp_client_factory=FakeClient)
        handle = manager.connect_tcp(TcpOptions(host="localhost"))["handle"]

        self.assertEqual(manager.close(handle), {"handle": handle, "closed": True})
        self.assertIs(FakeClient.instances[0].closed, True)

        with self.assertRaisesRegex(ModbusManagerError, "unknown handle"):
            manager.read_coils(handle, 0, 1)

    def test_tool_returns_json_errors(self) -> None:
        tool = ModbusTool(manager=ModbusManager(tcp_client_factory=FakeClient))

        result = tool.call("readCoils", {"handle": "missing", "address": 0, "count": 1})

        self.assertEqual(result["code"], 404)
        self.assertIn("unknown handle", result["message"])

    def test_tool_loads_opentool_schema(self) -> None:
        tool = ModbusTool(manager=ModbusManager(tcp_client_factory=FakeClient))

        open_tool = tool.load()

        self.assertIsNotNone(open_tool)
        assert open_tool is not None
        self.assertEqual(open_tool.info.title, "Modbus")
        self.assertTrue(any(function.name == "connectTcp" for function in open_tool.functions))


if __name__ == "__main__":
    unittest.main()
