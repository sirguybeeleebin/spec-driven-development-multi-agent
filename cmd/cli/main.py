from internal.apps.cli import parse_cli_args


def main() -> None:
    args = parse_cli_args()
    args.func(args)


if __name__ == "__main__":
    main()
