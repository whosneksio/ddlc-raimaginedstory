init python:
    def ai_after_renpy_load():
        global ai_cfg
        ai_cfg = ai_backend.load_config()
        with _ai_stream_lock:
            ai_stream_state["running"] = False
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
        if ai_session.get("active"):
            ai_ensure_ddlc_names()
            ai_sync_player_name()
            ai_update_save_name()

init 999 python:
    config.name = "Doki Doki Literature Club! - RAImaginedStory"
    config.replace_text = None
    if ai_after_renpy_load not in config.after_load_callbacks:
        config.after_load_callbacks.append(ai_after_renpy_load)

default ai_session = _ai_new_session_dict()


label ai_mod_entry:
    jump ai_mod_start_story


label ai_mod_hub(start_tab="stories"):
    $ ai_set_pref_tab(start_tab)
    $ ShowMenu("preferences")()
    return


label ai_mod_resume_loaded:
    $ ai_reload_all_data()
    if getattr(persistent, "ai_pending_load", None):
        $ ai_load_saved_slot(persistent.ai_pending_load)
        $ persistent.ai_pending_load = None
    $ ai_story = copy.deepcopy(ai_story)
    $ ai_persona = copy.deepcopy(ai_persona)
    $ ai_ensure_ddlc_names()
    $ ai_update_save_name()
    $ ai_apply_background(ai_session.get("current_bg", "bg club_day"), with_transition=True)
    $ ai_apply_music(ai_session.get("current_music", "t3"))
    $ _pending_user_prompt = ""
    jump ai_mod_generate_and_play


label ai_mod_start_story:
    $ ai_reload_all_data()
    $ ai_story = copy.deepcopy(ai_story)
    $ ai_persona = copy.deepcopy(ai_persona)
    $ ai_ensure_ddlc_names()
    $ ai_session = _ai_new_session_dict()
    $ ai_session["active"] = True
    $ ai_update_save_name()

    $ _start_bg = ai_story.get("starting_bg", "bg club_day")
    $ _start_music = ai_story.get("starting_music", "t3")
    $ ai_apply_background(_start_bg, with_transition=True)
    $ ai_apply_music(_start_music)

    if not ai_backend.is_api_ready(ai_cfg):
        "AI API is not configured yet. Opening Settings -> AI API so you can enter your URL, Key, and Model."
        $ ai_set_pref_tab("api")
        $ ShowMenu("preferences")()
        $ ai_reload_all_data()
        if not ai_backend.is_api_ready(ai_cfg):
            $ renpy.full_restart()

    $ _begin_prompt = ai_backend.render_persona_placeholders((ai_story.get("beginning_prompt") or "").strip(), ai_persona)
    $ _open_mode = ai_story.get("opening_mode", "literal_then_ai")

    if _open_mode == "literal_then_ai" and _begin_prompt:
        $ ai_session["transcript"].append("Narrator: " + _begin_prompt)
        $ ai_say_paginated(narrator, _begin_prompt)
        $ ai_record_literal_opening(_begin_prompt)
        $ ai_autosave_current()
        $ _first_trigger = "The opening scene above just occurred. Have the active characters appear and react naturally to %s to kick off the story." % ai_persona.get("name", "Alex")
    else:
        $ _first_trigger = "Begin the story now! Use the Beginning Prompt to set the opening moment and introduce the active characters speaking and reacting to %s." % ai_persona.get("name", "Alex")

    $ _pending_user_prompt = _first_trigger
    jump ai_mod_generate_and_play


label ai_mod_generate_and_play:
    while True:
        if _pending_user_prompt:
            $ ai_push_undo_snapshot(_pending_user_prompt)
            $ ai_start_stream_worker(_pending_user_prompt)

            $ _stream_done = False
            while not _stream_done:
                $ _ev = ai_pop_stream_event()
                if _ev is not None:
                    $ _ev_kind = _ev[0]
                    $ _ev_data = _ev[1]
                    if _ev_kind == "stage":
                        if ai_cfg.get("auto_bg", True) and _ev_data.get("background"):
                            $ ai_apply_background(_ev_data["background"], with_transition=True)
                        if ai_cfg.get("auto_music", True) and _ev_data.get("music"):
                            $ ai_apply_music(_ev_data["music"])
                    elif _ev_kind == "beat":
                        $ ai_say_beat(_ev_data)
                else:
                    if ai_stream_state["done"]:
                        $ _ev_tail = ai_pop_stream_event()
                        if _ev_tail is not None:
                            if _ev_tail[0] == "beat":
                                $ ai_say_beat(_ev_tail[1])
                        else:
                            $ _stream_done = True
                    else:
                        $ _wait_ok = renpy.call_screen("ai_thinking_overlay")

            if ai_stream_state["ok"] and ai_stream_state["parsed_final"]:
                $ _resp = ai_stream_state["parsed_final"]
                $ ai_session["last_error"] = ""
                $ ai_session["history"].append({"role": "user", "content": _pending_user_prompt})
                $ _compact_reply = ai_backend.compact_assistant_history(_resp) or _resp.get("raw_text", "")
                $ ai_session["history"].append({"role": "assistant", "content": _compact_reply})
                $ ai_session["history"], ai_session["story_memory"] = ai_backend.condense_history_into_memory(ai_session["history"], ai_session["story_memory"], ai_cfg.get("context_turns", 24), memory_kv=ai_session.get("memory_kv"), day_number=ai_session.get("day_number", 1))
                $ ai_apply_memory_and_affinity(_resp)

                if ai_stream_state["emitted_count"] == 0:
                    if ai_cfg.get("auto_bg", True) and _resp.get("background"):
                        $ ai_apply_background(_resp["background"], with_transition=True)
                    if ai_cfg.get("auto_music", True) and _resp.get("music"):
                        $ ai_apply_music(_resp["music"])
                    $ _beats = _resp.get("beats", [])
                    $ _b_idx = 0
                    while _b_idx < len(_beats):
                        $ ai_say_beat(_beats[_b_idx])
                        $ _b_idx += 1

                $ ai_session["last_choices"] = _resp.get("choices", [])
                $ _first_txt = (_resp.get("beats") or [{}])[0].get("text", "")
                $ ai_record_timeline_snapshot(_pending_user_prompt, _first_txt)
                $ ai_autosave_current()
                $ _pending_user_prompt = ""
            elif ai_stream_state.get("retry_requested"):
                $ ai_pop_undo()
            else:
                $ ai_session["last_error"] = ai_stream_state.get("error", "Unknown error")
                if ai_session["undo_stack"]:
                    $ ai_session["undo_stack"].pop()
                $ _pending_user_prompt = ""

        if not _pending_user_prompt:
            $ _turn = renpy.call_screen("ai_player_turn_overlay")

            if _turn is None:
                $ _pending_user_prompt = "[Continue the scene naturally]"
            else:
                $ _tcmd = _turn[0]

                if _tcmd == "say":
                    $ _player_text = _turn[1].strip()
                    if _player_text:
                        $ _pname = ai_persona.get("name", "Player")
                        $ ai_session["transcript"].append("%s: %s" % (_pname, _player_text))
                        $ _pending_user_prompt = "%s says/does: %s" % (_pname, _player_text)

                elif _tcmd == "custom_input":
                    $ _pname = ai_persona.get("name", "Player")
                    $ _typed = ai_input("What does %s say or do? (Tip: /ooc <note> directs the plot)" % _pname, default_val="", max_len=500)
                    if _typed and _typed.strip():
                        $ _typed = _typed.strip()
                        if _typed.lower().startswith("/ooc ") or _typed.lower().startswith("/dir "):
                            $ _dir_note = _typed[5:].strip()
                            $ ai_session["transcript"].append("[Director: %s]" % _dir_note)
                            $ _pending_user_prompt = "[DIRECTOR INSTRUCTION: %s. Stage and act out this plot shift seamlessly in-character.]" % _dir_note
                        else:
                            $ ai_session["transcript"].append("%s: %s" % (_pname, _typed))
                            $ _pending_user_prompt = "%s says/does: %s" % (_pname, _typed)

                elif _tcmd == "direct_scene":
                    $ _dir_note = ai_input("Director note (e.g. 'skip to festival', 'Natsuki drops cupcakes'):", default_val="", max_len=400)
                    if _dir_note and _dir_note.strip():
                        $ _dir_note = _dir_note.strip()
                        $ ai_session["transcript"].append("[Director: %s]" % _dir_note)
                        $ _pending_user_prompt = "[DIRECTOR INSTRUCTION: %s. Stage and act out this plot shift seamlessly in-character.]" % _dir_note

                elif _tcmd == "scene_jump":
                    $ _j_char = _turn[1]
                    $ _j_bg = _turn[2]
                    $ _j_music = _turn[3]
                    $ _j_desc = _turn[4]
                    if _j_char == "all":
                        $ ai_session["active_chars_override"] = None
                    else:
                        $ ai_session["active_chars_override"] = [_j_char]
                        $ ai_hide_other_chars(_j_char)
                    if _j_bg:
                        $ ai_apply_background(_j_bg, with_transition=True)
                    if _j_music:
                        $ ai_apply_music(_j_music)
                    $ ai_session["transcript"].append("[Scene Jump: %s]" % _j_desc)
                    $ _pending_user_prompt = "[DIRECTOR INSTRUCTION: Transition smoothly to '%s'. Only the currently present character(s) should be on screen and speak.]" % _j_desc

                elif _tcmd == "continue_scene":
                    $ _pending_user_prompt = "[Continue the scene; characters keep talking or reacting.]"

                elif _tcmd == "share_notebook":
                    $ _nb_text = _turn[1].strip()
                    $ _pname = ai_persona.get("name", "Maya")
                    $ ai_session["transcript"].append("[%s shares from notebook: %s]" % (_pname, _nb_text))
                    $ _pending_user_prompt = "[%s opens their worn notebook and nervously shares this entry aloud with everyone: \"%s\". Characters should react gently and thoughtfully.]" % (_pname, _nb_text)

                elif _tcmd == "next_day":
                    $ _nd_bg = _turn[1]
                    $ _nd_music = _turn[2]
                    $ _nd_desc = _turn[3]
                    $ _prev_day = int(ai_session.get("day_number", 1))
                    $ _recent_lines = [l for l in ai_session.get("transcript", [])[-6:] if not l.startswith("[")]
                    if _recent_lines:
                        $ ai_session["story_memory"].append("Day %d recap: %s" % (_prev_day, " / ".join(_recent_lines)[:180]))
                    $ ai_session["day_number"] = _prev_day + 1
                    $ ai_update_save_name()
                    $ ai_session["active_chars_override"] = None
                    $ ai_apply_background("bg black", with_transition=True)
                    $ renpy.say(narrator, "Day %d - %s" % (ai_session["day_number"], _nd_desc))
                    $ ai_apply_background(_nd_bg, with_transition=True)
                    $ ai_apply_music(_nd_music)
                    $ ai_session["transcript"].append("--- Day %d: %s ---" % (ai_session["day_number"], _nd_desc))
                    $ ai_autosave_current()
                    $ _pending_user_prompt = "[DIRECTOR INSTRUCTION: It is now Day %d (%s). Carry over memories and relationships from previous days and open the new day naturally with the club members greeting %s.]" % (ai_session["day_number"], _nd_desc, ai_persona.get("name", "Maya"))

                elif _tcmd == "branch_turn":
                    $ ai_branch_to_turn(_turn[1])
                    $ ai_autosave_current()

                elif _tcmd == "retry":
                    $ _prev = ai_session.get("last_user_prompt")
                    if _prev:
                        $ ai_pop_undo()
                        $ _pending_user_prompt = _prev

                elif _tcmd == "undo":
                    $ ai_pop_undo()
                    $ ai_autosave_current()

                elif _tcmd == "open_hub":
                    $ ai_autosave_current()
                    $ ai_set_pref_tab(_turn[1])
                    $ ShowMenu("preferences")()
                    $ ai_sync_player_name()
                    $ ai_update_save_name()
