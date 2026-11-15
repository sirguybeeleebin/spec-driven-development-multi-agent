from __future__ import annotations

import asyncio

from internal.apps import parse_cli_args, run_cli_command


async def main() -> None:
    await run_cli_command(parse_cli_args())


if __name__ == "__main__":
    asyncio.run(main())
