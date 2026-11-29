import flet as ft

import gtts, wikipedia, datetime, urllib.parse, threading, random, re, ast, operator, os, tempfile, webbrowser

ft.padding.symmetric = ft.Padding.symmetric
ft.border_radius.only = ft.BorderRadius.only

try:
    import flet_audio as fta
    HAS_FLET_AUDIO = True
except ImportError:
    HAS_FLET_AUDIO = False

try:
    from google import genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

GEMINI_API_KEY = "AQ.Ab8RN6IvzeWmoNBWz21KRCc8PxS1M6Bwuh5BkM3w077WLHfRug"
ai_client = genai.Client(api_key=GEMINI_API_KEY) if (HAS_GEMINI and len(GEMINI_API_KEY) > 15) else None

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}

def safe_eval_math(expr):
    if len(expr) > 50:
        raise ValueError("Too long")
    def _eval(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        elif isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            right = _eval(node.right)
            if isinstance(node.op, ast.Div) and right == 0:
                raise ZeroDivisionError("Zero division")
            return OPERATORS[type(node.op)](_eval(node.left), right)
        elif isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](_eval(node.operand))
        raise ValueError("Invalid")
    return _eval(ast.parse(expr, mode="eval").body)

def ask_zorix_brain(prompt, user_name):
    if ai_client:
        try:
            sys_prompt = (
                f"Tumhara naam Zorix AI hai. Tum {user_name} ke smart personal AI assistant ho. "
                "Hamesha chhote, friendly aur natural Hinglish (Hindi + English) mein jawab do (2 se 3 lines mein), "
                "taaki voice mein sunne mein accha lage."
            )
            response = ai_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"{sys_prompt}\n\nUser: {prompt}",
            )
            if response and response.text:
                return response.text.strip().replace("*", "")
        except Exception:
            pass
    topic = prompt.lower()
    for w in ["kaun hai", "kon hai", "kya hai", "ke baare mein batao", "who is", "what is"]:
        topic = topic.replace(w, "")
    topic = topic.strip() or prompt
    try:
        wikipedia.set_lang("hi")
        return wikipedia.summary(topic, sentences=2)
    except Exception:
        wikipedia.set_lang("en")
        return wikipedia.summary(topic, sentences=2)

def main(page: ft.Page):
    page.title = "ZORIX AI"
    page.bgcolor = "#090D16"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0

    current_user = {"name": ""}
    is_processing = {"active": False}
    audio_player = fta.Audio(autoplay=True) if HAS_FLET_AUDIO else None
    if audio_player:
        page.overlay.append(audio_player)

    def get_saved_user():
        try:
            return page.client_storage.get("zorix_username")
        except Exception:
            return None

    def save_user(name):
        try:
            page.client_storage.set("zorix_username", name.strip())
        except Exception:
            pass

    def clear_user():
        try:
            page.client_storage.remove("zorix_username")
        except Exception:
            pass

    status_text = ft.Text("ONLINE", size=12, color="#00FF9D", weight=ft.FontWeight.BOLD)
    user_badge = ft.Text("", size=12, color="#94A3B8")
    chat_list = ft.ListView(expand=True, spacing=12, padding=15, auto_scroll=True)
    msg_input = ft.TextField(
        hint_text="Zorix se kuch poochein...",
        border_radius=25,
        bgcolor="#1E293B",
        border_color="#334155",
        focused_border_color="#00E5FF",
        color="white",
        expand=True,
        max_length=300,
        content_padding=ft.padding.symmetric(horizontal=18, vertical=12),
    )
    def safe_update():
        try:
            page.update()
        except Exception:
            pass

    def set_status(text, color):
        status_text.value = text
        status_text.color = color
        safe_update()

    def add_chat_bubble(sender, text):
        is_user = sender == "User"
        if len(chat_list.controls) >= 60:
            chat_list.controls.pop(0)
        bubble = ft.Container(
            content=ft.Column([
                ft.Text(current_user["name"] if is_user else "ZORIX AI", size=11, weight=ft.FontWeight.BOLD, color="#090D16" if is_user else "#00E5FF"),
                ft.Text(text, size=15, color="#090D16" if is_user else "white", selectable=True),
            ], spacing=3),
            bgcolor="#00E5FF" if is_user else "#1E293B",
            padding=ft.padding.symmetric(horizontal=16, vertical=10),
            border_radius=ft.border_radius.only(top_left=18, top_right=18, bottom_left=18 if is_user else 4, bottom_right=4 if is_user else 18),
            width=280,
        )
        chat_list.controls.append(ft.Row([bubble], alignment=ft.MainAxisAlignment.END if is_user else ft.MainAxisAlignment.START))
        safe_update()

    def open_url(url):
        try:
            webbrowser.open(url)
        except Exception:
            add_chat_bubble("Zorix", "Browser open karne mein dikkat aayi.")

    def speak(text):
        add_chat_bubble("Zorix", text)
        if not HAS_FLET_AUDIO or not audio_player:
            set_status("ONLINE", "#00FF9D")
            return
        set_status("SPEAKING...", "#00E5FF")
        def play_task():
            try:
                tdir = tempfile.gettempdir()
                for f in os.listdir(tdir):
                    if f.startswith("zorix_tts_") and f.endswith(".mp3"):
                        try:
                            os.remove(os.path.join(tdir, f))
                        except Exception:
                            pass
                fpath = os.path.join(tdir, f"zorix_tts_{int(datetime.datetime.now().timestamp() * 1000)}.mp3")
                gtts.gTTS(text=text[:250], lang="hi").save(fpath)
                audio_player.src = fpath
                audio_player.update()
                audio_player.play()
            except Exception:
                pass
            finally:
                set_status("ONLINE", "#00FF9D")
        threading.Thread(target=play_task, daemon=True).start()
    def handle_command(command_text):
        if is_processing["active"]:
            return
        command = (command_text or "").strip()
        if not command:
            return
        add_chat_bubble("User", command)
        cmd = command.lower()

        if "time" in cmd or "samay" in cmd:
            speak(f"Abhi samay hua hai {datetime.datetime.now().strftime('%I:%M %p')}")
        elif "date" in cmd or "tarikh" in cmd:
            speak(f"Aaj ki tarikh hai {datetime.datetime.now().strftime('%d %B %Y')}")
        elif "youtube" in cmd:
            q = cmd.replace("youtube", "").replace("par", "").replace("kholo", "").replace("bajao", "").strip()
            if q:
                speak(f"YouTube par {q} search kar raha hoon.")
                open_url("https://youtube.com" + urllib.parse.quote(q))
            else:
                speak("YouTube khol raha hoon.")
                open_url("https://youtube.com")
        elif "google" in cmd:
            q = cmd.replace("google", "").replace("search", "").replace("par", "").strip()
            if q:
                speak(f"Google par {q} dhoondh raha hoon.")
                open_url("https://google.com" + urllib.parse.quote(q))
            else:
                speak("Google khol raha hoon.")
                open_url("https://google.com")
        elif re.fullmatch(r"[\d\s\+\-\*\/\(\)\.]+", cmd) and any(op in cmd for op in ["+", "-", "*", "/"]):
            try:
                ans = safe_eval_math(cmd)
                ans = int(ans) if isinstance(ans, float) and ans.is_integer() else round(ans, 4)
                speak(f"Iska jawab hai {ans}")
            except ZeroDivisionError:
                speak("Zero se divide nahi kar sakte.")
            except Exception:
                speak("Yeh hisab samajh nahi aaya.")
        else:
            is_processing["active"] = True
            set_status("THINKING...", "#FFD700")
            def ai_task():
                try:
                    ans = ask_zorix_brain(command, current_user["name"])
                    speak(ans)
                except Exception:
                    speak("Iska jawab Google par khol raha hoon.")
                    open_url("https://google.com" + urllib.parse.quote(command))
                finally:
                    is_processing["active"] = False
                    set_status("ONLINE", "#00FF9D")
            threading.Thread(target=ai_task, daemon=True).start()
    def on_send(e):
        t = msg_input.value
        msg_input.value = ""
        safe_update()
        handle_command(t)

    def on_mic(e):
        msg_input.focus()
        speak("Aapke mobile keyboard mein jo mic button hai, use dabakar bolein.")

    msg_input.on_submit = on_send

    def logout_user(e):
        clear_user()
        chat_list.controls.clear()
        show_login()

    def show_lobby(username):
        current_user["name"] = username
        save_user(username)
        user_badge.value = f"User: {username}"
        page.controls.clear()
        header = ft.Container(
            content=ft.Row([
                ft.Column([
                    ft.Text("Z O R I X", size=22, weight=ft.FontWeight.BOLD, color="#00E5FF"),
                    ft.Row([status_text, ft.Text("鈥�", color="#475569"), user_badge], spacing=6),
                ], spacing=2),
                ft.IconButton(icon=ft.Icons.LOGOUT_ROUNDED, icon_color="#F87171", tooltip="Switch User", on_click=logout_user),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            bgcolor="#111827",
            padding=ft.padding.symmetric(horizontal=18, vertical=12),
        )
        bottom_bar = ft.Container(
            content=ft.Row([
                ft.IconButton(icon=ft.Icons.MIC_ROUNDED, bgcolor="#EF4444", icon_color="white", on_click=on_mic),
                msg_input,
                ft.IconButton(icon=ft.Icons.SEND_ROUNDED, bgcolor="#00E5FF", icon_color="#090D16", on_click=on_send),
            ], spacing=8),
            bgcolor="#111827",
            padding=ft.padding.symmetric(horizontal=12, vertical=10),
        )
        page.add(ft.SafeArea(content=ft.Column([header, chat_list, bottom_bar], spacing=0, expand=True), expand=True))
        safe_update()
        hr = datetime.datetime.now().hour
        greet = "Good morning" if hr < 12 else ("Good afternoon" if hr < 18 else "Good evening")
        speak(f"Hey {username}, {greet}! Main Zorix hoon.")

    def show_login():
        page.controls.clear()
        name_input = ft.TextField(label="Apna naam likhein", border_radius=15, bgcolor="#1E293B", border_color="#00E5FF", color="white", width=260, max_length=25)
        def submit_name(e):
            if name_input.value and name_input.value.strip():
                show_lobby(name_input.value.strip())
        name_input.on_submit = submit_name
        start_btn = ft.Button(content=ft.Text("Start", weight=ft.FontWeight.BOLD, color="#090D16"), bgcolor="#00E5FF", width=260, height=45, on_click=submit_name)
        page.add(ft.SafeArea(content=ft.Container(content=ft.Column([
            ft.Text("Z O R I X", size=32, weight=ft.FontWeight.BOLD, color="#00E5FF"),
            ft.Text("Your Personal AI Assistant", size=14, color="#94A3B8"),
            ft.Container(height=20),
            name_input,
            start_btn,
        ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER), expand=True, alignment=ft.Alignment.CENTER), expand=True))
        safe_update()

    saved = get_saved_user()
    if saved:
        show_lobby(saved)
    else:
        show_login()

ft.run(main)
