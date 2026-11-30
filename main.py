import flet as ft
import urllib.request
import ssl
import os
import app_logic

GITHUB_RAW_URL = "https://githubusercontent.com"
LOCAL_LOGIC_FILE = os.path.join(os.path.expanduser("~"), "zorix_updated_logic.py")


def main(page: ft.Page):
    try:
        ctx = ssl._create_unverified_context()
        req = urllib.request.Request(GITHUB_RAW_URL, headers={"User-Agent": "ZorixUpdater/1.0"})
        with urllib.request.urlopen(req, timeout=8, context=ctx) as res:
            code = res.read().decode("utf-8")
            if "def run_zorix" in code:
                with open(LOCAL_LOGIC_FILE, "w", encoding="utf-8") as f:
                    f.write(code)
    except Exception:
        pass

    try:
        if os.path.exists(LOCAL_LOGIC_FILE):
            namespace = {}
            with open(LOCAL_LOGIC_FILE, "r", encoding="utf-8") as f:
                exec(f.read(), namespace)
            namespace["run_zorix"](page)
            return
    except Exception:
        pass

    app_logic.run_zorix(page)


if __name__ == "__main__":
    ft.run(main)
    
