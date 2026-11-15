from __future__ import annotations

import asyncio

from internal.apps.server import parse_server_args, run_server


async def main() -> None:
    args = parse_server_args()

    await run_server(
        socket_path=args.socket_path,
        max_concurrent_requests=args.max_concurrent_requests,
    )


if __name__ == "__main__":
    asyncio.run(main())
