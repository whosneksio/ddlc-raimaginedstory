from __future__ import unicode_literals

import json

from .constants import (
    _RE_BEATS_ARRAY,
    _RE_BG_FIELD,
    _RE_DASH_END,
    _RE_DASH_MID,
    _RE_FENCE_JSON,
    _RE_MULTI_COMMA,
    _RE_MUSIC_FIELD,
    _RE_SPEAKER_LINE,
    _RE_THINK_BLOCK,
    _to_unicode,
    basestring_type,
)


def _strip_think_tags(text):
    return _RE_THINK_BLOCK.sub("", text).strip()


def _extract_json_blob(text):
    text = _strip_think_tags(text)
    fence = _RE_FENCE_JSON.search(text)
    if fence:
        return fence.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start:end + 1]
    return None


def _normalize_speaker(raw_speaker, active_characters):
    s = _to_unicode(raw_speaker).strip().lower()
    aliases = {
        "m": "monika",
        "monika": "monika",
        "s": "sayori",
        "sayori": "sayori",
        "n": "natsuki",
        "natsuki": "natsuki",
        "y": "yuri",
        "yuri": "yuri",
        "narrator": "narrator",
        "narration": "narrator",
        "none": "narrator",
        "": "narrator",
        "mc": "mc",
        "player": "mc",
    }
    if s in aliases:
        mapped = aliases[s]
        if mapped in ("narrator", "mc") or mapped in active_characters:
            return mapped
    for cid in active_characters:
        if cid.lower() == s or cid.lower() in s:
            return cid
    return "narrator"


def _humanize_punctuation(text):
    if not text:
        return ""
    s = _to_unicode(text)
    if "\u2014" not in s and "\u2013" not in s and "--" not in s:
        return s
    s = _RE_DASH_END.sub(lambda m: ("..." + m.group(1)) if m.group(1) in ('"', "'", "") else m.group(1), s)
    s = _RE_DASH_MID.sub(", ", s)
    s = _RE_MULTI_COMMA.sub(",", s)
    return s.strip()


def _normalize_beat(raw, active_characters):
    if isinstance(raw, basestring_type):
        return {
            "speaker": "narrator",
            "expression": "neutral",
            "position": "keep",
            "sfx": None,
            "text": _humanize_punctuation(raw).strip(),
        }
    if not isinstance(raw, dict):
        return None
    text = _humanize_punctuation(raw.get("text") or raw.get("dialogue") or raw.get("line") or "").strip()
    if not text:
        return None
    speaker = _normalize_speaker(raw.get("speaker", "narrator"), active_characters)
    expr = _to_unicode(raw.get("expression") or "neutral").strip().lower()
    pos = _to_unicode(raw.get("position") or "keep").strip().lower()
    sfx = raw.get("sfx")
    if isinstance(sfx, basestring_type) and sfx.strip() and sfx.strip().lower() not in ("null", "none"):
        sfx = sfx.strip().lower()
    else:
        sfx = None
    return {
        "speaker": speaker,
        "expression": expr,
        "position": pos,
        "sfx": sfx,
        "text": text,
    }


def parse_ai_response(raw_text, active_characters=None):
    if active_characters is None:
        active_characters = ["sayori", "natsuki", "yuri", "monika"]

    cleaned = _strip_think_tags(_to_unicode(raw_text))
    blob = _extract_json_blob(cleaned)
    parsed = None
    if blob:
        try:
            parsed = json.loads(blob)
        except Exception:
            parsed = None

    beats = []
    choices = []
    bg = None
    music = None
    affinity_delta = {}
    memory_note = None
    memory_kv = {}

    if isinstance(parsed, dict):
        bg_val = parsed.get("background")
        if isinstance(bg_val, basestring_type) and bg_val.strip() and bg_val.strip().lower() != "null":
            bg = bg_val.strip()
        music_val = parsed.get("music")
        if isinstance(music_val, basestring_type) and music_val.strip() and music_val.strip().lower() != "null":
            music = music_val.strip()

        raw_beats = parsed.get("beats") or parsed.get("dialogue") or []
        if isinstance(raw_beats, list):
            for item in raw_beats:
                nb = _normalize_beat(item, active_characters)
                if nb:
                    beats.append(nb)

        raw_choices = parsed.get("choices") or []
        if isinstance(raw_choices, list):
            for c in raw_choices[:4]:
                cs = _humanize_punctuation(c).strip()
                if cs:
                    choices.append(cs)

        raw_aff = parsed.get("affinity_delta")
        if isinstance(raw_aff, dict):
            for raw_k, raw_v in raw_aff.items():
                norm_k = _normalize_speaker(raw_k, active_characters)
                if norm_k not in ("narrator", "mc"):
                    try:
                        affinity_delta[norm_k] = max(-5, min(5, int(raw_v)))
                    except Exception:
                        pass

        raw_mem = parsed.get("memory_note")
        if isinstance(raw_mem, basestring_type) and raw_mem.strip() and raw_mem.strip().lower() != "null":
            memory_note = raw_mem.strip()

        raw_kv = parsed.get("memory_kv")
        if isinstance(raw_kv, dict):
            for k, v in raw_kv.items():
                ks = _to_unicode(k).strip()
                vs = _to_unicode(v).strip()
                if ks and vs and vs.lower() != "null":
                    memory_kv[ks] = vs

    if not beats and cleaned:
        for line in cleaned.splitlines():
            line = line.strip()
            if not line:
                continue
            m = _RE_SPEAKER_LINE.match(line)
            if m:
                sp = m.group(1).lower()
                txt = _humanize_punctuation(m.group(2).strip().strip('"'))
                if sp in active_characters or sp == "narrator":
                    beats.append({
                        "speaker": sp,
                        "expression": "neutral",
                        "position": "keep",
                        "sfx": None,
                        "text": txt,
                    })
                    continue
            beats.append({
                "speaker": "narrator",
                "expression": "neutral",
                "position": "keep",
                "sfx": None,
                "text": _humanize_punctuation(line),
            })

    if not beats:
        beats.append({
            "speaker": "narrator",
            "expression": "neutral",
            "position": "keep",
            "sfx": None,
            "text": "(The room falls quiet for a moment.)",
        })

    if not choices:
        choices = [
            "Smile and reply warmly",
            "Ask what everyone is thinking",
        ]

    return {
        "background": bg,
        "music": music,
        "beats": beats,
        "choices": choices,
        "affinity_delta": affinity_delta,
        "memory_note": memory_note,
        "memory_kv": memory_kv,
        "raw_text": cleaned,
    }


class _IncrementalBeatExtractor(object):
    def __init__(self, active_characters):
        self.active_characters = active_characters
        self._chunks = []
        self.buf = ""
        self.stage_emitted = False
        self.in_beats_array = False
        self.scan_pos = 0
        self.beat_start = -1
        self.depth = 0
        self.in_str = False
        self.escape = False
        self.emitted_beats = []
        self._awaiting_think_end = False

    def feed(self, chunk):
        out_events = []
        piece = _to_unicode(chunk)
        if not piece:
            return out_events
        self._chunks.append(piece)

        if self._awaiting_think_end or "<think" in piece.lower():
            self.buf = "".join(self._chunks)
            self._chunks = [self.buf]
            low = self.buf.lower()
            while "<think>" in low:
                s_idx = low.find("<think>")
                e_idx = low.find("</think>", s_idx)
                if e_idx == -1:
                    self._awaiting_think_end = True
                    return out_events
                self.buf = self.buf[:s_idx] + self.buf[e_idx + 8:]
                low = self.buf.lower()
            self._chunks = [self.buf]
            self._awaiting_think_end = False
        else:
            self.buf = "".join(self._chunks)

        if not self.stage_emitted:
            m_beats = _RE_BEATS_ARRAY.search(self.buf)
            if m_beats:
                header_part = self.buf[:m_beats.start()]
                bg_m = _RE_BG_FIELD.search(header_part)
                mu_m = _RE_MUSIC_FIELD.search(header_part)
                bg_v = bg_m.group(1).strip() if bg_m and bg_m.group(1).strip().lower() != "null" else None
                mu_v = mu_m.group(1).strip() if mu_m and mu_m.group(1).strip().lower() != "null" else None
                if bg_v or mu_v:
                    out_events.append(("stage", {"background": bg_v, "music": mu_v}))
                self.stage_emitted = True
                self.in_beats_array = True
                self.scan_pos = m_beats.end()

        if not self.in_beats_array:
            return out_events

        n = len(self.buf)
        while self.scan_pos < n:
            ch = self.buf[self.scan_pos]
            if self.in_str:
                if self.escape:
                    self.escape = False
                elif ch == "\\":
                    self.escape = True
                elif ch == '"':
                    self.in_str = False
            else:
                if ch == '"':
                    self.in_str = True
                elif ch == "{":
                    if self.depth == 0:
                        self.beat_start = self.scan_pos
                    self.depth += 1
                elif ch == "}":
                    if self.depth > 0:
                        self.depth -= 1
                        if self.depth == 0 and self.beat_start != -1:
                            raw_obj = self.buf[self.beat_start:self.scan_pos + 1]
                            self.beat_start = -1
                            try:
                                obj = json.loads(raw_obj)
                                nb = _normalize_beat(obj, self.active_characters)
                                if nb:
                                    self.emitted_beats.append(nb)
                                    out_events.append(("beat", nb))
                            except Exception:
                                pass
                elif ch == "]" and self.depth == 0:
                    self.in_beats_array = False
                    self.scan_pos += 1
                    break
            self.scan_pos += 1

        return out_events
