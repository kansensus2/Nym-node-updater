# -*- coding: utf-8 -*-
"""
Nym Node Updater — массовое обновление nym-node на удалённых серверах по SSH.
Релизы: https://github.com/nymtech/nym/releases
Languages: RU / EN / UK / ZH  (чтобы добавить язык — скопируйте блок в STRINGS)
"""
import json
import locale
import queue
import re
import shlex
import sys
import threading
import time
import tkinter as tk
import urllib.request
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
import paramiko

# ───────────────────────── Оформление (стиль nym.com) ─────────────────────────
BG = "#0B0E13"
CARD = "#141922"
CARD_2 = "#1B212C"
BORDER = "#262E3B"
ACCENT = "#14E76F"       # фирменный зелёный; поменяйте при желании
ACCENT_HOVER = "#0FC25C"
TEXT = "#F2F4F6"
MUTED = "#8B95A5"
DANGER = "#FF5C5C"
WARN = "#F5B942"
BLUE = "#5AA9FF"

RELEASES_PAGE = "https://github.com/nymtech/nym/releases"
RELEASES_API = "https://api.github.com/repos/nymtech/nym/releases?per_page=40"
PROMO_URL = "https://github.com/kansensus2/Nym-vanity"
THANKS_NAME = "Uncle Lem | Nym @vvmmaann"
THANKS_URL = "https://t.me/vvmmaann"   # Telegram

APP_DIR = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
CONFIG_FILE = APP_DIR / "nym_updater.json"

ctk.set_appearance_mode("dark")

# ───────────────────────── Переводы ───────────────────────────────────────────
LANG_NAMES = {"ru": "Русский", "en": "English", "uk": "Українська", "zh": "中文"}
LANG = "en"

STRINGS = {
    "ru": {
        "app_sub": "Массовое обновление nym-node на ваших серверах по SSH",
        "releases_btn": "Релизы на GitHub ↗",
        "servers": "Серверы",
        "add_server": "+ Добавить сервер",
        "lbl_host": "IP / ХОСТ", "lbl_user": "ПОЛЬЗОВАТЕЛЬ", "lbl_pass": "ПАРОЛЬ", "lbl_copy": "КОПИРОВАТЬ",
        "ph_host": "IP или хост  (host:порт)", "ph_user": "Пользователь", "ph_pass": "Пароль",
        "ph_key": "Путь к SSH-ключу (необязательно)",
        "copy_btn": "⇉ Всем",
        "key_dialog": "Выберите приватный SSH-ключ",
        "params": "Параметры обновления",
        "lbl_version": "ВЕРСИЯ NYM-NODE",
        "lbl_service": "ИМЯ СЕРВИСА (systemd)",
        "lbl_url": "ССЫЛКА НА БИНАРНИК (заполняется автоматически)",
        "lbl_bin": "ПУТЬ К БИНАРНИКУ НА СЕРВЕРЕ (пусто = определить автоматически)",
        "refresh": "↻ Обновить список",
        "loading_ver": "Загрузка версий…",
        "loading_info": "Загрузка информации о релизах…",
        "extra_title": "Дополнительный код (bash)",
        "extra_hint_before": "Выполняется на каждом сервере до скачивания и замены бинарника (сервис ещё работает).",
        "extra_hint_after": "Выполняется на каждом сервере после замены бинарника, до запуска сервиса.",
        "run_when": "ВЫПОЛНЯТЬ", "mode_before": "До замены", "mode_after": "После замены",
        "wg_off": "Включить WireGuard", "wg_on": "✔ WireGuard включён",
        "wg_added": "Код WireGuard добавлен в дополнительный код, режим «после замены».",
        "wg_removed": "Код WireGuard удалён из дополнительного кода.",
        "start": "ЗАПУСТИТЬ ОБНОВЛЕНИЕ", "running": "ВЫПОЛНЯЕТСЯ…",
        "log_title": "Журнал",
        "published": "опубликован", "today": "сегодня", "days_ago": "{n} дн. назад",
        "err_badge": "ОШИБКА",
        "no_conn": "Нет связи с GitHub — вставьте ссылку вручную",
        "ver_failed": "не удалось загрузить",
        "promo_tag": "РЕКЛАМА",
        "promo_text": "Другая программа автора — Nym Vanity",
        "promo_btn": "Открыть на GitHub ↗",
        "thanks": "Благодарим за помощь в создании проекта:",
        "no_servers_t": "Нет серверов", "no_servers": "Добавьте хотя бы один IP-адрес.",
        "no_url_t": "Нет ссылки", "no_url": "Выберите версию или вставьте ссылку на бинарник nym-node.",
        "no_creds_t": "Нет данных для входа", "no_creds": "Для {host} укажите пароль или SSH-ключ.",
        "confirm_t": "Подтверждение",
        "confirm": "Обновить {n} сервер(ов)?\nСервис будет кратковременно остановлен.",
        "found": "Найдено версий nym-node: {n}. Новейшая: {tag} ({status})",
        "fetch_fail": "Не удалось получить список релизов ({err}). Вставьте ссылку на nym-node вручную.",
        "connecting": "Подключение…",
        "upd_ok": "✔ Обновлено успешно",
        "upd_fail": "✘ Ошибка, код выхода {code}",
        "summary": "═══ Завершено: успешно {ok}, с ошибками {fail} ═══",
        "copied": "Логин и пароль скопированы на {n} сервер(ов).",
        "copy_none": "Других серверов нет — добавьте ещё строки.",
        "copy_empty": "Сначала введите логин или пароль в этой строке.",
        "m_bin": "Бинарник", "m_cur": "Текущая версия:", "m_dl": "Скачиваю:", "m_new": "Новая версия:",
        "m_stop": "Останавливаю", "m_extra_b": "Дополнительные команды (до замены)", "m_extra_a": "Дополнительные команды (после замены)", "m_start": "Запускаю",
        "m_status": "Статус:", "m_inst": "Установлено:", "m_done": "ГОТОВО",
        "m_nf": "бинарник nym-node не найден. Укажите путь вручную в настройках.",
        "m_rb": "Ошибка, откат на старый бинарник",
    },
    "en": {
        "app_sub": "Bulk-update nym-node on your servers over SSH",
        "releases_btn": "GitHub Releases ↗",
        "servers": "Servers",
        "add_server": "+ Add server",
        "lbl_host": "IP / HOST", "lbl_user": "USER", "lbl_pass": "PASSWORD", "lbl_copy": "COPY",
        "ph_host": "IP or host  (host:port)", "ph_user": "Username", "ph_pass": "Password",
        "ph_key": "Path to SSH key (optional)",
        "copy_btn": "⇉ To all",
        "key_dialog": "Select a private SSH key",
        "params": "Update settings",
        "lbl_version": "NYM-NODE VERSION",
        "lbl_service": "SERVICE NAME (systemd)",
        "lbl_url": "BINARY URL (filled automatically)",
        "lbl_bin": "BINARY PATH ON SERVER (empty = auto-detect)",
        "refresh": "↻ Refresh list",
        "loading_ver": "Loading versions…",
        "loading_info": "Loading release info…",
        "extra_title": "Extra code (bash)",
        "extra_hint_before": "Runs on each server before the binary is downloaded and replaced (service still running).",
        "extra_hint_after": "Runs on each server after the binary is replaced, before the service starts.",
        "run_when": "RUN", "mode_before": "Before replace", "mode_after": "After replace",
        "wg_off": "Enable WireGuard", "wg_on": "✔ WireGuard enabled",
        "wg_added": "WireGuard code added to the extra code, mode “after replace”.",
        "wg_removed": "WireGuard code removed from the extra code.",
        "start": "START UPDATE", "running": "RUNNING…",
        "log_title": "Log",
        "published": "published", "today": "today", "days_ago": "{n} days ago",
        "err_badge": "ERROR",
        "no_conn": "Cannot reach GitHub — paste the link manually",
        "ver_failed": "failed to load",
        "promo_tag": "AD",
        "promo_text": "Another tool by the author — Nym Vanity",
        "promo_btn": "Open on GitHub ↗",
        "thanks": "Thanks for helping create this project:",
        "no_servers_t": "No servers", "no_servers": "Add at least one IP address.",
        "no_url_t": "No link", "no_url": "Select a version or paste the nym-node binary URL.",
        "no_creds_t": "No login data", "no_creds": "Enter a password or SSH key for {host}.",
        "confirm_t": "Confirmation",
        "confirm": "Update {n} server(s)?\nThe service will be briefly stopped.",
        "found": "nym-node versions found: {n}. Newest: {tag} ({status})",
        "fetch_fail": "Could not fetch the release list ({err}). Paste the nym-node link manually.",
        "connecting": "Connecting…",
        "upd_ok": "✔ Updated successfully",
        "upd_fail": "✘ Failed, exit code {code}",
        "summary": "═══ Finished: {ok} succeeded, {fail} failed ═══",
        "copied": "Username and password copied to {n} server(s).",
        "copy_none": "No other servers — add more rows.",
        "copy_empty": "Enter a username or password in this row first.",
        "m_bin": "Binary", "m_cur": "Current version:", "m_dl": "Downloading:", "m_new": "New version:",
        "m_stop": "Stopping", "m_extra_b": "Extra commands (before replace)", "m_extra_a": "Extra commands (after replace)", "m_start": "Starting",
        "m_status": "Status:", "m_inst": "Installed:", "m_done": "DONE",
        "m_nf": "nym-node binary not found. Set the path manually in the settings.",
        "m_rb": "Error, rolling back to the old binary",
    },
    "uk": {
        "app_sub": "Масове оновлення nym-node на ваших серверах через SSH",
        "releases_btn": "Релізи на GitHub ↗",
        "servers": "Сервери",
        "add_server": "+ Додати сервер",
        "lbl_host": "IP / ХОСТ", "lbl_user": "КОРИСТУВАЧ", "lbl_pass": "ПАРОЛЬ", "lbl_copy": "КОПІЮВАТИ",
        "ph_host": "IP або хост  (host:порт)", "ph_user": "Користувач", "ph_pass": "Пароль",
        "ph_key": "Шлях до SSH-ключа (необов'язково)",
        "copy_btn": "⇉ Всім",
        "key_dialog": "Виберіть приватний SSH-ключ",
        "params": "Параметри оновлення",
        "lbl_version": "ВЕРСІЯ NYM-NODE",
        "lbl_service": "НАЗВА СЕРВІСУ (systemd)",
        "lbl_url": "ПОСИЛАННЯ НА БІНАРНИК (заповнюється автоматично)",
        "lbl_bin": "ШЛЯХ ДО БІНАРНИКА НА СЕРВЕРІ (порожньо = визначити автоматично)",
        "refresh": "↻ Оновити список",
        "loading_ver": "Завантаження версій…",
        "loading_info": "Завантаження інформації про релізи…",
        "extra_title": "Додатковий код (bash)",
        "extra_hint_before": "Виконується на кожному сервері до завантаження та заміни бінарника (сервіс ще працює).",
        "extra_hint_after": "Виконується на кожному сервері після заміни бінарника, до запуску сервісу.",
        "run_when": "ВИКОНУВАТИ", "mode_before": "До заміни", "mode_after": "Після заміни",
        "wg_off": "Увімкнути WireGuard", "wg_on": "✔ WireGuard увімкнено",
        "wg_added": "Код WireGuard додано до додаткового коду, режим «після заміни».",
        "wg_removed": "Код WireGuard видалено з додаткового коду.",
        "start": "ЗАПУСТИТИ ОНОВЛЕННЯ", "running": "ВИКОНУЄТЬСЯ…",
        "log_title": "Журнал",
        "published": "опубліковано", "today": "сьогодні", "days_ago": "{n} дн. тому",
        "err_badge": "ПОМИЛКА",
        "no_conn": "Немає зв'язку з GitHub — вставте посилання вручну",
        "ver_failed": "не вдалося завантажити",
        "promo_tag": "РЕКЛАМА",
        "promo_text": "Інша програма автора — Nym Vanity",
        "promo_btn": "Відкрити на GitHub ↗",
        "thanks": "Дякуємо за допомогу у створенні проєкту:",
        "no_servers_t": "Немає серверів", "no_servers": "Додайте хоча б одну IP-адресу.",
        "no_url_t": "Немає посилання", "no_url": "Виберіть версію або вставте посилання на бінарник nym-node.",
        "no_creds_t": "Немає даних для входу", "no_creds": "Для {host} вкажіть пароль або SSH-ключ.",
        "confirm_t": "Підтвердження",
        "confirm": "Оновити {n} сервер(ів)?\nСервіс буде ненадовго зупинено.",
        "found": "Знайдено версій nym-node: {n}. Найновіша: {tag} ({status})",
        "fetch_fail": "Не вдалося отримати список релізів ({err}). Вставте посилання на nym-node вручну.",
        "connecting": "Підключення…",
        "upd_ok": "✔ Оновлено успішно",
        "upd_fail": "✘ Помилка, код виходу {code}",
        "summary": "═══ Завершено: успішно {ok}, з помилками {fail} ═══",
        "copied": "Логін і пароль скопійовано на {n} сервер(ів).",
        "copy_none": "Інших серверів немає — додайте ще рядки.",
        "copy_empty": "Спочатку введіть логін або пароль у цьому рядку.",
        "m_bin": "Бінарник", "m_cur": "Поточна версія:", "m_dl": "Завантажую:", "m_new": "Нова версія:",
        "m_stop": "Зупиняю", "m_extra_b": "Додаткові команди (до заміни)", "m_extra_a": "Додаткові команди (після заміни)", "m_start": "Запускаю",
        "m_status": "Статус:", "m_inst": "Встановлено:", "m_done": "ГОТОВО",
        "m_nf": "бінарник nym-node не знайдено. Вкажіть шлях вручну в налаштуваннях.",
        "m_rb": "Помилка, відкат на старий бінарник",
    },
    "zh": {
        "app_sub": "通过 SSH 批量更新服务器上的 nym-node",
        "releases_btn": "GitHub 发布页 ↗",
        "servers": "服务器",
        "add_server": "+ 添加服务器",
        "lbl_host": "IP / 主机", "lbl_user": "用户名", "lbl_pass": "密码", "lbl_copy": "复制",
        "ph_host": "IP 或主机 (主机:端口)", "ph_user": "用户名", "ph_pass": "密码",
        "ph_key": "SSH 密钥路径（可选）",
        "copy_btn": "⇉ 全部",
        "key_dialog": "选择 SSH 私钥",
        "params": "更新设置",
        "lbl_version": "NYM-NODE 版本",
        "lbl_service": "服务名称 (systemd)",
        "lbl_url": "二进制文件链接（自动填写）",
        "lbl_bin": "服务器上的二进制路径（留空 = 自动检测）",
        "refresh": "↻ 刷新列表",
        "loading_ver": "正在加载版本…",
        "loading_info": "正在加载发布信息…",
        "extra_title": "附加代码 (bash)",
        "extra_hint_before": "在每台服务器下载并替换二进制文件之前执行（服务仍在运行）。",
        "extra_hint_after": "在每台服务器替换二进制文件之后、启动服务之前执行。",
        "run_when": "执行时机", "mode_before": "替换前", "mode_after": "替换后",
        "wg_off": "启用 WireGuard", "wg_on": "✔ WireGuard 已启用",
        "wg_added": "WireGuard 代码已添加到附加代码，模式为“替换后”。",
        "wg_removed": "WireGuard 代码已从附加代码中移除。",
        "start": "开始更新", "running": "执行中…",
        "log_title": "日志",
        "published": "发布于", "today": "今天", "days_ago": "{n} 天前",
        "err_badge": "错误",
        "no_conn": "无法连接 GitHub — 请手动粘贴链接",
        "ver_failed": "加载失败",
        "promo_tag": "广告",
        "promo_text": "作者的另一款工具 — Nym Vanity",
        "promo_btn": "在 GitHub 打开 ↗",
        "thanks": "感谢以下人员对本项目的帮助：",
        "no_servers_t": "没有服务器", "no_servers": "请至少添加一个 IP 地址。",
        "no_url_t": "没有链接", "no_url": "请选择版本或粘贴 nym-node 二进制文件链接。",
        "no_creds_t": "缺少登录信息", "no_creds": "请为 {host} 填写密码或 SSH 密钥。",
        "confirm_t": "确认",
        "confirm": "更新 {n} 台服务器？\n服务将被短暂停止。",
        "found": "找到 nym-node 版本数：{n}。最新：{tag}（{status}）",
        "fetch_fail": "无法获取发布列表（{err}）。请手动粘贴 nym-node 链接。",
        "connecting": "正在连接…",
        "upd_ok": "✔ 更新成功",
        "upd_fail": "✘ 失败，退出码 {code}",
        "summary": "═══ 完成：成功 {ok}，失败 {fail} ═══",
        "copied": "用户名和密码已复制到 {n} 台服务器。",
        "copy_none": "没有其他服务器 — 请先添加更多行。",
        "copy_empty": "请先在此行输入用户名或密码。",
        "m_bin": "二进制文件", "m_cur": "当前版本：", "m_dl": "正在下载：", "m_new": "新版本：",
        "m_stop": "正在停止", "m_extra_b": "附加命令（替换前）", "m_extra_a": "附加命令（替换后）", "m_start": "正在启动",
        "m_status": "状态：", "m_inst": "已安装：", "m_done": "完成",
        "m_nf": "未找到 nym-node 二进制文件，请在设置中手动指定路径。",
        "m_rb": "出错，回滚到旧的二进制文件",
    },
}


def t(key, **kw):
    s = STRINGS.get(LANG, STRINGS["en"]).get(key) or STRINGS["en"].get(key, key)
    return s.format(**kw) if kw else s


_bound = []  # (widget, attr, key) — всё, что перепереводится при смене языка


def bind(widget, attr, key):
    _bound.append((widget, attr, key))
    widget.configure(**{attr: t(key)})
    return widget


def apply_lang():
    for item in list(_bound):
        w, attr, key = item
        try:
            if not w.winfo_exists():
                _bound.remove(item)
                continue
            w.configure(**{attr: t(key)})
        except Exception:
            try:
                _bound.remove(item)
            except ValueError:
                pass


def detect_lang():
    try:
        loc = (locale.getlocale()[0] or "").lower()
    except Exception:
        loc = ""
    if loc.startswith("ru") or "russian" in loc:
        return "ru"
    if loc.startswith("uk") or "ukrain" in loc:
        return "uk"
    if loc.startswith("zh") or "chinese" in loc:
        return "zh"
    return "en"


# ───────────────────────── Скрипт обновления на сервере ───────────────────────
UPDATE_SCRIPT = r"""
set -e
SERVICE=__SERVICE__
BIN=__BIN__
URL=__URL__

if [ -z "$BIN" ]; then
  BIN=$(systemctl show "$SERVICE" -p ExecStart 2>/dev/null | grep -o 'path=[^ ;]*' | head -1 | cut -d= -f2)
fi
if [ -z "$BIN" ] || [ ! -f "$BIN" ]; then
  echo "ERROR: @@m_nf@@"
  exit 2
fi
echo ">> @@m_bin@@: $BIN"
echo ">> @@m_cur@@"
"$BIN" --version 2>&1 | head -n 3 || true

__EXTRA_BEFORE__

TMP=$(mktemp /tmp/nym-node.XXXXXX)
echo ">> @@m_dl@@ $URL"
if command -v curl >/dev/null 2>&1; then
  curl -fsSL -o "$TMP" "$URL"
else
  wget -q -O "$TMP" "$URL"
fi
chmod +x "$TMP"
echo ">> @@m_new@@"
"$TMP" --version 2>&1 | head -n 3

STOPPED=""
trap 'rc=$?; if [ $rc -ne 0 ] && [ -n "$STOPPED" ] && [ -f "$BIN.bak" ]; then echo "!! @@m_rb@@"; cp -f "$BIN.bak" "$BIN"; systemctl start "$SERVICE" || true; fi; rm -f "$TMP"' EXIT

echo ">> @@m_stop@@ $SERVICE"
systemctl stop "$SERVICE"
STOPPED=1
cp -f "$BIN" "$BIN.bak"
install -m 755 "$TMP" "$BIN"

__EXTRA_AFTER__

echo ">> @@m_start@@ $SERVICE"
systemctl start "$SERVICE"
sleep 4
systemctl is-active --quiet "$SERVICE"
STOPPED=""
echo ">> @@m_status@@ $(systemctl is-active "$SERVICE")"
echo ">> @@m_inst@@"
"$BIN" --version 2>&1 | head -n 3 || true
echo ">> @@m_done@@"
"""


def build_script(service: str, binpath: str, url: str, extra: str, mode: str = "after") -> str:
    """mode: 'before' — доп. код до скачивания/замены бинарника, 'after' — после замены."""
    extra = extra.strip().replace("\r\n", "\n")
    script = (
        UPDATE_SCRIPT.replace("__SERVICE__", shlex.quote(service))
        .replace("__BIN__", shlex.quote(binpath))
        .replace("__URL__", shlex.quote(url))
    )
    script = re.sub(r"@@(\w+)@@", lambda m: t(m.group(1)), script)  # переводим до вставки чужого кода

    def block(key):
        return f"echo '>> {t(key)}'\n{extra}" if extra else ""

    before = block("m_extra_b") if mode == "before" else ""
    after = block("m_extra_a") if mode != "before" else ""
    return script.replace("__EXTRA_BEFORE__", before).replace("__EXTRA_AFTER__", after)


# ───────────────────────── Код включения WireGuard ────────────────────────────
WG_BEGIN = "# >>> NYM-WIREGUARD >>>"
WG_END = "# <<< NYM-WIREGUARD <<<"
WG_CODE = r"""sudo bash -c 'export DEBIAN_FRONTEND=noninteractive; N=$(ls -1 ~/.nym/nym-nodes 2>/dev/null | head -1); [ -n "$N" ] || { echo "!! no node under ~/.nym/nym-nodes (run as root)"; exit 1; }; U=$(systemctl list-units --all --type=service --no-legend | grep -oE "nym-node[^ ]*\.service" | grep -v autoupdate | head -1); [ -z "$U" ] && U="nym-node@$N.service"; F=$(systemctl show -p FragmentPath --value "$U" 2>/dev/null); echo ">> node=$N | unit=$U | file=$F"; if [ -f "$F" ]; then cp "$F" "$F.bak.$(date +%s)"; if grep -q -- "--wireguard-enabled true" "$F"; then echo ">> wg already on"; elif grep -qE -- "--wireguard-enabled[= ][a-zA-Z]+" "$F"; then sed -i -E "s/--wireguard-enabled[= ][a-zA-Z]+/--wireguard-enabled true/" "$F"; echo ">> wg flipped on"; elif grep -qE "ExecStart=.*nym-node run" "$F"; then sed -i -E "/ExecStart=.*nym-node run/ s/\$/ --wireguard-enabled true/" "$F"; echo ">> wg flag added"; else echo "!! cant auto-edit ExecStart (nymvisor?) - add --wireguard-enabled true yourself"; fi; systemctl daemon-reload; fi; systemctl restart "$U"; sleep 6; cd /root && curl -L https://raw.githubusercontent.com/nymtech/nym/refs/heads/develop/scripts/nym-node-setup/network-tunnel-manager.sh -o network-tunnel-manager.sh && chmod +x network-tunnel-manager.sh && ./network-tunnel-manager.sh complete_networking_configuration; systemctl restart "$U"; sleep 6; echo ">> node status: $(systemctl is-active "$U")"; ss -lntup 2>/dev/null | grep -qE ":51822\b" && echo ">> WireGuard UP (51822/udp listening)" || echo ">> WG still not up - send: journalctl -u $U -n 40"'"""


# ───────────────────────── Строка сервера ─────────────────────────────────────
class ServerRow(ctk.CTkFrame):
    def __init__(self, master, on_delete, on_copy, data=None):
        super().__init__(master, fg_color=CARD, corner_radius=12,
                         border_width=1, border_color=BORDER)
        data = data or {}
        self.on_delete = on_delete
        self.on_copy = on_copy
        self.columnconfigure(1, weight=3)   # host
        self.columnconfigure(2, weight=2)   # user
        self.columnconfigure(3, weight=2)   # password

        self.status = ctk.CTkLabel(self, text="●", text_color=MUTED, width=18)
        self.status.grid(row=1, column=0, padx=(12, 0), pady=(2, 4))

        self.host = self._field(1, "lbl_host", "ph_host")
        self.user = self._field(2, "lbl_user", "ph_user")
        self.password = self._field(3, "lbl_pass", "ph_pass", show="•")

        # кнопка «скопировать логин и пароль на все серверы» — рядом с паролем
        bind(ctk.CTkLabel(self, text="", text_color=MUTED, font=ctk.CTkFont(size=10, weight="bold")),
             "text", "lbl_copy").grid(row=0, column=4, padx=6, pady=(10, 0), sticky="w")
        self.copy_btn = ctk.CTkButton(
            self, text="", width=78, height=34, fg_color=CARD_2, hover_color=ACCENT,
            text_color=ACCENT, border_width=1, border_color=BORDER, command=self._copy_clicked)
        bind(self.copy_btn, "text", "copy_btn")
        self.copy_btn.grid(row=1, column=4, padx=6, pady=(2, 4))

        ctk.CTkButton(self, text="✕", width=34, height=34, fg_color=CARD_2, hover_color=DANGER,
                      text_color=TEXT, command=lambda: self.on_delete(self)
                      ).grid(row=1, column=5, padx=(0, 12), pady=(2, 4))

        # вторая строка: SSH-ключ
        self.key = ctk.CTkEntry(self, height=34, fg_color=BG, border_color=BORDER, text_color=TEXT,
                                placeholder_text_color=MUTED, corner_radius=8)
        bind(self.key, "placeholder_text", "ph_key")
        self.key.grid(row=2, column=1, columnspan=3, padx=6, pady=(0, 10), sticky="ew")
        ctk.CTkButton(self, text="…", width=34, height=34, fg_color=CARD_2, hover_color=BORDER,
                      text_color=TEXT, command=self._browse_key
                      ).grid(row=2, column=4, padx=6, pady=(0, 10), sticky="w")

        self.host.insert(0, data.get("host", ""))
        self.user.insert(0, data.get("user", "root"))
        self.key.insert(0, data.get("key", ""))

    def _field(self, col, label_key, ph_key, show=None):
        bind(ctk.CTkLabel(self, text="", text_color=MUTED, font=ctk.CTkFont(size=10, weight="bold")),
             "text", label_key).grid(row=0, column=col, padx=6, pady=(10, 0), sticky="w")
        e = ctk.CTkEntry(self, height=34, show=show, fg_color=BG, border_color=BORDER,
                         text_color=TEXT, placeholder_text_color=MUTED, corner_radius=8)
        bind(e, "placeholder_text", ph_key)
        e.grid(row=1, column=col, padx=6, pady=(2, 4), sticky="ew")
        return e

    def _copy_clicked(self):
        ok = self.on_copy(self)
        if ok:
            self.copy_btn.configure(text="✔")
            self.after(1300, self._restore_copy_text)

    def _restore_copy_text(self):
        try:
            self.copy_btn.configure(text=t("copy_btn"))
        except Exception:
            pass

    def _browse_key(self):
        p = filedialog.askopenfilename(title=t("key_dialog"))
        if p:
            self.key.delete(0, "end")
            self.key.insert(0, p)

    def set_status(self, color):
        self.status.configure(text_color=color)

    def get(self):
        return {
            "host": self.host.get().strip(),
            "user": self.user.get().strip() or "root",
            "password": self.password.get(),
            "key": self.key.get().strip(),
        }


# ───────────────────────── Приложение ─────────────────────────────────────────
class App(ctk.CTk):
    def __init__(self):
        global LANG
        super().__init__()
        self.title("NYM community Node Updater")
        self.geometry("1120x880")
        self.minsize(980, 720)
        self.configure(fg_color=BG)
        self._set_window_icon()

        self.cfg = self._read_config()
        LANG = self.cfg.get("lang") if self.cfg.get("lang") in STRINGS else detect_lang()

        self.extra_mode = self.cfg.get("extra_mode") if self.cfg.get("extra_mode") in ("before", "after") else "after"
        self.rows: list[ServerRow] = []
        self.release_info: dict[str, dict] = {}
        self.info_state = "loading"   # loading | ok | error
        self.log_queue: "queue.Queue[tuple[str, str]]" = queue.Queue()
        self.running = False

        self._build_header()
        self._build_thanks()
        self._build_promo()
        self._build_body()
        self._load_config()
        if not self.rows:
            self.add_row()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._poll_log)
        threading.Thread(target=self.fetch_releases, daemon=True).start()

    def _set_window_icon(self):
        """Иконка окна (в .exe лежит внутри через --add-data; рядом со скриптом — обычный файл)."""
        ico = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "icon.ico"
        if not ico.exists():
            return

        def apply():
            try:
                self.iconbitmap(str(ico))
            except Exception:
                pass
        self.after(250, apply)  # CTk сам ставит свою иконку при старте — перебиваем её

    # ── UI ──
    def _build_header(self):
        h = ctk.CTkFrame(self, fg_color="transparent")
        h.pack(fill="x", padx=28, pady=(22, 8))
        ctk.CTkLabel(h, text="NYM community", text_color=ACCENT,
                     font=ctk.CTkFont(size=30, weight="bold")).pack(side="left")
        ctk.CTkLabel(h, text="  Node Updater", text_color=TEXT,
                     font=ctk.CTkFont(size=30, weight="bold")).pack(side="left")

        btn = ctk.CTkButton(h, text="", width=170, height=36, fg_color="transparent",
                            border_width=1, border_color=ACCENT, text_color=ACCENT,
                            hover_color=CARD_2, command=lambda: webbrowser.open(RELEASES_PAGE))
        bind(btn, "text", "releases_btn")
        btn.pack(side="right")

        self.lang_menu = ctk.CTkOptionMenu(
            h, values=list(LANG_NAMES.values()), width=130, height=36, command=self._on_lang,
            fg_color=CARD_2, button_color=CARD_2, button_hover_color=BORDER,
            dropdown_fg_color=CARD_2, dropdown_hover_color=BORDER, text_color=TEXT)
        self.lang_menu.set(LANG_NAMES[LANG])
        self.lang_menu.pack(side="right", padx=(0, 12))

        sub = ctk.CTkLabel(self, text="", text_color=MUTED, font=ctk.CTkFont(size=14))
        bind(sub, "text", "app_sub")
        sub.pack(anchor="w", padx=30)

    def _build_thanks(self):
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(side="bottom", pady=(0, 10))
        lbl = ctk.CTkLabel(row, text="", text_color=MUTED, font=ctk.CTkFont(size=12))
        bind(lbl, "text", "thanks")
        lbl.pack(side="left")
        normal = ctk.CTkFont(size=12, weight="bold")
        hover = ctk.CTkFont(size=12, weight="bold", underline=True)
        name = ctk.CTkLabel(row, text=" " + THANKS_NAME, text_color=ACCENT, font=normal, cursor="hand2")
        name.pack(side="left")
        name.bind("<Button-1>", lambda e: webbrowser.open(THANKS_URL))
        name.bind("<Enter>", lambda e: name.configure(font=hover))
        name.bind("<Leave>", lambda e: name.configure(font=normal))

    def _build_promo(self):
        bar = ctk.CTkFrame(self, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
        bar.pack(side="bottom", fill="x", padx=28, pady=(0, 18))
        tag = ctk.CTkLabel(bar, text="", fg_color=CARD_2, text_color=MUTED, corner_radius=6,
                           font=ctk.CTkFont(size=10, weight="bold"), width=64, height=22)
        bind(tag, "text", "promo_tag")
        tag.pack(side="left", padx=(14, 10), pady=12)
        ctk.CTkLabel(bar, text="NYM community", text_color=ACCENT,
                     font=ctk.CTkFont(size=14, weight="bold")).pack(side="left")
        txt = ctk.CTkLabel(bar, text="", text_color=TEXT, font=ctk.CTkFont(size=13))
        bind(txt, "text", "promo_text")
        txt.pack(side="left", padx=(8, 0))
        b = ctk.CTkButton(bar, text="", width=170, height=32, corner_radius=16, fg_color=ACCENT,
                          hover_color=ACCENT_HOVER, text_color="#04130A",
                          font=ctk.CTkFont(size=12, weight="bold"),
                          command=lambda: webbrowser.open(PROMO_URL))
        bind(b, "text", "promo_btn")
        b.pack(side="right", padx=14)

    def _section(self, parent, key):
        lbl = ctk.CTkLabel(parent, text="", text_color=TEXT, font=ctk.CTkFont(size=16, weight="bold"))
        bind(lbl, "text", key)
        lbl.pack(anchor="w", pady=(14, 6))

    def _small_label(self, parent, key, row, col, span=1):
        lbl = ctk.CTkLabel(parent, text="", text_color=MUTED, font=ctk.CTkFont(size=10, weight="bold"))
        bind(lbl, "text", key)
        lbl.grid(row=row, column=col, columnspan=span, padx=12, pady=(10, 0), sticky="w")

    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=28, pady=(0, 10))
        body.columnconfigure(0, weight=3, uniform="c")
        body.columnconfigure(1, weight=2, uniform="c")
        body.rowconfigure(0, weight=1)

        left = ctk.CTkFrame(body, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(12, 0))

        # Серверы
        top = ctk.CTkFrame(left, fg_color="transparent")
        top.pack(fill="x", pady=(14, 6))
        title = ctk.CTkLabel(top, text="", text_color=TEXT, font=ctk.CTkFont(size=16, weight="bold"))
        bind(title, "text", "servers")
        title.pack(side="left")
        add = ctk.CTkButton(top, text="", width=160, height=32, fg_color=CARD_2, hover_color=BORDER,
                            text_color=ACCENT, command=self.add_row)
        bind(add, "text", "add_server")
        add.pack(side="right")

        self.servers_frame = ctk.CTkScrollableFrame(
            left, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER, height=260)
        self.servers_frame.pack(fill="both", expand=True)

        # Настройки обновления
        self._section(left, "params")
        st = ctk.CTkFrame(left, fg_color=CARD, corner_radius=14, border_width=1, border_color=BORDER)
        st.pack(fill="x")
        st.columnconfigure((0, 1), weight=1)

        self.version_var = tk.StringVar(value=t("loading_ver"))
        self._small_label(st, "lbl_version", 0, 0)
        self.version_box = ctk.CTkComboBox(
            st, variable=self.version_var, values=["…"], height=34, fg_color=BG,
            border_color=BORDER, button_color=ACCENT, button_hover_color=ACCENT_HOVER,
            dropdown_fg_color=CARD_2, text_color=TEXT, command=self._on_version)
        self.version_box.grid(row=1, column=0, padx=12, pady=(2, 8), sticky="ew")

        self._small_label(st, "lbl_service", 0, 1)
        self.service = ctk.CTkEntry(st, height=34, fg_color=BG, border_color=BORDER, text_color=TEXT)
        self.service.insert(0, "nym-node")
        self.service.grid(row=1, column=1, padx=12, pady=(2, 8), sticky="ew")

        # статус выбранной версии: LATEST / STABLE / PRE-RELEASE + дата
        sbar = ctk.CTkFrame(st, fg_color=CARD_2, corner_radius=10)
        sbar.grid(row=2, column=0, columnspan=2, padx=12, pady=(0, 6), sticky="ew")
        self.badge = ctk.CTkLabel(sbar, text="  …  ", text_color="#04130A", fg_color=MUTED,
                                  corner_radius=6, font=ctk.CTkFont(size=11, weight="bold"))
        self.badge.pack(side="left", padx=(10, 8), pady=8)
        self.date_lbl = ctk.CTkLabel(sbar, text=t("loading_info"), text_color=TEXT,
                                     font=ctk.CTkFont(size=12))
        self.date_lbl.pack(side="left")
        rb = ctk.CTkButton(sbar, text="", width=140, height=26, fg_color="transparent",
                           border_width=1, border_color=BORDER, hover_color=BORDER, text_color=ACCENT,
                           command=self.refresh_releases)
        bind(rb, "text", "refresh")
        rb.pack(side="right", padx=8)

        self._small_label(st, "lbl_url", 3, 0, span=2)
        self.url = ctk.CTkEntry(st, height=34, fg_color=BG, border_color=BORDER, text_color=TEXT)
        self.url.grid(row=4, column=0, columnspan=2, padx=12, pady=(2, 8), sticky="ew")

        self._small_label(st, "lbl_bin", 5, 0, span=2)
        self.binpath = ctk.CTkEntry(st, height=34, fg_color=BG, border_color=BORDER, text_color=TEXT,
                                    placeholder_text="/root/nym-node", placeholder_text_color=MUTED)
        self.binpath.grid(row=6, column=0, columnspan=2, padx=12, pady=(2, 12), sticky="ew")

        # Правая колонка: доп. код + запуск + лог
        head = ctk.CTkFrame(right, fg_color="transparent")
        head.pack(fill="x", pady=(14, 6))
        lbl = ctk.CTkLabel(head, text="", text_color=TEXT, font=ctk.CTkFont(size=16, weight="bold"))
        bind(lbl, "text", "extra_title")
        lbl.pack(side="left")
        self.wg_btn = ctk.CTkButton(head, text="", width=190, height=30, corner_radius=15,
                                    border_width=1, border_color=ACCENT, command=self.toggle_wireguard)
        self.wg_btn.pack(side="right")

        mode_row = ctk.CTkFrame(right, fg_color="transparent")
        mode_row.pack(fill="x", pady=(0, 6))
        rw = ctk.CTkLabel(mode_row, text="", text_color=MUTED, font=ctk.CTkFont(size=10, weight="bold"))
        bind(rw, "text", "run_when")
        rw.pack(side="left", padx=(2, 10))
        labels = self._mode_labels()
        self.mode_seg = ctk.CTkSegmentedButton(
            mode_row, values=[labels["before"], labels["after"]], command=self._on_mode,
            selected_color="#0E9F55", selected_hover_color="#0C8446", unselected_color=CARD_2,
            unselected_hover_color=BORDER, fg_color=CARD_2, text_color=TEXT)
        self.mode_seg.set(labels[self.extra_mode])
        self.mode_seg.pack(side="left", fill="x", expand=True)

        self.extra = ctk.CTkTextbox(right, height=130, fg_color=CARD, border_width=1,
                                    border_color=BORDER, text_color=TEXT, corner_radius=14,
                                    font=ctk.CTkFont(family="Consolas", size=12))
        self.extra.pack(fill="x")
        self.extra.bind("<KeyRelease>", lambda e: self._update_wg_btn())
        self.extra_hint = ctk.CTkLabel(right, text="", text_color=MUTED, font=ctk.CTkFont(size=11),
                                       wraplength=380, justify="left")
        self.extra_hint.pack(anchor="w", pady=(4, 0))
        self._update_hint()
        self._update_wg_btn()

        self.start_btn = ctk.CTkButton(
            right, text=t("start"), height=48, corner_radius=24,
            fg_color=ACCENT, hover_color=ACCENT_HOVER, text_color="#04130A",
            font=ctk.CTkFont(size=15, weight="bold"), command=self.start_update)
        self.start_btn.pack(fill="x", pady=(16, 6))

        self.progress = ctk.CTkProgressBar(right, progress_color=ACCENT, fg_color=CARD_2, height=6)
        self.progress.set(0)
        self.progress.pack(fill="x", pady=(0, 4))

        self._section(right, "log_title")
        self.log = ctk.CTkTextbox(right, fg_color="#07090C", border_width=1, border_color=BORDER,
                                  text_color=TEXT, corner_radius=14, state="disabled",
                                  font=ctk.CTkFont(family="Consolas", size=12))
        self.log.pack(fill="both", expand=True)
        for tag, color in (("ok", ACCENT), ("err", DANGER), ("warn", WARN), ("info", MUTED)):
            self.log.tag_config(tag, foreground=color)

    # ── Режим доп. кода и WireGuard ──
    def _mode_labels(self):
        return {"before": t("mode_before"), "after": t("mode_after")}

    def _on_mode(self, label):
        self.extra_mode = "before" if label == t("mode_before") else "after"
        self._update_hint()

    def _update_hint(self):
        self.extra_hint.configure(text=t("extra_hint_before" if self.extra_mode == "before" else "extra_hint_after"))

    def _wg_present(self):
        return WG_BEGIN in self.extra.get("1.0", "end")

    def _update_wg_btn(self):
        if self._wg_present():
            self.wg_btn.configure(text=t("wg_on"), fg_color=ACCENT, hover_color=ACCENT_HOVER,
                                  text_color="#04130A")
        else:
            self.wg_btn.configure(text=t("wg_off"), fg_color=CARD_2, hover_color=BORDER,
                                  text_color=ACCENT)

    def toggle_wireguard(self):
        text = self.extra.get("1.0", "end").strip("\n")
        if WG_BEGIN in text:
            text = re.sub(re.escape(WG_BEGIN) + r".*?" + re.escape(WG_END) + r"\n?", "", text,
                          flags=re.S).strip("\n")
            msg = "wg_removed"
        else:
            block = f"{WG_BEGIN}\n{WG_CODE}\n{WG_END}"
            text = (text + "\n\n" if text.strip() else "") + block
            # скрипт сам перезапускает ноду, поэтому выполняем его после замены бинарника
            self.extra_mode = "after"
            self.mode_seg.set(self._mode_labels()["after"])
            self._update_hint()
            msg = "wg_added"
        self.extra.delete("1.0", "end")
        self.extra.insert("1.0", text)
        self._update_wg_btn()
        self._log(t(msg), "ok")

    # ── Язык ──
    def _on_lang(self, name):
        global LANG
        LANG = next(code for code, n in LANG_NAMES.items() if n == name)
        apply_lang()
        self.start_btn.configure(text=t("running") if self.running else t("start"))
        for row in self.rows:
            row._restore_copy_text()
        labels = self._mode_labels()
        self.mode_seg.configure(values=[labels["before"], labels["after"]])
        self.mode_seg.set(labels[self.extra_mode])
        self._update_hint()
        self._update_wg_btn()
        self._refresh_info_label()
        self._save_config()

    def _refresh_info_label(self):
        if self.info_state == "loading":
            self.date_lbl.configure(text=t("loading_info"))
        elif self.info_state == "error":
            self.badge.configure(text=f"  {t('err_badge')}  ")
            self.date_lbl.configure(text=t("no_conn"))
        else:
            self._on_version(self.version_var.get())

    # ── Серверы ──
    def add_row(self, data=None):
        row = ServerRow(self.servers_frame, self.delete_row, self.copy_creds_to_all, data)
        row.pack(fill="x", padx=8, pady=6)
        self.rows.append(row)

    def delete_row(self, row):
        if len(self.rows) == 1:
            row.host.delete(0, "end")
            row.password.delete(0, "end")
            return
        self.rows.remove(row)
        row.destroy()

    def copy_creds_to_all(self, src) -> bool:
        """Копирует логин и пароль из строки src во все остальные строки."""
        user = src.user.get().strip()
        pwd = src.password.get()
        if not user and not pwd:
            self._log(t("copy_empty"), "warn")
            return False
        others = [r for r in self.rows if r is not src]
        if not others:
            self._log(t("copy_none"), "warn")
            return False
        for r in others:
            if user:
                r.user.delete(0, "end")
                r.user.insert(0, user)
            if pwd:
                r.password.delete(0, "end")
                r.password.insert(0, pwd)
        self._log(t("copied", n=len(others)), "ok")
        return True

    # ── Релизы GitHub ──
    def refresh_releases(self):
        self.info_state = "loading"
        self.badge.configure(text="  …  ", fg_color=MUTED)
        self.date_lbl.configure(text=t("loading_info"))
        threading.Thread(target=self.fetch_releases, daemon=True).start()

    @staticmethod
    def _get_json(url):
        req = urllib.request.Request(url, headers={"User-Agent": "nym-updater"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode("utf-8"))

    def fetch_releases(self):
        try:
            releases = self._get_json(RELEASES_API)
            latest_id = None
            try:  # какой релиз GitHub отметил как Latest
                latest_id = self._get_json(RELEASES_API.split("?")[0] + "/latest").get("id")
            except Exception:
                pass

            entries = []
            for rel in releases:
                if rel.get("draft"):
                    continue
                asset = next((a for a in rel.get("assets", []) if a["name"] == "nym-node"), None)
                if not asset:
                    continue
                entries.append({
                    "tag": rel["tag_name"],
                    "url": asset["browser_download_url"],
                    "pre": bool(rel.get("prerelease")),
                    "date": rel.get("published_at") or rel.get("created_at") or "",
                    "latest": rel.get("id") == latest_id,
                })
            if not entries:
                raise RuntimeError("nym-node asset not found")
            # если «Latest» от GitHub не содержит nym-node — берём новейший стабильный
            if not any(e["latest"] for e in entries):
                for e in entries:
                    if not e["pre"]:
                        e["latest"] = True
                        break

            infos = {}
            for e in entries:
                e["status"] = "LATEST" if e["latest"] else ("PRE-RELEASE" if e["pre"] else "STABLE")
                e["dt"] = self._parse_date(e["date"])
                dtxt = e["dt"].strftime("%d.%m.%Y") if e["dt"] else "—"
                infos[f'{e["tag"]}  ·  {dtxt}  ·  {e["status"]}'] = e
            self.release_info = infos
            self.after(0, self._fill_versions)
        except Exception as ex:
            self.after(0, lambda: self._versions_failed(str(ex)))

    @staticmethod
    def _parse_date(text):
        try:
            return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except ValueError:
            return None

    def _fill_versions(self):
        self.info_state = "ok"
        names = list(self.release_info)
        self.version_box.configure(values=names)
        self.version_var.set(names[0])
        self._on_version(names[0])
        newest = self.release_info[names[0]]
        self._log(t("found", n=len(names), tag=newest["tag"], status=newest["status"]), "info")

    def _versions_failed(self, err):
        self.info_state = "error"
        self.version_var.set(t("ver_failed"))
        self.badge.configure(text=f"  {t('err_badge')}  ", fg_color=DANGER)
        self.date_lbl.configure(text=t("no_conn"))
        self._log(t("fetch_fail", err=err), "warn")

    def _on_version(self, choice):
        e = self.release_info.get(choice)
        if not e:
            return
        self.url.delete(0, "end")
        self.url.insert(0, e["url"])
        color = {"LATEST": ACCENT, "STABLE": BLUE, "PRE-RELEASE": WARN}[e["status"]]
        self.badge.configure(text=f"  {e['status']}  ", fg_color=color)
        if e["dt"]:
            days = (datetime.now(timezone.utc) - e["dt"]).days
            ago = t("today") if days == 0 else t("days_ago", n=days)
            self.date_lbl.configure(
                text=f"{e['tag']}  ·  {t('published')} {e['dt'].strftime('%d.%m.%Y %H:%M')} UTC  ({ago})")
        else:
            self.date_lbl.configure(text=e["tag"])

    # ── Журнал ──
    def _log(self, text, tag="info"):
        self.log_queue.put((text, tag))

    def _poll_log(self):
        try:
            while True:
                text, tag = self.log_queue.get_nowait()
                if text.startswith("@status:"):
                    _, idx, color = text.split(":")
                    self.rows[int(idx)].set_status({"ok": ACCENT, "err": DANGER, "run": WARN}[color])
                    continue
                self.log.configure(state="normal")
                self.log.insert("end", text + "\n", tag)
                self.log.see("end")
                self.log.configure(state="disabled")
        except queue.Empty:
            pass
        self.after(100, self._poll_log)

    # ── Запуск обновления ──
    def start_update(self):
        if self.running:
            return
        servers = [(i, r.get()) for i, r in enumerate(self.rows) if r.get()["host"]]
        if not servers:
            messagebox.showwarning(t("no_servers_t"), t("no_servers"))
            return
        url = self.url.get().strip()
        if not url.startswith("http"):
            messagebox.showwarning(t("no_url_t"), t("no_url"))
            return
        for i, s in servers:
            if not s["password"] and not s["key"]:
                messagebox.showwarning(t("no_creds_t"), t("no_creds", host=s["host"]))
                return
        if not messagebox.askyesno(t("confirm_t"), t("confirm", n=len(servers))):
            return

        self._save_config()
        self.running = True
        self.start_btn.configure(state="disabled", text=t("running"))
        self.progress.set(0)
        for r in self.rows:
            r.set_status(MUTED)
        cfg = dict(url=url, service=self.service.get().strip() or "nym-node",
                   binpath=self.binpath.get().strip(), extra=self.extra.get("1.0", "end").strip(),
                   mode=self.extra_mode)
        threading.Thread(target=self._run_all, args=(servers, cfg), daemon=True).start()

    def _run_all(self, servers, cfg):
        total, done, failed = len(servers), 0, 0
        lock = threading.Lock()

        def job(item):
            nonlocal done, failed
            idx, s = item
            ok = self._update_one(idx, s, cfg)
            with lock:
                done += 1
                failed += 0 if ok else 1
                self.after(0, lambda d=done: self.progress.set(d / total))

        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(job, servers))

        self._log(t("summary", ok=total - failed, fail=failed), "ok" if not failed else "warn")
        self.running = False
        self.after(0, lambda: self.start_btn.configure(state="normal", text=t("start")))

    def _update_one(self, idx, s, cfg) -> bool:
        host, port = s["host"], 22
        if ":" in host and host.count(":") == 1:
            host, p = host.split(":")
            port = int(p)
        tag = f"[{host}]"
        self._log(f"@status:{idx}:run", "info")
        self._log(f"{tag} {t('connecting')}", "info")
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        try:
            kw = dict(hostname=host, port=port, username=s["user"], timeout=20,
                      banner_timeout=30, auth_timeout=30,
                      allow_agent=False, look_for_keys=False)
            if s["key"]:
                kw["key_filename"] = s["key"]
                kw["passphrase"] = s["password"] or None
            else:
                kw["password"] = s["password"]
            client.connect(**kw)

            script = build_script(cfg["service"], cfg["binpath"], cfg["url"], cfg["extra"], cfg["mode"])
            use_sudo = s["user"] != "root"
            cmd = "sudo -S -p '' bash -s" if use_sudo else "bash -s"

            chan = client.get_transport().open_session()
            chan.set_combine_stderr(True)
            chan.exec_command(cmd)
            payload = (s["password"] + "\n" if use_sudo else "") + script
            chan.sendall(payload.encode("utf-8"))
            chan.shutdown_write()

            buf = b""
            while True:
                if chan.recv_ready():
                    buf += chan.recv(4096)
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        self._emit(tag, line.decode("utf-8", "replace").rstrip())
                elif chan.exit_status_ready():
                    break
                else:
                    time.sleep(0.1)
            if buf:
                self._emit(tag, buf.decode("utf-8", "replace").rstrip())
            code = chan.recv_exit_status()

            if code == 0:
                self._log(f"{tag} {t('upd_ok')}", "ok")
                self._log(f"@status:{idx}:ok", "info")
                return True
            self._log(f"{tag} {t('upd_fail', code=code)}", "err")
        except Exception as e:
            self._log(f"{tag} ✘ {type(e).__name__}: {e}", "err")
        finally:
            client.close()
        self._log(f"@status:{idx}:err", "info")
        return False

    def _emit(self, tag, line):
        if not line:
            return
        kind = "info"
        if line == ">> " + t("m_done"):
            kind = "ok"
        elif line.startswith("ERROR") or line.startswith("!!"):
            kind = "err"
        self._log(f"{tag} {line}", kind)

    # ── Конфиг (пароли НЕ сохраняются) ──
    def _read_config(self):
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    def _save_config(self):
        data = {
            "lang": LANG,
            "servers": [{k: v for k, v in r.get().items() if k != "password"} for r in self.rows],
            "service": self.service.get(),
            "binpath": self.binpath.get(),
            "extra": self.extra.get("1.0", "end").strip(),
            "extra_mode": self.extra_mode,
        }
        try:
            CONFIG_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

    def _load_config(self):
        data = self.cfg
        for s in data.get("servers", []):
            self.add_row(s)
        if data.get("service"):
            self.service.delete(0, "end")
            self.service.insert(0, data["service"])
        self.binpath.insert(0, data.get("binpath", ""))
        self.extra.insert("1.0", data.get("extra", ""))
        self._update_wg_btn()

    def _on_close(self):
        self._save_config()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
