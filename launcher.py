import tkinter as tk
from tkinter import ttk, messagebox
import minecraft_launcher_lib
import subprocess
import threading
import shutil
import webbrowser
import os

MINECRAFT_DIR = os.path.join(os.getcwd(), "minecraft_files")

class MinecraftLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title("Мой Minecraft Лаунчер")
        self.root.geometry("400x320")
        self.root.resizable(False, False)

        tk.Label(root, text="Ваш никнейм:", font=("Arial", 10)).pack(pady=(20, 5))
        self.username_entry = tk.Entry(root, font=("Arial", 12), justify="center")
        self.username_entry.insert(0, "Player")
        self.username_entry.pack(pady=5)

        tk.Label(root, text="Выберите версию:", font=("Arial", 10)).pack(pady=(10, 5))
        self.version_combo = ttk.Combobox(root, state="readonly", font=("Arial", 10))
        self.version_combo.pack(pady=5)

        self.progress = ttk.Progressbar(root, orient="horizontal", length=300, mode="determinate")
        self.progress.pack(pady=(15, 5))

        self.status_label = tk.Label(root, text="Загрузка списка версий...", fg="gray")
        self.status_label.pack(pady=2)

        self.play_button = tk.Button(
            root, text="ИГРАТЬ", font=("Arial", 12, "bold"),
            bg="#4CAF50", fg="white", width=15, height=2,
            state="disabled", command=self.start_launch_thread
        )
        self.play_button.pack(pady=10)

        threading.Thread(target=self.load_versions, daemon=True).start()

    def is_java_installed(self):
        # Проверяем наличие java в системной переменной PATH
        if shutil.which("java") is not None:
            return True
        
        # Дополнительно проверяем стандартные папки установки (включая папки TLauncher и Program Files)
        possible_roots = [
            os.environ.get("ProgramFiles", "C:\\Program Files"),
            os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)"),
            os.path.join(os.environ.get("APPDATA", ""), ".tlauncher", "jvms")
        ]
        for base in possible_roots:
            if os.path.exists(base):
                for root_dir, _, files in os.walk(base):
                    if "javaw.exe" in files or "java.exe" in files:
                        return True
        return False

    def prompt_java_download(self):
        answer = messagebox.askyesno(
            "Java не найдена",
            "На вашем ПК не найдена установленная Java.\nБез неё Minecraft не запустится.\n\nОткрыть страницу для бесплатного скачивания Java?"
        )
        if answer:
            webbrowser.open("https://adoptium.net/temurin/releases/")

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
            messagebox.showwarning("Ошибка", "Введите никнейм!")
            return

        # Проверка Java перед началом установки/запуска
        if not self.is_java_installed():
            self.prompt_java_download()
            return

        self.play_button.config(state="disabled")
        self.progress["value"] = 0
        threading.Thread(target=self.install_and_launch, args=(username, version), daemon=True).start()

    def install_and_launch(self, username, version):
        try:
            callback = {
                "setStatus": lambda text: self.status_label.config(text=text[:45], fg="blue"),
                "setProgress": lambda value: self.progress.configure(value=value),
                "setMax": lambda value: self.progress.configure(maximum=value)
            }

            minecraft_launcher_lib.install.install_minecraft_version(version, MINECRAFT_DIR, callback=callback)

            self.status_label.config(text="Запуск игры...", fg="green")

            options = {
                "username": username,
                "uuid": "00000000-0000-0000-0000-000000000000",
                "token": ""
            }

            minecraft_command = minecraft_launcher_lib.command.get_minecraft_command(version, MINECRAFT_DIR, options)
            subprocess.Popen(minecraft_command)

            self.status_label.config(text="Игра запущена!", fg="green")
        except FileNotFoundError:
            self.status_label.config(text="Ошибка: Java не найдена", fg="red")
            self.root.after(0, self.prompt_java_download)
        except Exception as e:
            messagebox.showerror("Ошибка запуска", f"Не удалось запустить игру:\n{e}")
            self.status_label.config(text="Ошибка запуска", fg="red")
        finally:
            self.play_button.config(state="normal")

if __name__ == "__main__":
    root = tk.Tk()
    app = MinecraftLauncher(root)
    root.mainloop()
