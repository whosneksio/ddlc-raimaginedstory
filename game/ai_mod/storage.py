from __future__ import unicode_literals

import copy
import io
import json
import os
import subprocess
import sys
import threading
import time

from .constants import (
    AUTOSAVE_FILENAME,
    DEFAULT_CONFIG,
    DEFAULT_PERSONAS,
    DEFAULT_STORIES,
    _to_unicode,
    render_persona_placeholders,
    slugify,
    unicode_type,
)
from .memory import _ensure_memory_kv, default_affinities

DATA_DIR = None
SAVES_DIR = None
_FILE_IO_LOCK = threading.Lock()


def init_data_dir(gamedir=None):
    global DATA_DIR, SAVES_DIR
    if gamedir:
        base = os.path.join(gamedir, "raimagined_story_data")
    else:
        base = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "raimagined_story_data")
    if not os.path.isdir(base):
        os.makedirs(base)
    saves = os.path.join(base, "saves")
    if not os.path.isdir(saves):
        os.makedirs(saves)
    DATA_DIR = base
    SAVES_DIR = saves
    ensure_defaults()
    return DATA_DIR


def _data_path(filename):
    if DATA_DIR is None:
        init_data_dir(None)
    return os.path.join(DATA_DIR, filename)


def _read_json(filename, default_value):
    path = _data_path(filename)
    if not os.path.isfile(path):
        _write_json(filename, default_value)
        return copy.deepcopy(default_value)
    try:
        with io.open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return copy.deepcopy(default_value)


def _write_json_path(path, data):
    tmp_path = path + ".tmp"
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if not isinstance(text, unicode_type):
        text = text.decode("utf-8", "replace")
    with io.open(tmp_path, "w", encoding="utf-8") as f:
        f.write(text)
    if os.path.isfile(path):
        try:
            os.remove(path)
        except Exception:
            pass
    os.rename(tmp_path, path)


def _write_json(filename, data):
    _write_json_path(_data_path(filename), data)


def _migrate_config(cfg):
    merged = copy.deepcopy(DEFAULT_CONFIG)
    if isinstance(cfg, dict):
        if "base_url" in cfg and not cfg.get("url"):
            cfg["url"] = cfg["base_url"]
        for k in merged:
            if k in cfg:
                merged[k] = cfg[k]
    return merged


def ensure_defaults():
    raw_cfg = _read_json("config.json", DEFAULT_CONFIG)
    merged = _migrate_config(raw_cfg)
    _write_json("config.json", merged)

    stories = _read_json("stories.json", DEFAULT_STORIES)
    if not isinstance(stories, list) or not stories:
        _write_json("stories.json", DEFAULT_STORIES)

    personas = _read_json("personas.json", DEFAULT_PERSONAS)
    if not isinstance(personas, list) or not personas:
        _write_json("personas.json", DEFAULT_PERSONAS)


def load_config():
    return _migrate_config(_read_json("config.json", DEFAULT_CONFIG))


def save_config(cfg):
    merged = _migrate_config(cfg)
    _write_json("config.json", merged)
    return merged


def is_local_url(url):
    u = (url or "").lower()
    return ("localhost" in u) or ("127.0.0.1" in u) or ("0.0.0.0" in u)


def get_effective_api_key(cfg):
    key = (cfg.get("api_key") or "").strip()
    if key:
        return key
    return (
        os.environ.get("AI_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or ""
    ).strip()


def is_api_ready(cfg):
    has_url = bool((cfg.get("url") or "").strip())
    has_model = bool((cfg.get("model") or "").strip())
    has_auth = bool(get_effective_api_key(cfg)) or is_local_url(cfg.get("url", ""))
    return has_url and has_model and has_auth


def mask_api_key(key):
    key = (key or "").strip()
    if not key:
        return "(not set)"
    if len(key) <= 10:
        return "*" * len(key)
    return key[:6] + "..." + key[-4:]


def load_stories():
    stories = _read_json("stories.json", DEFAULT_STORIES)
    if not isinstance(stories, list) or not stories:
        stories = copy.deepcopy(DEFAULT_STORIES)
        _write_json("stories.json", stories)
    return stories


def save_stories(stories):
    _write_json("stories.json", stories)
    return stories


def get_story(story_id, stories=None):
    if stories is None:
        stories = load_stories()
    for s in stories:
        if s.get("id") == story_id:
            return s
    return stories[0]


def load_personas():
    personas = _read_json("personas.json", DEFAULT_PERSONAS)
    if not isinstance(personas, list) or not personas:
        personas = copy.deepcopy(DEFAULT_PERSONAS)
        _write_json("personas.json", personas)
    return personas


def save_personas(personas):
    _write_json("personas.json", personas)
    return personas


def get_persona(persona_id, personas=None):
    if personas is None:
        personas = load_personas()
    for p in personas:
        if p.get("id") == persona_id:
            return p
    return personas[0]


def get_clipboard_text():
    if sys.platform.startswith("win"):
        try:
            import ctypes
            CF_UNICODETEXT = 13
            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            user32.OpenClipboard.argtypes = [ctypes.c_void_p]
            user32.GetClipboardData.restype = ctypes.c_void_p
            kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
            kernel32.GlobalLock.restype = ctypes.c_void_p
            kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]

            if user32.OpenClipboard(0):
                try:
                    handle = user32.GetClipboardData(CF_UNICODETEXT)
                    if handle:
                        ptr = kernel32.GlobalLock(handle)
                        if ptr:
                            try:
                                text = ctypes.wstring_at(ptr)
                                return _to_unicode(text).strip()
                            finally:
                                kernel32.GlobalUnlock(handle)
                finally:
                    user32.CloseClipboard()
        except Exception:
            pass
    try:
        import pygame.scrap as scrap
        scrap.init()
        raw = scrap.get("text/plain;charset=utf-8") or scrap.get("text/plain")
        if raw:
            return _to_unicode(raw).replace("\x00", "").strip()
    except Exception:
        pass
    return ""


def open_data_folder():
    path = _data_path("")
    if sys.platform.startswith("win"):
        try:
            os.startfile(path)
            return True
        except Exception:
            pass
    elif sys.platform == "darwin":
        try:
            subprocess.Popen(["open", path])
            return True
        except Exception:
            pass
    else:
        try:
            subprocess.Popen(["xdg-open", path])
            return True
        except Exception:
            pass
    return False


def export_transcript(story, persona, transcript_lines):
    stamp = time.strftime("%Y%m%d_%H%M%S")
    filename = "transcript_%s_%s.txt" % (story.get("id", "story"), stamp)
    path = _data_path(filename)
    header = [
        "RAImaginedStory - Transcript",
        "Story: %s" % story.get("title", "Custom"),
        "Persona: %s (%s)" % (persona.get("name", "Player"), persona.get("pronouns", "")),
        "Exported: %s" % time.strftime("%Y-%m-%d %H:%M:%S"),
        "=" * 50,
        "",
    ]
    content = "\n".join(header + transcript_lines)
    with io.open(path, "w", encoding="utf-8") as f:
        f.write(_to_unicode(content))
    return path


def has_autosave():
    if SAVES_DIR is None:
        init_data_dir(None)
    return os.path.isfile(os.path.join(SAVES_DIR, AUTOSAVE_FILENAME))


def list_saves():
    if SAVES_DIR is None:
        init_data_dir(None)
    items = []
    if not os.path.isdir(SAVES_DIR):
        return items
    fnames = sorted(os.listdir(SAVES_DIR), reverse=True)
    if AUTOSAVE_FILENAME in fnames:
        fnames.remove(AUTOSAVE_FILENAME)
        fnames.insert(0, AUTOSAVE_FILENAME)
    for fname in fnames:
        if not fname.endswith(".json"):
            continue
        fpath = os.path.join(SAVES_DIR, fname)
        try:
            with io.open(fpath, "r", encoding="utf-8") as f:
                data = json.load(f)
            items.append({
                "filename": fname,
                "save_name": data.get("save_name", fname[:-5]),
                "story_title": data.get("story_title", "Story"),
                "persona_name": data.get("persona_name", "Alex"),
                "saved_at": data.get("saved_at", ""),
                "turn_count": len(data.get("history") or []) // 2,
                "is_autosave": bool(data.get("is_autosave") or fname == AUTOSAVE_FILENAME),
            })
        except Exception:
            pass
    return items


def _build_save_payload(save_name, story, persona, session_data, is_autosave=False):
    return {
        "save_name": save_name,
        "is_autosave": bool(is_autosave),
        "saved_at": time.strftime("%Y-%m-%d %H:%M"),
        "story_id": story.get("id"),
        "story_title": story.get("title", "Custom"),
        "persona_id": persona.get("id"),
        "persona_name": persona.get("name", "Alex"),
        "history": session_data.get("history", []),
        "transcript": session_data.get("transcript", []),
        "current_bg": session_data.get("current_bg", "bg club_day"),
        "current_music": session_data.get("current_music", "t3"),
        "last_choices": session_data.get("last_choices", []),
        "affinities": session_data.get("affinities", default_affinities()),
        "story_memory": session_data.get("story_memory", []),
        "memory_kv": _ensure_memory_kv(session_data.get("memory_kv")),
        "active_chars_override": session_data.get("active_chars_override"),
        "day_number": int(session_data.get("day_number", 1)),
        "notebook_notes": session_data.get("notebook_notes", []),
        "pinned_quotes": session_data.get("pinned_quotes", []),
        "timeline": session_data.get("timeline", []),
    }


def save_autosave(story, persona, session_data):
    if SAVES_DIR is None:
        init_data_dir(None)
    title = render_persona_placeholders((story or {}).get("title", "Story"), persona)[:28]
    fpath = os.path.join(SAVES_DIR, AUTOSAVE_FILENAME)
    payload = _build_save_payload("Autosave: " + title, story, persona, session_data, is_autosave=True)
    with _FILE_IO_LOCK:
        _write_json_path(fpath, payload)
    return AUTOSAVE_FILENAME


def save_story_slot(save_name, story, persona, session_data):
    if SAVES_DIR is None:
        init_data_dir(None)
    clean_name = (save_name or "").strip() or (story.get("title", "Save")[:24])
    fname = "%s_%s.json" % (time.strftime("%Y%m%d_%H%M%S"), slugify(clean_name, "slot"))
    fpath = os.path.join(SAVES_DIR, fname)
    payload = _build_save_payload(clean_name, story, persona, session_data, is_autosave=False)
    _write_json_path(fpath, payload)
    return fname


def load_story_slot(filename):
    if SAVES_DIR is None:
        init_data_dir(None)
    fpath = os.path.join(SAVES_DIR, filename)
    if not os.path.isfile(fpath):
        return None
    with io.open(fpath, "r", encoding="utf-8") as f:
        return json.load(f)


def delete_story_slot(filename):
    if SAVES_DIR is None:
        init_data_dir(None)
    fpath = os.path.join(SAVES_DIR, filename)
    if os.path.isfile(fpath):
        os.remove(fpath)
        return True
    return False
