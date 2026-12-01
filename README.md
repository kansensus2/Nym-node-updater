# NYM community Node Updater

🇷🇺 [Русский](#русский) · 🇬🇧 [English](#english)

![NYM community Node Updater](docs/screenshot.png)


> Неофициальный инструмент сообщества. Не связан с Nym Technologies.
> *Unofficial community tool. Not affiliated with Nym Technologies.*

---

## Русский

Программа для Windows, которая обновляет `nym-node` сразу на нескольких серверах по SSH.

### Возможности
- Список серверов: IP (`host:порт`), пользователь, пароль или SSH-ключ; кнопка «⇉ Всем» копирует логин и пароль на все строки.
- Версии берутся с [GitHub Releases](https://github.com/nymtech/nym/releases) с пометкой **LATEST / STABLE / PRE-RELEASE** и датой публикации.
- Дополнительный bash-код: выполняется **до** или **после** замены бинарника (переключатель).
- Кнопка **WireGuard** вставляет готовый код включения WireGuard.
- Параллельное обновление (до 5 серверов), журнал, статус по каждому серверу.
- Автоматический откат на старый бинарник, если сервис не запустился.
- Языки: русский, English, українська, 中文.

### Запуск из исходников
```
pip install -r requirements.txt
python nym_updater.py
```

### Сборка .exe
Через PyCharm: откройте `build.py` → Run. Или в консоли: `python build.py`.
Результат: `dist/NymNodeUpdater.exe` (иконка берётся из `icon.ico`).
Готовые сборки выкладываются в раздел **Releases**.

### Безопасность
- Пароли хранятся только в памяти и **не записываются** на диск.
- `nym_updater.json` (рядом с программой) содержит IP, имена пользователей, пути к ключам и дополнительный код. Не публикуйте его — файл уже в `.gitignore`.
- Неизвестные SSH-ключи серверов принимаются автоматически (`AutoAddPolicy`), то есть подлинность сервера при первом подключении не проверяется.
- Дополнительный код выполняется на серверах с правами root. Проверяйте его перед запуском; код WireGuard скачивает и запускает скрипт из репозитория Nym.
- Сначала проверьте обновление на одном сервере.

---

## English

A Windows tool that updates `nym-node` on multiple servers over SSH.

### Features
- Server list: IP (`host:port`), user, password or SSH key; the “⇉ To all” button copies the username and password to every row.
- Versions come from [GitHub Releases](https://github.com/nymtech/nym/releases), labelled **LATEST / STABLE / PRE-RELEASE** with the publication date.
- Extra bash code runs **before** or **after** the binary is replaced (toggle).
- A **WireGuard** button inserts a ready-made snippet that enables WireGuard.
- Parallel updates (up to 5 servers), live log, per-server status.
- Automatic rollback to the old binary if the service fails to start.
- Languages: Russian, English, Ukrainian, Chinese.

### Run from source
```
pip install -r requirements.txt
python nym_updater.py
```

### Build the .exe
In PyCharm: open `build.py` → Run. Or from a terminal: `python build.py`.
Output: `dist/NymNodeUpdater.exe` (icon from `icon.ico`).
Prebuilt binaries are published under **Releases**.

### Security notes
- Passwords are kept in memory only and are **never written** to disk.
- `nym_updater.json` (next to the program) stores IPs, usernames, key paths and extra code. Do not publish it — it is already in `.gitignore`.
- Unknown SSH host keys are accepted automatically (`AutoAddPolicy`), so the server identity is not verified on first connect.
- Extra code runs on the servers as root. Review it before running; the WireGuard snippet downloads and executes a script from the Nym repository.
- Try the update on a single server first.

---

## Credits
Thanks for helping create this project: **Uncle Lem | Nym** — [@vvmmaann](https://t.me/vvmmaann) (Telegram).
