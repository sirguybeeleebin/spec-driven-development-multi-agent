import asyncio

from internal.apps import parse_server_args, run_server


async def main() -> None:
    args = parse_server_args()

    await run_server(
        socket_path=args.socket_path,
        max_pool_size=args.max_pool_size,
    )


if __name__ == "__main__":
    asyncio.run(main())
