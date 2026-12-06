from __future__ import unicode_literals

import json
import re

from .constants import (
    BACKGROUND_OPTIONS,
    CHARACTER_PROFILES,
    MUSIC_OPTIONS,
    SFX_OPTIONS,
    _RE_WORD_TOKENS,
    _STOPWORDS,
    _to_unicode,
    basestring_type,
    render_persona_placeholders,
)

_SYS_PROMPT_CACHE = {}


def default_affinities():
    return {"sayori": 50, "natsuki": 50, "yuri": 50, "monika": 50}


def default_memory_kv():
    return {"kv": {}, "events": []}


def _ensure_memory_kv(memory_kv):
    if not isinstance(memory_kv, dict):
        return default_memory_kv()
    kv = memory_kv.get("kv")
    events = memory_kv.get("events")
    return {
        "kv": dict(kv) if isinstance(kv, dict) else {},
        "events": list(events) if isinstance(events, list) else [],
    }


def _extract_keywords(text):
    tokens = []
    seen = set()
    for m in _RE_WORD_TOKENS.finditer(_to_unicode(text).lower()):
        w = m.group(0)
        if w not in _STOPWORDS and w not in seen:
            seen.add(w)
            tokens.append(w)
            if len(tokens) >= 16:
                break
    return tokens


def affinity_label(score):
    s = int(score or 50)
    if s >= 85:
        return "Devoted"
    if s >= 70:
        return "Close"
    if s >= 55:
        return "Warm"
    if s >= 40:
        return "Friendly"
    if s >= 25:
        return "Guarded"
    return "Tense"


def build_system_prompt(
    story,
    persona,
    current_bg="bg club_day",
    current_music="t3",
    active_chars_override=None,
    affinities=None,
    story_memory=None,
    day_number=1,
):
    story_chars = tuple(story.get("active_characters") or ["sayori", "natsuki", "yuri", "monika"])
    cast_chars = tuple(active_chars_override) if active_chars_override else story_chars
    p_name = persona.get("name", "Alex")
    p_pronouns = persona.get("pronouns", "they/them")
    p_pers = render_persona_placeholders(persona.get("personality", "Friendly and observant."), persona)
    p_back = render_persona_placeholders(persona.get("backstory", "A member of the Literature Club."), persona)
    s_title = render_persona_placeholders(story.get("title", "Custom Story"), persona)
    s_begin = render_persona_placeholders(story.get("beginning_prompt", ""), persona)
    s_tone = render_persona_placeholders(story.get("tone_and_rules", ""), persona)

    cache_key = (cast_chars, p_name, p_pronouns, p_pers, p_back, s_title, s_begin, s_tone)
    cached = _SYS_PROMPT_CACHE.get(cache_key)
    if cached is not None:
        return cached

    char_lines = []
    for cid in cast_chars:
        if cid in CHARACTER_PROFILES:
            char_lines.append("- " + CHARACTER_PROFILES[cid]["guide"])
    if not char_lines:
        char_lines.append("- " + CHARACTER_PROFILES["monika"]["guide"])

    bg_list = ", ".join(b[0] for b in BACKGROUND_OPTIONS)
    music_list = ", ".join(m[0] for m in MUSIC_OPTIONS)
    sfx_list = ", ".join(SFX_OPTIONS)
    allowed_speakers = ", ".join(list(cast_chars) + ["narrator"])

    prompt = (
        "You are the AI Narrative Director and Character Actors for a custom Doki Doki Literature Club! visual novel story.\n\n"
        "=== CHARACTERS ===\n"
        "{chars}\n\n"
        "=== PLAYER PERSONA ===\n"
        "Name: {p_name} ({p_pronouns})\n"
        "Personality: {p_personality}\n"
        "Appearance / Backstory: {p_backstory}\n"
        "Address the player by {p_name} and react authentically. Do NOT write dialogue lines for {p_name}.\n\n"
        "=== CUSTOM STORY SCENARIO ===\n"
        "Title: {s_title}\n"
        "Opening Setting:\n{s_begin}\n\n"
        "Tone & Rules:\n{s_tone}\n\n"
        "=== NATURAL HUMAN VOICE ===\n"
        "- Write how real teenagers actually talk and think in a visual novel: casual, imperfect, grounded, with natural contractions and pauses.\n"
        "- NEVER use em dashes, en dashes, or double hyphens (--). Use commas, periods, or ellipses (...) instead.\n"
        "- Avoid AI writing cliches and melodrama: no therapy-speak ('safe space', 'validate'), no purple prose ('tapestry', 'palpable', 'lingers in the air', 'unspoken weight'), and no 'it's not X, it's Y' phrasing.\n"
        "- Show feelings through small gestures, tone, and subtext instead of summarizing emotions.\n\n"
        "=== RESPONSE FORMAT (STRICT JSON ONLY) ===\n"
        "Respond ONLY with one valid JSON object (no markdown outside JSON). Schema:\n"
        "{{\n"
        "  \"background\": \"optional id from [{bg_list}] when scene changes, else null\",\n"
        "  \"music\": \"optional id from [{music_list}] when mood shifts, else null\",\n"
        "  \"beats\": [\n"
        "    {{\n"
        "      \"speaker\": \"one of: {speakers}\",\n"
        "      \"expression\": \"neutral|happy|excited|sad|angry|shy|surprised|worried|smug|thinking|tsun|yandere|glitch\",\n"
        "      \"position\": \"t11|t21|t22|t31|t32|t33|t41|t42|t43|t44|keep|hide\",\n"
        "      \"sfx\": \"optional sfx from [{sfx_list}] or null\",\n"
        "      \"text\": \"1-2 short sentences (<150 chars) for DDLC's textbox\"\n"
        "    }}\n"
        "  ],\n"
        "  \"choices\": [\"2 or 3 short natural choices for the player\"],\n"
        "  \"affinity_delta\": {{\"sayori\": 0, \"natsuki\": 0, \"yuri\": 0, \"monika\": 0}},\n"
        "  \"memory_note\": \"optional 1-sentence key fact/promise to remember, or null\",\n"
        "  \"memory_kv\": {{\"optional_fact_key\": \"short value (e.g. promises, preferences, secrets)\"}}\n"
        "}}\n\n"
        "Guidelines:\n"
        "- Output \"background\" and \"music\" BEFORE \"beats\" so scenes stream smoothly.\n"
        "- Keep each beat under 150 chars (use 2-5 short beats per turn).\n"
        "- Use non-overlapping positions when multiple characters are visible (t21/t22, t31/t32/t33, t41..t44).\n"
        "- Respect the [STATE] block on the latest user turn (relationships, KV memory facts, recalled history).\n"
        "- If you receive [DIRECTOR INSTRUCTION: ...], stage and follow it seamlessly.\n"
    ).format(
        chars="\n".join(char_lines),
        p_name=p_name,
        p_pronouns=p_pronouns,
        p_personality=p_pers,
        p_backstory=p_back,
        s_title=s_title,
        s_begin=s_begin,
        s_tone=s_tone,
        bg_list=bg_list,
        music_list=music_list,
        sfx_list=sfx_list,
        speakers=allowed_speakers,
    )
    if len(_SYS_PROMPT_CACHE) > 16:
        _SYS_PROMPT_CACHE.clear()
    _SYS_PROMPT_CACHE[cache_key] = prompt
    return prompt


def compact_assistant_history(parsed):
    if not isinstance(parsed, dict):
        return ""
    compact = {}
    if parsed.get("background"):
        compact["background"] = parsed["background"]
    if parsed.get("music"):
        compact["music"] = parsed["music"]
    compact_beats = []
    for b in (parsed.get("beats") or []):
        compact_beats.append({
            "speaker": b.get("speaker", "narrator"),
            "expression": b.get("expression", "neutral"),
            "text": b.get("text", ""),
        })
    compact["beats"] = compact_beats
    return json.dumps(compact, ensure_ascii=False, separators=(",", ":"))


def _summarize_assistant_content(raw_content):
    try:
        obj = json.loads(raw_content)
        beats = obj.get("beats") or []
        parts = []
        chars = []
        for b in beats[:4]:
            sp = _to_unicode(b.get("speaker", "narrator"))
            txt = _to_unicode(b.get("text", "")).strip()
            if sp != "narrator" and sp not in chars:
                chars.append(sp)
            if txt:
                prefix = (sp.capitalize() + ": ") if sp != "narrator" else ""
                parts.append(prefix + txt[:60])
        return " / ".join(parts)[:180], chars
    except Exception:
        return _to_unicode(raw_content).strip()[:140], []


def update_memory_kv_from_turn(memory_kv, parsed, current_bg=None, day_number=1):
    mk = _ensure_memory_kv(memory_kv)
    kv = mk["kv"]
    if current_bg:
        kv["location"] = _to_unicode(current_bg)
    kv["day"] = "Day %d" % int(day_number or 1)

    if isinstance(parsed, dict):
        speakers = []
        for b in (parsed.get("beats") or []):
            sp = b.get("speaker")
            if sp and sp not in ("narrator", "mc") and sp not in speakers:
                speakers.append(sp)
        if speakers:
            kv["recent_speakers"] = ", ".join(s.capitalize() for s in speakers)

        raw_kv = parsed.get("memory_kv")
        if isinstance(raw_kv, dict):
            for k, v in raw_kv.items():
                ks = re.sub(r"\s+", "_", _to_unicode(k).strip().lower())[:40]
                vs = _to_unicode(v).strip()[:160]
                if ks and vs and vs.lower() != "null":
                    kv[ks] = vs

        note = parsed.get("memory_note")
        if isinstance(note, basestring_type) and note.strip() and note.strip().lower() != "null":
            ev = {
                "day": int(day_number or 1),
                "chars": speakers,
                "kw": _extract_keywords(note),
                "text": note.strip()[:180],
                "pinned": True,
            }
            if not any(e.get("text") == ev["text"] for e in mk["events"]):
                mk["events"].append(ev)

    if len(kv) > 40:
        core_keys = ("location", "day", "recent_speakers")
        trimmed = {}
        for ck in core_keys:
            if ck in kv:
                trimmed[ck] = kv[ck]
        other_keys = [k for k in kv if k not in trimmed][-37:]
        for ok_k in other_keys:
            trimmed[ok_k] = kv[ok_k]
        mk["kv"] = trimmed

    if len(mk["events"]) > 80:
        pinned = [e for e in mk["events"] if e.get("pinned")][-30:]
        unpinned = [e for e in mk["events"] if not e.get("pinned")][-50:]
        mk["events"] = (pinned + unpinned)[-80:]
    return mk


def condense_history_into_memory(history_messages, story_memory, context_turns=24, memory_kv=None, day_number=1):
    limit = max(4, int(context_turns or 24))
    if len(history_messages) <= limit + 4:
        return history_messages, story_memory

    evict_count = max(2, len(history_messages) - limit)
    if evict_count % 2 != 0:
        evict_count += 1
    overflow = history_messages[:evict_count]
    kept = history_messages[evict_count:]
    new_mem = list(story_memory or [])
    mk = _ensure_memory_kv(memory_kv) if memory_kv is not None else None

    i = 0
    while i < len(overflow):
        msg = overflow[i]
        role = msg.get("role")
        if role == "user":
            u_txt = _to_unicode(msg.get("content", "")).strip()
            a_sum = ""
            a_chars = []
            if i + 1 < len(overflow) and overflow[i + 1].get("role") == "assistant":
                a_sum, a_chars = _summarize_assistant_content(overflow[i + 1].get("content", ""))
                i += 1
            if u_txt and not u_txt.startswith("[System Update:"):
                combined = u_txt[:95]
                if a_sum:
                    combined += " -> " + a_sum[:110]
                summary_line = "Day %d: %s" % (int(day_number or 1), combined)
                if summary_line not in new_mem:
                    new_mem.append(summary_line)
                if mk is not None:
                    mk["events"].append({
                        "day": int(day_number or 1),
                        "chars": a_chars,
                        "kw": _extract_keywords(combined),
                        "text": combined[:200],
                        "pinned": False,
                    })
        i += 1

    if mk is not None:
        if len(mk["events"]) > 80:
            pinned = [e for e in mk["events"] if e.get("pinned")][-30:]
            unpinned = [e for e in mk["events"] if not e.get("pinned")][-50:]
            mk["events"] = (pinned + unpinned)[-80:]
        if isinstance(memory_kv, dict):
            memory_kv["kv"] = mk["kv"]
            memory_kv["events"] = mk["events"]

    return kept, new_mem[-30:]


def retrieve_relevant_memories(query_text, active_chars, memory_kv=None, story_memory=None, max_items=10):
    q_kw = set(_extract_keywords(query_text))
    active_set = set(active_chars or [])
    mk = _ensure_memory_kv(memory_kv)
    candidates = []
    seen_txt = set()

    total_ev = len(mk["events"])
    for idx, ev in enumerate(mk["events"]):
        txt = _to_unicode(ev.get("text", "")).strip()
        if not txt or txt in seen_txt:
            continue
        seen_txt.add(txt)
        ev_kw = set(ev.get("kw") or [])
        ev_chars = set(ev.get("chars") or [])
        overlap = len(q_kw & ev_kw)
        char_match = len(active_set & ev_chars)
        recency = float(idx + 1) / float(max(1, total_ev))
        score = (overlap * 3.0) + (char_match * 0.8) + (1.5 if ev.get("pinned") else 0.0) + (recency * 2.0)
        candidates.append((score, idx, "D%d: %s" % (int(ev.get("day", 1)), txt)))

    for s_idx, m in enumerate(story_memory or []):
        m_txt = _to_unicode(m).strip()
        if not m_txt:
            continue
        if any(m_txt[:40] in st for st in seen_txt):
            continue
        seen_txt.add(m_txt)
        m_kw = set(_extract_keywords(m_txt))
        overlap = len(q_kw & m_kw)
        score = (overlap * 3.0) + 1.2 + (float(s_idx + 1) / float(max(1, len(story_memory or []))))
        candidates.append((score, 1000 + s_idx, m_txt))

    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    top = candidates[:max_items]
    top.sort(key=lambda item: item[1])
    return [item[2] for item in top]


def _format_turn_state_block(
    query_text,
    active_chars,
    current_bg,
    current_music,
    affinities,
    story_memory,
    memory_kv,
    day_number,
):
    aff_map = affinities or default_affinities()
    aff_parts = []
    for cid in active_chars:
        if cid in CHARACTER_PROFILES:
            sc = int(aff_map.get(cid, 50))
            aff_parts.append("%s:%d(%s)" % (cid.capitalize(), sc, affinity_label(sc)))

    mk = _ensure_memory_kv(memory_kv)
    kv_items = []
    for k, v in sorted(mk["kv"].items()):
        if k in ("day", "location"):
            continue
        kv_items.append("%s=%s" % (k, v))

    recalled = retrieve_relevant_memories(
        query_text, active_chars, memory_kv=mk, story_memory=story_memory, max_items=8
    )

    lines = [
        "[STATE | Day %d | BG: %s | Music: %s | Cast: %s]" % (
            int(day_number or 1),
            current_bg,
            current_music,
            ",".join(active_chars),
        ),
        "Bonds: " + (", ".join(aff_parts) if aff_parts else "Neutral"),
    ]
    if kv_items:
        lines.append("KV Memory: " + "; ".join(kv_items[:20]))
    if recalled:
        lines.append("Recalled Memory:\n- " + "\n- ".join(recalled))
    return "\n".join(lines)


def build_messages(
    story,
    persona,
    history_messages,
    context_turns=24,
    current_bg="bg club_day",
    current_music="t3",
    active_chars_override=None,
    affinities=None,
    story_memory=None,
    memory_kv=None,
    day_number=1,
):
    active_chars = list(active_chars_override or story.get("active_characters") or ["sayori", "natsuki", "yuri", "monika"])
    sys_prompt = build_system_prompt(
        story,
        persona,
        active_chars_override=active_chars,
    )
    msgs = [{"role": "system", "content": sys_prompt}]
    if history_messages:
        limit = max(2, int(context_turns or 24))
        sliced = history_messages[-limit:]
        last_idx = len(sliced) - 1
        for idx, m in enumerate(sliced):
            role = m.get("role", "user")
            content = _to_unicode(m.get("content", ""))
            if role not in ("user", "assistant") or not content.strip():
                continue
            if idx == last_idx and role == "user":
                state_block = _format_turn_state_block(
                    content,
                    active_chars,
                    current_bg,
                    current_music,
                    affinities,
                    story_memory,
                    memory_kv,
                    day_number,
                )
                content = state_block + "\n\n" + content
            msgs.append({"role": role, "content": content})
    return msgs
