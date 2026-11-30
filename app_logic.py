import flet as ft
from gtts import gTTS
from google import genai
import urllib.request
import urllib.parse
import json
import os
import datetime

try:
    import flet_audio as fta
except ImportError:
    fta = None


def get_greeting() -> str:
    hour = datetime.datetime.now().hour
    if 0 <= hour < 12:
        return "Good morning! Main Zorix hoon. Batayein kya karna hai?"
    elif 12 <= hour < 18:
        return "Good afternoon! Main Zorix hoon. Kaise madad karun?"
    else:
        return "Good evening! Zorix online hai. Aaj kya kaam hai?"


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
            return "Maaf kijiye, mujhe yeh command abhi nahi aati."
    except Exception:
        return "Maaf kijiye, mujhe yeh command abhi nahi aati."


def run_zorix(page: ft.Page):
    page.title = "Zorix AI"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#0F172A"
    page.padding = 16

    saved_key = {"value": ""}
    audio_path = os.path.join(os.getcwd(), "zorix_voice.mp3")
    audio_player = None
    if fta:
        try:
            audio_player = fta.Audio(src=audio_path, autoplay=False)
            page.overlay.append(audio_player)
        except Exception:
            audio_player = None

    chat_list = ft.ListView(
        expand=True,
        spacing=12,
        auto_scroll=True,
    )

    def speak(text: str):
        if not audio_player:
            return
        try:
            tts = gTTS(text=text[:300], lang="hi")
            tts.save(audio_path)
            audio_player.src = audio_path
            audio_player.update()
            audio_player.play()
        except Exception:
            pass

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

    def process_command(user_text: str):
        command = user_text.lower().strip()

        if "time" in command or "samay" in command:
            now = datetime.datetime.now().strftime("%I:%M %p")
            return f"Abhi samay hua hai {now}"

        elif "youtube" in command:
            page.launch_url("https://youtube.com")
            return "YouTube khol raha hoon."

        elif "google" in command:
            page.launch_url("https://google.com")
            return "Google khol raha hoon."

        elif "kaun ho" in command or "who are you" in command:
            return "Main Zorix hoon, aapka personal AI assistant."

        elif "band ho ja" in command or "exit" in command or "bye" in command:
            return "Alvida! Zorix offline ja raha hai."

        if saved_key["value"]:
            try:
                client = genai.Client(api_key=saved_key["value"])
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=f"You are Zorix, a helpful personal AI assistant. Reply briefly in Hinglish: {user_text}",
                )
                if response.text:
                    return response.text.strip()
            except Exception as e:
                return f"Gemini Error: {str(e)}"

        return get_wiki_summary(user_text)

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
            msg = "Gemini API Key save ho gayi hai!"
            add_message("Zorix AI", msg, is_user=False)
            speak(msg)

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

        reply = process_command(user_msg)
        add_message("Zorix AI", reply, is_user=False)
        speak(reply)

    user_input = ft.TextField(
        hint_text="Aapka Command (e.g. time, youtube, google)...",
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
                padding=ft.Padding(bottom=10),
        
    )

    page.add(
        header,
        ft.Divider(color="#1E293B", height=1),
        chat_list,
        ft.Row([user_input, send_btn], spacing=8),
    )

    greeting = get_greeting()
    add_message("Zorix AI", greeting, is_user=False)
    speak(greeting)
  
