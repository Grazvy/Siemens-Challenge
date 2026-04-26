import os
import threading
import time
import webbrowser
from pathlib import Path

import uvicorn


def load_env_file(path=".env"):
    env_path = Path(path)
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key and key not in os.environ:
            os.environ[key] = value


def get_server_config():
    host = os.getenv("APP_HOST", "127.0.0.1")
    port = int(os.getenv("APP_PORT", "8000"))
    return host, port, f"http://{host}:{port}"


def open_browser(url):
    time.sleep(1)
    webbrowser.open(url)


def main():
    load_env_file()
    host, port, url = get_server_config()

    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY is not configured. Add it to your shell environment "
            "or create a local .env file from .env.example."
        )

    threading.Thread(target=open_browser, args=(url,), daemon=True).start()
    uvicorn.run("app:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
