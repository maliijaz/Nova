import threading

from assistant.gui.icon import PNG_PATH, generate_assets


def _make_icon_image():
    from PIL import Image

    if not PNG_PATH.exists():
        generate_assets()
    return Image.open(PNG_PATH)


def setup_tray(app) -> None:
    import pystray

    def on_show(_icon, _item):
        app.after(0, app.deiconify)

    def on_quit(icon, _item):
        icon.stop()

        def _shutdown():
            try:
                import keyboard

                keyboard.unhook_all()
            except Exception:
                pass
            app.destroy()

        app.after(0, _shutdown)

    menu = pystray.Menu(
        pystray.MenuItem("Show Nova", on_show, default=True),
        pystray.MenuItem("Quit", on_quit),
    )
    icon = pystray.Icon("nova", _make_icon_image(), "Nova", menu)

    app.tray_icon = icon
    threading.Thread(target=icon.run, daemon=True).start()
