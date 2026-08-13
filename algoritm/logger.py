import os
from datetime import datetime
from pathlib import Path

DESKTOP_PATH = Path.home() / "Desktop"
LOG_FILE_PATH = DESKTOP_PATH / "log_program.txt"


def log(*args, sep=" "):
    message = sep.join(str(arg) for arg in args)

    timestamp = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
    log_entry = f"[{timestamp}] {message}"

    print(log_entry)

    try:
        with open(LOG_FILE_PATH, "a", encoding="utf-8") as f:
            f.write(log_entry + "\n")
    except Exception as e:
        print(f"Ошибка при записи лога в файл: {e}")