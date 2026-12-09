import tkinter as tk
from tkinter import ttk, messagebox
import minecraft_launcher_lib
import subprocess
import threading
import webbrowser
import shutil
import os

MINECRAFT_DIR = os.path.join(os.getcwd(), "minecraft_files")

class McFLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title("McFLauncher")
        self.root.geometry("420x340")
        self.root.resizable(False, False)

        # Заголовок внутри окна
        tk.Label(root, text="McFLauncher", font=("Arial", 16, "bold")).pack(pady=(15, 5))

        # Поле для ввода ника
        tk.Label(root, text="Ваш никнейм:", font=("Arial", 10)).pack(pady=(5, 2))
        self.username_entry = tk.Entry(root, font=("Arial", 12), justify="center")
        self.username_entry.insert(0, "Player")
        self.username_entry.pack(pady=5)

        # Выбор версии
        tk.Label(root, text="Выберите версию:", font=("Arial", 10)).pack(pady=(10, 2))
        self.version_combo = ttk.Combobox(root, state="readonly", font=("Arial", 10))
        self.version_combo.pack(pady=5)

        # Прогресс-бар загрузки
        self.progress = ttk.Progressbar(root, orient="horizontal", length=300, mode="determinate")
        self.progress.pack(pady=(15, 5))

        # Статус загрузки/запуска
        self.status_label = tk.Label(root, text="Загрузка списка версий...", fg="gray")
        self.status_label.pack(pady=(2, 10))

        # Кнопка запуска
        self.play_button = tk.Button(
            root, text="ИГРАТЬ", font=("Arial", 12, "bold"),
            bg="#4CAF50", fg="white", width=16, height=2,
            state="disabled", command=self.start_launch_thread
        )
        self.play_button.pack(pady=5)

        threading.Thread(target=self.load_versions, daemon=True).start()

    def find_java(self):
        java_path = shutil.which("javaw") or shutil.which("java")
        if java_path:
            return java_path

        search_dirs = [
            os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files"), "Java"),
            os.path.join(os.environ.get("ProgramFiles", "C:\\Program Files"), "Eclipse Adoptium"),
            os.path.join(os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)"), "Java"),
            os.path.join(os.environ.get("APPDATA", ""), ".tlauncher", "jvms")
        ]

        for base_dir in search_dirs:
            if os.path.exists(base_dir):
                for root_dir, dirs, files in os.walk(base_dir):
                    if "javaw.exe" in files:
                        return os.path.join(root_dir, "javaw.exe")
                    if "java.exe" in files:
                        return os.path.join(root_dir, "java.exe")
        return None

    def load_versions(self):
        try:
            versions = minecraft_launcher_lib.utils.get_version_list()
            releases = [v["id"] for v in versions if v["type"] == "release"]
            
            self.version_combo["values"] = releases
            if releases:
                self.version_combo.current(0)
            
            self.status_label.config(text="Готов к запуску", fg="green")
            self.play_button.config(state="normal")
        except Exception:
            self.status_label.config(text="Ошибка сети при получении версий", fg="red")

    def start_launch_thread(self):
        username = self.username_entry.get().strip()
        version = self.version_combo.get()

        if not username:
            messagebox.showwarning("McFLauncher - Ошибка", "Введите никнейм!")
            return

        java_exec = self.find_java()
        if not java_exec:
            answer = messagebox.askyesno(
                "McFLauncher - Java не найдена",
                "На компьютере не найдена Java, без неё Minecraft не запустится.\n\n"
                "Открыть официальный сайт Adoptium для скачивания Java?"
            )
            if answer:
                webbrowser.open("https://adoptium.net/temurin/releases/")
            return

        self.play_button.config(state="disabled")
        threading.Thread(target=self.install_and_launch, args=(username, version, java_exec), daemon=True).start()

    def install_and_launch(self, username, version, java_exec):
        try:
            callback = {
                "setStatus": lambda text: self.status_label.config(text=text, fg="blue"),
                "setProgress": lambda value: self.progress.config(value=value),
                "setMax": lambda value: self.progress.config(maximum=value)
            }

            minecraft_launcher_lib.install.install_minecraft_version(version, MINECRAFT_DIR, callback=callback)

            self.status_label.config(text="Запуск игры...", fg="green")

            options = {
                "username": username,
                "uuid": "00000000-0000-0000-0000-000000000000",
                "token": "",
                "executablePath": java_exec
            }

            minecraft_command = minecraft_launcher_lib.command.get_minecraft_command(version, MINECRAFT_DIR, options)
            subprocess.Popen(minecraft_command)

            self.status_label.config(text="Игра запущена!", fg="green")
        except Exception as e:
            messagebox.showerror("McFLauncher - Ошибка запуска", f"Не удалось запустить игру:\n{e}")
            self.status_label.config(text="Ошибка запуска", fg="red")
        finally:
            self.play_button.config(state="normal")

if __name__ == "__main__":
    root = tk.Tk()
    app = McFLauncher(root)
    root.mainloop()
