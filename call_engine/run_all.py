"""One command launcher: pick Terminal or Frontend, language, then record yes/no."""
import argparse
import json
import os
import subprocess
import sys
import time
import webbrowser
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from call_engine.paths import is_frozen, project_root

ROOT = project_root()
PYTHON = sys.executable


def wait_for_engine(host: str, port: int, engine: subprocess.Popen, timeout: float = 30.0) -> None:
    host = {"0.0.0.0": "127.0.0.1", "::": "::1"}.get(host, host)
    address = f"[{host}]" if ":" in host else host
    url = f"http://{address}:{port}/health/ready"
    deadline = time.monotonic() + timeout
    while (remaining := deadline - time.monotonic()) > 0:
        if engine.poll() is not None:
            raise RuntimeError(f"Engine exited with status {engine.returncode}")
        try:
            with urlopen(url, timeout=min(0.5, remaining)) as response:
                if json.load(response).get("status") == "ready":
                    return
        except HTTPError as error:
            with error:
                if error.code == 503:
                    checks = json.load(error)["checks"]
                    missing = ", ".join(name.upper() for name, ok in checks.items() if not ok)
                    raise RuntimeError(f"Engine configuration is incomplete. Set {missing}.") from None
        except (URLError, TimeoutError, ValueError):
            pass
        time.sleep(min(0.2, remaining))
    raise RuntimeError(f"Engine did not report readiness at {url}")


def ask_menu() -> tuple[str, str, bool]:
    print(
        "\n=== SinTam launcher ===\n"
        "How do you want to run?\n"
        "  1) Terminal  — mic + text in this window\n"
        "  2) Frontend  — open browser UI\n"
    )
    mode = input("Choose 1 or 2 [1]: ").strip() or "1"
    if mode not in {"1", "2"}:
        raise SystemExit("Invalid choice. Use 1 or 2.")

    print(
        "\nSelect language (manual select = best accuracy):\n"
        "  1) Sinhala → Tamil\n"
        "  2) Tamil → Sinhala\n"
        "  3) Auto detect (~3 s)\n"
    )
    lang = input("Choose 1, 2 or 3 [1]: ").strip() or "1"
    language = {"1": "sinhala", "2": "tamil", "3": "auto"}.get(lang)
    if not language:
        raise SystemExit("Invalid choice. Use 1, 2 or 3.")

    print(
        "\nRecord this call?\n"
        "  1) Yes — save mic + translation audio\n"
        "  2) No\n"
    )
    rec = input("Choose 1 or 2 [2]: ").strip() or "2"
    if rec not in {"1", "2"}:
        raise SystemExit("Invalid choice. Use 1 or 2.")
    return ("terminal" if mode == "1" else "frontend", language, rec == "1")


def start_engine(host: str, port: int, env: dict) -> subprocess.Popen:
    if is_frozen():
        cmd = [PYTHON, "--serve-engine", "--host", host, "--port", str(port)]
    else:
        cmd = [
            PYTHON, "-m", "uvicorn", "call_engine.app:app",
            "--host", host, "--port", str(port), "--ws-max-size", "6401",
        ]
    return subprocess.Popen(cmd, cwd=ROOT, env=env)


def start_client(language: str, record: bool, env: dict) -> subprocess.Popen:
    # Demo tire = live_client. Keep minimal_client.py as the short (~40-line) PBX handoff script.
    if is_frozen():
        cmd = [PYTHON, "--client", "live", language]
        if record:
            cmd.append("--record")
    else:
        cmd = [PYTHON, "-m", "call_engine.live_client", language]
        if record:
            cmd.append("--record")
    return subprocess.Popen(cmd, cwd=ROOT, env=env)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "language",
        nargs="?",
        choices=("sinhala", "tamil", "auto"),
        help="Skip menus: language for terminal mode",
    )
    parser.add_argument(
        "--ui",
        action="store_true",
        help="Frontend mode (open browser). Use with sinhala|tamil|auto or menu.",
    )
    parser.add_argument(
        "--record",
        action="store_true",
        help="Record call (mic + translation). Skip menus uses this; menu asks otherwise.",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    if args.language:
        mode, language, record = ("frontend" if args.ui else "terminal"), args.language, args.record
    else:
        mode, language, record = ask_menu()
        if args.ui:
            mode = "frontend"
        if args.record:
            record = True

    env = os.environ.copy()
    env.setdefault("CALL_ENGINE_URL", f"ws://{args.host}:{args.port}/call?a=si&b=ta")

    engine = start_engine(args.host, args.port, env)
    client = None
    try:
        print(f"\nStarting engine on {args.host}:{args.port} …", flush=True)
        wait_for_engine(args.host, args.port, engine)
        print("Engine ready.", flush=True)
        if record:
            print("Call recording: ON", flush=True)

        if mode == "frontend":
            qs = f"lang={language}&record={'1' if record else '0'}"
            url = f"http://{args.host}:{args.port}/?{qs}"
            print(f"Opening frontend: {url}", flush=True)
            print(
                "Confirm Record Yes/No on the page if needed, then press Start. Ctrl+C stops the engine.\n",
                flush=True,
            )
            webbrowser.open(url)
            engine.wait()
        else:
            print(f"Starting terminal client ({language}) …\n", flush=True)
            client = start_client(language, record, env)
            while engine.poll() is None and client.poll() is None:
                time.sleep(0.3)
    except KeyboardInterrupt:
        print("\nStopping…", flush=True)
    finally:
        for proc in (client, engine):
            if proc and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
        print("Stopped.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
