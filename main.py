import flet as ft
import flet_audio as fta
from gtts import gTTS
from google import genai
import urllib.request
import urllib.parse
import json
import os
import datetime


def get_wiki_summary(query: str) -> str:
    try:
        clean_query = query.strip().replace(" ", "_")
        url = f"https://wikipedia.org{urllib.parse.quote(clean_query)}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "ZorixAI/1.0 (contact@zorix.ai)"}
        )
        with urllib.request.urlopen(req, timeout=8) as response:
            data = json.loads(response.read().decode("utf-8"))
            if "extract" in data and data["extract"]:
                return data["extract"]
            return "Is topic par koi jaankari nahi mili."
    except Exception:
        return "Wikipedia se jaankari nahi mil paayi. Kripya koi aur shabd try karein."


def generate_response(user_text: str, api_key: str) -> str:
    text = user_text.lower().strip()

    if "time" in text or "samay" in text:
        now = datetime.datetime.now().strftime("%I:%M %p")
        return f"Abhi samay ho raha hai {now}."
    elif "date" in text or "tarikh" in text:
        today = datetime.datetime.now().strftime("%d %B %Y")
        return f"Aaj ki tarikh hai {today}."

    if api_key and api_key.strip():
        try:
            client = genai.Client(api_key=api_key.strip())
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"You are Zorix AI, a helpful assistant. Reply briefly in Hinglish or the user's language: {user_text}",
            )
            if response.text:
                return response.text.strip()
        except Exception as e:
            return f"Gemini Error: {str(e)}"

    if any(greet in text for greet in ["hello", "hi", "hey", "namaste"]):
        return "Namaste! Main Zorix AI hoon. Main aapki kya madad kar sakta hoon?"
    return get_wiki_summary(user_text)


def main(page: ft.Page):
    page.title = "Zorix AI"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0F172A"
    page.padding = 16

    saved_key = {"value": ""}
    audio_path = os.path.join(os.getcwd(), "zorix_reply.mp3")
    audio_player = fta.Audio(src=audio_path, autoplay=False)
    page.overlay.append(audio_player)

    chat_list = ft.ListView(
        expand=True,
        spacing=12,
        auto_scroll=True,
    )

    def add_message(sender: str, message: str, is_user: bool):
        bubble = ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        sender,
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color="#94A3B8" if not is_user else "#BAE6FD",
                    ),
                    ft.Text(message, size=15, color=ft.Colors.WHITE, selectable=True),
                ],
                spacing=4,
            ),
            bgcolor="#2563EB" if is_user else "#1E293B",
            padding=12,
            border_radius=14,
            width=280,
        )
        row = ft.Row(
            [bubble],
            alignment=ft.MainAxisAlignment.END if is_user else ft.MainAxisAlignment.START,
        )
        chat_list.controls.append(row)
        page.update()

    def speak_text(text: str):
        try:
            tts = gTTS(text=text[:300], lang="en")
            tts.save(audio_path)
            audio_player.src = audio_path
            audio_player.update()
            audio_player.play()
        except Exception:
            pass

    def open_key_dialog(e):
        key_field = ft.TextField(
            label="Gemini API Key",
            value=saved_key["value"],
            password=True,
            can_reveal_password=True,
        )

        def save_key(ev):
            saved_key["value"] = key_field.value.strip()
            dialog.open = False
            page.update()
            add_message("Zorix AI", "Gemini API Key save ho gayi hai!", is_user=False)

        dialog = ft.AlertDialog(
            title=ft.Text("Set Gemini API Key"),
            content=key_field,
            actions=[ft.TextButton("Save", on_click=save_key)],
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    def send_message(e):
        user_msg = user_input.value.strip()
        if not user_msg:
            return

        user_input.value = ""
        add_message("You", user_msg, is_user=True)

        reply = generate_response(user_msg, saved_key["value"])
        add_message("Zorix AI", reply, is_user=False)
        speak_text(reply)

    user_input = ft.TextField(
        hint_text="Zorix AI se kuch bhi poochein...",
        expand=True,
        border_radius=25,
        bgcolor="#1E293B",
        border_color="#334155",
        color=ft.Colors.WHITE,
        on_submit=send_message,
    )

    send_btn = ft.IconButton(
        icon=ft.Icons.SEND_ROUNDED,
        icon_color=ft.Colors.WHITE,
        bgcolor="#2563EB",
        on_click=send_message,
    )

    header = ft.Container(
        content=ft.Row(
            [
                ft.Row(
                    [
                        ft.Icon(ft.Icons.AUTO_AWESOME, color="#38BDF8", size=28),
                        ft.Text("Zorix AI", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                    ],
                    spacing=10,
                ),
                ft.IconButton(
                    icon=ft.Icons.KEY_ROUNDED,
                    icon_color="#38BDF8",
                    tooltip="Set Gemini API Key",
                    on_click=open_key_dialog,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        padding=ft.padding.only(bottom=10),
    )

    page.add(
        header,
        ft.Divider(color="#1E293B", height=1),
        chat_list,
        ft.Row([user_input, send_btn], spacing=8),
    )

    add_message("Zorix AI", "Hello! Main Zorix AI hoon. Upar 🔑 icon se apni Gemini Key set karein ya seedha sawal poochein!", is_user=False)


if __name__ == "__main__":
    ft.app(target=main)
    
