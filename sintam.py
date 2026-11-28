"""SinTam entry point for Python and the Windows .exe build."""

from __future__ import annotations

import sys
from multiprocessing import freeze_support


def _serve_engine(argv: list[str]) -> None:
    from call_engine import serve

    host = "127.0.0.1"
    port = 8000
    args = argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--host" and i + 1 < len(args):
            host = args[i + 1]
            i += 2
        elif args[i] == "--port" and i + 1 < len(args):
            port = int(args[i + 1])
            i += 2
        else:
            i += 1
    serve(host=host, port=port)


def _run_client(argv: list[str]) -> None:
    # sintam.exe --client live|minimal LANGUAGE [--record]
    if len(argv) < 3:
        raise SystemExit("Usage: SinTam.exe --client live|minimal <language> [--record]")
    kind = argv[1].lower()
    language = argv[2].lower()
    record = "--record" in argv
    import asyncio

    if kind == "minimal" and language != "auto":
        from call_engine.minimal_client import main

        asyncio.run(main(language))
        return
    from call_engine.live_client import interpret

    asyncio.run(interpret(language, record=record))


def main() -> None:
    argv = sys.argv[1:]
    if argv and argv[0] == "--serve-engine":
        _serve_engine(argv)
        return
    if argv and argv[0] == "--client":
        try:
            _run_client(argv)
        except KeyboardInterrupt:
            print("\nstopped.")
        return

    from call_engine.run_all import main as launcher_main

    try:
        launcher_main()
    except RuntimeError as error:
        print(error, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    freeze_support()
    main()
