import asyncio
import sys

from internal.apps.cli import parse_cli_args, run_cli_command


async def main() -> None:
    args = parse_cli_args()
    await run_cli_command(args)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, BrokenPipeError):
        sys.exit(1)
    except Exception as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
