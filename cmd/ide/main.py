from internal.apps import parse_ide_args, run_ide


def main() -> int:
    args = parse_ide_args()

    return run_ide(
        root=args.root,
        socket_path=args.socket_path,
    )


if __name__ == "__main__":
    raise SystemExit(main())
