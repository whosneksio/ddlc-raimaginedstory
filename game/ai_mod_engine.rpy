init -4 python:
    def _ai_new_session_dict():
        return {
            "active": False,
            "history": [],
            "transcript": [],
            "visible_chars": {},
            "char_sprites": {},
            "visible_order": [],
            "current_bg": "bg club_day",
            "current_music": "t3",
            "last_choices": [],
            "undo_stack": [],
            "last_user_prompt": "",
            "last_error": "",
            "affinities": ai_backend.default_affinities(),
            "story_memory": [],
            "memory_kv": ai_backend.default_memory_kv(),
            "active_chars_override": None,
            "day_number": 1,
            "notebook_notes": [],
            "pinned_quotes": [],
            "timeline": [],
        }

    _ai_stream_lock = threading.Lock()
    ai_stream_state = {
        "running": False,
        "done": False,
        "ok": False,
        "error": "",
        "cancelled": False,
        "retry_requested": False,
        "started_at": 0.0,
        "slow_notified": False,
        "events": [],
        "emitted_count": 0,
        "parsed_final": None,
    }

    ai_test_status = ""
    ai_test_ok = True
    _ai_pref_tab = "general"

    def ai_reload_all_data():
        global ai_cfg, ai_stories, ai_personas, ai_story, ai_persona, ai_saves_cache
        ai_cfg = ai_backend.load_config()
        ai_stories = ai_backend.load_stories()
        ai_personas = ai_backend.load_personas()
        ai_story = ai_backend.get_story(ai_cfg.get("active_story_id"), ai_stories)
        ai_persona = ai_backend.get_persona(ai_cfg.get("active_persona_id"), ai_personas)
        ai_saves_cache = ai_backend.list_saves()
        ai_sync_player_name()

    def ai_refresh_saves():
        global ai_saves_cache
        ai_saves_cache = ai_backend.list_saves()

    def ai_record_literal_opening(prompt_text):
        payload = json.dumps({
            "beats": [{
                "speaker": "narrator",
                "expression": "neutral",
                "position": "keep",
                "text": prompt_text,
            }]
        }, ensure_ascii=False)
        ai_session["history"].append({"role": "assistant", "content": payload})

    def ai_apply_memory_and_affinity(parsed):
        if not parsed:
            return
        deltas = parsed.get("affinity_delta") or {}
        for cid, delta in deltas.items():
            if cid in ai_session["affinities"]:
                cur = int(ai_session["affinities"].get(cid, 50))
                ai_session["affinities"][cid] = max(0, min(100, cur + int(delta)))
        note = parsed.get("memory_note")
        if note and note not in ai_session["story_memory"]:
            ai_session["story_memory"].append(note)
            if len(ai_session["story_memory"]) > 30:
                ai_session["story_memory"] = ai_session["story_memory"][-30:]
        ai_session["memory_kv"] = ai_backend.update_memory_kv_from_turn(
            ai_session.get("memory_kv"),
            parsed,
            current_bg=ai_session.get("current_bg"),
            day_number=ai_session.get("day_number", 1),
        )

    def ai_push_undo_snapshot(user_prompt):
        mk = ai_session.get("memory_kv") or ai_backend.default_memory_kv()
        snap = {
            "history": list(ai_session["history"]),
            "transcript": list(ai_session["transcript"]),
            "visible_chars": dict(ai_session["visible_chars"]),
            "current_bg": ai_session["current_bg"],
            "current_music": ai_session["current_music"],
            "last_choices": list(ai_session["last_choices"]),
            "last_user_prompt": ai_session["last_user_prompt"],
            "affinities": dict(ai_session["affinities"]),
            "story_memory": list(ai_session["story_memory"]),
            "memory_kv": {"kv": dict(mk.get("kv", {})), "events": list(mk.get("events", []))},
            "active_chars_override": list(ai_session["active_chars_override"]) if ai_session.get("active_chars_override") else None,
        }
        ai_session["undo_stack"].append(snap)
        if len(ai_session["undo_stack"]) > 20:
            ai_session["undo_stack"].pop(0)
        ai_session["last_user_prompt"] = user_prompt

    def ai_pop_undo():
        if not ai_session["undo_stack"]:
            return False
        snap = ai_session["undo_stack"].pop()
        ai_session["history"] = snap["history"]
        ai_session["transcript"] = snap["transcript"]
        ai_session["current_bg"] = snap["current_bg"]
        ai_session["last_choices"] = snap["last_choices"]
        ai_session["last_user_prompt"] = snap["last_user_prompt"]
        ai_session["affinities"] = snap.get("affinities", ai_backend.default_affinities())
        ai_session["story_memory"] = snap.get("story_memory", [])
        ai_session["memory_kv"] = snap.get("memory_kv", ai_backend.default_memory_kv())
        ai_session["active_chars_override"] = snap.get("active_chars_override")
        ai_apply_background(snap["current_bg"], with_transition=False)
        ai_apply_music(snap["current_music"])
        ai_session["visible_chars"] = {}
        ai_session["char_sprites"] = {}
        ai_session["visible_order"] = []
        return True

    def ai_select_story(story_id):
        global ai_story
        ai_cfg["active_story_id"] = story_id
        ai_backend.save_config(ai_cfg)
        ai_story = ai_backend.get_story(story_id, ai_stories)

    def ai_switch_persona(persona_id, announce_to_ai=True):
        global ai_persona
        ai_cfg["active_persona_id"] = persona_id
        ai_backend.save_config(ai_cfg)
        ai_persona = copy.deepcopy(ai_backend.get_persona(persona_id, ai_personas))
        ai_sync_player_name()
        ai_update_save_name()
        if announce_to_ai and ai_session.get("active"):
            note = (
                "[System Update: The player changed their active persona to '%s' (%s). "
                "Personality: %s. Backstory: %s. Characters should react to this persona naturally.]"
            ) % (
                ai_persona.get("name", "Alex"),
                ai_persona.get("pronouns", "they/them"),
                ai_persona.get("personality", ""),
                ai_persona.get("backstory", ""),
            )
            ai_session["history"].append({"role": "user", "content": note})
            ai_session["transcript"].append("[Persona switched to %s]" % ai_persona.get("name", "Alex"))

    def ai_toggle_story_char(story_obj, char_id):
        chars = list(story_obj.get("active_characters") or [])
        if char_id in chars:
            if len(chars) > 1:
                chars.remove(char_id)
        else:
            chars.append(char_id)
        story_obj["active_characters"] = chars
        ai_backend.save_stories(ai_stories)

    def ai_create_new_story():
        global ai_story
        new_id = ai_backend.slugify("story", "story")
        new_story = {
            "id": new_id,
            "title": "New Custom Story",
            "beginning_prompt": "Write your custom beginning prompt here...",
            "opening_mode": "literal_then_ai",
            "starting_bg": "bg club_day",
            "starting_music": "t3",
            "active_characters": ["sayori", "natsuki", "yuri", "monika"],
            "tone_and_rules": "Respond naturally in-character to the player's choices and persona.",
        }
        ai_stories.append(new_story)
        ai_backend.save_stories(ai_stories)
        ai_select_story(new_id)

    def ai_delete_story(story_id):
        global ai_story
        if len(ai_stories) <= 1:
            return
        for idx, st in enumerate(ai_stories):
            if st.get("id") == story_id:
                ai_stories.pop(idx)
                break
        ai_backend.save_stories(ai_stories)
        ai_select_story(ai_stories[0].get("id"))

    def ai_create_new_persona():
        global ai_persona
        new_id = ai_backend.slugify("persona", "persona")
        new_p = {
            "id": new_id,
            "name": "New Persona",
            "pronouns": "they/them",
            "personality": "Curious, expressive, and ready for a new Literature Club story.",
            "backstory": "A student joining the club today.",
        }
        ai_personas.append(new_p)
        ai_backend.save_personas(ai_personas)
        ai_switch_persona(new_id, announce_to_ai=False)

    def ai_delete_persona(persona_id):
        global ai_persona
        if len(ai_personas) <= 1:
            return
        for idx, p in enumerate(ai_personas):
            if p.get("id") == persona_id:
                ai_personas.pop(idx)
                break
        ai_backend.save_personas(ai_personas)
        ai_switch_persona(ai_personas[0].get("id"), announce_to_ai=False)

    def ai_start_stream_worker(user_prompt):
        with _ai_stream_lock:
            ai_stream_state["running"] = True
            ai_stream_state["done"] = False
            ai_stream_state["ok"] = False
            ai_stream_state["error"] = ""
            ai_stream_state["cancelled"] = False
            ai_stream_state["retry_requested"] = False
            ai_stream_state["started_at"] = time.time()
            ai_stream_state["slow_notified"] = False
            ai_stream_state["events"] = []
            ai_stream_state["emitted_count"] = 0
            ai_stream_state["parsed_final"] = None

        cfg_snap = dict(ai_cfg)
        story_snap = dict(ai_story)
        if story_snap.get("active_characters"):
            story_snap["active_characters"] = list(story_snap["active_characters"])
        persona_snap = dict(ai_persona)

        active_chars = list(
            ai_session.get("active_chars_override")
            or story_snap.get("active_characters")
            or ["sayori", "natsuki", "yuri", "monika"]
        )

        temp_history = list(ai_session["history"]) + [{"role": "user", "content": user_prompt}]
        messages = ai_backend.build_messages(
            story_snap,
            persona_snap,
            temp_history,
            context_turns=cfg_snap.get("context_turns", 24),
            current_bg=ai_session.get("current_bg", "bg club_day"),
            current_music=ai_session.get("current_music", "t3"),
            active_chars_override=active_chars,
            affinities=ai_session.get("affinities"),
            story_memory=ai_session.get("story_memory"),
            memory_kv=ai_session.get("memory_kv"),
            day_number=ai_session.get("day_number", 1),
        )

        def _on_event(kind, data):
            with _ai_stream_lock:
                if ai_stream_state["cancelled"]:
                    return
                ai_stream_state["events"].append((kind, data))
                if kind == "beat":
                    ai_stream_state["emitted_count"] += 1

        def _is_cancelled():
            with _ai_stream_lock:
                return ai_stream_state["cancelled"]

        def _worker():
            ok, raw_res, emitted = ai_backend.call_chat_stream(
                cfg_snap,
                messages,
                active_chars,
                on_event=_on_event,
                cancel_check=_is_cancelled,
            )
            with _ai_stream_lock:
                if ai_stream_state["cancelled"]:
                    ai_stream_state["running"] = False
                    ai_stream_state["done"] = True
                    return
                if ok:
                    parsed = ai_backend.parse_ai_response(raw_res, active_characters=active_chars)
                    ai_stream_state["ok"] = True
                    ai_stream_state["parsed_final"] = parsed
                else:
                    ai_stream_state["ok"] = False
                    ai_stream_state["error"] = raw_res
                ai_stream_state["running"] = False
                ai_stream_state["done"] = True

        t = threading.Thread(target=_worker)
        t.daemon = True
        t.start()

    def ai_cancel_worker():
        with _ai_stream_lock:
            ai_stream_state["cancelled"] = True
            ai_stream_state["retry_requested"] = False
            ai_stream_state["running"] = False
            ai_stream_state["done"] = True
            ai_stream_state["ok"] = False
            ai_stream_state["error"] = "Cancelled by player."

    def ai_retry_from_wait():
        with _ai_stream_lock:
            ai_stream_state["cancelled"] = True
            ai_stream_state["retry_requested"] = True
            ai_stream_state["running"] = False
            ai_stream_state["done"] = True
            ai_stream_state["ok"] = False
            ai_stream_state["error"] = ""

    def ai_stream_is_slow(threshold=10.0):
        with _ai_stream_lock:
            if not ai_stream_state["running"] or ai_stream_state["done"]:
                return False
            started = float(ai_stream_state.get("started_at") or 0.0)
            return started > 0.0 and (time.time() - started) >= threshold

    def ai_pop_stream_event():
        with _ai_stream_lock:
            if ai_stream_state["events"]:
                return ai_stream_state["events"].pop(0)
            return None

    def ai_stream_has_activity():
        with _ai_stream_lock:
            return bool(ai_stream_state["events"]) or ai_stream_state["done"]

    def ai_run_connection_test():
        global ai_test_status, ai_test_ok
        ok, msg = ai_backend.test_connection(ai_cfg)
        ai_test_status = msg
        ai_test_ok = bool(ok)

    def ai_open_data_folder():
        ai_backend.open_data_folder()

    def ai_save_current_slot(slot_name):
        global ai_saves_cache, ai_test_status, ai_test_ok
        fname = ai_backend.save_story_slot(slot_name, ai_story, ai_persona, ai_session)
        ai_refresh_saves()
        ai_test_status = "Saved slot: " + slot_name
        ai_test_ok = True
        return fname

    def ai_autosave_current():
        global ai_saves_cache
        if not ai_cfg.get("autosave", True):
            return
        if not ai_session.get("active"):
            return
        if not (ai_session.get("history") or ai_session.get("transcript")):
            return
        mk = ai_session.get("memory_kv") or ai_backend.default_memory_kv()
        story_snap = dict(ai_story)
        persona_snap = dict(ai_persona)
        sess_snap = {
            "history": list(ai_session["history"]),
            "transcript": list(ai_session["transcript"]),
            "current_bg": ai_session.get("current_bg", "bg club_day"),
            "current_music": ai_session.get("current_music", "t3"),
            "last_choices": list(ai_session.get("last_choices", [])),
            "affinities": dict(ai_session.get("affinities", ai_backend.default_affinities())),
            "story_memory": list(ai_session.get("story_memory", [])),
            "memory_kv": {"kv": dict(mk.get("kv", {})), "events": list(mk.get("events", []))},
            "active_chars_override": list(ai_session["active_chars_override"]) if ai_session.get("active_chars_override") else None,
            "day_number": int(ai_session.get("day_number", 1)),
            "notebook_notes": copy.deepcopy(ai_session.get("notebook_notes", [])),
            "pinned_quotes": copy.deepcopy(ai_session.get("pinned_quotes", [])),
            "timeline": list(ai_session.get("timeline", [])),
        }
        title = ai_backend.render_persona_placeholders(story_snap.get("title", "Story"), persona_snap)[:28]
        auto_entry = {
            "filename": ai_backend.AUTOSAVE_FILENAME,
            "save_name": "Autosave: " + title,
            "story_title": story_snap.get("title", "Custom"),
            "persona_name": persona_snap.get("name", "Alex"),
            "saved_at": time.strftime("%Y-%m-%d %H:%M"),
            "turn_count": len(sess_snap["history"]) // 2,
            "is_autosave": True,
        }
        ai_saves_cache = [auto_entry] + [s for s in ai_saves_cache if s.get("filename") != ai_backend.AUTOSAVE_FILENAME]

        def _bg_write():
            try:
                ai_backend.save_autosave(story_snap, persona_snap, sess_snap)
            except Exception:
                pass

        t = threading.Thread(target=_bg_write)
        t.daemon = True
        t.start()

    def ai_load_saved_slot(filename):
        global ai_story, ai_persona
        data = ai_backend.load_story_slot(filename)
        if not data:
            return False
        ai_select_story(data.get("story_id") or ai_story.get("id"))
        ai_switch_persona(data.get("persona_id") or ai_persona.get("id"), announce_to_ai=False)
        ai_session["active"] = True
        ai_session["history"] = data.get("history", [])
        ai_session["transcript"] = data.get("transcript", [])
        ai_session["visible_chars"] = {}
        ai_session["char_sprites"] = {}
        ai_session["visible_order"] = []
        ai_session["current_bg"] = data.get("current_bg", "bg club_day")
        ai_session["current_music"] = data.get("current_music", "t3")
        ai_session["last_choices"] = data.get("last_choices", [])
        ai_session["affinities"] = data.get("affinities", ai_backend.default_affinities())
        ai_session["story_memory"] = data.get("story_memory", [])
        ai_session["memory_kv"] = ai_backend._ensure_memory_kv(data.get("memory_kv"))
        ai_session["active_chars_override"] = data.get("active_chars_override")
        ai_session["day_number"] = int(data.get("day_number", 1))
        ai_session["notebook_notes"] = data.get("notebook_notes", [])
        ai_session["pinned_quotes"] = data.get("pinned_quotes", [])
        ai_session["timeline"] = data.get("timeline", [])
        ai_session["undo_stack"] = []
        ai_session["last_error"] = ""
        return True

    def ai_delete_saved_slot(filename):
        ai_backend.delete_story_slot(filename)
        ai_refresh_saves()

    def ai_notebook_write():
        pname = ai_persona.get("name", "Maya")
        note = renpy.invoke_in_new_context(
            _ai_input_ctx,
            "Write in %s's worn notebook:" % pname,
            "",
            400,
        )
        if note and note.strip():
            ai_session["notebook_notes"].append({
                "day": int(ai_session.get("day_number", 1)),
                "text": note.strip(),
            })

    def ai_notebook_delete(idx):
        notes = ai_session.get("notebook_notes", [])
        if 0 <= idx < len(notes):
            notes.pop(idx)

    def ai_notebook_pin_last():
        tr = ai_session.get("transcript", [])
        for line in reversed(tr):
            if line and not line.startswith("["):
                entry = {"day": int(ai_session.get("day_number", 1)), "line": line}
                if entry not in ai_session["pinned_quotes"]:
                    ai_session["pinned_quotes"].append(entry)
                break

    def ai_pin_delete(idx):
        pins = ai_session.get("pinned_quotes", [])
        if 0 <= idx < len(pins):
            pins.pop(idx)

    def ai_record_timeline_snapshot(prompt_label, first_reply_snippet=""):
        tl = ai_session.get("timeline", [])
        mk = ai_session.get("memory_kv") or ai_backend.default_memory_kv()
        snap = {
            "turn_num": len(tl) + 1,
            "day": int(ai_session.get("day_number", 1)),
            "prompt_label": (prompt_label or "")[:80],
            "reply_snippet": (first_reply_snippet or "")[:90],
            "history": list(ai_session["history"]),
            "transcript": list(ai_session["transcript"]),
            "current_bg": ai_session["current_bg"],
            "current_music": ai_session["current_music"],
            "last_choices": list(ai_session["last_choices"]),
            "affinities": dict(ai_session["affinities"]),
            "story_memory": list(ai_session["story_memory"]),
            "memory_kv": {"kv": dict(mk.get("kv", {})), "events": list(mk.get("events", []))},
            "active_chars_override": list(ai_session["active_chars_override"]) if ai_session.get("active_chars_override") else None,
            "day_number": int(ai_session.get("day_number", 1)),
            "notebook_notes": copy.deepcopy(ai_session["notebook_notes"]),
            "pinned_quotes": copy.deepcopy(ai_session["pinned_quotes"]),
        }
        tl.append(snap)
        if len(tl) > 40:
            tl.pop(0)
        ai_session["timeline"] = tl

    def ai_branch_to_turn(idx):
        tl = ai_session.get("timeline", [])
        if not (0 <= idx < len(tl)):
            return False
        snap = tl[idx]
        mk = snap.get("memory_kv") or ai_backend.default_memory_kv()
        ai_session["history"] = list(snap["history"])
        ai_session["transcript"] = list(snap["transcript"])
        ai_session["last_choices"] = list(snap["last_choices"])
        ai_session["affinities"] = dict(snap["affinities"])
        ai_session["story_memory"] = list(snap["story_memory"])
        ai_session["memory_kv"] = {"kv": dict(mk.get("kv", {})), "events": list(mk.get("events", []))}
        ai_session["active_chars_override"] = list(snap["active_chars_override"]) if snap.get("active_chars_override") else None
        ai_session["day_number"] = int(snap.get("day_number", 1))
        ai_session["notebook_notes"] = copy.deepcopy(snap.get("notebook_notes", []))
        ai_session["pinned_quotes"] = copy.deepcopy(snap.get("pinned_quotes", []))
        ai_session["timeline"] = tl[:idx + 1]
        ai_session["undo_stack"] = []
        ai_session["last_error"] = ""
        ai_apply_background(snap["current_bg"], with_transition=True)
        ai_apply_music(snap["current_music"])
        return True

    def ai_set_pref_tab(tab_name):
        global _ai_pref_tab
        _ai_pref_tab = tab_name
        if tab_name == "saves":
            ai_refresh_saves()

    def _ai_get_input_widget():
        return renpy.get_widget("input", "input") or renpy.get_widget("input", "input", layer="transient")

    def ai_input_paste():
        clip = ai_backend.get_clipboard_text()
        if not clip:
            return
        w = _ai_get_input_widget()
        if w is None or not getattr(w, "editable", True):
            return
        clean = clip.replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
        allow = getattr(w, "allow", None)
        exclude = getattr(w, "exclude", None)
        filtered = "".join(
            c for c in clean
            if (not allow or c in allow) and (not exclude or c not in exclude)
        )
        if not filtered:
            return
        cur = getattr(w, "content", u"") or u""
        max_len = getattr(w, "length", None)
        if max_len:
            remaining = max_len - len(cur)
            if remaining <= 0:
                return
            filtered = filtered[:remaining]
        pos = max(0, min(len(cur), int(getattr(w, "caret_pos", len(cur)))))
        new_content = cur[:pos] + filtered + cur[pos:]
        w.caret_pos = pos + len(filtered)
        w.update_text(new_content, w.editable, check_size=True)
        renpy.display.render.redraw(w, 0)

    def ai_input_confirm():
        w = _ai_get_input_widget()
        if w is None:
            return u""
        content = getattr(w, "content", u"") or u""
        edit_text = getattr(w, "edit_text", u"") or u""
        if edit_text:
            pos = max(0, min(len(content), int(getattr(w, "caret_pos", len(content)))))
            content = content[:pos] + edit_text + content[pos:]
        return content

    def ai_input(prompt_text, default_val="", max_len=None):
        rv = renpy.input(prompt_text, default=default_val, length=max_len)
        if rv is None or isinstance(rv, bool):
            return None
        return rv

    def _ai_input_ctx(prompt_text, default_val, max_len):
        return ai_input(prompt_text, default_val, max_len)

    def ai_menu_edit_story(field, prompt_text, max_len):
        cur = ai_story.get(field, "")
        val = renpy.invoke_in_new_context(_ai_input_ctx, prompt_text, cur, max_len)
        if val is not None:
            val_s = val.strip()
            if val_s or field != "title":
                ai_story[field] = val_s
                ai_backend.save_stories(ai_stories)

    def ai_menu_paste_story(field):
        clip = ai_backend.get_clipboard_text()
        if clip:
            ai_story[field] = clip
            ai_backend.save_stories(ai_stories)

    def ai_menu_edit_persona(field, prompt_text, max_len):
        cur = ai_persona.get(field, "")
        val = renpy.invoke_in_new_context(_ai_input_ctx, prompt_text, cur, max_len)
        if val is not None:
            val_s = val.strip()
            if val_s or field != "name":
                ai_persona[field] = val_s
                ai_backend.save_personas(ai_personas)
                ai_sync_player_name()

    def ai_menu_paste_persona(field):
        clip = ai_backend.get_clipboard_text()
        if clip:
            ai_persona[field] = clip
            ai_backend.save_personas(ai_personas)
            ai_sync_player_name()

    def ai_menu_edit_cfg(field, prompt_text, max_len):
        cur = str(ai_cfg.get(field, ""))
        val = renpy.invoke_in_new_context(_ai_input_ctx, prompt_text, cur, max_len)
        if val is not None:
            ai_cfg[field] = val.strip()
            ai_backend.save_config(ai_cfg)

    def ai_menu_paste_api_key():
        global ai_test_status, ai_test_ok
        clip = ai_backend.get_clipboard_text()
        if clip:
            ai_cfg["api_key"] = clip.strip()
            ai_backend.save_config(ai_cfg)
            ai_test_status = "API key pasted from clipboard."
            ai_test_ok = True
        else:
            ai_test_status = "Clipboard is empty or has no plain text."
            ai_test_ok = False

    def ai_menu_save_slot():
        global ai_test_status, ai_test_ok
        if not ai_session.get("active"):
            ai_test_status = "Start a story first before saving a slot!"
            ai_test_ok = False
            return
        default_name = ai_story.get("title", "My Save")[:24]
        sname = renpy.invoke_in_new_context(_ai_input_ctx, "Save slot name:", default_name, 40)
        if sname is not None:
            ai_save_current_slot(sname.strip() or default_name)

    def ai_menu_prepare_load(filename):
        persistent.ai_pending_load = filename

    def ai_menu_export_transcript():
        global ai_test_status, ai_test_ok
        if ai_session.get("transcript"):
            path = ai_backend.export_transcript(ai_story, ai_persona, ai_session["transcript"])
            ai_test_status = "Transcript saved to: " + path
            ai_test_ok = True
        else:
            ai_test_status = "No dialogue to export yet. Start a story first!"
            ai_test_ok = False

    def ai_update_save_name():
        if ai_session.get("active"):
            st_title = ai_backend.render_persona_placeholders(ai_story.get("title", "AI Story"), ai_persona)
            p_name = ai_persona.get("name", "Maya")
            d_num = int(ai_session.get("day_number", 1))
            store.save_name = "%s - Day %d (%s)" % (st_title[:28], d_num, p_name)
