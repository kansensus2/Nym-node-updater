# -*- coding: utf-8 -*-
"""
Сборка NymNodeUpdater.exe с иконкой icon.ico.

Запуск из PyCharm: откройте этот файл → правый клик → Run 'build'
(или зелёный треугольник ▶ слева от `if __name__ == "__main__":`).

Результат: dist\\NymNodeUpdater.exe
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
APP = ROOT / "nym_updater.py"
ICON = ROOT / "icon.ico"
NAME = "NymNodeUpdater"


def ensure(module: str, pip_name: str | None = None):
    """Ставит библиотеку в текущий интерпретатор PyCharm, если её ещё нет."""
    try:
        __import__(module)
    except ImportError:
        print(f"Устанавливаю {pip_name or module}…")
        subprocess.check_call([sys.executable, "-m", "pip", "install", pip_name or module])


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    if not APP.exists():
        sys.exit(f"[ОШИБКА] Не найден {APP.name} — положите build.py рядом с ним.")
    if not ICON.exists():
        sys.exit(f"[ОШИБКА] Не найден {ICON.name} — положите иконку в папку проекта.")

    for module, pip_name in (("customtkinter", "customtkinter"),
                             ("paramiko", "paramiko"),
                             ("PyInstaller", "pyinstaller")):
        ensure(module, pip_name)

    import PyInstaller.__main__ as pyinstaller

    pyinstaller.run([
        "--noconfirm",
        "--clean",
        "--onefile",                     # один .exe-файл
        "--windowed",                    # без чёрного окна консоли
        "--name", NAME,
        "--icon", str(ICON),             # иконка самого .exe-файла
        "--add-data", f"{ICON}{os.pathsep}.",   # иконка внутри программы (для заголовка окна)
        "--collect-data", "customtkinter",
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT),
        str(APP),
    ])

    exe = ROOT / "dist" / f"{NAME}.exe"
    if exe.exists():
        print(f"\nГОТОВО: {exe}")
    else:
        sys.exit("\n[ОШИБКА] Сборка не удалась — смотрите сообщения выше.")


if __name__ == "__main__":
    main()
