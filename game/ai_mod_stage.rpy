init -5 python:
    import sys
    import os
    import copy
    import json
    import re
    import time
    import threading

    if config.gamedir not in sys.path:
        sys.path.insert(0, config.gamedir)

    import ai_mod as ai_backend
    ai_backend.init_data_dir(config.gamedir)

    _AI_RE_WS = re.compile(r"\s+")
    _AI_RE_SENT = re.compile(r"(?<=[.!?])\s+")

    AI_EXPR_MAP = {
        "sayori": {
            "neutral":   ["1a", "1b", "2a"],
            "happy":     ["1r", "1c", "1q", "2c", "1a"],
            "excited":   ["4r", "3r", "4a", "1r", "2c"],
            "sad":       ["1k", "1f", "1u", "1g", "1e"],
            "angry":     ["1i", "1j", "2i", "1e"],
            "shy":       ["1n", "1v", "1l", "4b", "1q"],
            "surprised": ["1m", "1o", "4m", "1b"],
            "worried":   ["1e", "1g", "1h", "1f"],
            "smug":      ["1d", "2d", "1a"],
            "thinking":  ["1d", "2d", "1b"],
            "tsun":      ["1p", "1i", "1n"],
            "yandere":   ["1j", "1k", "1a"],
            "glitch":    ["1k", "1f", "1a"],
        },
        "monika": {
            "neutral":   ["1a", "1b", "2a"],
            "happy":     ["1b", "2b", "3b", "5a", "1a"],
            "excited":   ["3b", "5a", "2b", "1b"],
            "sad":       ["1i", "1g", "1f", "1d"],
            "angry":     ["1r", "1p", "2p", "1i"],
            "shy":       ["1m", "1n", "5b", "1b"],
            "surprised": ["1l", "1o", "2l", "1b"],
            "worried":   ["1f", "1g", "1i", "1d"],
            "smug":      ["4b", "5a", "3b", "2b"],
            "thinking":  ["1d", "2d", "1a"],
            "tsun":      ["1p", "2b", "1b"],
            "yandere":   ["5a", "1j", "1a"],
            "glitch":    ["1j", "5a", "1a"],
        },
        "natsuki": {
            "neutral":   ["1a", "1b", "2a"],
            "happy":     ["1d", "1z", "2d", "1c", "1a"],
            "excited":   ["4d", "3d", "1z", "1d"],
            "sad":       ["1u", "1s", "1f", "1e"],
            "angry":     ["1o", "4e", "2e", "1e", "1p"],
            "shy":       ["1q", "4q", "1n", "1i", "1l"],
            "surprised": ["1m", "1k", "4k", "1c"],
            "worried":   ["1f", "1s", "1g", "1e"],
            "smug":      ["1y", "4y", "2y", "1d"],
            "thinking":  ["1c", "2c", "1b"],
            "tsun":      ["4e", "1p", "1q", "4b"],
            "yandere":   ["1k", "1e", "1a"],
            "glitch":    ["1k", "1e", "1a"],
        },
        "yuri": {
            "neutral":   ["1a", "1b", "2a"],
            "happy":     ["1c", "1d", "2c", "1a"],
            "excited":   ["3c", "1d", "2c", "1c"],
            "sad":       ["1v", "1f", "1u", "1g"],
            "angry":     ["1r", "1p", "1e", "1f"],
            "shy":       ["4b", "4a", "3b", "1n", "1q"],
            "surprised": ["1n", "1o", "3n", "1e"],
            "worried":   ["1f", "1g", "1v", "1e"],
            "smug":      ["1d", "2d", "1c"],
            "thinking":  ["2a", "2b", "1b", "1a"],
            "tsun":      ["1p", "4b", "1e"],
            "yandere":   ["1y5", "1y4", "1y1", "3y1", "1e"],
            "glitch":    ["1y5", "1y4", "1e", "1a"],
        },
    }

    AI_SFX_MAP = {
        "door_open":  "sfx/closet-open.ogg",
        "door_close": "sfx/closet-close.ogg",
        "page_turn":  "sfx/pageflip.ogg",
        "thud":       "sfx/fall.ogg",
        "giggle":     "sfx/giggle.ogg",
        "slap":       "sfx/slap.ogg",
        "glitch":     "sfx/glitch1.ogg",
    }

    ai_cfg = ai_backend.load_config()
    ai_stories = ai_backend.load_stories()
    ai_personas = ai_backend.load_personas()
    ai_story = ai_backend.get_story(ai_cfg.get("active_story_id"), ai_stories)
    ai_persona = ai_backend.get_persona(ai_cfg.get("active_persona_id"), ai_personas)
    ai_saves_cache = ai_backend.list_saves()

    def ai_sync_player_name():
        global ai_persona
        if ai_persona:
            store.player = ai_persona.get("name", "Alex")

    def ai_ensure_ddlc_names():
        for var_name, default_val in (
            ("s_name", "Sayori"),
            ("m_name", "Monika"),
            ("n_name", "Natsuki"),
            ("y_name", "Yuri"),
        ):
            if not hasattr(store, var_name) or getattr(store, var_name) in (None, "", "Girl 1", "Girl 2", "Girl 3", "???"):
                setattr(store, var_name, default_val)
        ai_sync_player_name()

    def ai_get_speaker_obj(speaker_id):
        if speaker_id == "sayori" and hasattr(store, "s"):
            return store.s
        if speaker_id == "monika" and hasattr(store, "m"):
            return store.m
        if speaker_id == "natsuki" and hasattr(store, "n"):
            return store.n
        if speaker_id == "yuri" and hasattr(store, "y"):
            return store.y
        if speaker_id == "mc" and hasattr(store, "mc"):
            return store.mc
        if speaker_id == "narrator":
            return store.narrator
        fallback_names = {
            "sayori": ("Sayori", "#ff88aa"),
            "monika": ("Monika", "#77cc88"),
            "natsuki": ("Natsuki", "#ff99cc"),
            "yuri": ("Yuri", "#aa77dd"),
            "mc": (ai_persona.get("name", "Player"), "#ffffff"),
        }
        if speaker_id in fallback_names:
            cname, ccol = fallback_names[speaker_id]
            return Character(cname, color=ccol)
        return store.narrator

    def ai_resolve_sprite_tag(char_id, expression):
        if char_id not in AI_EXPR_MAP:
            return None
        expr_dict = AI_EXPR_MAP[char_id]
        candidates = list(expr_dict.get(expression, [])) + list(expr_dict.get("neutral", ["1a"])) + ["1a", "1b"]
        for pose in candidates:
            tag = "%s %s" % (char_id, pose)
            if renpy.has_image(tag):
                return tag
        return None

    def ai_resolve_transform(pos_name, char_id):
        if not pos_name or pos_name == "keep":
            pos_name = ai_session["visible_chars"].get(char_id, "t11")
        if hasattr(store, pos_name):
            return getattr(store, pos_name), pos_name
        fallbacks = {
            "t11": center,
            "t21": left,
            "t22": right,
            "t31": left,
            "t32": center,
            "t33": right,
            "t41": left,
            "t42": center,
            "t43": center,
            "t44": right,
        }
        return fallbacks.get(pos_name, center), pos_name

    def ai_apply_background(bg_tag, with_transition=True):
        if not bg_tag:
            return
        if bg_tag == "black" and not renpy.has_image("black") and renpy.has_image("bg black"):
            bg_tag = "bg black"
        if not renpy.has_image(bg_tag):
            return
        if ai_session.get("current_bg") == bg_tag and not with_transition:
            return
        renpy.scene()
        renpy.show(bg_tag)
        ai_session["current_bg"] = bg_tag
        ai_session["visible_chars"] = {}
        ai_session["char_sprites"] = {}
        ai_session["visible_order"] = []
        if with_transition:
            trans = getattr(store, "dissolve_scene_full", Dissolve(0.5))
            renpy.with_statement(trans)

    def ai_apply_music(track_id):
        if not track_id:
            return
        if track_id == ai_session.get("current_music"):
            return
        if track_id in ("none", "stop", "silence"):
            renpy.music.stop(fadeout=1.5)
            ai_session["current_music"] = "none"
            return
        track_val = getattr(store, track_id, None)
        if track_val:
            try:
                if renpy.loadable(track_val):
                    renpy.music.play(track_val, fadeout=1.0, fadein=1.0)
                    ai_session["current_music"] = track_id
            except Exception:
                pass

    def ai_apply_sfx(sfx_name):
        if not sfx_name or not ai_cfg.get("auto_sfx", True):
            return
        path = AI_SFX_MAP.get(sfx_name)
        if path:
            try:
                if renpy.loadable(path):
                    renpy.play(path, channel="sound")
            except Exception:
                pass

    def _ai_ideal_slots(count):
        if count <= 1:
            return ["t11"]
        if count == 2:
            return ["t21", "t22"]
        if count == 3:
            return ["t31", "t32", "t33"]
        return ["t41", "t42", "t43", "t44"]

    def _ai_show_char_at(char_id, sprite_tag, pos_name, z_order):
        transform_obj, _ = ai_resolve_transform(pos_name, char_id)
        try:
            renpy.show(sprite_tag, at_list=[transform_obj], zorder=z_order)
        except Exception:
            try:
                renpy.show(sprite_tag, at_list=[transform_obj])
            except Exception:
                pass

    def _ai_rebalance_stage(active_speaker=None, requested_pos="keep"):
        order = [c for c in ai_session.get("visible_order", []) if c in ai_session.get("char_sprites", {})]
        ai_session["visible_order"] = order
        if not order:
            return

        ideal = _ai_ideal_slots(len(order))
        valid_family = set(ideal)
        cur_map = dict(ai_session.get("visible_chars", {}))

        if active_speaker and requested_pos and requested_pos != "keep":
            req_t = requested_pos.replace("f", "t", 1) if requested_pos.startswith("f") else requested_pos
            if req_t in valid_family:
                for other_c in order:
                    if other_c != active_speaker and cur_map.get(other_c) == req_t:
                        cur_map[other_c] = cur_map.get(active_speaker, "")
                cur_map[active_speaker] = req_t

        assigned = [cur_map.get(c) for c in order]
        needs_rebalance = (
            any(p not in valid_family for p in assigned)
            or len(set(assigned)) != len(order)
        )

        if needs_rebalance:
            for idx, cid in enumerate(order):
                cur_map[cid] = ideal[idx] if idx < len(ideal) else ideal[-1]

        ai_session["visible_chars"] = cur_map

        for cid in order:
            if cid == active_speaker:
                continue
            sp_tag = ai_session["char_sprites"].get(cid)
            if sp_tag:
                _ai_show_char_at(cid, sp_tag, cur_map[cid], 2)

        if active_speaker and active_speaker in cur_map:
            sp_tag = ai_session["char_sprites"].get(active_speaker)
            if sp_tag:
                _ai_show_char_at(active_speaker, sp_tag, cur_map[active_speaker], 3)

    def ai_apply_beat_stage(beat):
        speaker = beat.get("speaker", "narrator")
        if beat.get("sfx"):
            ai_apply_sfx(beat["sfx"])
        if speaker not in AI_EXPR_MAP:
            return
        pos_req = beat.get("position", "keep")
        if pos_req == "hide":
            renpy.hide(speaker)
            ai_session["visible_chars"].pop(speaker, None)
            ai_session["char_sprites"].pop(speaker, None)
            if speaker in ai_session["visible_order"]:
                ai_session["visible_order"].remove(speaker)
            _ai_rebalance_stage(active_speaker=None)
            return

        sprite_tag = ai_resolve_sprite_tag(speaker, beat.get("expression", "neutral"))
        if not sprite_tag:
            return
        was_visible = speaker in ai_session.get("visible_chars", {})
        ai_session["char_sprites"][speaker] = sprite_tag
        if speaker not in ai_session["visible_order"]:
            ai_session["visible_order"].append(speaker)
        _ai_rebalance_stage(active_speaker=speaker, requested_pos=pos_req)
        if not was_visible and not beat.get("sfx"):
            ai_apply_sfx("page_turn")

    def ai_hide_other_chars(keep_char):
        for other_c in list(ai_session.get("visible_order", [])):
            if other_c != keep_char:
                renpy.hide(other_c)
                ai_session["visible_chars"].pop(other_c, None)
                ai_session["char_sprites"].pop(other_c, None)
                if other_c in ai_session["visible_order"]:
                    ai_session["visible_order"].remove(other_c)
        _ai_rebalance_stage(active_speaker=keep_char)

    def ai_escape_renpy_text(text):
        if not text:
            return ""
        s = ai_backend._to_unicode(text)
        pname = ai_persona.get("name", "Alex") if ai_persona else "Alex"
        s = s.replace("[player]", pname)
        s = s.replace("[", "[[").replace("{", "{{")
        return s

    def ai_split_for_textbox(text, max_chars=165):
        clean = _AI_RE_WS.sub(" ", ai_backend._to_unicode(text)).strip()
        if not clean:
            return []
        if len(clean) <= max_chars:
            return [clean]

        sentences = _AI_RE_SENT.split(clean)
        chunks = []
        cur = ""
        for sent in sentences:
            sent = sent.strip()
            if not sent:
                continue
            if len(sent) > max_chars:
                if cur:
                    chunks.append(cur)
                    cur = ""
                words = sent.split(" ")
                w_buf = ""
                for w in words:
                    cand = (w_buf + " " + w).strip() if w_buf else w
                    if len(cand) <= max_chars:
                        w_buf = cand
                    else:
                        if w_buf:
                            chunks.append(w_buf)
                        w_buf = w
                if w_buf:
                    cur = w_buf
            else:
                cand = (cur + " " + sent).strip() if cur else sent
                if len(cand) <= max_chars:
                    cur = cand
                else:
                    if cur:
                        chunks.append(cur)
                    cur = sent
        if cur:
            chunks.append(cur)
        return chunks

    def ai_say_paginated(speaker_obj, text):
        for chunk in ai_split_for_textbox(text, max_chars=165):
            renpy.say(speaker_obj, ai_escape_renpy_text(chunk))

    def ai_say_beat(beat):
        speaker_id = beat.get("speaker", "narrator")
        text = ai_backend.render_persona_placeholders(beat.get("text", ""), ai_persona)
        if not text:
            return
        ai_apply_beat_stage(beat)
        speaker_obj = ai_get_speaker_obj(speaker_id)
        label_name = speaker_id.capitalize() if speaker_id != "narrator" else "Narrator"
        if speaker_id == "mc":
            label_name = ai_persona.get("name", "Player")
        ai_session["transcript"].append("%s: %s" % (label_name, text))
        ai_say_paginated(speaker_obj, text)
