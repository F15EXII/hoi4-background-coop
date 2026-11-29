import argparse
import json
import sys
from .config import config_path, load_config, validate


def main():
    parser = argparse.ArgumentParser(description="HOI4 Background Co-op (experimental)")
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init-config", help="Create a local config; does not launch a game")
    init.add_argument("--client-exe", required=True)
    init.add_argument("--desktop", default="HOI4BackgroundCoop")
    for name in ["serve", "status", "launch", "close"]:
        sub.add_parser(name)
    args = parser.parse_args()
    if args.command == "init-config":
        data = validate({"client_exe": args.client_exe, "desktop": args.desktop})
        file = config_path()
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("x", encoding="utf-8") as out:
            out.write(json.dumps(data, indent=2) + "\n")
        print(file)
        return
    if args.command == "serve":
        from .server import main as serve
        serve()
        return
    if sys.platform != "win32":
        parser.error("The live game adapter requires Windows")
    from . import backend
    backend.configure(load_config())
    print(json.dumps(getattr(backend, args.command)(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
