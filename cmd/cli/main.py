import asyncio

from internal.apps import parse_cli_args, run_cli_command


async def main() -> None:
    args = parse_cli_args()
    await run_cli_command(args)


if __name__ == "__main__":
    asyncio.run(main())
