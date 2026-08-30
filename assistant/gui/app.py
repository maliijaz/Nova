import threading
import time
from datetime import datetime

import customtkinter as ctk
from PIL import Image

from assistant.core import brain
from assistant.gui.icon import ICO_PATH, PNG_PATH, generate_assets
from assistant.gui.tray import setup_tray
from assistant.storage import db
from assistant.voice import stt, tts

PUSH_TO_TALK_KEY = "f9"

BG = "#0e1016"
HEADER_BG = "#161a24"
INPUT_BG = "#161a24"
ENTRY_BG = "#1f2430"
SIDEBAR_BG = "#12141c"
SESSION_ROW_BG = "#1a1e29"
SESSION_ROW_ACTIVE = "#242a3a"
USER_BUBBLE = "#3b6fed"
ASSISTANT_BUBBLE = "#1f2430"
TEXT_LIGHT = "#f2f3f7"
TEXT_MUTED = "#8b90a0"
ACCENT = "#7c5cff"
ONLINE_GREEN = "#2ecc71"
LISTEN_BLUE = "#4da3ff"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class AssistantApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        if not ICO_PATH.exists() or not PNG_PATH.exists():
            generate_assets()

        self.title("Nova")
        self.geometry("860x760")
        self.minsize(560, 520)
        self.configure(fg_color=BG)
        try:
            self.iconbitmap(str(ICO_PATH))
        except Exception:
            pass
        self.after(150, self._apply_taskbar_icon)

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=0, minsize=230)
        self.grid_columnconfigure(1, weight=1)

        self._sidebar_visible = True
        self._pending_user_text = None

        self._build_header()
        self._build_sidebar()
        self._build_chat_area()
        self._build_input_area()

        self.session_id = db.get_latest_session_id() or db.create_session()
        self._load_session(self.session_id)
        self._refresh_sidebar()
        self.entry.focus()

        self.tray_icon = None
        setup_tray(self)
        self.protocol("WM_DELETE_WINDOW", self._hide_to_tray)

        self._recorder = stt.Recorder()
        self._voice_active = False
        self._speak_next_reply = False
        self._thinking_row = None
        self._thinking_after_id = None
        self._setup_push_to_talk()

    def _apply_taskbar_icon(self):
        # Tk's iconbitmap() on Windows only reliably sets the small (title-bar)
        # icon; the taskbar button uses the big icon, which needs WM_SETICON
        # sent directly to the real top-level HWND (winfo_id() is a child HWND).
        try:
            import ctypes

            WM_SETICON = 0x0080
            ICON_SMALL, ICON_BIG = 0, 1
            IMAGE_ICON = 1
            LR_LOADFROMFILE, LR_DEFAULTSIZE = 0x10, 0x40

            hwnd = int(self.wm_frame(), 16)
            user32 = ctypes.windll.user32
            hicon_big = user32.LoadImageW(
                0, str(ICO_PATH), IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE
            )
            hicon_small = user32.LoadImageW(
                0, str(ICO_PATH), IMAGE_ICON, 16, 16, LR_LOADFROMFILE
            )
            if hicon_big:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big)
            if hicon_small:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
        except Exception:
            pass

    # ---------- layout ----------

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color=HEADER_BG, corner_radius=0, height=68)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(2, weight=1)

        self.history_button = ctk.CTkButton(
            header,
            text="☰",
            width=36,
            height=36,
            corner_radius=8,
            fg_color="transparent",
            hover_color="#232838",
            text_color=TEXT_LIGHT,
            font=("Segoe UI", 15),
            command=self._toggle_sidebar,
        )
        self.history_button.grid(row=0, column=0, rowspan=2, padx=(12, 4))

        icon_img = Image.open(PNG_PATH)
        self._icon_ctk = ctk.CTkImage(light_image=icon_img, dark_image=icon_img, size=(38, 38))
        ctk.CTkLabel(header, image=self._icon_ctk, text="").grid(
            row=0, column=1, rowspan=2, padx=(4, 10), pady=12
        )

        ctk.CTkLabel(
            header, text="Nova", font=("Segoe UI Semibold", 18), text_color=TEXT_LIGHT, anchor="w"
        ).grid(row=0, column=2, sticky="sw", pady=(10, 0))
        ctk.CTkLabel(
            header,
            text="Local AI assistant",
            font=("Segoe UI", 11),
            text_color=TEXT_MUTED,
            anchor="w",
        ).grid(row=1, column=2, sticky="nw", pady=(0, 10))

        status_frame = ctk.CTkFrame(header, fg_color="transparent")
        status_frame.grid(row=0, column=3, rowspan=2, padx=16)
        self.status_dot = ctk.CTkLabel(
            status_frame, text="●", text_color=ONLINE_GREEN, font=("Segoe UI", 12)
        )
        self.status_dot.grid(row=0, column=0, padx=(0, 6))
        ctk.CTkLabel(
            status_frame, text="GPU ready", font=("Segoe UI", 11), text_color=TEXT_MUTED
        ).grid(row=0, column=1)

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, fg_color=SIDEBAR_BG, corner_radius=0, width=230)
        self.sidebar.grid(row=1, column=0, rowspan=2, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_rowconfigure(1, weight=1)
        self.sidebar.grid_columnconfigure(0, weight=1)

        self.new_chat_button = ctk.CTkButton(
            self.sidebar,
            text="+  New Chat",
            height=38,
            corner_radius=10,
            fg_color=ACCENT,
            hover_color="#6a4de0",
            font=("Segoe UI Semibold", 13),
            command=self._new_chat,
        )
        self.new_chat_button.grid(row=0, column=0, sticky="ew", padx=12, pady=12)

        self.session_list = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent")
        self.session_list.grid(row=1, column=0, sticky="nsew", padx=6, pady=(0, 6))
        self.session_list.grid_columnconfigure(0, weight=1)

    def _build_chat_area(self):
        self.chat_frame = ctk.CTkScrollableFrame(self, fg_color=BG, corner_radius=0)
        self.chat_frame.grid(row=1, column=1, sticky="nsew", padx=6, pady=(8, 0))
        self.chat_frame.grid_columnconfigure(0, weight=1)

    def _build_input_area(self):
        container = ctk.CTkFrame(self, fg_color=INPUT_BG, corner_radius=0)
        container.grid(row=2, column=1, sticky="ew")
        container.grid_columnconfigure(0, weight=1)

        row = ctk.CTkFrame(container, fg_color="transparent")
        row.grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 4))
        row.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(
            row,
            placeholder_text="Message Nova...",
            fg_color=ENTRY_BG,
            border_width=0,
            corner_radius=20,
            height=42,
            font=("Segoe UI", 13),
        )
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.entry.bind("<Return>", lambda _event: self.send_message())

        self.send_button = ctk.CTkButton(
            row,
            text="Send",
            width=76,
            height=42,
            corner_radius=20,
            fg_color=ACCENT,
            hover_color="#6a4de0",
            font=("Segoe UI Semibold", 13),
            command=self.send_message,
        )
        self.send_button.grid(row=0, column=1)

        self.status_label = ctk.CTkLabel(
            container,
            text=f"Hold {PUSH_TO_TALK_KEY.upper()} to talk",
            text_color=TEXT_MUTED,
            font=("Segoe UI", 11),
        )
        self.status_label.grid(row=1, column=0, sticky="w", padx=18, pady=(0, 10))

    def _toggle_sidebar(self):
        self._sidebar_visible = not self._sidebar_visible
        if self._sidebar_visible:
            self.sidebar.grid()
        else:
            self.sidebar.grid_remove()

    # ---------- voice ----------

    def _setup_push_to_talk(self):
        try:
            import keyboard

            keyboard.on_press_key(PUSH_TO_TALK_KEY, lambda _e: self.after(0, self._start_voice))
            keyboard.on_release_key(PUSH_TO_TALK_KEY, lambda _e: self.after(0, self._stop_voice))
        except Exception as exc:
            self.status_label.configure(text=f"Voice hotkey unavailable: {exc}")

    def _start_voice(self):
        if self._voice_active:
            return
        self._voice_active = True
        self.status_label.configure(text="Listening... (release F9)", text_color=LISTEN_BLUE)
        self._recorder.start()

    def _stop_voice(self):
        if not self._voice_active:
            return
        self._voice_active = False
        self.status_label.configure(text="Transcribing...", text_color=TEXT_MUTED)
        audio = self._recorder.stop()
        threading.Thread(target=self._process_voice, args=(audio,), daemon=True).start()

    def _process_voice(self, audio):
        try:
            text = stt.transcribe(audio)
        except Exception as exc:
            text = ""
            self.after(0, lambda: self.status_label.configure(text=f"Voice error: {exc}"))
        self.after(0, self._on_voice_text, text)

    def _on_voice_text(self, text: str):
        self.status_label.configure(text=f"Hold {PUSH_TO_TALK_KEY.upper()} to talk", text_color=TEXT_MUTED)
        if not text:
            return
        self._append("user", text)
        self.send_button.configure(state="disabled")
        self._speak_next_reply = True
        self._pending_user_text = text
        self._start_thinking()
        threading.Thread(target=self._get_reply, args=(text,), daemon=True).start()

    # ---------- tray ----------

    def _hide_to_tray(self):
        self.withdraw()

    # ---------- sessions ----------

    def _clear_chat_view(self):
        for widget in self.chat_frame.winfo_children():
            widget.destroy()
        self._thinking_row = None

    def _new_chat(self):
        self.session_id = db.create_session()
        self._clear_chat_view()
        self._refresh_sidebar()
        self.entry.focus()

    def _load_session(self, session_id: int):
        self.session_id = session_id
        self._clear_chat_view()
        for msg in db.get_session_messages(session_id):
            self._append(msg["role"], msg["content"])
        self._refresh_sidebar()

    def _refresh_sidebar(self):
        for widget in self.session_list.winfo_children():
            widget.destroy()

        for session in db.get_sessions():
            is_active = session["id"] == self.session_id
            row = ctk.CTkFrame(
                self.session_list,
                fg_color=SESSION_ROW_ACTIVE if is_active else SESSION_ROW_BG,
                corner_radius=8,
            )
            row.grid(sticky="ew", pady=3)
            row.grid_columnconfigure(0, weight=1)

            label = ctk.CTkLabel(
                row,
                text=session["title"],
                text_color=TEXT_LIGHT,
                font=("Segoe UI", 12),
                anchor="w",
                justify="left",
            )
            label.grid(row=0, column=0, sticky="ew", padx=(10, 4), pady=(8, 2))

            date_label = ctk.CTkLabel(
                row,
                text=session["updated_at"][:10],
                text_color=TEXT_MUTED,
                font=("Segoe UI", 9),
                anchor="w",
            )
            date_label.grid(row=1, column=0, sticky="ew", padx=(10, 4), pady=(0, 8))

            delete_btn = ctk.CTkButton(
                row,
                text="✕",
                width=22,
                height=22,
                corner_radius=6,
                fg_color="transparent",
                hover_color="#3a2030",
                text_color=TEXT_MUTED,
                font=("Segoe UI", 10),
                command=lambda sid=session["id"]: self._delete_session(sid),
            )
            delete_btn.grid(row=0, column=1, rowspan=2, padx=(0, 6))

            for widget in (row, label, date_label):
                widget.bind("<Button-1>", lambda _e, sid=session["id"]: self._load_session(sid))

    def _delete_session(self, session_id: int):
        db.delete_session(session_id)
        if session_id == self.session_id:
            remaining = db.get_sessions()
            new_id = remaining[0]["id"] if remaining else db.create_session()
            self._load_session(new_id)
        else:
            self._refresh_sidebar()

    # ---------- chat ----------

    def _append(self, role: str, content: str):
        is_user = role == "user"

        row = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        row.grid(sticky="ew", pady=5)
        row.grid_columnconfigure(0, weight=1)

        bubble = ctk.CTkFrame(
            row,
            fg_color=USER_BUBBLE if is_user else ASSISTANT_BUBBLE,
            corner_radius=16,
        )
        bubble.grid(row=0, column=0, sticky="e" if is_user else "w", padx=8)

        label = ctk.CTkLabel(
            bubble,
            text=content,
            text_color=TEXT_LIGHT,
            font=("Segoe UI", 13),
            justify="left",
            anchor="w",
            wraplength=360,
            width=360,
        )
        label.grid(row=0, column=0, padx=14, pady=10, sticky="w")
        bubble.grid_propagate(True)

        timestamp = ctk.CTkLabel(
            row,
            text=datetime.now().strftime("%I:%M %p").lstrip("0"),
            text_color=TEXT_MUTED,
            font=("Segoe UI", 9),
        )
        timestamp.grid(row=1, column=0, sticky="e" if is_user else "w", padx=16)

        self.after(20, self._scroll_to_bottom)

    def _scroll_to_bottom(self):
        try:
            self.chat_frame._parent_canvas.yview_moveto(1.0)
        except Exception:
            pass

    def send_message(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._append("user", text)
        self.send_button.configure(state="disabled")
        self._pending_user_text = text
        self._start_thinking()

        threading.Thread(target=self._get_reply, args=(text,), daemon=True).start()

    def _start_thinking(self):
        self._thinking_start = time.monotonic()
        self._thinking_row = ctk.CTkFrame(self.chat_frame, fg_color="transparent")
        self._thinking_row.grid(sticky="ew", pady=5)
        self._thinking_row.grid_columnconfigure(0, weight=1)

        bubble = ctk.CTkFrame(self._thinking_row, fg_color=ASSISTANT_BUBBLE, corner_radius=16)
        bubble.grid(row=0, column=0, sticky="w", padx=8)

        self._thinking_label = ctk.CTkLabel(
            bubble,
            text="Nova is thinking...",
            text_color=TEXT_MUTED,
            font=("Segoe UI", 13),
        )
        self._thinking_label.grid(row=0, column=0, padx=14, pady=10)

        self.after(20, self._scroll_to_bottom)
        self._tick_thinking()

    def _tick_thinking(self):
        if self._thinking_row is None:
            return
        elapsed = time.monotonic() - self._thinking_start
        suffix = f" ({elapsed:.0f}s)" if elapsed >= 3 else ""
        self._thinking_label.configure(text=f"Nova is thinking...{suffix}")
        self._thinking_after_id = self.after(1000, self._tick_thinking)

    def _stop_thinking(self):
        if self._thinking_after_id is not None:
            self.after_cancel(self._thinking_after_id)
            self._thinking_after_id = None
        if self._thinking_row is not None:
            self._thinking_row.destroy()
            self._thinking_row = None

    def _get_reply(self, text: str):
        session_id = self.session_id
        try:
            reply = brain.handle(session_id, text)
        except Exception as exc:
            reply = f"(error talking to the local model: {exc})"
        self.after(0, self._on_reply, session_id, reply)

    def _on_reply(self, session_id: int, reply: str):
        self._stop_thinking()
        self._append("assistant", reply)
        self.send_button.configure(state="normal")
        if self._speak_next_reply:
            self._speak_next_reply = False
            tts.speak(reply)

        if self._pending_user_text and db.get_session_title(session_id) == db.DEFAULT_SESSION_TITLE:
            title = self._pending_user_text.strip()
            if len(title) > 42:
                title = title[:42].rstrip() + "..."
            db.rename_session(session_id, title)
            if session_id == self.session_id:
                self._refresh_sidebar()


def run():
    try:
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Nova.VirtualAssistant")
    except Exception:
        pass

    db.init_db()
    app = AssistantApp()
    app.mainloop()
