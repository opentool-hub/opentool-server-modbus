from __future__ import annotations

import sys

from opentool_python.opentool_server import CliArguments, OpenToolServer

from .tool import ModbusTool


def build_cli_arguments(argv: list[str]) -> CliArguments:
    return (
        CliArguments(argv)
        .add_custom_option(
            "defaultTimeoutS",
            default="3.0",
            help="Default Modbus client timeout in seconds.",
        )
        .add_custom_option(
            "defaultUnitId",
            default="1",
            help="Default Modbus unit/slave id.",
        )
    )


def main() -> None:
    cli_arguments = build_cli_arguments(sys.argv[1:])
    server = OpenToolServer(cli_tool=ModbusTool(), cli_arguments=cli_arguments)
    server.start()


if __name__ == "__main__":
    main()
