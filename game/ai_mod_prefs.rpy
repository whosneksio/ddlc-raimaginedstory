screen ai_pref_stories_panel():
    style_prefix "ai_ui"
    vbox:
        xsize 850
        spacing 10

        frame:
            xfill True
            xpadding 12
            ypadding 10
            background Solid("#fff4f9")
            vbox:
                spacing 8
                hbox:
                    xfill True
                    text "Select Story:" size 16 color "#552244" bold True yalign 0.5
                    hbox:
                        xalign 1.0
                        spacing 8
                        textbutton "+ New Story":
                            xpadding 10
                            ypadding 5
                            background Solid("#5ea675")
                            hover_background Solid("#458a5b")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_create_new_story)
                        textbutton "Delete":
                            xpadding 10
                            ypadding 5
                            background Solid("#cc6677")
                            hover_background Solid("#aa4455")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_delete_story, ai_story.get("id"))
                hbox:
                    spacing 6
                    for st in ai_stories[:4]:
                        $ _st_sel = (st.get("id") == ai_story.get("id"))
                        textbutton ai_safe_ui(st.get("title", "Untitled")[:24]):
                            xpadding 10
                            ypadding 6
                            background (Solid("#ff66aa") if _st_sel else Solid("#f2cde0"))
                            hover_background Solid("#ff88c2")
                            text_size 13
                            text_color ("#ffffff" if _st_sel else "#441133")
                            action Function(ai_select_story, st.get("id"))
                if len(ai_stories) > 4:
                    hbox:
                        spacing 6
                        for st in ai_stories[4:8]:
                            $ _st_sel = (st.get("id") == ai_story.get("id"))
                            textbutton ai_safe_ui(st.get("title", "Untitled")[:24]):
                                xpadding 10
                                ypadding 6
                                background (Solid("#ff66aa") if _st_sel else Solid("#f2cde0"))
                                hover_background Solid("#ff88c2")
                                text_size 13
                                text_color ("#ffffff" if _st_sel else "#441133")
                                action Function(ai_select_story, st.get("id"))

        frame:
            xfill True
            xpadding 12
            ypadding 8
            background Solid("#fff4f9")
            hbox:
                xfill True
                text ("Title: " + ai_safe_ui(ai_story.get("title", ""))) size 16 color "#441133" bold True yalign 0.5
                textbutton "Edit Title":
                    xalign 1.0
                    xpadding 12
                    ypadding 5
                    background Solid("#ff77bb")
                    text_size 13
                    text_color "#ffffff"
                    action Function(ai_menu_edit_story, "title", "Story Title:", 80)

        frame:
            xfill True
            xpadding 12
            ypadding 10
            background Solid("#fff4f9")
            vbox:
                spacing 6
                hbox:
                    xfill True
                    text "Beginning Prompt (Opening Scene):" size 16 color "#552244" bold True
                    hbox:
                        xalign 1.0
                        spacing 6
                        textbutton "Edit":
                            xpadding 12
                            ypadding 4
                            background Solid("#ff77bb")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_menu_edit_story, "beginning_prompt", "Beginning Prompt:", 1200)
                        textbutton "Paste Clipboard":
                            xpadding 10
                            ypadding 4
                            background Solid("#b06c90")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_menu_paste_story, "beginning_prompt")
                text (ai_safe_ui(ai_story.get("beginning_prompt", "")) or "(empty)") size 14 color "#331122"

        hbox:
            spacing 8
            text "Opening Mode:" size 15 color "#552244" bold True yalign 0.5
            $ _om = ai_story.get("opening_mode", "literal_then_ai")
            textbutton "Show Prompt First, Then AI":
                xpadding 10
                ypadding 5
                background (Solid("#ff66aa") if _om == "literal_then_ai" else Solid("#e8cde0"))
                text_size 13
                text_color ("#ffffff" if _om == "literal_then_ai" else "#441133")
                action Function(ai_set_story_field, "opening_mode", "literal_then_ai")
            textbutton "AI Expands Prompt Directly":
                xpadding 10
                ypadding 5
                background (Solid("#ff66aa") if _om == "ai_expand" else Solid("#e8cde0"))
                text_size 13
                text_color ("#ffffff" if _om == "ai_expand" else "#441133")
                action Function(ai_set_story_field, "opening_mode", "ai_expand")

        frame:
            xfill True
            xpadding 12
            ypadding 10
            background Solid("#fff4f9")
            vbox:
                spacing 6
                hbox:
                    xfill True
                    text "Tone & Rules:" size 16 color "#552244" bold True
                    hbox:
                        xalign 1.0
                        spacing 6
                        textbutton "Edit":
                            xpadding 12
                            ypadding 4
                            background Solid("#ff77bb")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_menu_edit_story, "tone_and_rules", "Narrative Tone & AI Director Rules:", 800)
                        textbutton "Paste Clipboard":
                            xpadding 10
                            ypadding 4
                            background Solid("#b06c90")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_menu_paste_story, "tone_and_rules")
                text (ai_safe_ui(ai_story.get("tone_and_rules", "")) or "(none)") size 14 color "#331122"

        hbox:
            spacing 8
            text "Characters:" size 15 color "#552244" bold True yalign 0.5
            $ _ac = ai_story.get("active_characters", [])
            for _cid, _clabel in [("sayori", "Sayori"), ("natsuki", "Natsuki"), ("yuri", "Yuri"), ("monika", "Monika")]:
                $ _on = (_cid in _ac)
                textbutton (("(On) " if _on else "(Off) ") + _clabel):
                    xpadding 10
                    ypadding 5
                    background (Solid("#ff77bb") if _on else Solid("#e8cde0"))
                    text_size 13
                    text_color ("#ffffff" if _on else "#441133")
                    action Function(ai_toggle_story_char, ai_story, _cid)

        text "Starting Background:" size 15 color "#552244" bold True
        hbox:
            spacing 6
            for _bg_id, _bg_name in ai_backend.BACKGROUND_OPTIONS[:5]:
                $ _bgsel = (ai_story.get("starting_bg") == _bg_id)
                textbutton _bg_name:
                    xpadding 9
                    ypadding 4
                    background (Solid("#ff77bb") if _bgsel else Solid("#e8cde0"))
                    text_size 13
                    text_color ("#ffffff" if _bgsel else "#441133")
                    action Function(ai_set_story_field, "starting_bg", _bg_id)
        hbox:
            spacing 6
            for _bg_id, _bg_name in ai_backend.BACKGROUND_OPTIONS[5:]:
                $ _bgsel = (ai_story.get("starting_bg") == _bg_id)
                textbutton _bg_name:
                    xpadding 9
                    ypadding 4
                    background (Solid("#ff77bb") if _bgsel else Solid("#e8cde0"))
                    text_size 13
                    text_color ("#ffffff" if _bgsel else "#441133")
                    action Function(ai_set_story_field, "starting_bg", _bg_id)

        text "Starting Music:" size 15 color "#552244" bold True
        hbox:
            spacing 6
            for _m_id, _m_name in ai_backend.MUSIC_OPTIONS[:5]:
                $ _msel = (ai_story.get("starting_music") == _m_id)
                textbutton _m_name:
                    xpadding 9
                    ypadding 4
                    background (Solid("#ff77bb") if _msel else Solid("#e8cde0"))
                    text_size 13
                    text_color ("#ffffff" if _msel else "#441133")
                    action Function(ai_set_story_field, "starting_music", _m_id)
        hbox:
            spacing 6
            for _m_id, _m_name in ai_backend.MUSIC_OPTIONS[5:]:
                $ _msel = (ai_story.get("starting_music") == _m_id)
                textbutton _m_name:
                    xpadding 9
                    ypadding 4
                    background (Solid("#ff77bb") if _msel else Solid("#e8cde0"))
                    text_size 13
                    text_color ("#ffffff" if _msel else "#441133")
                    action Function(ai_set_story_field, "starting_music", _m_id)

        null height 4
        textbutton ("Start This Story as " + ai_safe_ui(ai_persona.get("name", "Alex"))):
            xfill True
            ypadding 10
            background Solid("#ff4da6")
            hover_background Solid("#e62e8a")
            text_xalign 0.5
            text_size 17
            text_color "#ffffff"
            action Start("ai_mod_start_story")


screen ai_pref_personas_panel():
    style_prefix "ai_ui"
    vbox:
        xsize 850
        spacing 10

        frame:
            xfill True
            xpadding 12
            ypadding 10
            background Solid("#fff4f9")
            vbox:
                spacing 8
                hbox:
                    xfill True
                    text "Saved Personas:" size 16 color "#552244" bold True yalign 0.5
                    hbox:
                        xalign 1.0
                        spacing 8
                        textbutton "+ New Persona":
                            xpadding 10
                            ypadding 5
                            background Solid("#5ea675")
                            hover_background Solid("#458a5b")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_create_new_persona)
                        textbutton "Delete":
                            xpadding 10
                            ypadding 5
                            background Solid("#cc6677")
                            hover_background Solid("#aa4455")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_delete_persona, ai_persona.get("id"))
                hbox:
                    spacing 6
                    for p in ai_personas[:5]:
                        $ _p_sel = (p.get("id") == ai_persona.get("id"))
                        textbutton ("%s (%s)" % (ai_safe_ui(p.get("name", "Player")), ai_safe_ui(p.get("pronouns", "")))):
                            xpadding 10
                            ypadding 6
                            background (Solid("#ff66aa") if _p_sel else Solid("#f2cde0"))
                            hover_background Solid("#ff88c2")
                            text_size 13
                            text_color ("#ffffff" if _p_sel else "#441133")
                            action Function(ai_switch_persona, p.get("id"), True)

        frame:
            xfill True
            xpadding 12
            ypadding 10
            background Solid("#fff4f9")
            hbox:
                xfill True
                text ("Display Name: " + ai_safe_ui(ai_persona.get("name", ""))) size 16 color "#441133" bold True yalign 0.5
                textbutton "Edit Name":
                    xalign 1.0
                    xpadding 12
                    ypadding 5
                    background Solid("#ff77bb")
                    text_size 13
                    text_color "#ffffff"
                    action Function(ai_menu_edit_persona, "name", "Persona Name:", 40)

        frame:
            xfill True
            xpadding 12
            ypadding 10
            background Solid("#fff4f9")
            hbox:
                xfill True
                text ("Pronouns: " + ai_safe_ui(ai_persona.get("pronouns", ""))) size 16 color "#441133" bold True yalign 0.5
                hbox:
                    xalign 1.0
                    spacing 6
                    for _pr in ["he/him", "she/her", "they/them"]:
                        textbutton _pr:
                            xpadding 10
                            ypadding 4
                            background (Solid("#ff66aa") if ai_persona.get("pronouns") == _pr else Solid("#e8cde0"))
                            text_size 13
                            text_color ("#ffffff" if ai_persona.get("pronouns") == _pr else "#441133")
                            action Function(ai_set_persona_field, "pronouns", _pr)
                    textbutton "Custom":
                        xpadding 10
                        ypadding 4
                        background Solid("#b06c90")
                        text_size 13
                        text_color "#ffffff"
                        action Function(ai_menu_edit_persona, "pronouns", "Custom Pronouns:", 30)

        frame:
            xfill True
            xpadding 12
            ypadding 10
            background Solid("#fff4f9")
            vbox:
                spacing 6
                hbox:
                    xfill True
                    text "Personality & Traits:" size 16 color "#552244" bold True
                    hbox:
                        xalign 1.0
                        spacing 6
                        textbutton "Edit":
                            xpadding 12
                            ypadding 4
                            background Solid("#ff77bb")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_menu_edit_persona, "personality", "Persona Personality & Traits:", 600)
                        textbutton "Paste Clipboard":
                            xpadding 10
                            ypadding 4
                            background Solid("#b06c90")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_menu_paste_persona, "personality")
                text ai_safe_ui(ai_persona.get("personality", "")) size 14 color "#331122"

        frame:
            xfill True
            xpadding 12
            ypadding 10
            background Solid("#fff4f9")
            vbox:
                spacing 6
                hbox:
                    xfill True
                    text "Appearance & Backstory:" size 16 color "#552244" bold True
                    hbox:
                        xalign 1.0
                        spacing 6
                        textbutton "Edit":
                            xpadding 12
                            ypadding 4
                            background Solid("#ff77bb")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_menu_edit_persona, "backstory", "Persona Appearance & Backstory:", 600)
                        textbutton "Paste Clipboard":
                            xpadding 10
                            ypadding 4
                            background Solid("#b06c90")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_menu_paste_persona, "backstory")
                text ai_safe_ui(ai_persona.get("backstory", "")) size 14 color "#331122"


screen ai_pref_api_panel():
    style_prefix "ai_ui"
    vbox:
        xsize 850
        spacing 10

        hbox:
            xfill True
            text "AI API (OpenAI-Compatible)" size 18 color "#552244" bold True yalign 0.5

        frame:
            xfill True
            xpadding 12
            ypadding 9
            background Solid("#fff4f9")
            hbox:
                xfill True
                $ _disp_url = (ai_cfg.get("url") or "").strip() or "(not set)"
                text ("URL: " + ai_safe_ui(_disp_url)) size 14 color "#441133" yalign 0.5
                textbutton "Edit URL":
                    xalign 1.0
                    xpadding 12
                    ypadding 4
                    background Solid("#ff77bb")
                    text_size 13
                    text_color "#ffffff"
                    action Function(ai_menu_edit_cfg, "url", "Chat Completions URL (e.g. https://your-endpoint/v1/chat/completions):", 260)

        frame:
            xfill True
            xpadding 12
            ypadding 9
            background Solid("#fff4f9")
            hbox:
                xfill True
                $ _raw_k = ai_backend.get_effective_api_key(ai_cfg)
                $ _disp_k = _raw_k if _ai_show_key else ai_backend.mask_api_key(_raw_k)
                text ("Key: " + _disp_k) size 15 color "#441133" bold True yalign 0.5
                hbox:
                    xalign 1.0
                    spacing 6
                    textbutton ("Hide" if _ai_show_key else "Show"):
                        xpadding 10
                        ypadding 4
                        background Solid("#cc99bb")
                        text_size 13
                        text_color "#ffffff"
                        action Function(ai_toggle_show_key)
                    textbutton "Type Key":
                        xpadding 10
                        ypadding 4
                        background Solid("#ff77bb")
                        text_size 13
                        text_color "#ffffff"
                        action Function(ai_menu_edit_cfg, "api_key", "API Key (leave empty only for local endpoints):", 240)
                    textbutton "Paste Clipboard":
                        xpadding 10
                        ypadding 4
                        background Solid("#5ea675")
                        text_size 13
                        text_color "#ffffff"
                        action Function(ai_menu_paste_api_key)

        frame:
            xfill True
            xpadding 12
            ypadding 9
            background Solid("#fff4f9")
            hbox:
                xfill True
                $ _disp_model = (ai_cfg.get("model") or "").strip() or "(not set)"
                text ("Model: " + ai_safe_ui(_disp_model)) size 15 color "#441133" bold True yalign 0.5
                textbutton "Edit Model":
                    xalign 1.0
                    xpadding 12
                    ypadding 4
                    background Solid("#ff77bb")
                    text_size 13
                    text_color "#ffffff"
                    action Function(ai_menu_edit_cfg, "model", "Model ID:", 140)

        frame:
            xfill True
            xpadding 12
            ypadding 9
            background Solid("#fff4f9")
            vbox:
                spacing 8
                hbox:
                    spacing 18
                    hbox:
                        spacing 6
                        text ("Temp: %.2f" % float(ai_cfg.get("temperature", 0.85))) size 14 color "#441133" yalign 0.5
                        textbutton "-":
                            xpadding 8
                            ypadding 3
                            background Solid("#e0b8d0")
                            text_size 13
                            action Function(ai_adjust_float, "temperature", -0.1, 0.1, 1.5)
                        textbutton "+":
                            xpadding 8
                            ypadding 3
                            background Solid("#e0b8d0")
                            text_size 13
                            action Function(ai_adjust_float, "temperature", 0.1, 0.1, 1.5)

                    hbox:
                        spacing 6
                        text ("Max Tokens: %d" % int(ai_cfg.get("max_tokens", 1100))) size 14 color "#441133" yalign 0.5
                        textbutton "-":
                            xpadding 8
                            ypadding 3
                            background Solid("#e0b8d0")
                            text_size 13
                            action Function(ai_adjust_int, "max_tokens", -200, 300, 4000)
                        textbutton "+":
                            xpadding 8
                            ypadding 3
                            background Solid("#e0b8d0")
                            text_size 13
                            action Function(ai_adjust_int, "max_tokens", 200, 300, 4000)

                    hbox:
                        spacing 6
                        text ("Context: %d" % int(ai_cfg.get("context_turns", 24))) size 14 color "#441133" yalign 0.5
                        textbutton "-":
                            xpadding 8
                            ypadding 3
                            background Solid("#e0b8d0")
                            text_size 13
                            action Function(ai_adjust_int, "context_turns", -4, 4, 60)
                        textbutton "+":
                            xpadding 8
                            ypadding 3
                            background Solid("#e0b8d0")
                            text_size 13
                            action Function(ai_adjust_int, "context_turns", 4, 4, 60)

                hbox:
                    spacing 6
                    textbutton (("(On) " if ai_cfg.get("stream", True) else "(Off) ") + "Streaming"):
                        xpadding 9
                        ypadding 4
                        background Solid("#f0d0e4")
                        text_size 12
                        text_color "#441133"
                        action Function(ai_toggle_cfg_bool, "stream")
                    textbutton (("(On) " if ai_cfg.get("auto_bg", True) else "(Off) ") + "Backgrounds"):
                        xpadding 9
                        ypadding 4
                        background Solid("#f0d0e4")
                        text_size 12
                        text_color "#441133"
                        action Function(ai_toggle_cfg_bool, "auto_bg")
                    textbutton (("(On) " if ai_cfg.get("auto_music", True) else "(Off) ") + "Music"):
                        xpadding 9
                        ypadding 4
                        background Solid("#f0d0e4")
                        text_size 12
                        text_color "#441133"
                        action Function(ai_toggle_cfg_bool, "auto_music")
                    textbutton (("(On) " if ai_cfg.get("auto_sfx", True) else "(Off) ") + "Sound FX"):
                        xpadding 9
                        ypadding 4
                        background Solid("#f0d0e4")
                        text_size 12
                        text_color "#441133"
                        action Function(ai_toggle_cfg_bool, "auto_sfx")
                    textbutton (("(On) " if ai_cfg.get("allow_suggested_choices", True) else "(Off) ") + "Choices"):
                        xpadding 9
                        ypadding 4
                        background Solid("#f0d0e4")
                        text_size 12
                        text_color "#441133"
                        action Function(ai_toggle_cfg_bool, "allow_suggested_choices")

        hbox:
            spacing 10
            textbutton "Test API Connection":
                xpadding 16
                ypadding 8
                background Solid("#449977")
                hover_background Solid("#337755")
                text_size 15
                text_color "#ffffff"
                action Function(ai_run_connection_test)

        if ai_test_status:
            frame:
                xfill True
                xpadding 12
                ypadding 8
                background (Solid("#eef7f2") if ai_test_ok else Solid("#fff0f2"))
                text ai_safe_ui(ai_test_status) size 14 color ("#224433" if ai_test_ok else "#881122")


screen ai_pref_saves_panel():
    style_prefix "ai_ui"
    vbox:
        xsize 850
        spacing 10

        hbox:
            xfill True
            text "Story Save Slots" size 18 color "#552244" bold True yalign 0.5
            hbox:
                xalign 1.0
                spacing 8
                $ _as_on = bool(ai_cfg.get("autosave", True))
                textbutton (("(On) " if _as_on else "(Off) ") + "Autosave"):
                    xpadding 10
                    ypadding 6
                    background (Solid("#7799bb") if _as_on else Solid("#d0b8c8"))
                    text_size 13
                    text_color "#ffffff"
                    action Function(ai_toggle_cfg_bool, "autosave")
                textbutton "+ Save Current Story":
                    xpadding 12
                    ypadding 6
                    background Solid("#5ea675")
                    hover_background Solid("#458a5b")
                    text_size 13
                    text_color "#ffffff"
                    action Function(ai_menu_save_slot)
                textbutton "Export Transcript":
                    xpadding 12
                    ypadding 6
                    background Solid("#9977bb")
                    hover_background Solid("#775599")
                    text_size 13
                    text_color "#ffffff"
                    action Function(ai_menu_export_transcript)
                textbutton "Data Folder":
                    xpadding 10
                    ypadding 6
                    background Solid("#ff77bb")
                    text_size 13
                    text_color "#ffffff"
                    action Function(ai_open_data_folder)
                textbutton "Reload JSON":
                    xpadding 10
                    ypadding 6
                    background Solid("#66aa88")
                    text_size 13
                    text_color "#ffffff"
                    action Function(ai_reload_all_data)

        if ai_test_status:
            frame:
                xfill True
                xpadding 10
                ypadding 7
                background (Solid("#eef7f2") if ai_test_ok else Solid("#fff0f2"))
                text ai_safe_ui(ai_test_status) size 13 color ("#224433" if ai_test_ok else "#881122")

        if not ai_saves_cache:
            frame:
                xfill True
                xpadding 12
                ypadding 10
                background Solid("#fff4f9")
                text "No saved story slots yet. Start a story and click '+ Save Current Story' anytime." size 14 color "#664455"
        for sv in ai_saves_cache[:8]:
            $ _is_auto = bool(sv.get("is_autosave"))
            frame:
                xfill True
                xpadding 12
                ypadding 8
                background (Solid("#eef5ff") if _is_auto else Solid("#fff4f9"))
                hbox:
                    xfill True
                    vbox:
                        xsize 580
                        spacing 2
                        text ai_safe_ui(sv.get("save_name", "Save")) size 15 color "#441133" bold True
                        text ("%s  |  Persona: %s  |  Turns: %d  |  %s" % (ai_safe_ui(sv.get("story_title", "")), ai_safe_ui(sv.get("persona_name", "")), sv.get("turn_count", 0), sv.get("saved_at", ""))) size 12 color "#664455"
                    hbox:
                        xalign 1.0
                        yalign 0.5
                        spacing 6
                        textbutton "Load":
                            xpadding 12
                            ypadding 5
                            background Solid("#ff77bb")
                            text_size 13
                            text_color "#ffffff"
                            action [Function(ai_menu_prepare_load, sv.get("filename")), Start("ai_mod_resume_loaded")]
                        textbutton "Delete":
                            xpadding 10
                            ypadding 5
                            background Solid("#cc6677")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_delete_saved_slot, sv.get("filename"))

        frame:
            xfill True
            xpadding 12
            ypadding 10
            background Solid("#fff4f9")
            vbox:
                spacing 6
                text "Current Relationships & Story Memory:" size 15 color "#552244" bold True
                hbox:
                    spacing 18
                    for _cid in ("sayori", "natsuki", "yuri", "monika"):
                        $ _sc = int(ai_session["affinities"].get(_cid, 50))
                        text ("%s: %d (%s)" % (_cid.capitalize(), _sc, ai_backend.affinity_label(_sc))) size 13 color "#441133"
                if ai_session.get("story_memory"):
                    for _mem in ai_session["story_memory"][-6:]:
                        text ("- " + ai_safe_ui(_mem)) size 12 color "#553344"
                else:
                    text "Key story memories will appear here automatically as you play." size 12 color "#775566"
