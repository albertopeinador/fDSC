import multiprocessing
import os
import sys
import threading
import time

from streamlit.web import cli as stcli

# Makes PyInstaller follow your package's imports (replace with your real package name)
# import yourpackage  # noqa: F401

from pathlib import Path

def cache_dir(app_name="YourApp"):
    if sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches"
    elif sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    d = base / app_name / "matplotlib"
    d.mkdir(parents=True, exist_ok=True)
    return d

os.environ["MPLCONFIGDIR"] = str(cache_dir())
os.environ.setdefault("MPLBACKEND", "Agg")   # Streamlit only needs the non-GUI backend

# ...the rest of run.py (streamlit imports, watchdog, etc.) goes below

def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


def watchdog(grace=3, poll=1):
    print("watchdog thread started", flush=True)
    from streamlit.runtime import Runtime
    seen_client, last_seen, last_err = False, time.time(), None
    while True:
        time.sleep(poll)
        try:
            n = Runtime.instance()._session_mgr.num_active_sessions()
        except Exception as e:
            if repr(e) != last_err:            # print each distinct error once
                print("watchdog:", repr(e), flush=True)
                last_err = repr(e)
            continue
        # print("watchdog sessions:", n, flush=True)
        if n > 0:
            seen_client, last_seen = True, time.time()
        elif seen_client and time.time() - last_seen > grace:
            print("watchdog: exiting", flush=True)
            os._exit(0)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    threading.Thread(target=watchdog, daemon=True).start()
    print("launching streamlit", flush=True)
    sys.argv = [
        "streamlit", "run", resource_path("main.py"),
        "--global.developmentMode=false",
        "--server.port=8501",
        "--server.fileWatcherType=none",
        "--browser.gatherUsageStats=false",
    ]
    sys.exit(stcli.main())