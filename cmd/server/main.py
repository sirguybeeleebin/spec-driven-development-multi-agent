from internal.apps.server import parse_server_args, run_server


def main() -> None:
    args = parse_server_args()
    run_server(socket_path=args.socket_path)


if __name__ == "__main__":
    main()
