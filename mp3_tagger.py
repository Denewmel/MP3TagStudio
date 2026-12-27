#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MP3 Tag Studio — Windows 11 GUI редактор тегов MP3.

Языки: Русский (по умолчанию), English, Esperanto.
Переключение языка: кнопка с иконкой глобуса в левом нижнем углу.
"""

from __future__ import annotations

import ctypes
import io
import json
import re
import shutil
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
from typing import Any, Optional

import tkinter as tk
from tkinter import filedialog, messagebox

try:
    import customtkinter as ctk
except ImportError as exc:
    raise SystemExit(
        "Не установлен пакет customtkinter. Запустите: pip install -r requirements.txt"
    ) from exc

try:
    from PIL import Image, ImageDraw, ImageOps
except ImportError as exc:
    raise SystemExit(
        "Не установлен пакет Pillow. Запустите: pip install -r requirements.txt"
    ) from exc

try:
    from mutagen.id3 import (
        APIC,
        COMM,
        Encoding,
        ID3,
        ID3NoHeaderError,
        TALB,
        TBPM,
        TCOM,
        TCON,
        TDRC,
        TIT2,
        TIT3,
        TLAN,
        TMOO,
        TPE1,
        TPE2,
        TPOS,
        TPUB,
        TRCK,
        TYER,
        USLT,
    )
    from mutagen.mp3 import MP3
except ImportError as exc:
    raise SystemExit(
        "Не установлен пакет mutagen. Запустите: pip install -r requirements.txt"
    ) from exc


# ---------------------------------------------------------------------------
# Константы и данные автора
# ---------------------------------------------------------------------------

APP_TITLE = "MP3 Tag Studio"
APP_VERSION = "1.0.0"
COVER_PREVIEW_SIZE = (300, 300)
DEFAULT_FONT = "Segoe UI" if sys.platform == "win32" else "Arial"
MONO_FONT = "Consolas" if sys.platform == "win32" else "Courier"
SETTINGS_FILE = Path.home() / ".mp3_tag_studio_settings.json"

AUTHOR_INFO = {
    "name": "Denewmel",
    "github": "",    # например: "https://github.com/username"
    "telegram": "",  # например: "https://t.me/username"
    "email": "",     # например: "you@example.com"
}

INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

SUPPORTED_LANGS: list[tuple[str, str]] = [
    ("ru", "Русский"),
    ("en", "English"),
    ("eo", "Esperanto"),
]

# ---------------------------------------------------------------------------
# Локализация (Русский, English, Esperanto)
# ---------------------------------------------------------------------------

TRANSLATIONS: dict[str, dict[str, Any]] = {
    "ru": {
        "open_mp3": "Открыть MP3",
        "batch_btn": "Автоматический режим",
        "online_fetch_btn": "Найти онлайн (iTunes + LRC)",
        "online_searching": "Поиск в iTunes и LRCLIB...",
        "batch_title": "Автоматический режим",
        "batch_preparing": "Подготовка...",
        "batch_progress": "Обработка {idx}/{total}: {name}",
        "batch_done": "Готово! Обновлено: {ok} из {total}  •  Обложек: {covers}  •  Текстов: {lyrics}  •  Караоке: {lrc}",
        "batch_stopped": "Остановлено пользователем ({done}/{total}).",
        "batch_stop_btn": "Остановить",
        "batch_start_btn": "Запустить",
        "batch_idle_hint": "Нажмите «Запустить», чтобы автоматически найти теги, обложки (1000×1000), тексты и караоке (.lrc) для всех MP3 в открытой папке.",
        "batch_close_btn": "Закрыть",
        "batch_mark_tags": "теги",
        "batch_mark_cover": "обложка",
        "batch_mark_lyrics": "текст",
        "batch_mark_lrc": "караоке",
        "batch_no_match": "не найдено",
        "batch_ai_title": "Готовый запрос для ИИ ({count} тр.):",
        "batch_copy_ai_btn": "Скопировать запрос для ИИ ({count})",
        "batch_copied_ai_btn": "Скопировано!",
        "batch_ai_apply_done": "Пакетно обновлено: {updated} из {total} треков.\nНе найдено файлов по имени: {missing}.",
        "batch_ai_need_folder": "Сначала откройте папку с MP3-файлами, чтобы применить JSON-массив.",
        "batch_ai_prompt_intro": (
            "Заполни ID3-теги для следующих MP3-файлов, которые не нашлись автоматически "
            "или заполнились частично. Верни ТОЛЬКО валидный JSON-массив, где каждый объект "
            "содержит поле \"filename\" (точно как в списке ниже) и доступные поля:\n"
            "title, artist, album_artist, album, year, genre, language, track_number, "
            "disc_number, composer, bpm, publisher, mood, subtitle, comment, lyrics.\n"
            "Если поле неизвестно, оставь пустую строку \"\".\n\nСписок файлов:"
        ),
        "batch_open_folder_first": "Сначала откройте папку с MP3-файлами.",
        "online_no_query": "Сначала откройте MP3-файл или заполните Исполнитель / Название.",
        "online_not_found": "По запросу «{q}» ничего не найдено в iTunes и LRCLIB.",
        "online_done_msg": "Найдено и заполнено:\n• Теги (iTunes): {tags}\n• Обложка 1000×1000: {cover}\n• Текст (USLT): {lyrics}\n• Караоке (.lrc): {lrc}\n\nНажмите «Сохранить теги», чтобы записать их в файл.",
        "yes_short": "да",
        "no_short": "нет",
        "open_folder": "Открыть папку",
        "library": "Библиотека",
        "tracks_count": "{n} треков",
        "tracks_filtered": "{shown} из {total}",
        "search_placeholder": "Поиск файла...",
        "legend": "✓ готовы все теги и обложка   ◐ частично   ○ пусто",
        "prev_btn": "← Пред.",
        "next_btn": "След. →",
        "no_file": "Файл не выбран",
        "open_hint": "Откройте .mp3 или папку со списком треков",
        "no_cover": "Нет обложки\n\nJPG / PNG / WEBP",
        "cover_error_display": "Не удалось отобразить обложку",
        "load_cover": "Загрузить обложку",
        "export_cover": "Экспорт",
        "delete_cover": "Удалить",
        "dirty_badge": "● Есть несохранённые изменения",
        "tab_basic": "  Основные  ",
        "tab_desc": "  Описание и текст  ",
        "tab_ai": "  AI-конфиг  ",
        "tab_about": "  Об авторе  ",
        "rail_library": "Библиотека",
        "rail_auto": "Авто-режим",
        "rail_ai": "AI-конфиг",
        "rail_about": "О программе",
        "rail_lang": "Язык",
        "seg_tags": "Теги",
        "seg_lyrics": "Текст",
        "field_title": "Название трека (Title)",
        "field_artist": "Исполнитель (Artist)",
        "field_album_artist": "Исполнитель альбома",
        "field_album": "Альбом (Album)",
        "field_year": "Год / Дата",
        "field_genre": "Жанр (Genre)",
        "field_language": "Язык (rus / eng)",
        "field_track_number": "Номер трека (1/10)",
        "field_disc_number": "Номер диска (1/1)",
        "field_composer": "Композитор",
        "field_bpm": "BPM / Темп",
        "field_publisher": "Лейбл / Издатель",
        "field_mood": "Настроение",
        "field_subtitle": "Подзаголовок / Версия (Acoustic, Remaster...)",
        "desc_label": "Полное описание песни / комментарий (ID3 COMM)",
        "lyrics_label": "Текст песни (ID3 USLT)",
        "ai_load_file": "Загрузить JSON файл",
        "ai_apply": "Применить JSON из поля ниже",
        "ai_copy_prompt": "Скопировать промпт для ИИ",
        "ai_merge": "Заменять только непустые поля из конфига (не затирать существующие теги пустотой)",
        "ai_hint": (
            "Вставьте сюда JSON от ChatGPT / Gemini / Claude (можно прямо с ```json ... ```). "
            "Если указан путь cover_path, обложка подтянется автоматически."
        ),
        "about_desc": (
            "Удобный редактор ID3-тегов для MP3-файлов под Windows 11, созданный для того, "
            "чтобы музыкальная библиотека красиво и правильно отображалась на телефоне "
            "(Android и iOS). Позволяет редактировать названия, альбомы, описания и тексты песен, "
            "подгружать квадратные обложки 1000×1000 JPEG и быстро заполнять теги из JSON-конфигов от ИИ."
        ),
        "about_stack_title": "Используемый стек",
        "about_stack": [
            ("Python 3.13", "основной язык приложения"),
            ("CustomTkinter", "современный тёмный интерфейс в стиле Windows 11"),
            ("Mutagen", "чтение и запись тегов ID3v2.3 (UTF-16) и ID3v2.4 (UTF-8)"),
            ("Pillow", "обработка, обрезка и оптимизация обложек в JPEG"),
            ("PyInstaller", "сборка в автономный portable .exe файл"),
        ],
        "about_author_title": "Авторство",
        "about_author_label": "Автор:  ",
        "about_ai_credit": "Разработано с использованием ИИ: Google Gemini",
        "rename_chk": "Переименовать: Исполнитель - Название.mp3",
        "auto_next_chk": "После сохранения → следующий трек",
        "save_as_btn": "Сохранить как...",
        "save_btn": "Сохранить теги",
        "status_ready": "Готово. Откройте MP3-файл или папку с музыкой.",
        "status_folder_opened": "Открыта папка: найдено {n} MP3-треков.",
        "status_track": "Трек {idx}/{total}: {name}",
        "status_opened": "Открыт: {name}",
        "status_cover_loaded": "Загружена обложка: {name}",
        "status_cover_exported": "Обложка сохранена: {name}",
        "status_cover_cleared": "Обложка удалена (нажмите «Сохранить теги», чтобы применить).",
        "status_prompt_copied": "Промпт для ИИ скопирован в буфер обмена.",
        "status_ai_applied": "Конфиг от ИИ применён (полей обновлено: {n}).",
        "status_saved": "Сохранено ({ver}): {name}",
        "status_saved_as": "Сохранено как новый файл: {name}",
        "status_lang_changed": "Язык изменён: {lang}",
        "dlg_open_mp3": "Выберите MP3-файл",
        "dlg_open_folder": "Выберите папку с MP3-файлами",
        "dlg_open_cover": "Выберите изображение для обложки",
        "dlg_export_cover": "Сохранить обложку как",
        "dlg_open_json": "Выберите JSON-конфиг от ИИ",
        "dlg_save_as": "Сохранить MP3 как новый файл",
        "ft_mp3": "MP3 аудио",
        "ft_all": "Все файлы",
        "ft_images": "Изображения",
        "ft_json": "JSON конфиг",
        "ft_text": "Текстовые файлы",
        "msg_no_mp3_in_folder": "В выбранной папке нет .mp3 файлов.",
        "msg_search_subfolders": "В корне этой папки нет .mp3 файлов.\nПоискать также во вложенных подпапках?",
        "msg_dirty": (
            "В файле «{name}» есть несохранённые изменения.\n\n"
            "Да — сохранить и перейти\n"
            "Нет — перейти без сохранения\n"
            "Отмена — остаться на этом треке"
        ),
        "msg_open_first": "Сначала откройте MP3-файл.",
        "msg_read_err": "Ошибка чтения файла:\n{err}",
        "msg_cover_err": "Не удалось загрузить обложку:\n{err}",
        "msg_no_cover_export": "В текущем файле нет обложки для экспорта.",
        "msg_cover_export_err": "Ошибка сохранения обложки:\n{err}",
        "msg_json_load_err": "Не удалось загрузить конфиг:\n{err}",
        "msg_json_parse_err": "Ошибка в JSON-конфиге:\n{err}",
        "msg_json_empty": "В JSON не найдено знакомых полей тегов.",
        "msg_cover_not_found": "Файл обложки из конфига не найден:\n{path}\n\nВы можете выбрать его вручную в центре окна.",
        "msg_rename_exists": "Теги сохранены, но файл не переименован — имя уже занято:\n{name}",
        "msg_save_err": "Ошибка сохранения тегов:\n{err}",
        "msg_save_as_err": "Ошибка сохранения нового файла:\n{err}",
        "msg_start_err": "Ошибка запуска {title}:\n{err}",
        "ai_prompt": """Сгенерируй ТОЛЬКО валидный JSON (без лишнего текста) с полными тегами для MP3-песни, чтобы она красиво и правильно хранилась на телефоне.
Песня: [Укажите название / исполнителя / ссылку / описание]

Используй строго такую структуру:
{
  "title": "Название трека",
  "artist": "Исполнитель",
  "album": "Название альбома",
  "album_artist": "Исполнитель альбома",
  "year": "2024",
  "genre": "Жанр",
  "track_number": "1/10",
  "disc_number": "1/1",
  "composer": "Композитор",
  "bpm": "120",
  "publisher": "Лейбл / Издатель",
  "language": "rus",
  "mood": "Настроение",
  "subtitle": "Подзаголовок или версия (например, Acoustic / Remaster)",
  "description": "Подробное описание песни, история создания, интересные факты",
  "lyrics": "Текст песни (если известен, иначе пустая строка)",
  "cover_path": ""
}""",
    },
    "en": {
        "open_mp3": "Open MP3",
        "batch_btn": "Auto Mode",
        "online_fetch_btn": "Fetch online (iTunes + LRC)",
        "online_searching": "Searching iTunes & LRCLIB...",
        "batch_title": "Auto Mode",
        "batch_preparing": "Preparing...",
        "batch_progress": "Processing {idx}/{total}: {name}",
        "batch_done": "Done! Updated: {ok}/{total}  •  Covers: {covers}  •  Lyrics: {lyrics}  •  Karaoke: {lrc}",
        "batch_stopped": "Stopped by user ({done}/{total}).",
        "batch_stop_btn": "Stop",
        "batch_start_btn": "Start",
        "batch_idle_hint": "Click Start to automatically fetch tags, covers (1000×1000), lyrics, and karaoke (.lrc) for all MP3 files in the open folder.",
        "batch_close_btn": "Close",
        "batch_mark_tags": "tags",
        "batch_mark_cover": "cover",
        "batch_mark_lyrics": "lyrics",
        "batch_mark_lrc": "karaoke",
        "batch_no_match": "no match",
        "batch_ai_title": "Ready AI prompt ({count} tracks):",
        "batch_copy_ai_btn": "Copy AI prompt ({count})",
        "batch_copied_ai_btn": "Copied!",
        "batch_ai_apply_done": "Batch updated: {updated} of {total} tracks.\nUnmatched filenames: {missing}.",
        "batch_ai_need_folder": "Open a folder with MP3 files first to apply a JSON array.",
        "batch_ai_prompt_intro": (
            "Fill in ID3 tags for the following MP3 files that were not matched automatically "
            "or are only partially filled. Return ONLY a valid JSON array where each object "
            "includes \"filename\" (exactly as listed below) and these fields:\n"
            "title, artist, album_artist, album, year, genre, language, track_number, "
            "disc_number, composer, bpm, publisher, mood, subtitle, comment, lyrics.\n"
            "Leave unknown fields as an empty string \"\".\n\nFiles:"
        ),
        "batch_open_folder_first": "Open a folder with MP3 files first.",
        "online_no_query": "Open an MP3 file or fill in Artist / Title first.",
        "online_not_found": "Nothing found on iTunes or LRCLIB for “{q}”.",
        "online_done_msg": "Fetched and filled:\n• Tags (iTunes): {tags}\n• Cover 1000×1000: {cover}\n• Lyrics (USLT): {lyrics}\n• Synced karaoke (.lrc): {lrc}\n\nClick Save tags to write them to the file.",
        "yes_short": "yes",
        "no_short": "no",
        "open_folder": "Open folder",
        "library": "Library",
        "tracks_count": "{n} tracks",
        "tracks_filtered": "{shown} of {total}",
        "search_placeholder": "Search file...",
        "legend": "✓ tags & cover ready   ◐ partial   ○ empty",
        "prev_btn": "← Prev",
        "next_btn": "Next →",
        "no_file": "No file selected",
        "open_hint": "Open an .mp3 file or a music folder",
        "no_cover": "No cover\n\nJPG / PNG / WEBP",
        "cover_error_display": "Failed to display cover art",
        "load_cover": "Load cover art",
        "export_cover": "Export",
        "delete_cover": "Remove",
        "dirty_badge": "● Unsaved changes",
        "tab_basic": "  Basic  ",
        "tab_desc": "  Notes & Lyrics  ",
        "tab_ai": "  AI Config  ",
        "tab_about": "  About  ",
        "rail_library": "Library",
        "rail_auto": "Auto Mode",
        "rail_ai": "AI Config",
        "rail_about": "About",
        "rail_lang": "Language",
        "seg_tags": "Tags",
        "seg_lyrics": "Lyrics",
        "field_title": "Track title (Title)",
        "field_artist": "Artist",
        "field_album_artist": "Album artist",
        "field_album": "Album",
        "field_year": "Year / Date",
        "field_genre": "Genre",
        "field_language": "Language (eng / rus)",
        "field_track_number": "Track number (1/10)",
        "field_disc_number": "Disc number (1/1)",
        "field_composer": "Composer",
        "field_bpm": "BPM / Tempo",
        "field_publisher": "Label / Publisher",
        "field_mood": "Mood",
        "field_subtitle": "Subtitle / Version (Acoustic, Remaster...)",
        "desc_label": "Full song description / comment (ID3 COMM)",
        "lyrics_label": "Lyrics (ID3 USLT)",
        "ai_load_file": "Load JSON file",
        "ai_apply": "Apply JSON below",
        "ai_copy_prompt": "Copy AI prompt",
        "ai_merge": "Only overwrite non-empty fields from config (preserve existing tags)",
        "ai_hint": (
            "Paste JSON from ChatGPT / Gemini / Claude here (```json ... ``` fences are supported). "
            "If cover_path is set, the cover image loads automatically."
        ),
        "about_desc": (
            "A clean ID3 tag editor for MP3 files on Windows 11, built to keep your music library "
            "properly organized on phones (Android and iOS). Edit titles, albums, descriptions, and lyrics, "
            "embed square 1000×1000 JPEG cover art, and quickly apply tags from AI-generated JSON configs."
        ),
        "about_stack_title": "Tech Stack",
        "about_stack": [
            ("Python 3.13", "core application language"),
            ("CustomTkinter", "modern dark UI styled for Windows 11"),
            ("Mutagen", "reading and writing ID3v2.3 (UTF-16) and ID3v2.4 (UTF-8) tags"),
            ("Pillow", "image processing, cropping, and JPEG cover optimization"),
            ("PyInstaller", "packaging into a standalone portable .exe"),
        ],
        "about_author_title": "Credits",
        "about_author_label": "Author:  ",
        "about_ai_credit": "Developed with AI assistance: Google Gemini",
        "rename_chk": "Rename: Artist - Title.mp3",
        "auto_next_chk": "Next track after save",
        "save_as_btn": "Save as...",
        "save_btn": "Save tags",
        "status_ready": "Ready. Open an MP3 file or a music folder.",
        "status_folder_opened": "Folder opened: {n} MP3 tracks found.",
        "status_track": "Track {idx}/{total}: {name}",
        "status_opened": "Opened: {name}",
        "status_cover_loaded": "Cover loaded: {name}",
        "status_cover_exported": "Cover saved: {name}",
        "status_cover_cleared": "Cover removed (click Save tags to apply).",
        "status_prompt_copied": "AI prompt copied to clipboard.",
        "status_ai_applied": "AI config applied ({n} fields updated).",
        "status_saved": "Saved ({ver}): {name}",
        "status_saved_as": "Saved as new file: {name}",
        "status_lang_changed": "Language changed: {lang}",
        "dlg_open_mp3": "Select an MP3 file",
        "dlg_open_folder": "Select a folder with MP3 files",
        "dlg_open_cover": "Select a cover image",
        "dlg_export_cover": "Save cover image as",
        "dlg_open_json": "Select AI JSON config",
        "dlg_save_as": "Save MP3 as a new file",
        "ft_mp3": "MP3 audio",
        "ft_all": "All files",
        "ft_images": "Images",
        "ft_json": "JSON config",
        "ft_text": "Text files",
        "msg_no_mp3_in_folder": "No .mp3 files found in the selected folder.",
        "msg_search_subfolders": "No .mp3 files found in the root folder.\nSearch inside subfolders as well?",
        "msg_dirty": (
            "There are unsaved changes in “{name}”.\n\n"
            "Yes — save and continue\n"
            "No — discard and continue\n"
            "Cancel — stay on this track"
        ),
        "msg_open_first": "Open an MP3 file first.",
        "msg_read_err": "Failed to read file:\n{err}",
        "msg_cover_err": "Failed to load cover image:\n{err}",
        "msg_no_cover_export": "No cover art to export in the current file.",
        "msg_cover_export_err": "Failed to save cover image:\n{err}",
        "msg_json_load_err": "Failed to load config:\n{err}",
        "msg_json_parse_err": "JSON config error:\n{err}",
        "msg_json_empty": "No recognized tag fields found in JSON.",
        "msg_cover_not_found": "Cover file from config not found:\n{path}\n\nYou can select it manually in the center panel.",
        "msg_rename_exists": "Tags saved, but file was not renamed because the name already exists:\n{name}",
        "msg_save_err": "Failed to save tags:\n{err}",
        "msg_save_as_err": "Failed to save new file:\n{err}",
        "msg_start_err": "Startup error in {title}:\n{err}",
        "ai_prompt": """Generate ONLY valid JSON (no extra text) with complete ID3 tags for an MP3 song so it displays cleanly on a phone.
Song: [Enter title / artist / link / description]

Use this exact structure:
{
  "title": "Track title",
  "artist": "Artist",
  "album": "Album title",
  "album_artist": "Album artist",
  "year": "2024",
  "genre": "Genre",
  "track_number": "1/10",
  "disc_number": "1/1",
  "composer": "Composer",
  "bpm": "120",
  "publisher": "Label / Publisher",
  "language": "eng",
  "mood": "Mood",
  "subtitle": "Subtitle or version (e.g., Acoustic / Remaster)",
  "description": "Detailed song description, background, interesting facts",
  "lyrics": "Lyrics (if known, otherwise empty string)",
  "cover_path": ""
}""",
    },
    "eo": {
        "open_mp3": "Malfermi MP3",
        "batch_btn": "Aŭtomata reĝimo",
        "online_fetch_btn": "Serĉi rete (iTunes + LRC)",
        "online_searching": "Serĉado en iTunes kaj LRCLIB...",
        "batch_title": "Aŭtomata reĝimo",
        "batch_preparing": "Preparado...",
        "batch_progress": "Prilaborado {idx}/{total}: {name}",
        "batch_done": "Preta! Ĝisdatigitaj: {ok}/{total}  •  Kovriloj: {covers}  •  Tekstoj: {lyrics}  •  Karaoko: {lrc}",
        "batch_stopped": "Haltigita de uzanto ({done}/{total}).",
        "batch_stop_btn": "Halti",
        "batch_start_btn": "Komenci",
        "batch_idle_hint": "Alklaku Komenci por aŭtomate trovi etikedojn, kovrilojn (1000×1000), tekstojn kaj karaokon (.lrc) por ĉiuj MP3-dosieroj en la malfermita dosierujo.",
        "batch_close_btn": "Fermi",
        "batch_mark_tags": "etikedoj",
        "batch_mark_cover": "kovrilo",
        "batch_mark_lyrics": "teksto",
        "batch_mark_lrc": "karaoko",
        "batch_no_match": "ne trovita",
        "batch_ai_title": "Preta AI-peto ({count} trakoj):",
        "batch_copy_ai_btn": "Kopii AI-peton ({count})",
        "batch_copied_ai_btn": "Kopiita!",
        "batch_ai_apply_done": "Aro ĝisdatigita: {updated} el {total} trakoj.\nNe trovitaj dosiernomoj: {missing}.",
        "batch_ai_need_folder": "Unue malfermu dosierujon kun MP3-dosieroj por apliki JSON-tabelon.",
        "batch_ai_prompt_intro": (
            "Plenigu ID3-etikedojn por la jenaj MP3-dosieroj, kiuj ne estis trovitaj aŭtomate "
            "aŭ estas nur parte plenigitaj. Redonu NUR validan JSON-tabelon, kie ĉiu objekto "
            "enhavas \"filename\" (ekzakte kiel sube) kaj ĉi tiujn kampojn:\n"
            "title, artist, album_artist, album, year, genre, language, track_number, "
            "disc_number, composer, bpm, publisher, mood, subtitle, comment, lyrics.\n"
            "Lasu nekonatajn kampojn kiel malplenan ĉenon \"\".\n\nDosieroj:"
        ),
        "batch_open_folder_first": "Unue malfermu dosierujon kun MP3-dosieroj.",
        "online_no_query": "Malfermu MP3-dosieron aŭ plenigu Artisto / Titolo unue.",
        "online_not_found": "Nenio trovita en iTunes aŭ LRCLIB por “{q}”.",
        "online_done_msg": "Trovita kaj plenigita:\n• Etikedoj (iTunes): {tags}\n• Kovrilo 1000×1000: {cover}\n• Teksto (USLT): {lyrics}\n• Karaoko (.lrc): {lrc}\n\nKlaku Konservi etikedojn por skribi al la dosiero.",
        "yes_short": "jes",
        "no_short": "ne",
        "open_folder": "Malfermi dosierujon",
        "library": "Biblioteko",
        "tracks_count": "{n} trakoj",
        "tracks_filtered": "{shown} el {total}",
        "search_placeholder": "Serĉi dosieron...",
        "legend": "✓ etikedoj kaj kovrilo pretas   ◐ parte   ○ malplena",
        "prev_btn": "← Ant.",
        "next_btn": "Sekv. →",
        "no_file": "Neniu dosiero elektita",
        "open_hint": "Malfermu .mp3-dosieron aŭ muzikdosierujon",
        "no_cover": "Neniu kovrilo\n\nJPG / PNG / WEBP",
        "cover_error_display": "Ne eblis montri la kovrilon",
        "load_cover": "Alŝuti kovrilon",
        "export_cover": "Eksporti",
        "delete_cover": "Forigi",
        "dirty_badge": "● Nekonservitaj ŝanĝoj",
        "tab_basic": "  Bazaj  ",
        "tab_desc": "  Priskribo kaj teksto  ",
        "tab_ai": "  AI-agordo  ",
        "tab_about": "  Pri aŭtoro  ",
        "rail_library": "Biblioteko",
        "rail_auto": "Aŭtomata",
        "rail_ai": "AI-agordo",
        "rail_about": "Pri programo",
        "rail_lang": "Lingvo",
        "seg_tags": "Etikedoj",
        "seg_lyrics": "Teksto",
        "field_title": "Titolo de trako (Title)",
        "field_artist": "Artisto (Artist)",
        "field_album_artist": "Artisto de albumo",
        "field_album": "Albumo (Album)",
        "field_year": "Jaro / Dato",
        "field_genre": "Ĝenro (Genre)",
        "field_language": "Lingvo (epo / eng / rus)",
        "field_track_number": "Numero de trako (1/10)",
        "field_disc_number": "Numero de disko (1/1)",
        "field_composer": "Komponisto",
        "field_bpm": "BPM / Tempo",
        "field_publisher": "Eldonejo",
        "field_mood": "Etoso",
        "field_subtitle": "Subtitolo / Versio (Acoustic, Remaster...)",
        "desc_label": "Plena priskribo de kanto / komento (ID3 COMM)",
        "lyrics_label": "Kantoteksto (ID3 USLT)",
        "ai_load_file": "Ŝargi JSON-dosieron",
        "ai_apply": "Apliki JSON malsupre",
        "ai_copy_prompt": "Kopii AI-peton",
        "ai_merge": "Anstataŭigi nur ne-malplenajn kampojn el la agordo",
        "ai_hint": (
            "Algluu JSON de ChatGPT / Gemini / Claude ĉi tien (blokoj ```json ... ``` estas subtenataj). "
            "Se cover_path estas indikita, la kovrilo aŭtomate ŝargiĝos."
        ),
        "about_desc": (
            "Komforta redaktilo de ID3-etikedoj por MP3-dosieroj en Windows 11, kreita por ke via "
            "muzikbiblioteko bele kaj ĝuste montriĝu en telefono (Android kaj iOS). Ĝi permesas redakti "
            "titolojn, albumojn, priskribojn kaj kantotekstojn, aldoni kvadratajn kovrilojn 1000×1000 JPEG "
            "kaj rapide apliki etikedojn el JSON-agordoj de AI."
        ),
        "about_stack_title": "Uzata teknologio",
        "about_stack": [
            ("Python 3.13", "ĉefa programlingvo"),
            ("CustomTkinter", "moderna malhela interfaco en stilo Windows 11"),
            ("Mutagen", "legado kaj skribado de etikedoj ID3v2.3 (UTF-16) kaj ID3v2.4 (UTF-8)"),
            ("Pillow", "prilaborado, tondado kaj optimumigo de kovriloj al JPEG"),
            ("PyInstaller", "pakado en memstaran porteblan .exe-dosieron"),
        ],
        "about_author_title": "Aŭtoreco",
        "about_author_label": "Aŭtoro:  ",
        "about_ai_credit": "Ellaborita per uzo de AI: Google Gemini",
        "rename_chk": "Alinomi: Artisto - Titolo.mp3",
        "auto_next_chk": "Sekva trako post konservado",
        "save_as_btn": "Konservi kiel...",
        "save_btn": "Konservi etikedojn",
        "status_ready": "Preta. Malfermu MP3-dosieron aŭ muzikdosierujon.",
        "status_folder_opened": "Dosierujo malfermita: {n} MP3-trakoj trovitaj.",
        "status_track": "Trako {idx}/{total}: {name}",
        "status_opened": "Malfermita: {name}",
        "status_cover_loaded": "Kovrilo ŝargita: {name}",
        "status_cover_exported": "Kovrilo konservita: {name}",
        "status_cover_cleared": "Kovrilo forigita (klaku Konservi etikedojn por apliki).",
        "status_prompt_copied": "AI-peto kopiita al la tondujo.",
        "status_ai_applied": "AI-agordo aplikita ({n} kampoj ĝisdatigitaj).",
        "status_saved": "Konservita ({ver}): {name}",
        "status_saved_as": "Konservita kiel nova dosiero: {name}",
        "status_lang_changed": "Lingvo ŝanĝita: {lang}",
        "dlg_open_mp3": "Elektu MP3-dosieron",
        "dlg_open_folder": "Elektu dosierujon kun MP3-dosieroj",
        "dlg_open_cover": "Elektu bildon por kovrilo",
        "dlg_export_cover": "Konservi kovrilon kiel",
        "dlg_open_json": "Elektu AI JSON-agordon",
        "dlg_save_as": "Konservi MP3 kiel novan dosieron",
        "ft_mp3": "MP3-sono",
        "ft_all": "Ĉiuj dosieroj",
        "ft_images": "Bildoj",
        "ft_json": "JSON-agordo",
        "ft_text": "Tekstaj dosieroj",
        "msg_no_mp3_in_folder": "Neniuj .mp3-dosieroj trovitaj en la elektita dosierujo.",
        "msg_search_subfolders": "Neniuj .mp3-dosieroj trovitaj en ĉefa dosierujo.\nĈu serĉi ankaŭ en subdosierujoj?",
        "msg_dirty": (
            "Estas nekonservitaj ŝanĝoj en “{name}”.\n\n"
            "Jes — konservi kaj daŭrigi\n"
            "Ne — daŭrigi sen konservado\n"
            "Nuligi — resti ĉe ĉi tiu trako"
        ),
        "msg_open_first": "Unue malfermu MP3-dosieron.",
        "msg_read_err": "Eraro dum legado de dosiero:\n{err}",
        "msg_cover_err": "Ne eblis ŝargi la kovrilon:\n{err}",
        "msg_no_cover_export": "Neniu kovrilo por eksporti en la nuna dosiero.",
        "msg_cover_export_err": "Eraro dum konservado de kovrilo:\n{err}",
        "msg_json_load_err": "Ne eblis ŝargi la agordon:\n{err}",
        "msg_json_parse_err": "Eraro en JSON-agordo:\n{err}",
        "msg_json_empty": "Neniuj konataj etikedaj kampoj trovitaj en JSON.",
        "msg_cover_not_found": "Kovril-dosiero el la agordo ne trovita:\n{path}\n\nVi povas elekti ĝin mane en la meza panelo.",
        "msg_rename_exists": "Etikedoj konservitaj, sed dosiero ne alinomita — la nomo jam ekzistas:\n{name}",
        "msg_save_err": "Eraro dum konservado de etikedoj:\n{err}",
        "msg_save_as_err": "Eraro dum konservado de nova dosiero:\n{err}",
        "msg_start_err": "Lanĉa eraro en {title}:\n{err}",
        "ai_prompt": """Generu NUR validan JSON (sen ekstra teksto) kun plenaj ID3-etikedoj por MP3-kanto por ke ĝi bele montriĝu en telefono.
Kanto: [Indiku titolon / artiston / ligilon / priskribon]

Uzu ĉi tiun ekzaktan strukturon:
{
  "title": "Titolo de trako",
  "artist": "Artisto",
  "album": "Nomo de albumo",
  "album_artist": "Artisto de albumo",
  "year": "2024",
  "genre": "Ĝenro",
  "track_number": "1/10",
  "disc_number": "1/1",
  "composer": "Komponisto",
  "bpm": "120",
  "publisher": "Eldonejo",
  "language": "epo",
  "mood": "Etoso",
  "subtitle": "Subtitolo aŭ versio (ekz. Acoustic / Remaster)",
  "description": "Detala priskribo de la kanto, fono, interesaj faktoj",
  "lyrics": "Kantoteksto (se konata, alie malplena ĉeno)",
  "cover_path": ""
}""",
    },
}


JSON_KEY_ALIASES: dict[str, tuple[str, ...]] = {
    "title": ("title", "name", "song_title", "track_title", "название", "titolo"),
    "artist": ("artist", "performer", "author", "исполнитель", "artisto"),
    "album": ("album", "album_title", "альбом", "albumo"),
    "album_artist": ("album_artist", "albumArtist", "исполнитель_альбома"),
    "year": ("year", "date", "release_year", "release_date", "год", "дата", "jaro"),
    "genre": ("genre", "genres", "style", "жанр", "ĝenro"),
    "track_number": ("track_number", "track", "track_no", "номер_трека"),
    "disc_number": ("disc_number", "disc", "disc_no", "номер_диска"),
    "composer": ("composer", "music_by", "композитор", "komponisto"),
    "bpm": ("bpm", "tempo", "темп"),
    "publisher": ("publisher", "label", "лейбл", "издатель", "eldonejo"),
    "language": ("language", "lang", "язык", "lingvo"),
    "mood": ("mood", "vibe", "настроение", "etoso"),
    "subtitle": ("subtitle", "version", "edition", "подзаголовок", "subtitolo"),
    "description": ("description", "comment", "notes", "summary", "описание", "комментарий", "priskribo"),
    "lyrics": ("lyrics", "text", "текст", "kantoteksto"),
    "cover_path": ("cover_path", "cover", "cover_file", "artwork_path", "обложка", "kovrilo"),
}


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------

def get_resource_path(filename: str) -> Path:
    """Находит файл ресурсов рядом со скриптом или внутри PyInstaller _MEIPASS."""
    if hasattr(sys, "_MEIPASS"):
        meipass_path = Path(getattr(sys, "_MEIPASS")) / filename
        if meipass_path.exists():
            return meipass_path
    if getattr(sys, "frozen", False):
        exe_dir_path = Path(sys.executable).resolve().parent / filename
        if exe_dir_path.exists():
            return exe_dir_path
    return Path(__file__).resolve().parent / filename


def load_saved_language() -> str:
    try:
        if SETTINGS_FILE.exists():
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            lang = str(data.get("language", "ru")).strip().lower()
            if lang in TRANSLATIONS:
                return lang
    except Exception:
        pass
    return "ru"


def save_language(lang: str) -> None:
    try:
        SETTINGS_FILE.write_text(
            json.dumps({"language": lang}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def create_globe_icon(size: int = 24, color: tuple[int, int, int, int] = (244, 244, 245, 255)) -> Image.Image:
    """Рисует чёткую минималистичную иконку глобуса для кнопки смены языка."""
    s = 96
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    w = 6
    m = 8
    draw.ellipse([m, m, s - m, s - m], outline=color, width=w)
    # Меридиан (вертикальный овал)
    draw.ellipse([s * 0.30, m, s * 0.70, s - m], outline=color, width=w)
    # Экватор и две широты
    draw.line([m, s * 0.50, s - m, s * 0.50], fill=color, width=w)
    draw.line([s * 0.17, s * 0.28, s * 0.83, s * 0.28], fill=color, width=max(4, w - 1))
    draw.line([s * 0.17, s * 0.72, s * 0.83, s * 0.72], fill=color, width=max(4, w - 1))
    return img.resize((size, size), Image.Resampling.LANCZOS)


def extract_json_payload(raw_text: str) -> dict[str, Any]:
    text = raw_text.strip()
    if not text:
        raise ValueError("Empty JSON config.")

    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError(f"JSON parse error: {exc}") from exc
        data = json.loads(text[start : end + 1])

    if not isinstance(data, dict):
        raise ValueError("JSON config must be an object {...}.")
    return data


def extract_json_any(raw_text: str) -> Any:
    """Извлекает либо один JSON-объект {...}, либо JSON-массив [...]."""
    text = raw_text.strip()
    if not text:
        raise ValueError("Empty JSON config.")

    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    if fence_match:
        text = fence_match.group(1).strip()

    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        arr_start, arr_end = text.find("["), text.rfind("]")
        obj_start, obj_end = text.find("{"), text.rfind("}")
        if arr_start != -1 and arr_end > arr_start and (obj_start == -1 or arr_start < obj_start):
            data = json.loads(text[arr_start : arr_end + 1])
        elif obj_start != -1 and obj_end > obj_start:
            data = json.loads(text[obj_start : obj_end + 1])
        else:
            raise ValueError(f"JSON parse error: {exc}") from exc

    if not isinstance(data, (dict, list)):
        raise ValueError("JSON must be an object {...} or an array [...].")
    return data


def normalize_ai_config(data: dict[str, Any]) -> dict[str, str]:
    result: dict[str, str] = {}
    lower_map = {str(k).strip().lower(): v for k, v in data.items()}

    for target_key, aliases in JSON_KEY_ALIASES.items():
        for alias in aliases:
            if alias.lower() in lower_map:
                value = lower_map[alias.lower()]
                if value is None:
                    result[target_key] = ""
                elif isinstance(value, list):
                    result[target_key] = ", ".join(str(x).strip() for x in value if str(x).strip())
                else:
                    result[target_key] = str(value).strip()
                break
    return result


def sanitize_filename(name: str) -> str:
    cleaned = INVALID_FILENAME_CHARS.sub(" ", name)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    return cleaned or "track"


def process_cover_image(
    raw_bytes: bytes,
    make_square: bool = True,
    max_size: int = 1000,
    jpeg_quality: int = 92,
) -> tuple[bytes, str, tuple[int, int]]:
    with Image.open(io.BytesIO(raw_bytes)) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            bg = Image.new("RGB", img.size, (18, 18, 22))
            rgba = img.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[-1])
            img = bg
        else:
            img = img.convert("RGB")

        if make_square:
            side = min(img.size)
            img = ImageOps.fit(img, (side, side), method=Image.Resampling.LANCZOS)

        if max(img.size) > max_size:
            img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)

        out = io.BytesIO()
        img.save(out, format="JPEG", quality=jpeg_quality, optimize=True)
        return out.getvalue(), "image/jpeg", img.size


def format_duration(seconds: float) -> str:
    total = int(round(seconds))
    mins, secs = divmod(total, 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}:{mins:02d}:{secs:02d}"
    return f"{mins}:{secs:02d}"


def _first_text(tags: ID3, frame_id: str) -> str:
    frame = tags.get(frame_id)
    if frame is None:
        return ""
    texts = getattr(frame, "text", None)
    if not texts:
        return ""
    return str(texts[0]).strip()



HTTP_USER_AGENT = f"MP3TagStudio/{APP_VERSION} (Denewmel)"


def parse_artist_title_from_filename(stem: str) -> tuple[str, str]:
    """Извлекает (исполнитель, название) из имени файла вида '01 - Artist - Title'."""
    cleaned = stem.replace("_", " ").strip()
    cleaned = re.sub(r"^\d{1,3}\s*[\.\-–—]\s*", "", cleaned)
    for sep in (" - ", " — ", " – "):
        if sep in cleaned:
            left, right = cleaned.split(sep, 1)
            return left.strip(), right.strip()
    return "", cleaned.strip()


def _http_get_json(url: str, timeout: int = 12, retry_429: bool = True) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": HTTP_USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ctype = resp.headers.get("Content-Type", "")
            raw = resp.read().decode("utf-8", errors="replace")
            if "json" not in ctype.lower() and not raw.lstrip().startswith(("{", "[")):
                return None
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        if exc.code == 429 and retry_429:
            retry_after = exc.headers.get("Retry-After", "2")
            try:
                wait_s = min(max(float(retry_after), 1.0), 4.0)
            except ValueError:
                wait_s = 2.0
            time.sleep(wait_s)
            return _http_get_json(url, timeout=timeout, retry_429=False)
        return None
    except Exception:
        return None


def download_bytes(url: str, timeout: int = 15) -> Optional[bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": HTTP_USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except Exception:
        return None


def fetch_itunes_metadata(
    query: str,
    artist_hint: str = "",
    title_hint: str = "",
    timeout: int = 12,
) -> Optional[dict[str, Any]]:
    """Бесплатный поиск метаданных и обложки 1000×1000 через iTunes Search API (без ключа)."""
    q = query.strip()
    if not q:
        return None
    params = urllib.parse.urlencode({"term": q, "media": "music", "entity": "song", "limit": "5"})
    data = _http_get_json(f"https://itunes.apple.com/search?{params}", timeout=timeout)
    if not isinstance(data, dict):
        return None
    results = data.get("results") or []
    if not results:
        return None

    def score_item(item: dict[str, Any]) -> int:
        s = 0
        it_title = str(item.get("trackName", "")).lower()
        it_artist = str(item.get("artistName", "")).lower()
        if title_hint and title_hint.lower() in it_title:
            s += 3
        if title_hint and it_title == title_hint.lower():
            s += 2
        if artist_hint and artist_hint.lower() in it_artist:
            s += 3
        if artist_hint and it_artist == artist_hint.lower():
            s += 2
        return s

    best = max(results, key=score_item)
    rel_date = str(best.get("releaseDate", ""))
    year_m = re.match(r"(\d{4})", rel_date)
    t_num = best.get("trackNumber")
    t_cnt = best.get("trackCount")
    d_num = best.get("discNumber")
    d_cnt = best.get("discCount")
    art = str(best.get("artworkUrl100", "")).strip()
    cover_url = re.sub(r"\d+x\d+bb", "1000x1000bb", art) if art else ""
    dur_ms = best.get("trackTimeMillis") or 0

    return {
        "title": str(best.get("trackName", "")).strip(),
        "artist": str(best.get("artistName", "")).strip(),
        "album": str(best.get("collectionName", "")).strip(),
        "album_artist": str(best.get("artistName", "")).strip(),
        "year": year_m.group(1) if year_m else "",
        "genre": str(best.get("primaryGenreName", "")).strip(),
        "track_number": f"{t_num}/{t_cnt}" if t_num and t_cnt else (str(t_num) if t_num else ""),
        "disc_number": f"{d_num}/{d_cnt}" if d_num and d_cnt else (str(d_num) if d_num else ""),
        "cover_url": cover_url,
        "duration": float(dur_ms) / 1000.0 if dur_ms else 0.0,
    }


def fetch_lrclib_lyrics(
    artist: str,
    title: str,
    album: str = "",
    duration: float = 0.0,
    timeout: int = 12,
) -> dict[str, str]:
    """Бесплатный поиск текста и караоке (LRC) через LRCLIB (без ключа)."""
    plain = ""
    synced = ""

    if artist and title:
        qparams: dict[str, str] = {"artist_name": artist, "track_name": title}
        if album:
            qparams["album_name"] = album
        if duration and duration > 1:
            qparams["duration"] = str(int(round(duration)))
        url = f"https://lrclib.net/api/get?{urllib.parse.urlencode(qparams)}"
        data = _http_get_json(url, timeout=timeout)
        if isinstance(data, dict):
            plain = str(data.get("plainLyrics") or "").strip()
            synced = str(data.get("syncedLyrics") or "").strip()

    if not plain and not synced:
        search_q = f"{artist} {title}".strip()
        if search_q:
            surl = f"https://lrclib.net/api/search?{urllib.parse.urlencode({'q': search_q})}"
            items = _http_get_json(surl, timeout=timeout)
            if isinstance(items, list) and items:
                pick = next(
                    (it for it in items if isinstance(it, dict) and (it.get("syncedLyrics") or it.get("plainLyrics"))),
                    None,
                )
                if pick:
                    plain = str(pick.get("plainLyrics") or "").strip()
                    synced = str(pick.get("syncedLyrics") or "").strip()

    return {"plain": plain, "synced": synced}


def write_lrc_file(mp3_path: Path, synced_lrc: str) -> Optional[Path]:
    """Сохраняет .lrc файл караоке рядом с .mp3 в кодировке UTF-8."""
    text = synced_lrc.strip()
    if not text:
        return None
    lrc_path = mp3_path.with_suffix(".lrc")
    lrc_path.write_text(text, encoding="utf-8")
    return lrc_path


def probe_mp3_status(path: Path) -> str:
    try:
        tags = ID3(str(path))
        has_title = bool(_first_text(tags, "TIT2"))
        has_artist = bool(_first_text(tags, "TPE1"))
        has_album = bool(_first_text(tags, "TALB"))
        has_year = bool(_first_text(tags, "TDRC") or _first_text(tags, "TYER"))
        has_genre = bool(_first_text(tags, "TCON"))
        has_cover = bool(tags.getall("APIC"))
        checks = (has_title, has_artist, has_album, has_year, has_genre, has_cover)
        if all(checks):
            return "✓"
        if any(checks):
            return "◐"
        return "○"
    except Exception:
        return "○"



class HoverTooltip:
    """Минималистичная тёмная подсказка, появляющаяся при наведении курсора."""

    def __init__(self, widget: tk.Widget, text: str, delay_ms: int = 350) -> None:
        self.widget = widget
        self.text = text
        self.delay_ms = delay_ms
        self._after_id: Optional[str] = None
        self._tip_win: Optional[tk.Toplevel] = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event: Any = None) -> None:
        self._cancel()
        self._after_id = self.widget.after(self.delay_ms, self._show)

    def _cancel(self) -> None:
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None

    def _show(self) -> None:
        if self._tip_win is not None or not self.widget.winfo_exists():
            return
        x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2
        y = self.widget.winfo_rooty() - 36
        win = tk.Toplevel(self.widget)
        win.wm_overrideredirect(True)
        win.attributes("-topmost", True)
        win.configure(bg="#18181b")

        frame = tk.Frame(win, bg="#27272a", highlightbackground="#3f3f46", highlightthickness=1)
        frame.pack()
        tk.Label(
            frame,
            text=self.text,
            bg="#27272a",
            fg="#f4f4f5",
            font=(DEFAULT_FONT, 10, "bold"),
            padx=10,
            pady=5,
        ).pack()

        win.update_idletasks()
        w = win.winfo_reqwidth()
        h = win.winfo_reqheight()
        pos_x = max(8, x - w // 2)
        pos_y = max(8, self.widget.winfo_rooty() - h - 8)
        win.wm_geometry(f"+{pos_x}+{pos_y}")
        self._tip_win = win

    def _hide(self, _event: Any = None) -> None:
        self._cancel()
        if self._tip_win is not None:
            try:
                self._tip_win.destroy()
            except Exception:
                pass
            self._tip_win = None


# ---------------------------------------------------------------------------
# Основное приложение
# ---------------------------------------------------------------------------

class MP3TagStudioApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.lang: str = load_saved_language()
        self.title(APP_TITLE)
        self.minsize(1200, 700)
        self._apply_app_icon()
        self.after(220, self._apply_app_icon)

        self.current_file: Optional[Path] = None
        self.folder_files: list[Path] = []
        self.filtered_files: list[Path] = []
        self.file_statuses: dict[Path, str] = {}

        self.cover_bytes: Optional[bytes] = None
        self.cover_mime: str = "image/jpeg"
        self.cover_modified: bool = False
        self.cover_preview_ctk: Optional[ctk.CTkImage] = None

        globe_pil = create_globe_icon(22)
        self.globe_icon_ctk = ctk.CTkImage(light_image=globe_pil, dark_image=globe_pil, size=(22, 22))

        self.fields: dict[str, ctk.CTkEntry] = {}
        self._dirty: bool = False
        self._loading: bool = False

        # Постоянные переменные опций (переживают переключение языка)
        self.id3_version_var = ctk.StringVar(value="ID3v2.3")
        self.rename_var = ctk.BooleanVar(value=True)
        self.auto_next_var = ctk.BooleanVar(value=True)
        self.merge_ai_var = ctk.BooleanVar(value=True)
        self.search_var = tk.StringVar(value="")

        self._active_tab_index: int = 0
        self._last_status_key: tuple[str, dict[str, Any]] = ("status_ready", {})
        self._tech_info_text: str = ""
        self._cover_meta_text: str = ""
        self._current_synced_lrc: str = ""

        self._build_ui()
        self._bind_shortcuts()
        self._set_status_key("status_ready")

        self.after(0, self._maximize_window)
        self.after(180, self._maximize_window)

    def tr(self, key: str, **kwargs: Any) -> str:
        text = TRANSLATIONS.get(self.lang, TRANSLATIONS["ru"]).get(key, key)
        if isinstance(text, str) and kwargs:
            return text.format(**kwargs)
        return text

    def _apply_window_icon(self, win: tk.Misc, is_default: bool = False) -> None:
        ico_path = get_resource_path("icon.ico")
        if not ico_path.exists():
            return
        try:
            if is_default:
                win.iconbitmap(default=str(ico_path))
            else:
                win.iconbitmap(str(ico_path))
        except Exception:
            try:
                win.iconbitmap(str(ico_path))
            except Exception:
                pass

    def _apply_app_icon(self) -> None:
        self._apply_window_icon(self, is_default=True)

    def _maximize_any_window(self, win: tk.Misc) -> None:
        try:
            win.wm_state("zoomed")
        except tk.TclError:
            pass
        if sys.platform == "win32":
            try:
                hwnd = ctypes.windll.user32.GetParent(win.winfo_id())
                if hwnd:
                    ctypes.windll.user32.ShowWindow(hwnd, 3)
            except Exception:
                pass

    def _maximize_window(self) -> None:
        self._maximize_any_window(self)

    def _bind_shortcuts(self) -> None:
        self.bind("<Control-s>", lambda _e: self.save_tags())
        self.bind("<Control-o>", lambda _e: self.open_mp3_file())
        try:
            self.bind("<Control-Shift-O>", lambda _e: self.open_folder())
        except tk.TclError:
            pass
        self.bind("<Alt-Up>", lambda _e: self.select_adjacent_track(-1))
        self.bind("<Alt-Down>", lambda _e: self.select_adjacent_track(1))
        try:
            self.bind("<Control-Shift-S>", lambda _e: self.save_tags_as())
        except tk.TclError:
            pass

    # ---------------------------- Смена языка ----------------------------

    def _close_language_popup(self) -> None:
        popup = getattr(self, "_lang_popup", None)
        if popup is not None:
            try:
                popup.destroy()
            except Exception:
                pass
            self._lang_popup = None

    def _open_language_menu(self) -> None:
        if getattr(self, "_lang_popup", None) is not None:
            self._close_language_popup()
            return

        popup = tk.Toplevel(self)
        popup.wm_overrideredirect(True)
        popup.attributes("-topmost", True)
        popup.configure(bg="#18181b")
        self._lang_popup = popup

        card = ctk.CTkFrame(
            popup,
            corner_radius=12,
            fg_color="#232329",
            border_width=1,
            border_color="#3f3f46",
        )
        card.pack(padx=2, pady=2)

        for code, label in SUPPORTED_LANGS:
            is_active = code == self.lang
            btn = ctk.CTkButton(
                card,
                text=label,
                width=168,
                height=38,
                corner_radius=8,
                anchor="w",
                fg_color="#2563eb" if is_active else "transparent",
                hover_color="#1d4ed8" if is_active else "#32323a",
                text_color="#ffffff" if is_active else "#e4e4e7",
                font=ctk.CTkFont(
                    family=DEFAULT_FONT,
                    size=14,
                    weight="bold" if is_active else "normal",
                ),
                command=lambda c=code, lbl=label: (
                    self._close_language_popup(),
                    self._switch_language(c, lbl),
                ),
            )
            btn.pack(padx=6, pady=3)

        popup.update_idletasks()
        pw = popup.winfo_reqwidth()
        ph = popup.winfo_reqheight()
        bx = self.lang_btn.winfo_rootx()
        by = self.lang_btn.winfo_rooty() - ph - 8
        popup.wm_geometry(f"+{bx}+{max(8, by)}")

        self._lang_popup_opened_at = time.monotonic()
        popup.bind("<Escape>", lambda _e: self._close_language_popup())
        popup.bind("<FocusOut>", lambda _e: self.after(180, self._check_popup_focus))
        popup.lift()
        popup.focus_set()

    def _check_popup_focus(self) -> None:
        popup = getattr(self, "_lang_popup", None)
        if popup is None:
            return
        if time.monotonic() - getattr(self, "_lang_popup_opened_at", 0.0) < 0.35:
            return
        try:
            px = popup.winfo_pointerx()
            py = popup.winfo_pointery()
            wx, wy = popup.winfo_rootx(), popup.winfo_rooty()
            if wx <= px <= wx + popup.winfo_width() and wy <= py <= wy + popup.winfo_height():
                return
            focused = self.focus_get()
            if focused is None or (focused != popup and str(popup) not in str(focused)):
                self._close_language_popup()
        except Exception:
            self._close_language_popup()

    def _switch_language(self, new_lang: str, lang_label: str) -> None:
        if new_lang == self.lang or new_lang not in TRANSLATIONS:
            return

        # Сохраняем текущее состояние формы и открытой вкладки
        field_vals = {k: e.get() for k, e in self.fields.items()}
        desc_val = self.description_box.get("1.0", tk.END).rstrip("\n")
        lyrics_val = self.lyrics_box.get("1.0", tk.END).rstrip("\n")
        ai_val = self.ai_textbox.get("1.0", tk.END).rstrip("\n")
        saved_section = getattr(self, "_active_section", "library")
        saved_subview = getattr(self, "_active_lib_subview", "tags")

        was_dirty = self._dirty
        self.lang = new_lang
        save_language(new_lang)

        # Перестраиваем интерфейс на новом языке
        self._loading = True
        try:
            self._close_language_popup()
            for child in self.winfo_children():
                child.destroy()
            self.fields = {}
            self._build_ui()

            # Восстанавливаем все значения
            for k, val in field_vals.items():
                if k in self.fields:
                    self.fields[k].insert(0, val)
            if desc_val:
                self.description_box.insert("1.0", desc_val)
            if lyrics_val:
                self.lyrics_box.insert("1.0", lyrics_val)
            if ai_val:
                self.ai_textbox.insert("1.0", ai_val)

            if self.current_file is not None:
                self.file_label.configure(text=self.current_file.name)
                self.tech_info_label.configure(text=self._tech_info_text)
            if self.cover_bytes:
                self._render_cover_preview(self.cover_bytes)
            else:
                self._render_cover_preview(None)

            self._apply_library_filter(select_path=self.current_file)
            self._dirty = was_dirty
            self.dirty_badge.configure(text=self.tr("dirty_badge") if was_dirty else "")

            self._switch_section(saved_section)
            self._switch_lib_subview(saved_subview)
            self._set_status_key("status_lang_changed", lang=lang_label)
        finally:
            self._loading = False

    # ---------------------------- Построение UI (вариант 3: боковой рельс) ----------------------------

    def _build_ui(self) -> None:
        self._active_section = getattr(self, "_active_section", "library")
        self._active_lib_subview = getattr(self, "_active_lib_subview", "tags")

        # Генерируем чёткие векторные иконки один раз под тёмную тему
        self._ui_icons = {
            "library": create_ui_icon("library", 28, "#f4f4f5"),
            "library_dim": create_ui_icon("library", 28, "#a1a1aa"),
            "auto": create_ui_icon("auto", 28, "#f4f4f5"),
            "auto_dim": create_ui_icon("auto", 28, "#a1a1aa"),
            "globe": create_ui_icon("globe", 28, "#f4f4f5"),
            "globe_dim": create_ui_icon("globe", 28, "#a1a1aa"),
            "ai": create_ui_icon("ai", 28, "#f4f4f5"),
            "ai_dim": create_ui_icon("ai", 28, "#a1a1aa"),
            "about": create_ui_icon("about", 28, "#f4f4f5"),
            "about_dim": create_ui_icon("about", 28, "#a1a1aa"),
            "folder": create_ui_icon("folder", 22, "#f4f4f5"),
            "music": create_ui_icon("music", 22, "#f4f4f5"),
            "tag": create_ui_icon("tag", 20, "#ffffff"),
            "tag_dim": create_ui_icon("tag", 20, "#a1a1aa"),
            "doc": create_ui_icon("doc", 20, "#ffffff"),
            "doc_dim": create_ui_icon("doc", 20, "#a1a1aa"),
        }

        # Пропорции как на макете под 2K: рельс ~156px, библиотека ~38%, рабочая зона ~62%
        self.grid_columnconfigure(0, weight=0, minsize=156)
        self.grid_columnconfigure(1, weight=2, uniform="main_split")
        self.grid_columnconfigure(2, weight=3, uniform="main_split")
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)

        self._build_nav_rail()
        self._build_library_panel()
        self._build_workspace()
        self._build_footer()

        self._switch_section(self._active_section)
        self._switch_lib_subview(self._active_lib_subview)

    def _build_nav_rail(self) -> None:
        rail = ctk.CTkFrame(self, corner_radius=0, fg_color="#18181b", width=156)
        rail.grid(row=0, column=0, rowspan=2, sticky="nsew")
        rail.grid_propagate(False)
        rail.grid_columnconfigure(0, weight=1)
        rail.grid_rowconfigure(3, weight=1)  # Распорка между верхними и нижними пунктами

        self._rail_buttons: dict[str, tuple[ctk.CTkFrame, ctk.CTkFrame, ctk.CTkLabel, ctk.CTkLabel, str]] = {}

        def make_rail_item(
            row: int,
            key: str,
            icon_key: str,
            label: str,
            cmd: Any,
            pad_top: int = 8,
            pad_bot: int = 2,
        ) -> ctk.CTkFrame:
            holder = ctk.CTkFrame(rail, fg_color="transparent", width=156, height=82)
            holder.grid(row=row, column=0, sticky="ew", padx=0, pady=(pad_top, pad_bot))
            holder.grid_propagate(False)

            card = ctk.CTkFrame(holder, width=128, height=78, corner_radius=12, fg_color="transparent", cursor="hand2")
            card.pack(anchor="center", pady=2)
            card.pack_propagate(False)

            ico_lbl = ctk.CTkLabel(
                card,
                text="",
                width=28,
                height=28,
                image=self._ui_icons.get(f"{icon_key}_dim") or self._ui_icons[icon_key],
                cursor="hand2",
            )
            ico_lbl.pack(anchor="center", pady=(13, 4))

            txt_lbl = ctk.CTkLabel(
                card,
                text=label,
                width=120,
                anchor="center",
                justify="center",
                font=ctk.CTkFont(family=DEFAULT_FONT, size=13, weight="bold"),
                text_color="#a1a1aa",
                cursor="hand2",
            )
            txt_lbl.pack(anchor="center")

            indicator = ctk.CTkFrame(holder, width=5, height=48, corner_radius=3, fg_color="transparent")
            indicator.place(x=5, rely=0.5, anchor="w")

            def _on_enter(_e: Any) -> None:
                if key == "lang" or self._active_section != key:
                    card.configure(fg_color="#232329")

            def _on_leave(_e: Any) -> None:
                if key == "lang" or self._active_section != key:
                    card.configure(fg_color="transparent")

            def _on_release(_e: Any) -> None:
                cmd()

            for w in (card, ico_lbl, txt_lbl):
                w.bind("<Enter>", _on_enter, add="+")
                w.bind("<Leave>", _on_leave, add="+")
                w.bind("<ButtonRelease-1>", _on_release, add="+")

            self._rail_buttons[key] = (indicator, card, ico_lbl, txt_lbl, icon_key)
            return card

        make_rail_item(0, "library", "library", self.tr("rail_library"), lambda: self._switch_section("library"), pad_top=16)
        make_rail_item(1, "auto", "auto", self.tr("rail_auto"), lambda: self._switch_section("auto"))
        make_rail_item(2, "ai", "ai", self.tr("rail_ai"), lambda: self._switch_section("ai"))

        # Внизу ровно по той же оси X=0.5: сначала Язык, под ним О программе
        self.lang_btn = make_rail_item(4, "lang", "globe", self.tr("rail_lang"), self._open_language_menu, pad_top=4, pad_bot=4)
        HoverTooltip(self.lang_btn, "Язык / Language / Lingvo")
        make_rail_item(5, "about", "about", self.tr("rail_about"), lambda: self._switch_section("about"), pad_top=4, pad_bot=16)

    def _switch_section(self, section: str) -> None:
        self._active_section = section
        if section == "about":
            self._lib_panel.grid_remove()
            self._ws_panel.grid(row=0, column=1, columnspan=2, padx=14, pady=(14, 12), sticky="nsew")
        else:
            self._lib_panel.grid(row=0, column=1, padx=(14, 8), pady=(14, 12), sticky="nsew")
            self._ws_panel.grid(row=0, column=2, columnspan=1, padx=(8, 14), pady=(14, 12), sticky="nsew")

        for key, frame in self._section_frames.items():
            if key == section:
                frame.grid(row=0, column=0, sticky="nsew")
            else:
                frame.grid_remove()

        for key, (ind, card, ico_lbl, txt_lbl, icon_key) in self._rail_buttons.items():
            if key == "lang":
                continue
            if key == section:
                ind.configure(fg_color="#2563eb")
                card.configure(fg_color="#27272a")
                ico_lbl.configure(image=self._ui_icons[icon_key])
                txt_lbl.configure(text_color="#ffffff")
            else:
                ind.configure(fg_color="transparent")
                card.configure(fg_color="transparent")
                ico_lbl.configure(image=self._ui_icons.get(f"{icon_key}_dim") or self._ui_icons[icon_key])
                txt_lbl.configure(text_color="#a1a1aa")

    def _switch_lib_subview(self, subview: str) -> None:
        self._active_lib_subview = subview
        if subview == "lyrics":
            self._lib_tags_frame.grid_remove()
            self._lib_lyrics_frame.grid(row=1, column=0, sticky="nsew")
            self._pill_tags_btn.configure(
                fg_color="transparent", hover_color="#3f3f46", text_color="#a1a1aa",
                image=self._ui_icons["tag_dim"],
            )
            self._pill_lyrics_btn.configure(
                fg_color="#2563eb", hover_color="#1d4ed8", text_color="#ffffff",
                image=self._ui_icons["doc"],
            )
        else:
            self._lib_lyrics_frame.grid_remove()
            self._lib_tags_frame.grid(row=1, column=0, sticky="nsew")
            self._pill_tags_btn.configure(
                fg_color="#2563eb", hover_color="#1d4ed8", text_color="#ffffff",
                image=self._ui_icons["tag"],
            )
            self._pill_lyrics_btn.configure(
                fg_color="transparent", hover_color="#3f3f46", text_color="#a1a1aa",
                image=self._ui_icons["doc_dim"],
            )

    def _build_library_panel(self) -> None:
        lib = ctk.CTkFrame(
            self,
            corner_radius=12,
            fg_color="#1f1f23",
            border_width=1,
            border_color="#2e2e36",
        )
        self._lib_panel = lib
        lib.grid(row=0, column=1, padx=(14, 8), pady=(14, 12), sticky="nsew")
        lib.grid_columnconfigure(0, weight=1)
        lib.grid_rowconfigure(2, weight=1)

        # Поиск + аккуратные иконки «Открыть папку» и «Открыть MP3»
        top_row = ctk.CTkFrame(lib, fg_color="transparent")
        top_row.grid(row=0, column=0, padx=16, pady=(16, 10), sticky="ew")
        top_row.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            top_row,
            placeholder_text=self.tr("search_placeholder"),
            textvariable=self.search_var,
            height=42,
            corner_radius=10,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14),
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.search_entry.bind("<KeyRelease>", lambda _e: self._apply_library_filter())

        open_folder_btn = ctk.CTkButton(
            top_row,
            text="",
            image=self._ui_icons["folder"],
            width=44,
            height=42,
            corner_radius=10,
            fg_color="#27272a",
            hover_color="#3f3f46",
            command=self.open_folder,
        )
        open_folder_btn.grid(row=0, column=1, padx=(0, 6))
        HoverTooltip(open_folder_btn, f"{self.tr('open_folder')} (Ctrl+Shift+O)")

        open_mp3_btn = ctk.CTkButton(
            top_row,
            text="",
            image=self._ui_icons["music"],
            width=44,
            height=42,
            corner_radius=10,
            fg_color="#27272a",
            hover_color="#3f3f46",
            command=self.open_mp3_file,
        )
        open_mp3_btn.grid(row=0, column=2)
        HoverTooltip(open_mp3_btn, f"{self.tr('open_mp3')} (Ctrl+O)")

        meta_row = ctk.CTkFrame(lib, fg_color="transparent")
        meta_row.grid(row=1, column=0, padx=18, pady=(0, 8), sticky="ew")
        meta_row.grid_columnconfigure(0, weight=1)

        self.lib_count_label = ctk.CTkLabel(
            meta_row,
            text=self.tr("tracks_count", n=len(self.folder_files)),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14, weight="bold"),
            text_color="#e4e4e7",
            anchor="w",
        )
        self.lib_count_label.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            meta_row,
            text=self.tr("legend"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=12),
            text_color="#8a8a93",
            anchor="w",
        ).grid(row=1, column=0, pady=(2, 0), sticky="w")

        list_wrap = ctk.CTkFrame(
            lib,
            corner_radius=12,
            fg_color="#242429",
            border_width=1,
            border_color="#32323c",
        )
        list_wrap.grid(row=2, column=0, padx=16, pady=(0, 12), sticky="nsew")
        list_wrap.grid_columnconfigure(0, weight=1)
        list_wrap.grid_rowconfigure(0, weight=1)

        self.track_listbox = tk.Listbox(
            list_wrap,
            bd=0,
            highlightthickness=0,
            activestyle="none",
            exportselection=False,
            font=(DEFAULT_FONT, 13),
            bg="#242429",
            fg="#f4f4f5",
            selectbackground="#2563eb",
            selectforeground="#ffffff",
        )
        self.track_listbox.grid(row=0, column=0, padx=(10, 0), pady=10, sticky="nsew")
        self.track_listbox.bind("<<ListboxSelect>>", self._on_listbox_select)

        scrollbar = ctk.CTkScrollbar(list_wrap, command=self.track_listbox.yview)
        scrollbar.grid(row=0, column=1, padx=(2, 6), pady=10, sticky="ns")
        self.track_listbox.configure(yscrollcommand=scrollbar.set)

        nav = ctk.CTkFrame(lib, fg_color="transparent")
        nav.grid(row=3, column=0, padx=16, pady=(0, 16), sticky="ew")
        nav.grid_columnconfigure((0, 1), weight=1)

        prev_btn = ctk.CTkButton(
            nav,
            text=self.tr("prev_btn"),
            height=40,
            corner_radius=9,
            fg_color="#2e2e35",
            hover_color="#3f3f46",
            text_color="#f4f4f5",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14),
            command=lambda: self.select_adjacent_track(-1),
        )
        prev_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        HoverTooltip(prev_btn, "Alt+↑")

        next_btn = ctk.CTkButton(
            nav,
            text=self.tr("next_btn"),
            height=40,
            corner_radius=9,
            fg_color="#2e2e35",
            hover_color="#3f3f46",
            text_color="#f4f4f5",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14),
            command=lambda: self.select_adjacent_track(1),
        )
        next_btn.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        HoverTooltip(next_btn, "Alt+↓")

    def _build_workspace(self) -> None:
        ws = ctk.CTkFrame(
            self,
            corner_radius=12,
            fg_color="#1f1f23",
            border_width=1,
            border_color="#2e2e36",
        )
        self._ws_panel = ws
        ws.grid(row=0, column=2, padx=(8, 14), pady=(14, 12), sticky="nsew")
        ws.grid_columnconfigure(0, weight=1)
        ws.grid_rowconfigure(0, weight=1)

        self._section_frames: dict[str, ctk.CTkFrame] = {}

        # --- Секция 1: Библиотека (Теги / Текст) ---
        sec_lib = ctk.CTkFrame(ws, fg_color="transparent")
        sec_lib.grid_columnconfigure(0, weight=1)
        sec_lib.grid_rowconfigure(1, weight=1)
        self._section_frames["library"] = sec_lib

        seg_bar = ctk.CTkFrame(sec_lib, fg_color="transparent")
        seg_bar.grid(row=0, column=0, padx=20, pady=(18, 14), sticky="ew")

        # Кастомный гладкий переключатель с иконками (как на макете!)
        pill_wrap = ctk.CTkFrame(
            seg_bar,
            corner_radius=12,
            fg_color="#27272a",
            border_width=1,
            border_color="#383842",
        )
        pill_wrap.pack(anchor="center")

        self._pill_tags_btn = ctk.CTkButton(
            pill_wrap,
            text=self.tr("seg_tags"),
            image=self._ui_icons["tag"],
            compound="left",
            width=155,
            height=44,
            corner_radius=9,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14, weight="bold"),
            command=lambda: self._switch_lib_subview("tags"),
        )
        self._pill_tags_btn.pack(side="left", padx=(4, 2), pady=4)

        self._pill_lyrics_btn = ctk.CTkButton(
            pill_wrap,
            text=self.tr("seg_lyrics"),
            image=self._ui_icons["doc_dim"],
            compound="left",
            width=155,
            height=44,
            corner_radius=9,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14, weight="bold"),
            command=lambda: self._switch_lib_subview("lyrics"),
        )
        self._pill_lyrics_btn.pack(side="left", padx=(2, 4), pady=4)

        # Подвид: Теги (Обложка слева + Поля справа)
        self._lib_tags_frame = ctk.CTkFrame(sec_lib, fg_color="transparent")
        self._lib_tags_frame.grid_columnconfigure(0, weight=0, minsize=356)
        self._lib_tags_frame.grid_columnconfigure(1, weight=1)
        self._lib_tags_frame.grid_rowconfigure(0, weight=1)

        self._build_cover_card(self._lib_tags_frame)
        tags_right = ctk.CTkFrame(
            self._lib_tags_frame,
            corner_radius=12,
            fg_color="#242429",
            border_width=1,
            border_color="#32323c",
        )
        tags_right.grid(row=0, column=1, padx=(8, 18), pady=(0, 18), sticky="nsew")
        self._build_basic_tab(tags_right)

        # Подвид: Текст и описание
        self._lib_lyrics_frame = ctk.CTkFrame(sec_lib, fg_color="transparent")
        self._build_desc_tab(self._lib_lyrics_frame)

        # --- Секция 2: AI-конфиг ---
        sec_ai = ctk.CTkFrame(ws, fg_color="transparent")
        self._section_frames["ai"] = sec_ai
        self._build_ai_tab(sec_ai)

        # --- Секция 3: Автоматический режим (встроенная вкладка без отдельного окна!) ---
        sec_auto = ctk.CTkFrame(ws, fg_color="transparent")
        self._section_frames["auto"] = sec_auto
        self._build_auto_tab(sec_auto)

        # --- Секция 4: О программе ---
        sec_about = ctk.CTkFrame(ws, fg_color="transparent")
        self._section_frames["about"] = sec_about
        self._build_about_tab(sec_about)

    def _build_cover_card(self, parent: ctk.CTkFrame) -> None:
        panel = ctk.CTkFrame(
            parent,
            corner_radius=12,
            fg_color="#242429",
            border_width=1,
            border_color="#32323c",
        )
        panel.grid(row=0, column=0, padx=(18, 8), pady=(0, 18), sticky="new")
        panel.grid_columnconfigure(0, weight=1)

        self.file_label = ctk.CTkLabel(
            panel,
            text=self.tr("no_file"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=15, weight="bold"),
            wraplength=300,
            justify="center",
        )
        self.file_label.grid(row=0, column=0, padx=16, pady=(18, 4))

        self.tech_info_label = ctk.CTkLabel(
            panel,
            text=self.tr("open_hint"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=12),
            text_color="#a1a1aa",
        )
        self.tech_info_label.grid(row=1, column=0, padx=16, pady=(0, 14))

        preview_w, preview_h = 300, 300
        cover_frame = ctk.CTkFrame(
            panel,
            width=preview_w,
            height=preview_h,
            corner_radius=12,
            fg_color="#1f1f23",
        )
        cover_frame.grid(row=2, column=0, padx=20, pady=(0, 10))
        cover_frame.grid_propagate(False)

        self.cover_label = ctk.CTkLabel(
            cover_frame,
            text=self.tr("no_cover"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14),
            text_color="#a1a1aa",
        )
        self.cover_label.place(relx=0.5, rely=0.5, anchor="center")

        self.cover_meta_label = ctk.CTkLabel(
            panel,
            text="",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=12),
            text_color="#a1a1aa",
        )
        self.cover_meta_label.grid(row=3, column=0, padx=16, pady=(0, 12))

        btn_box = ctk.CTkFrame(panel, fg_color="transparent")
        btn_box.grid(row=4, column=0, padx=20, pady=(0, 10), sticky="ew")
        btn_box.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_box,
            text=self.tr("load_cover"),
            height=42,
            corner_radius=9,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14, weight="bold"),
            command=self.load_custom_cover,
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        ctk.CTkButton(
            btn_box,
            text=self.tr("export_cover"),
            height=36,
            corner_radius=8,
            fg_color="#3f3f46",
            hover_color="#52525b",
            text_color="#f4f4f5",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=13),
            command=self.export_cover,
        ).grid(row=1, column=0, sticky="ew", padx=(0, 5))

        ctk.CTkButton(
            btn_box,
            text=self.tr("delete_cover"),
            height=36,
            corner_radius=8,
            fg_color="#3f3f46",
            hover_color="#7f1d1d",
            text_color="#f4f4f5",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=13),
            command=self.clear_cover,
        ).grid(row=1, column=1, sticky="ew", padx=(5, 0))

        self.dirty_badge = ctk.CTkLabel(
            panel,
            text="",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=12, weight="bold"),
            text_color="#f59e0b",
        )
        self.dirty_badge.grid(row=5, column=0, padx=16, pady=(6, 16))

    def _build_basic_tab(self, parent: ctk.CTkFrame) -> None:
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent", scrollbar_button_color="#3f3f46")
        scroll.pack(fill="both", expand=True, padx=10, pady=10)
        scroll.grid_columnconfigure((0, 1), weight=1)

        layout_rows = [
            (("title", self.tr("field_title")), None),
            (("artist", self.tr("field_artist")), ("album_artist", self.tr("field_album_artist"))),
            (("album", self.tr("field_album")), ("year", self.tr("field_year"))),
            (("genre", self.tr("field_genre")), ("language", self.tr("field_language"))),
            (("track_number", self.tr("field_track_number")), ("disc_number", self.tr("field_disc_number"))),
            (("composer", self.tr("field_composer")), ("bpm", self.tr("field_bpm"))),
            (("publisher", self.tr("field_publisher")), ("mood", self.tr("field_mood"))),
            (("subtitle", self.tr("field_subtitle")), None),
        ]

        for r_idx, (left_item, right_item) in enumerate(layout_rows):
            key, label = left_item
            span = 2 if right_item is None else 1
            self._add_entry(scroll, key, label, row=r_idx, col=0, columnspan=span)
            if right_item is not None:
                rkey, rlabel = right_item
                self._add_entry(scroll, rkey, rlabel, row=r_idx, col=1, columnspan=1)

    def _add_entry(
        self,
        parent: ctk.CTkBaseClass,
        key: str,
        label: str,
        row: int,
        col: int,
        columnspan: int = 1,
    ) -> None:
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=row, column=col, columnspan=columnspan, padx=12, pady=12, sticky="ew")

        ctk.CTkLabel(
            box,
            text=label,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14),
            text_color="#d4d4d8",
        ).pack(anchor="w", pady=(0, 4))

        entry = ctk.CTkEntry(
            box,
            height=44,
            corner_radius=9,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=15),
        )
        entry.pack(fill="x")
        entry.bind("<KeyRelease>", lambda _e: self._mark_dirty())
        self.fields[key] = entry

    def _build_desc_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(1, weight=1)
        parent.grid_rowconfigure(3, weight=2)

        ctk.CTkLabel(
            parent,
            text=self.tr("desc_label"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14, weight="bold"),
        ).grid(row=0, column=0, padx=16, pady=(12, 6), sticky="w")

        self.description_box = ctk.CTkTextbox(
            parent,
            corner_radius=10,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14),
            wrap="word",
        )
        self.description_box.grid(row=1, column=0, padx=16, pady=(0, 14), sticky="nsew")
        self.description_box.bind("<KeyRelease>", lambda _e: self._mark_dirty())

        ctk.CTkLabel(
            parent,
            text=self.tr("lyrics_label"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14, weight="bold"),
        ).grid(row=2, column=0, padx=16, pady=(0, 6), sticky="w")

        self.lyrics_box = ctk.CTkTextbox(
            parent,
            corner_radius=10,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14),
            wrap="word",
        )
        self.lyrics_box.grid(row=3, column=0, padx=16, pady=(0, 14), sticky="nsew")
        self.lyrics_box.bind("<KeyRelease>", lambda _e: self._mark_dirty())

    def _build_ai_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(2, weight=1)

        top_bar = ctk.CTkFrame(parent, fg_color="transparent")
        top_bar.grid(row=0, column=0, padx=16, pady=(14, 8), sticky="ew")

        ctk.CTkButton(
            top_bar,
            text=self.tr("ai_apply"),
            height=38,
            corner_radius=9,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=13, weight="bold"),
            command=self.apply_ai_config_from_text,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            top_bar,
            text=self.tr("ai_load_file"),
            height=38,
            corner_radius=9,
            fg_color="#2e2e35",
            hover_color="#3f3f46",
            text_color="#f4f4f5",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=13),
            command=self.load_ai_config_file,
        ).pack(side="left", padx=(0, 8))

        self.online_fetch_btn = ctk.CTkButton(
            top_bar,
            text=self.tr("online_fetch_btn"),
            height=38,
            corner_radius=9,
            fg_color="#2e2e35",
            hover_color="#3f3f46",
            text_color="#f4f4f5",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=13),
            command=self.fetch_online_for_current,
        )
        self.online_fetch_btn.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            top_bar,
            text=self.tr("ai_copy_prompt"),
            height=38,
            corner_radius=9,
            fg_color="#2e2e35",
            hover_color="#3f3f46",
            text_color="#f4f4f5",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=13),
            command=self.copy_ai_prompt,
        ).pack(side="right")

        ctk.CTkCheckBox(
            parent,
            text=self.tr("ai_merge"),
            variable=self.merge_ai_var,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=13),
            checkbox_width=18,
            checkbox_height=18,
        ).grid(row=1, column=0, padx=16, pady=(0, 8), sticky="w")

        self.ai_textbox = ctk.CTkTextbox(
            parent,
            corner_radius=10,
            font=ctk.CTkFont(family=MONO_FONT, size=13),
            wrap="word",
        )
        self.ai_textbox.grid(row=2, column=0, padx=16, pady=(0, 10), sticky="nsew")

        ctk.CTkLabel(
            parent,
            text=self.tr("ai_hint"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=12),
            text_color="#a1a1aa",
            justify="left",
            wraplength=900,
        ).grid(row=3, column=0, padx=16, pady=(0, 14), sticky="w")

    def _build_about_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(0, weight=1)

        card = ctk.CTkFrame(parent, corner_radius=14, fg_color="#27272a")
        card.grid(row=0, column=0, padx=24, pady=20, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        title_row = ctk.CTkFrame(card, fg_color="transparent")
        title_row.pack(anchor="w", padx=36, pady=(32, 14))

        ctk.CTkLabel(
            title_row,
            text=APP_TITLE,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=34, weight="bold"),
            text_color="#f4f4f5",
        ).pack(side="left")

        ctk.CTkLabel(
            title_row,
            text=f"   v{APP_VERSION}",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=20, weight="bold"),
            text_color="#60a5fa",
        ).pack(side="left", pady=(6, 0))

        ctk.CTkLabel(
            card,
            text=self.tr("about_desc"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=16),
            text_color="#e4e4e7",
            justify="left",
            wraplength=920,
        ).pack(anchor="w", padx=36, pady=(0, 26))

        ctk.CTkFrame(card, height=1, fg_color="#3f3f46").pack(fill="x", padx=36, pady=(0, 24))

        ctk.CTkLabel(
            card,
            text=self.tr("about_stack_title"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=19, weight="bold"),
            text_color="#f4f4f5",
        ).pack(anchor="w", padx=36, pady=(0, 12))

        for tech, desc in self.tr("about_stack"):
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(anchor="w", padx=36, pady=4)
            ctk.CTkLabel(
                row,
                text=f"•  {tech}",
                font=ctk.CTkFont(family=DEFAULT_FONT, size=15, weight="bold"),
                text_color="#f4f4f5",
                width=165,
                anchor="w",
            ).pack(side="left")
            ctk.CTkLabel(
                row,
                text=f"—  {desc}",
                font=ctk.CTkFont(family=DEFAULT_FONT, size=15),
                text_color="#d4d4d8",
                anchor="w",
            ).pack(side="left")

        ctk.CTkFrame(card, height=1, fg_color="#3f3f46").pack(fill="x", padx=36, pady=(24, 22))

        ctk.CTkLabel(
            card,
            text=self.tr("about_author_title"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=19, weight="bold"),
            text_color="#f4f4f5",
        ).pack(anchor="w", padx=36, pady=(0, 10))

        author_row = ctk.CTkFrame(card, fg_color="transparent")
        author_row.pack(anchor="w", padx=36, pady=(0, 6))
        ctk.CTkLabel(
            author_row,
            text=self.tr("about_author_label"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=16),
            text_color="#d4d4d8",
        ).pack(side="left")
        ctk.CTkLabel(
            author_row,
            text=AUTHOR_INFO["name"],
            font=ctk.CTkFont(family=DEFAULT_FONT, size=17, weight="bold"),
            text_color="#60a5fa",
        ).pack(side="left")

        ctk.CTkLabel(
            card,
            text=self.tr("about_ai_credit"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=15),
            text_color="#d4d4d8",
        ).pack(anchor="w", padx=36, pady=(0, 20))

        links_frame = ctk.CTkFrame(card, fg_color="transparent")
        links_frame.pack(anchor="w", padx=36, pady=(0, 24))

        link_defs = [
            ("GitHub", AUTHOR_INFO.get("github", "").strip(), False),
            ("Telegram", AUTHOR_INFO.get("telegram", "").strip(), False),
            ("Email", AUTHOR_INFO.get("email", "").strip(), True),
        ]
        for label, value, is_email in link_defs:
            if not value:
                continue
            url = f"mailto:{value}" if is_email and not value.startswith("mailto:") else value
            ctk.CTkButton(
                links_frame,
                text=label,
                height=38,
                width=130,
                corner_radius=9,
                font=ctk.CTkFont(family=DEFAULT_FONT, size=14, weight="bold"),
                command=lambda u=url: webbrowser.open(u),
            ).pack(side="left", padx=(0, 12))

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, corner_radius=0, fg_color="#18181b", height=62)
        footer.grid(row=1, column=1, columnspan=2, sticky="ew")
        footer.grid_columnconfigure(1, weight=1)

        opts = ctk.CTkFrame(footer, fg_color="transparent")
        opts.grid(row=0, column=0, padx=(16, 12), pady=11, sticky="w")

        ctk.CTkOptionMenu(
            opts,
            values=["ID3v2.3", "ID3v2.4"],
            variable=self.id3_version_var,
            width=116,
            height=36,
            corner_radius=9,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=13, weight="bold"),
        ).pack(side="left")

        save_btns = ctk.CTkFrame(footer, fg_color="transparent")
        save_btns.grid(row=0, column=2, padx=(0, 18), pady=11, sticky="e")

        save_as_btn = ctk.CTkButton(
            save_btns,
            text=self.tr("save_as_btn"),
            width=165,
            height=38,
            corner_radius=9,
            fg_color="#2e2e35",
            hover_color="#3f3f46",
            text_color="#f4f4f5",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=13, weight="bold"),
            command=self.save_tags_as,
        )
        save_as_btn.pack(side="left", padx=(0, 10))
        HoverTooltip(save_as_btn, "Ctrl+Shift+S")

        save_btn = ctk.CTkButton(
            save_btns,
            text=self.tr("save_btn"),
            width=185,
            height=38,
            corner_radius=9,
            font=ctk.CTkFont(family=DEFAULT_FONT, size=13, weight="bold"),
            command=self.save_tags,
        )
        save_btn.pack(side="left")
        HoverTooltip(save_btn, "Ctrl+S")

    # ---------------------------- Статус / dirty ----------------------------

    def _set_status_key(self, key: str, **kwargs: Any) -> None:
        self._last_status_key = (key, kwargs)

    def _mark_dirty(self) -> None:
        if self._loading or self.current_file is None:
            return
        if not self._dirty:
            self._dirty = True
            self.dirty_badge.configure(text=self.tr("dirty_badge"))

    def _clear_dirty(self) -> None:
        self._dirty = False
        self.dirty_badge.configure(text="")

    def _confirm_discard_if_dirty(self) -> bool:
        if not self._dirty or self.current_file is None:
            return True
        answer = messagebox.askyesnocancel(
            APP_TITLE,
            self.tr("msg_dirty", name=self.current_file.name),
        )
        if answer is None:
            return False
        if answer is True:
            return self.save_tags(allow_auto_next=False)
        self._clear_dirty()
        return True

    # ---------------------------- Библиотека ----------------------------

    def open_mp3_file(self) -> None:
        if not self._confirm_discard_if_dirty():
            return
        path_str = filedialog.askopenfilename(
            title=self.tr("dlg_open_mp3"),
            filetypes=[(self.tr("ft_mp3"), "*.mp3"), (self.tr("ft_all"), "*.*")],
        )
        if not path_str:
            return
        path = Path(path_str)
        self.folder_files = [path]
        self.file_statuses = {path: probe_mp3_status(path)}
        self.search_var.set("")
        self._apply_library_filter(select_path=path)
        self.load_mp3(path)

    def open_folder(self) -> None:
        if not self._confirm_discard_if_dirty():
            return
        folder = filedialog.askdirectory(title=self.tr("dlg_open_folder"))
        if not folder:
            return
        root = Path(folder)
        files = sorted(root.glob("*.mp3"), key=lambda p: p.name.lower())
        if not files:
            if messagebox.askyesno(APP_TITLE, self.tr("msg_search_subfolders")):
                files = sorted(root.rglob("*.mp3"), key=lambda p: str(p).lower())
        if not files:
            messagebox.showinfo(APP_TITLE, self.tr("msg_no_mp3_in_folder"))
            return

        self.folder_files = files
        self.file_statuses = {p: probe_mp3_status(p) for p in files}
        self.search_var.set("")
        self._apply_library_filter(select_path=files[0])
        self.load_mp3(files[0])
        self._set_status_key("status_folder_opened", n=len(files))

    def _apply_library_filter(self, select_path: Optional[Path] = None) -> None:
        query = self.search_var.get().strip().lower()
        if query:
            self.filtered_files = [p for p in self.folder_files if query in p.name.lower()]
        else:
            self.filtered_files = list(self.folder_files)

        self.track_listbox.delete(0, tk.END)
        for p in self.filtered_files:
            icon = self.file_statuses.get(p, "○")
            self.track_listbox.insert(tk.END, f" {icon}  {p.name}")

        total = len(self.folder_files)
        shown = len(self.filtered_files)
        if total == shown:
            self.lib_count_label.configure(text=self.tr("tracks_count", n=total))
        else:
            self.lib_count_label.configure(text=self.tr("tracks_filtered", shown=shown, total=total))

        target = select_path or self.current_file
        if target in self.filtered_files:
            idx = self.filtered_files.index(target)
            self.track_listbox.selection_clear(0, tk.END)
            self.track_listbox.selection_set(idx)
            self.track_listbox.see(idx)

    def _on_listbox_select(self, _event: Any) -> None:
        sel = self.track_listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self.filtered_files):
            selected = self.filtered_files[idx]
            if selected == self.current_file:
                return
            if not self._confirm_discard_if_dirty():
                if self.current_file in self.filtered_files:
                    cur_idx = self.filtered_files.index(self.current_file)
                    self.track_listbox.selection_clear(0, tk.END)
                    self.track_listbox.selection_set(cur_idx)
                return
            self.load_mp3(selected)

    def select_adjacent_track(self, delta: int) -> None:
        if not self.filtered_files:
            return
        if not self._confirm_discard_if_dirty():
            return
        if self.current_file in self.filtered_files:
            cur_idx = self.filtered_files.index(self.current_file)
            new_idx = (cur_idx + delta) % len(self.filtered_files)
        else:
            new_idx = 0
        target = self.filtered_files[new_idx]
        self.track_listbox.selection_clear(0, tk.END)
        self.track_listbox.selection_set(new_idx)
        self.track_listbox.see(new_idx)
        self.load_mp3(target)

    # ---------------------------- Чтение MP3 ----------------------------

    def load_mp3(self, path: Path) -> None:
        try:
            audio = MP3(str(path))
            tags = audio.tags if audio.tags is not None else ID3()
        except ID3NoHeaderError:
            audio = MP3(str(path))
            tags = ID3()
        except Exception as exc:
            messagebox.showerror(APP_TITLE, self.tr("msg_read_err", err=exc))
            return

        self._loading = True
        try:
            self.current_file = path
            self.cover_modified = False
            self._current_synced_lrc = ""
            self.file_label.configure(text=path.name)

            info_parts = []
            if audio.info:
                info_parts.append(format_duration(audio.info.length))
                info_parts.append(f"{int(audio.info.bitrate / 1000)} kbps")
                info_parts.append(f"{audio.info.sample_rate} Hz")
            size_mb = path.stat().st_size / (1024 * 1024)
            info_parts.append(f"{size_mb:.1f} MB")
            self._tech_info_text = " • ".join(info_parts)
            self.tech_info_label.configure(text=self._tech_info_text)

            year_val = _first_text(tags, "TDRC") or _first_text(tags, "TYER")
            mapping = {
                "title": _first_text(tags, "TIT2"),
                "artist": _first_text(tags, "TPE1"),
                "album": _first_text(tags, "TALB"),
                "album_artist": _first_text(tags, "TPE2"),
                "year": year_val,
                "genre": _first_text(tags, "TCON"),
                "track_number": _first_text(tags, "TRCK"),
                "disc_number": _first_text(tags, "TPOS"),
                "composer": _first_text(tags, "TCOM"),
                "bpm": _first_text(tags, "TBPM"),
                "publisher": _first_text(tags, "TPUB"),
                "language": _first_text(tags, "TLAN"),
                "mood": _first_text(tags, "TMOO"),
                "subtitle": _first_text(tags, "TIT3"),
            }
            for key, value in mapping.items():
                entry = self.fields.get(key)
                if entry is not None:
                    entry.delete(0, tk.END)
                    entry.insert(0, value)

            comm_text = ""
            comm_frames = tags.getall("COMM")
            if comm_frames:
                comm_text = "\n".join(str(t) for t in comm_frames[0].text).strip()
            self.description_box.delete("1.0", tk.END)
            self.description_box.insert("1.0", comm_text)

            lyrics_text = ""
            uslt_frames = tags.getall("USLT")
            if uslt_frames:
                lyrics_text = str(uslt_frames[0].text).strip()
            self.lyrics_box.delete("1.0", tk.END)
            self.lyrics_box.insert("1.0", lyrics_text)

            apic_frames = tags.getall("APIC")
            if apic_frames:
                best = next((f for f in apic_frames if f.type == 3), apic_frames[0])
                self.cover_bytes = bytes(best.data)
                self.cover_mime = best.mime or "image/jpeg"
                self._render_cover_preview(self.cover_bytes)
            else:
                self.cover_bytes = None
                self.cover_mime = "image/jpeg"
                self._render_cover_preview(None)

            self._clear_dirty()
            if path in self.filtered_files:
                idx = self.filtered_files.index(path)
                self.track_listbox.selection_clear(0, tk.END)
                self.track_listbox.selection_set(idx)
                self.track_listbox.see(idx)
                self._set_status_key("status_track", idx=idx + 1, total=len(self.filtered_files), name=path.name)
            else:
                self._set_status_key("status_opened", name=path.name)
        finally:
            self._loading = False

    # ---------------------------- Обложка ----------------------------

    def _render_cover_preview(self, data: Optional[bytes]) -> None:
        if not data:
            self.cover_preview_ctk = None
            self.cover_label.configure(image="", text=self.tr("no_cover"))
            self._cover_meta_text = ""
            self.cover_meta_label.configure(text="")
            return

        try:
            with Image.open(io.BytesIO(data)) as img:
                w, h = img.size
                fmt = img.format or "IMG"
                display_img = ImageOps.fit(
                    img.convert("RGB"),
                    COVER_PREVIEW_SIZE,
                    method=Image.Resampling.LANCZOS,
                )
            self.cover_preview_ctk = ctk.CTkImage(
                light_image=display_img,
                dark_image=display_img,
                size=COVER_PREVIEW_SIZE,
            )
            self.cover_label.configure(image=self.cover_preview_ctk, text="")
            kb = len(data) / 1024
            self._cover_meta_text = f"{w}×{h} px • {fmt} • {kb:.0f} KB"
            self.cover_meta_label.configure(text=self._cover_meta_text)
        except Exception:
            self.cover_label.configure(image="", text=self.tr("cover_error_display"))
            self.cover_meta_label.configure(text="")

    def load_custom_cover(self, explicit_path: Optional[Path] = None) -> None:
        if explicit_path is None:
            path_str = filedialog.askopenfilename(
                title=self.tr("dlg_open_cover"),
                filetypes=[
                    (self.tr("ft_images"), "*.jpg *.jpeg *.png *.webp *.bmp"),
                    (self.tr("ft_all"), "*.*"),
                ],
            )
            if not path_str:
                return
            path = Path(path_str)
        else:
            path = explicit_path

        try:
            raw = path.read_bytes()
            processed, mime, _size = process_cover_image(raw, make_square=True, max_size=1000)
            self.cover_bytes = processed
            self.cover_mime = mime
            self.cover_modified = True
            self._render_cover_preview(self.cover_bytes)
            self._mark_dirty()
            self._set_status_key("status_cover_loaded", name=path.name)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, self.tr("msg_cover_err", err=exc))

    def export_cover(self) -> None:
        if not self.cover_bytes:
            messagebox.showinfo(APP_TITLE, self.tr("msg_no_cover_export"))
            return
        default_name = f"{self.current_file.stem}_cover.jpg" if self.current_file else "cover.jpg"
        save_path = filedialog.asksaveasfilename(
            title=self.tr("dlg_export_cover"),
            initialfile=default_name,
            defaultextension=".jpg",
            filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png")],
        )
        if not save_path:
            return
        try:
            with Image.open(io.BytesIO(self.cover_bytes)) as img:
                ext = Path(save_path).suffix.lower()
                if ext == ".png":
                    img.save(save_path, format="PNG")
                else:
                    img.convert("RGB").save(save_path, format="JPEG", quality=95)
            self._set_status_key("status_cover_exported", name=Path(save_path).name)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, self.tr("msg_cover_export_err", err=exc))

    def clear_cover(self) -> None:
        self.cover_bytes = None
        self.cover_modified = True
        self._render_cover_preview(None)
        self._mark_dirty()
        self._set_status_key("status_cover_cleared")

    # ---------------------------- AI-конфиг ----------------------------

    def copy_ai_prompt(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.tr("ai_prompt"))
        self._set_status_key("status_prompt_copied")

    def load_ai_config_file(self) -> None:
        path_str = filedialog.askopenfilename(
            title=self.tr("dlg_open_json"),
            filetypes=[
                (self.tr("ft_json"), "*.json"),
                (self.tr("ft_text"), "*.txt"),
                (self.tr("ft_all"), "*.*"),
            ],
        )
        if not path_str:
            return
        cfg_path = Path(path_str)
        try:
            raw_text = cfg_path.read_text(encoding="utf-8-sig")
            self.ai_textbox.delete("1.0", tk.END)
            self.ai_textbox.insert("1.0", raw_text)
            self._apply_ai_raw_text(raw_text, base_dir=cfg_path.parent)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, self.tr("msg_json_load_err", err=exc))

    def apply_ai_config_from_text(self) -> None:
        raw_text = self.ai_textbox.get("1.0", tk.END).strip()
        base_dir = self.current_file.parent if self.current_file else None
        self._apply_ai_raw_text(raw_text, base_dir=base_dir)

    def _apply_batch_ai_list(self, items: list[Any]) -> None:
        if not self.folder_files:
            messagebox.showinfo(APP_TITLE, self.tr("batch_ai_need_folder"))
            return

        use_v23 = self.id3_version_var.get() == "ID3v2.3"
        encoding = Encoding.UTF16 if use_v23 else Encoding.UTF8
        v2_version = 3 if use_v23 else 4
        merge_only_nonempty = self.merge_ai_var.get()

        by_name = {f.name.lower(): f for f in self.folder_files}
        by_stem = {f.stem.lower(): f for f in self.folder_files}

        text_frames = {
            "title": ("TIT2", TIT2),
            "artist": ("TPE1", TPE1),
            "album_artist": ("TPE2", TPE2),
            "album": ("TALB", TALB),
            "genre": ("TCON", TCON),
            "language": ("TLAN", TLAN),
            "track_number": ("TRCK", TRCK),
            "disc_number": ("TPOS", TPOS),
            "composer": ("TCOM", TCOM),
            "bpm": ("TBPM", TBPM),
            "publisher": ("TPUB", TPUB),
            "mood": ("TMOO", TMOO),
            "subtitle": ("TIT3", TIT3),
        }

        updated = 0
        missing = 0
        for raw_item in items:
            if not isinstance(raw_item, dict):
                missing += 1
                continue
            fname = str(raw_item.get("filename") or raw_item.get("file") or "").strip()
            if not fname:
                missing += 1
                continue
            target = by_name.get(Path(fname).name.lower()) or by_stem.get(Path(fname).stem.lower())
            if not target or not target.exists():
                missing += 1
                continue

            normalized = normalize_ai_config(raw_item)
            try:
                try:
                    tags = ID3(str(target))
                except ID3NoHeaderError:
                    tags = ID3()

                for key, (fid, fcls) in text_frames.items():
                    if key in normalized:
                        val = normalized[key]
                        if merge_only_nonempty and not val:
                            continue
                        tags.delall(fid)
                        if val:
                            tags.add(fcls(encoding=encoding, text=val))

                if "year" in normalized:
                    yr = normalized["year"]
                    if not (merge_only_nonempty and not yr):
                        tags.delall("TDRC")
                        tags.delall("TYER")
                        if yr:
                            if use_v23:
                                tags.add(TYER(encoding=encoding, text=yr))
                            else:
                                tags.add(TDRC(encoding=encoding, text=yr))

                desc_val = normalized.get("description", None)
                if desc_val is None and "comment" in raw_item:
                    desc_val = str(raw_item.get("comment") or "").strip()
                if desc_val is not None and not (merge_only_nonempty and not desc_val):
                    tags.delall("COMM")
                    if desc_val:
                        tags.add(COMM(encoding=encoding, lang="eng", desc="", text=desc_val))

                if "lyrics" in normalized:
                    lyr = normalized["lyrics"]
                    if not (merge_only_nonempty and not lyr):
                        tags.delall("USLT")
                        if lyr:
                            tags.add(USLT(encoding=encoding, lang="eng", desc="", text=lyr))

                tags.save(str(target), v2_version=v2_version)
                self.file_statuses[target] = probe_mp3_status(target)
                updated += 1
            except Exception:
                missing += 1

        self._apply_library_filter(select_path=self.current_file or (self.folder_files[0] if self.folder_files else None))
        if self.current_file and self.current_file.exists():
            self.load_mp3(self.current_file)
        messagebox.showinfo(
            APP_TITLE,
            self.tr("batch_ai_apply_done", updated=updated, total=len(items), missing=missing),
        )

    def _apply_ai_raw_text(self, raw_text: str, base_dir: Optional[Path] = None) -> None:
        try:
            parsed = extract_json_any(raw_text)
        except Exception as exc:
            messagebox.showerror(APP_TITLE, self.tr("msg_json_parse_err", err=exc))
            return

        if isinstance(parsed, list):
            self._apply_batch_ai_list(parsed)
            return

        normalized = normalize_ai_config(parsed)

        if not normalized:
            messagebox.showwarning(APP_TITLE, self.tr("msg_json_empty"))
            return

        merge_only_nonempty = self.merge_ai_var.get()
        applied_count = 0

        for key, entry in self.fields.items():
            if key in normalized:
                val = normalized[key]
                if merge_only_nonempty and not val:
                    continue
                entry.delete(0, tk.END)
                entry.insert(0, val)
                applied_count += 1

        if "description" in normalized:
            desc = normalized["description"]
            if not (merge_only_nonempty and not desc):
                self.description_box.delete("1.0", tk.END)
                self.description_box.insert("1.0", desc)
                applied_count += 1

        if "lyrics" in normalized:
            lyr = normalized["lyrics"]
            if not (merge_only_nonempty and not lyr):
                self.lyrics_box.delete("1.0", tk.END)
                self.lyrics_box.insert("1.0", lyr)
                applied_count += 1

        cover_path_str = normalized.get("cover_path", "").strip()
        if cover_path_str:
            candidate = Path(cover_path_str)
            if not candidate.is_absolute() and base_dir is not None:
                candidate = base_dir / candidate
            if candidate.exists() and candidate.is_file():
                self.load_custom_cover(explicit_path=candidate)
                applied_count += 1
            else:
                messagebox.showwarning(APP_TITLE, self.tr("msg_cover_not_found", path=candidate))

        if applied_count > 0:
            self._mark_dirty()
        self._switch_section("library"); self._switch_lib_subview("tags")
        self._set_status_key("status_ai_applied", n=applied_count)

    # ---------------------------- Сохранение ----------------------------

    def _write_tags_to_path(self, target_path: Path) -> dict[str, str]:
        use_v23 = self.id3_version_var.get() == "ID3v2.3"
        encoding = Encoding.UTF16 if use_v23 else Encoding.UTF8
        v2_version = 3 if use_v23 else 4

        try:
            tags = ID3(str(target_path))
        except ID3NoHeaderError:
            tags = ID3()

        def set_text_frame(frame_id: str, frame_cls: Any, value: str) -> None:
            tags.delall(frame_id)
            if value:
                tags.add(frame_cls(encoding=encoding, text=value))

        vals = {k: e.get().strip() for k, e in self.fields.items()}

        set_text_frame("TIT2", TIT2, vals["title"])
        set_text_frame("TPE1", TPE1, vals["artist"])
        set_text_frame("TALB", TALB, vals["album"])
        set_text_frame("TPE2", TPE2, vals["album_artist"])
        set_text_frame("TCON", TCON, vals["genre"])
        set_text_frame("TRCK", TRCK, vals["track_number"])
        set_text_frame("TPOS", TPOS, vals["disc_number"])
        set_text_frame("TCOM", TCOM, vals["composer"])
        set_text_frame("TBPM", TBPM, vals["bpm"])
        set_text_frame("TPUB", TPUB, vals["publisher"])
        set_text_frame("TLAN", TLAN, vals["language"])
        set_text_frame("TMOO", TMOO, vals["mood"])
        set_text_frame("TIT3", TIT3, vals["subtitle"])

        year = vals["year"]
        tags.delall("TDRC")
        tags.delall("TYER")
        if year:
            if use_v23:
                year_4 = re.match(r"\d{4}", year)
                if year_4:
                    tags.add(TYER(encoding=encoding, text=year_4.group(0)))
            else:
                tags.add(TDRC(encoding=encoding, text=year))

        desc = self.description_box.get("1.0", tk.END).strip()
        tags.delall("COMM")
        if desc:
            tags.add(COMM(encoding=encoding, lang="eng", desc="", text=desc))

        lyrics = self.lyrics_box.get("1.0", tk.END).strip()
        tags.delall("USLT")
        if lyrics:
            tags.add(USLT(encoding=encoding, lang="eng", desc="", text=lyrics))

        if self.cover_modified:
            tags.delall("APIC")
            if self.cover_bytes:
                tags.add(
                    APIC(
                        encoding=Encoding.LATIN1,
                        mime=self.cover_mime or "image/jpeg",
                        type=3,
                        desc="Cover",
                        data=self.cover_bytes,
                    )
                )

        tags.save(str(target_path), v2_version=v2_version)
        return vals

    def save_tags_as(self) -> bool:
        if self.current_file is None or not self.current_file.exists():
            messagebox.showinfo(APP_TITLE, self.tr("msg_open_first"))
            return False

        vals = {k: e.get().strip() for k, e in self.fields.items()}
        if vals["artist"] and vals["title"]:
            suggested = f"{sanitize_filename(vals['artist'] + ' - ' + vals['title'])}.mp3"
        elif vals["title"]:
            suggested = f"{sanitize_filename(vals['title'])}.mp3"
        else:
            suggested = f"{self.current_file.stem}_tagged.mp3"

        dest_str = filedialog.asksaveasfilename(
            title=self.tr("dlg_save_as"),
            initialdir=str(self.current_file.parent),
            initialfile=suggested,
            defaultextension=".mp3",
            filetypes=[(self.tr("ft_mp3"), "*.mp3"), (self.tr("ft_all"), "*.*")],
        )
        if not dest_str:
            return False

        dest = Path(dest_str)
        try:
            if dest.resolve() != self.current_file.resolve():
                shutil.copy2(self.current_file, dest)
            self._write_tags_to_path(dest)
            if self._current_synced_lrc:
                write_lrc_file(dest, self._current_synced_lrc)
            self.cover_modified = False
            self._clear_dirty()
            self._set_status_key("status_saved_as", name=dest.name)
            return True
        except Exception as exc:
            messagebox.showerror(APP_TITLE, self.tr("msg_save_as_err", err=exc))
            return False

    def save_tags(self, allow_auto_next: bool = True) -> bool:
        if self.current_file is None or not self.current_file.exists():
            messagebox.showinfo(APP_TITLE, self.tr("msg_open_first"))
            return False

        path = self.current_file
        try:
            vals = self._write_tags_to_path(path)
            self.cover_modified = False
            self._clear_dirty()

            new_path = path
            if self.rename_var.get() and (vals["artist"] or vals["title"]):
                if vals["artist"] and vals["title"]:
                    stem = f"{vals['artist']} - {vals['title']}"
                else:
                    stem = vals["title"] or vals["artist"]
                target = path.with_name(f"{sanitize_filename(stem)}.mp3")
                if target != path:
                    if target.exists():
                        messagebox.showwarning(APP_TITLE, self.tr("msg_rename_exists", name=target.name))
                    else:
                        path.rename(target)
                        new_path = target
                        self.folder_files = [new_path if p == path else p for p in self.folder_files]
                        self.file_statuses.pop(path, None)
                        self.current_file = new_path
                        self.file_label.configure(text=new_path.name)

            if self._current_synced_lrc:
                write_lrc_file(new_path, self._current_synced_lrc)
            self.file_statuses[new_path] = probe_mp3_status(new_path)
            self._apply_library_filter(select_path=new_path)
            self._set_status_key("status_saved", ver=self.id3_version_var.get(), name=new_path.name)

            if allow_auto_next and self.auto_next_var.get() and len(self.filtered_files) > 1:
                cur_idx = self.filtered_files.index(new_path) if new_path in self.filtered_files else -1
                if cur_idx != -1 and cur_idx + 1 < len(self.filtered_files):
                    self.after(80, lambda: self.select_adjacent_track(1))
            return True
        except Exception as exc:
            messagebox.showerror(APP_TITLE, self.tr("msg_save_err", err=exc))
            return False


    # ---------------------------- Онлайн-поиск (iTunes + LRCLIB) ----------------------------

    def fetch_online_for_current(self) -> None:
        if self.current_file is None and not self.fields["title"].get().strip():
            messagebox.showinfo(APP_TITLE, self.tr("online_no_query"))
            return

        cur_artist = self.fields["artist"].get().strip()
        cur_title = self.fields["title"].get().strip()
        cur_album = self.fields["album"].get().strip()
        if (not cur_artist or not cur_title) and self.current_file is not None:
            pa, pt = parse_artist_title_from_filename(self.current_file.stem)
            cur_artist = cur_artist or pa
            cur_title = cur_title or pt

        query = f"{cur_artist} {cur_title}".strip()
        if not query:
            messagebox.showinfo(APP_TITLE, self.tr("online_no_query"))
            return

        duration = 0.0
        if self.current_file is not None:
            try:
                audio = MP3(str(self.current_file))
                if audio.info:
                    duration = float(audio.info.length)
            except Exception:
                pass

        if hasattr(self, "online_fetch_btn"):
            self.online_fetch_btn.configure(state="disabled", text=self.tr("online_searching"))

        def worker() -> None:
            meta = fetch_itunes_metadata(query, artist_hint=cur_artist, title_hint=cur_title)
            s_artist = (meta or {}).get("artist") or cur_artist
            s_title = (meta or {}).get("title") or cur_title
            s_album = (meta or {}).get("album") or cur_album
            s_dur = (meta or {}).get("duration") or duration
            cover_raw = None
            if meta and meta.get("cover_url"):
                cover_raw = download_bytes(meta["cover_url"])
            lyr = fetch_lrclib_lyrics(s_artist, s_title, album=s_album, duration=s_dur)
            self.after(0, lambda: self._apply_online_result(query, meta, cover_raw, lyr))

        threading.Thread(target=worker, daemon=True).start()

    def _apply_online_result(
        self,
        query: str,
        meta: Optional[dict[str, Any]],
        cover_raw: Optional[bytes],
        lyr: dict[str, str],
    ) -> None:
        if hasattr(self, "online_fetch_btn") and self.online_fetch_btn.winfo_exists():
            self.online_fetch_btn.configure(state="normal", text=self.tr("online_fetch_btn"))

        has_meta = bool(meta)
        has_cover = bool(cover_raw)
        has_plain = bool(lyr.get("plain"))
        has_synced = bool(lyr.get("synced"))

        if not (has_meta or has_cover or has_plain or has_synced):
            messagebox.showinfo(APP_TITLE, self.tr("online_not_found", q=query))
            return

        if meta:
            for key in ("title", "artist", "album", "album_artist", "year", "genre", "track_number", "disc_number"):
                val = str(meta.get(key, "")).strip()
                if val and key in self.fields:
                    self.fields[key].delete(0, tk.END)
                    self.fields[key].insert(0, val)

        if cover_raw:
            try:
                processed, mime, _size = process_cover_image(cover_raw, make_square=True, max_size=1000)
                self.cover_bytes = processed
                self.cover_mime = mime
                self.cover_modified = True
                self._render_cover_preview(self.cover_bytes)
            except Exception:
                has_cover = False

        if has_plain:
            self.lyrics_box.delete("1.0", tk.END)
            self.lyrics_box.insert("1.0", lyr["plain"])

        if has_synced:
            self._current_synced_lrc = lyr["synced"]
            if not has_plain:
                plain_fallback = re.sub(r"\[\d{2}:\d{2}(?:\.\d{1,3})?\]\s*", "", lyr["synced"]).strip()
                self.lyrics_box.delete("1.0", tk.END)
                self.lyrics_box.insert("1.0", plain_fallback)

        self._mark_dirty()
        self._switch_section("library"); self._switch_lib_subview("tags")
        yes, no = self.tr("yes_short"), self.tr("no_short")
        messagebox.showinfo(
            APP_TITLE,
            self.tr(
                "online_done_msg",
                tags=yes if has_meta else no,
                cover=yes if has_cover else no,
                lyrics=yes if (has_plain or has_synced) else no,
                lrc=yes if has_synced else no,
            ),
        )

    def _fit_toplevel_to_workarea(self, win: tk.Misc) -> None:
        """Нативно разворачивает окно на весь экран без рамок (с учётом панели задач)."""
        try:
            win.wm_state("zoomed")
        except tk.TclError:
            pass
        win.after(60, lambda: win.wm_state("zoomed") if win.winfo_exists() else None)

    def _build_auto_tab(self, parent: ctk.CTkFrame) -> None:
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(2, weight=1)

        self._auto_stop_event = threading.Event()
        self._auto_running = False
        self._auto_prompt_text = ""

        self._auto_status_lbl = ctk.CTkLabel(
            parent,
            text=self.tr("batch_title"),
            font=ctk.CTkFont(family=DEFAULT_FONT, size=20, weight="bold"),
            anchor="w",
        )
        self._auto_status_lbl.grid(row=0, column=0, sticky="ew", padx=26, pady=(22, 10))

        self._auto_pbar = ctk.CTkProgressBar(parent, height=16, corner_radius=8)
        self._auto_pbar.set(0)
        self._auto_pbar.grid(row=1, column=0, sticky="ew", padx=26, pady=(0, 14))

        self._auto_log_box = ctk.CTkTextbox(
            parent,
            corner_radius=12,
            font=ctk.CTkFont(family=MONO_FONT, size=14),
            fg_color="#242429",
            border_width=1,
            border_color="#32323c",
            wrap="word",
        )
        self._auto_log_box.grid(row=2, column=0, sticky="nsew", padx=26, pady=(0, 16))
        inner_tb = self._auto_log_box._textbox
        inner_tb.tag_configure("ok", foreground="#86efac")
        inner_tb.tag_configure("partial", foreground="#fde047")
        inner_tb.tag_configure("miss", foreground="#fdba74")
        inner_tb.tag_configure("err", foreground="#fca5a5")
        inner_tb.tag_configure("info", foreground="#a1a1aa")
        self._auto_log_box.insert("1.0", self.tr("batch_idle_hint") + "\n", "info")

        footer = ctk.CTkFrame(parent, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=26, pady=(0, 22))
        footer.grid_columnconfigure(0, weight=1)
        btns = ctk.CTkFrame(footer, fg_color="transparent")
        btns.grid(row=0, column=0)

        self._auto_copy_btn = ctk.CTkButton(
            btns,
            text="",
            width=265,
            height=44,
            corner_radius=10,
            fg_color="#3f3f46",
            hover_color="#52525b",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=14, weight="bold"),
            command=self._copy_auto_ai_prompt,
        )

        self._auto_action_btn = ctk.CTkButton(
            btns,
            text=self.tr("batch_start_btn"),
            width=220,
            height=44,
            corner_radius=10,
            fg_color="#2563eb",
            hover_color="#1d4ed8",
            font=ctk.CTkFont(family=DEFAULT_FONT, size=15, weight="bold"),
            command=self._start_or_stop_auto,
        )
        self._auto_action_btn.pack(side="left", padx=8)

    def _copy_auto_ai_prompt(self) -> None:
        txt = self._auto_prompt_text.strip()
        if not txt:
            return
        self.clipboard_clear()
        self.clipboard_append(txt)
        orig_label = self._auto_copy_btn.cget("text")
        self._auto_copy_btn.configure(text=self.tr("batch_copied_ai_btn"), fg_color="#15803d", hover_color="#166534")
        self.after(
            1800,
            lambda lbl=orig_label: self._auto_copy_btn.configure(
                text=lbl,
                fg_color="#3f3f46",
                hover_color="#52525b",
            )
            if self._auto_copy_btn.winfo_exists()
            else None,
        )

    def _open_batch_autotag_dialog(self) -> None:
        self._switch_section("auto")

    def _start_or_stop_auto(self) -> None:
        if self._auto_running:
            self._auto_stop_event.set()
            return

        if not self.folder_files:
            messagebox.showinfo(APP_TITLE, self.tr("batch_open_folder_first"))
            return

        files_snapshot = list(self.folder_files)
        self._auto_stop_event = threading.Event()
        stop_event = self._auto_stop_event
        self._auto_running = True
        self._auto_prompt_text = ""
        self._auto_copy_btn.pack_forget()
        self._auto_log_box.delete("1.0", tk.END)
        self._auto_pbar.set(0)
        self._auto_status_lbl.configure(text=self.tr("batch_preparing"))
        self._auto_action_btn.configure(
            text=self.tr("batch_stop_btn"),
            fg_color="#b91c1c",
            hover_color="#991b1b",
        )

        use_v23 = self.id3_version_var.get() == "ID3v2.3"
        encoding = Encoding.UTF16 if use_v23 else Encoding.UTF8
        v2_version = 3 if use_v23 else 4

        def append_log(line: str, tag: str = "ok") -> None:
            if self._auto_log_box.winfo_exists():
                self._auto_log_box.insert(tk.END, line + "\n", tag)
                self._auto_log_box.see(tk.END)

        def worker() -> None:
            total = len(files_snapshot)
            ok_cnt = 0
            cover_cnt = 0
            lyr_cnt = 0
            lrc_cnt = 0
            ai_needed_items: list[str] = []

            for idx, mp3_path in enumerate(files_snapshot, 1):
                if stop_event.is_set():
                    self.after(0, lambda i=idx - 1: self._auto_status_lbl.configure(text=self.tr("batch_stopped", done=i, total=total)))
                    break

                self.after(0, lambda i=idx, n=mp3_path.name: (
                    self._auto_status_lbl.configure(text=self.tr("batch_progress", idx=i, total=total, name=n)),
                    self._auto_pbar.set((i - 1) / total),
                ))

                try:
                    audio = MP3(str(mp3_path))
                    duration = float(audio.info.length) if audio.info else 0.0
                    try:
                        tags = ID3(str(mp3_path))
                    except ID3NoHeaderError:
                        tags = ID3()

                    cur_artist = _first_text(tags, "TPE1")
                    cur_title = _first_text(tags, "TIT2")
                    cur_album = _first_text(tags, "TALB")
                    if not cur_artist or not cur_title:
                        pa, pt = parse_artist_title_from_filename(mp3_path.stem)
                        cur_artist = cur_artist or pa
                        cur_title = cur_title or pt

                    query = f"{cur_artist} {cur_title}".strip()
                    meta = fetch_itunes_metadata(query, artist_hint=cur_artist, title_hint=cur_title) if query else None
                    s_artist = (meta or {}).get("artist") or cur_artist
                    s_title = (meta or {}).get("title") or cur_title
                    s_album = (meta or {}).get("album") or cur_album

                    marks: list[str] = []
                    if meta:
                        def _set(fid: str, fcls: Any, val: str) -> None:
                            if val:
                                tags.delall(fid)
                                tags.add(fcls(encoding=encoding, text=val))

                        _set("TIT2", TIT2, meta["title"])
                        _set("TPE1", TPE1, meta["artist"])
                        _set("TALB", TALB, meta["album"])
                        _set("TPE2", TPE2, meta["album_artist"])
                        _set("TCON", TCON, meta["genre"])
                        _set("TRCK", TRCK, meta["track_number"])
                        _set("TPOS", TPOS, meta["disc_number"])
                        if meta["year"]:
                            tags.delall("TDRC")
                            tags.delall("TYER")
                            if use_v23:
                                tags.add(TYER(encoding=encoding, text=meta["year"]))
                            else:
                                tags.add(TDRC(encoding=encoding, text=meta["year"]))
                        marks.append(self.tr("batch_mark_tags"))

                        if meta.get("cover_url"):
                            raw_img = download_bytes(meta["cover_url"])
                            if raw_img:
                                processed, mime, _sz = process_cover_image(raw_img, make_square=True, max_size=1000)
                                tags.delall("APIC")
                                tags.add(APIC(encoding=Encoding.LATIN1, mime=mime, type=3, desc="Cover", data=processed))
                                cover_cnt += 1
                                marks.append(self.tr("batch_mark_cover"))

                    lyr = fetch_lrclib_lyrics(s_artist, s_title, album=s_album, duration=duration)
                    plain = lyr.get("plain", "")
                    synced = lyr.get("synced", "")
                    if plain:
                        tags.delall("USLT")
                        tags.add(USLT(encoding=encoding, lang="eng", desc="", text=plain))
                        lyr_cnt += 1
                        marks.append(self.tr("batch_mark_lyrics"))
                    elif synced:
                        plain_fb = re.sub(r"\[\d{2}:\d{2}(?:\.\d{1,3})?\]\s*", "", synced).strip()
                        tags.delall("USLT")
                        tags.add(USLT(encoding=encoding, lang="eng", desc="", text=plain_fb))
                        lyr_cnt += 1
                        marks.append(self.tr("batch_mark_lyrics"))

                    tags.save(str(mp3_path), v2_version=v2_version)

                    new_path = mp3_path
                    if s_artist and s_title:
                        target = mp3_path.with_name(f"{sanitize_filename(s_artist + ' - ' + s_title)}.mp3")
                        if target != mp3_path and not target.exists():
                            mp3_path.rename(target)
                            new_path = target

                    if synced:
                        write_lrc_file(new_path, synced)
                        lrc_cnt += 1
                        marks.append(self.tr("batch_mark_lrc"))

                    if marks:
                        ok_cnt += 1
                    self.file_statuses.pop(mp3_path, None)
                    self.file_statuses[new_path] = probe_mp3_status(new_path)
                    self.folder_files = [new_path if p == mp3_path else p for p in self.folder_files]
                    if marks:
                        has_tags = self.tr("batch_mark_tags") in marks
                        has_lrc = self.tr("batch_mark_lrc") in marks
                        if has_tags and has_lrc:
                            prefix, tag_name = "✓", "ok"
                        else:
                            prefix, tag_name = "◐", "partial"
                            if not has_tags:
                                ai_needed_items.append(f"- {new_path.name}  [missing: tags/cover]")
                        label = ", ".join(marks)
                    else:
                        prefix, tag_name = "—", "miss"
                        label = self.tr("batch_no_match")
                        ai_needed_items.append(f"- {new_path.name}  [missing: all]")
                    self.after(0, lambda line=f"{prefix} {new_path.name}  [{label}]", t=tag_name: append_log(line, t))
                except Exception as exc:
                    ai_needed_items.append(f"- {mp3_path.name}  [error: {exc}]")
                    self.after(0, lambda line=f"✗ {mp3_path.name}  [{exc}]": append_log(line, "err"))

                time.sleep(0.4)

            def finish() -> None:
                self._auto_running = False
                if self._auto_log_box.winfo_exists():
                    self._auto_pbar.set(1.0)
                    if not stop_event.is_set():
                        self._auto_status_lbl.configure(
                            text=self.tr("batch_done", ok=ok_cnt, total=total, covers=cover_cnt, lyrics=lyr_cnt, lrc=lrc_cnt)
                        )
                    if ai_needed_items:
                        self._auto_prompt_text = self.tr("batch_ai_prompt_intro") + "\n" + "\n".join(ai_needed_items)
                        self._auto_copy_btn.configure(text=self.tr("batch_copy_ai_btn", count=len(ai_needed_items)))
                        self._auto_copy_btn.pack(side="left", padx=8, before=self._auto_action_btn)
                    self._auto_action_btn.configure(
                        text=self.tr("batch_start_btn"),
                        fg_color="#2563eb",
                        hover_color="#1d4ed8",
                    )
                self._apply_library_filter(select_path=self.folder_files[0] if self.folder_files else None)
                if self.folder_files:
                    self.load_mp3(self.folder_files[0])

            self.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

def create_ui_icon(kind: str, size: int = 28, color: str = "#e4e4e7") -> ctk.CTkImage:
    """Рисует чёткую минималистичную линейную иконку через Pillow (3× supersampling)."""
    scale = 4
    s = size * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = max(2, int(round(scale * 1.9)))
    c = color

    if kind == "library":
        # Скруглённый квадрат + линии списка
        d.rounded_rectangle([s*0.14, s*0.16, s*0.86, s*0.84], radius=s*0.12, outline=c, width=w)
        for fy in (0.36, 0.50, 0.64):
            d.line([(s*0.30, s*fy), (s*0.70, s*fy)], fill=c, width=w)
    elif kind == "auto":
        # Четырёхконечная искра (magic wand / auto)
        cx, cy = s*0.50, s*0.50
        pts = [
            (cx, s*0.12), (cx + s*0.10, cy - s*0.10),
            (s*0.88, cy), (cx + s*0.10, cy + s*0.10),
            (cx, s*0.88), (cx - s*0.10, cy + s*0.10),
            (s*0.12, cy), (cx - s*0.10, cy - s*0.10),
        ]
        d.polygon(pts, outline=c, width=w)
    elif kind == "ai":
        # Две аккуратные искры ИИ (симметрично по центру 0.50: 0.12..0.88)
        for cx, cy, r in ((0.42, 0.56, 0.30), (0.72, 0.28, 0.16)):
            pts = [
                (s*cx, s*(cy - r)), (s*(cx + r*0.28), s*(cy - r*0.28)),
                (s*(cx + r), s*cy), (s*(cx + r*0.28), s*(cy + r*0.28)),
                (s*cx, s*(cy + r)), (s*(cx - r*0.28), s*(cy + r*0.28)),
                (s*(cx - r), s*cy), (s*(cx - r*0.28), s*(cy - r*0.28)),
            ]
            d.polygon(pts, outline=c, width=w)
    elif kind == "about":
        d.ellipse([s*0.12, s*0.12, s*0.88, s*0.88], outline=c, width=w)
        d.ellipse([s*0.46, s*0.28, s*0.54, s*0.36], fill=c)
        d.line([(s*0.50, s*0.46), (s*0.50, s*0.72)], fill=c, width=w)
    elif kind == "folder":
        d.polygon(
            [(s*0.12, s*0.26), (s*0.42, s*0.26), (s*0.50, s*0.36), (s*0.88, s*0.36),
             (s*0.88, s*0.80), (s*0.12, s*0.80)],
            outline=c, width=w,
        )
    elif kind == "music":
        d.ellipse([s*0.18, s*0.60, s*0.44, s*0.84], outline=c, width=w)
        d.ellipse([s*0.56, s*0.54, s*0.82, s*0.78], outline=c, width=w)
        d.line([(s*0.44, s*0.70), (s*0.44, s*0.24), (s*0.82, s*0.18), (s*0.82, s*0.66)], fill=c, width=w)
    elif kind == "tag":
        d.polygon(
            [(s*0.14, s*0.14), (s*0.50, s*0.14), (s*0.86, s*0.50), (s*0.50, s*0.86), (s*0.14, s*0.50)],
            outline=c, width=w,
        )
        d.ellipse([s*0.29, s*0.29, s*0.39, s*0.39], fill=c)
    elif kind == "doc":
        d.rounded_rectangle([s*0.20, s*0.12, s*0.80, s*0.88], radius=s*0.09, outline=c, width=w)
        for fy in (0.34, 0.50, 0.66):
            d.line([(s*0.34, s*fy), (s*0.66, s*fy)], fill=c, width=w)
    elif kind == "globe":
        d.ellipse([s*0.12, s*0.12, s*0.88, s*0.88], outline=c, width=w)
        d.ellipse([s*0.32, s*0.12, s*0.68, s*0.88], outline=c, width=w)
        d.line([(s*0.14, s*0.50), (s*0.86, s*0.50)], fill=c, width=w)
        d.line([(s*0.18, s*0.31), (s*0.82, s*0.31)], fill=c, width=max(2, w - 1))
        d.line([(s*0.18, s*0.69), (s*0.82, s*0.69)], fill=c, width=max(2, w - 1))

    img = img.resize((size, size), Image.LANCZOS)
    return ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))


def _set_windows_app_id() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "Denewmel.MP3TagStudio.1.0.0"
            )
        except Exception:
            pass


def _apply_initial_scaling() -> None:
    try:
        if sys.platform == "win32":
            screen_w = ctypes.windll.user32.GetSystemMetrics(0)
        else:
            screen_w = 1920
    except Exception:
        screen_w = 1920

    if screen_w >= 3200:
        ctk.set_widget_scaling(1.35)
    elif screen_w >= 2400:
        ctk.set_widget_scaling(1.2)
    elif screen_w >= 1920:
        ctk.set_widget_scaling(1.0)


def main() -> None:
    try:
        _set_windows_app_id()
        _apply_initial_scaling()
        app = MP3TagStudioApp()
        app.mainloop()
    except Exception as exc:
        import traceback
        err_text = f"Ошибка запуска {APP_TITLE}:\n{exc}\n\n{traceback.format_exc()}"
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(APP_TITLE, err_text)
            root.destroy()
        except Exception:
            print(err_text, file=sys.stderr)
        raise


if __name__ == "__main__":
    main()