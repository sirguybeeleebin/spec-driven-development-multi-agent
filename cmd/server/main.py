from __future__ import annotations

import asyncio

from internal.apps import parse_server_args, run_server


def main() -> None:
    args = parse_server_args()

    asyncio.run(
        run_server(
            command_socket_path=args.command_socket_path,
            max_pool_size=args.max_pool_size,
        ),
    )


if __name__ == "__main__":
    main()
