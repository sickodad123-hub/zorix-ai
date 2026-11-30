import flet as ft
import urllib.request
import os

GITHUB_RAW_URL = "https://githubusercontent.com"
LOCAL_LOGIC_FILE = os.path.join(os.getcwd(), "app_logic.py")


def main(page: ft.Page):
    try:
        req = urllib.request.Request(GITHUB_RAW_URL, headers={"User-Agent": "ZorixUpdater/1.0"})
        with urllib.request.urlopen(req, timeout=6) as res:
            code = res.read().decode("utf-8")
            with open(LOCAL_LOGIC_FILE, "w", encoding="utf-8") as f:
                f.write(code)
    except Exception:
        pass

    namespace = {}
    if os.path.exists(LOCAL_LOGIC_FILE):
        with open(LOCAL_LOGIC_FILE, "r", encoding="utf-8") as f:
            exec(f.read(), namespace)
        namespace["run_zorix"](page)
    else:
        page.add(ft.Text("Internet on karke app dubara kholein taaki Zorix AI update ho sake."))


if __name__ == "__main__":
    ft.run(main)
    
