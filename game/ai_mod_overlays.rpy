init python:
    def ai_poll_worker():
        if ai_stream_has_activity():
            renpy.end_interaction(True)
        elif ai_stream_is_slow(10.0) and not ai_stream_state.get("slow_notified"):
            ai_stream_state["slow_notified"] = True
            renpy.restart_interaction()

    def ai_adjust_float(key, delta, min_v, max_v):
        val = float(ai_cfg.get(key, 0.85)) + delta
        val = max(min_v, min(max_v, round(val, 2)))
        ai_cfg[key] = val
        ai_backend.save_config(ai_cfg)

    def ai_adjust_int(key, delta, min_v, max_v):
        val = int(ai_cfg.get(key, 1000)) + delta
        val = max(min_v, min(max_v, val))
        ai_cfg[key] = val
        ai_backend.save_config(ai_cfg)

    def ai_toggle_cfg_bool(key):
        ai_cfg[key] = not bool(ai_cfg.get(key, True))
        ai_backend.save_config(ai_cfg)

    def ai_set_model(model_id):
        ai_cfg["model"] = model_id
        ai_backend.save_config(ai_cfg)

    def ai_set_story_field(field, value):
        ai_story[field] = value
        ai_backend.save_stories(ai_stories)

    def ai_set_persona_field(field, value):
        ai_persona[field] = value
        ai_backend.save_personas(ai_personas)
        ai_sync_player_name()

    _ai_show_key = False
    def ai_toggle_show_key():
        global _ai_show_key
        _ai_show_key = not _ai_show_key

    def ai_safe_ui(val):
        return ai_escape_renpy_text(val)

init 999 python:
    _gui_mod = getattr(store, "gui", None)
    _ai_font = getattr(_gui_mod, "text_font", None) if _gui_mod else None
    if not _ai_font or not renpy.loadable(_ai_font):
        _ai_font = style.default.font

    _ai_choice_idle_bg = Frame("gui/button/choice_idle_background.png", 15, 5) if renpy.loadable("gui/button/choice_idle_background.png") else Solid("#ffe6f4")
    _ai_choice_hover_bg = Frame("gui/button/choice_hover_background.png", 15, 5) if renpy.loadable("gui/button/choice_hover_background.png") else Solid("#ffbde1")

    style.ai_ui_text = Style(style.default)
    style.ai_ui_text.font = _ai_font
    style.ai_ui_text.outlines = []
    style.ai_ui_text.drop_shadow = None
    style.ai_ui_text.antialias = True

    style.ai_ui_button = Style(style.default)
    style.ai_ui_button.background = None

    style.ai_ui_button_text = Style(style.ai_ui_text)
    style.ai_ui_button_text.outlines = []
    style.ai_ui_button_text.drop_shadow = None
    style.ai_ui_button_text.bold = False

    style.ai_ui_frame = Style(style.default)

    style.ai_ui_input = Style(style.input)
    style.ai_ui_input.font = _ai_font
    style.ai_ui_input.size = 17
    style.ai_ui_input.color = "#221118"
    style.ai_ui_input.outlines = []
    style.ai_ui_input.drop_shadow = None
    style.ai_ui_input.antialias = True

    style.ai_ui_vscrollbar = Style(style.vscrollbar)
    style.ai_ui_vscrollbar.xmaximum = 8
    style.ai_ui_vscrollbar.base_bar = Solid("#f7e0ec")
    style.ai_ui_vscrollbar.thumb = Solid("#df88b8")
    style.ai_ui_vscrollbar.hover_thumb = Solid("#bb5599")
    style.ai_ui_vscrollbar.thumb_offset = 0
    style.ai_ui_vscrollbar.top_gutter = 0
    style.ai_ui_vscrollbar.bottom_gutter = 0


screen ai_thinking_overlay():
    modal True
    zorder 150
    style_prefix "ai_ui"
    timer 0.05 repeat True action Function(ai_poll_worker)

    frame:
        xalign 0.5
        yalign 0.96
        padding (1, 1)
        background Solid("#d890b888")
        frame:
            xpadding 16
            ypadding 6
            background Solid("#fff7fbe0")
            hbox:
                spacing 14
                if ai_stream_state.get("slow_notified") or ai_stream_is_slow(10.0):
                    text "Taking a while..." size 15 color "#883355" yalign 0.5
                    textbutton "Retry":
                        text_size 14
                        text_color "#ff3388"
                        text_hover_color "#cc1166"
                        yalign 0.5
                        action [Function(ai_retry_from_wait), Return(False)]
                else:
                    text "Writing..." size 15 color "#663355" yalign 0.5
                textbutton "Cancel":
                    text_size 13
                    text_color "#995577"
                    text_hover_color "#ff4499"
                    yalign 0.5
                    action [Function(ai_cancel_worker), Return(False)]


screen ai_scene_jump_popup():
    modal True
    zorder 200
    style_prefix "ai_ui"
    add Solid("#00000088")

    frame:
        xalign 0.5
        yalign 0.5
        xsize 680
        padding (2, 2)
        background Solid("#d88bb8")
        frame:
            xfill True
            xpadding 22
            ypadding 18
            background Solid("#fff7fb")
            vbox:
                spacing 12
                hbox:
                    xfill True
                    text "Scene & 1-on-1 Hangout Jump" size 21 color "#552244" bold True
                    textbutton "Close":
                        xalign 1.0
                        xpadding 12
                        ypadding 5
                        background Solid("#cc77aa")
                        hover_background Solid("#aa5588")
                        text_size 14
                        text_color "#ffffff"
                        action Hide("ai_scene_jump_popup")

                text "1-on-1 Hangouts (or return to Full Club):" size 15 color "#552244" bold True
                hbox:
                    spacing 8
                    textbutton "Sayori":
                        xpadding 12
                        ypadding 7
                        background Solid("#ff99bb")
                        hover_background Solid("#ee7799")
                        text_size 15
                        text_color "#ffffff"
                        action [Hide("ai_scene_jump_popup"), Return(("scene_jump", "sayori", "bg residential_day", "t2", "1-on-1 hangout with Sayori"))]
                    textbutton "Natsuki":
                        xpadding 12
                        ypadding 7
                        background Solid("#ff88cc")
                        hover_background Solid("#ee66aa")
                        text_size 15
                        text_color "#ffffff"
                        action [Hide("ai_scene_jump_popup"), Return(("scene_jump", "natsuki", "bg kitchen", "t6", "1-on-1 baking hangout with Natsuki"))]
                    textbutton "Yuri":
                        xpadding 12
                        ypadding 7
                        background Solid("#aa77dd")
                        hover_background Solid("#8855bb")
                        text_size 15
                        text_color "#ffffff"
                        action [Hide("ai_scene_jump_popup"), Return(("scene_jump", "yuri", "bg closet", "t4", "1-on-1 quiet reading with Yuri"))]
                    textbutton "Monika":
                        xpadding 12
                        ypadding 7
                        background Solid("#66bb88")
                        hover_background Solid("#449966")
                        text_size 15
                        text_color "#ffffff"
                        action [Hide("ai_scene_jump_popup"), Return(("scene_jump", "monika", "bg club_day", "t9", "1-on-1 talk with Monika"))]
                    textbutton "Full Club":
                        xpadding 12
                        ypadding 7
                        background Solid("#9966aa")
                        hover_background Solid("#774488")
                        text_size 15
                        text_color "#ffffff"
                        action [Hide("ai_scene_jump_popup"), Return(("scene_jump", "all", "bg club_day", "t3", "Back with the full Literature Club"))]

                text "Quick Location Shift (keeps current cast):" size 15 color "#552244" bold True
                hbox:
                    spacing 6
                    for _bg_id, _bg_name in ai_backend.BACKGROUND_OPTIONS[:5]:
                        textbutton _bg_name:
                            xpadding 10
                            ypadding 6
                            background Solid("#f2cde0")
                            hover_background Solid("#ff99cc")
                            text_size 14
                            text_color "#441133"
                            action [Hide("ai_scene_jump_popup"), Return(("scene_jump", "all" if not ai_session.get("active_chars_override") else ai_session["active_chars_override"][0], _bg_id, None, "Moving to " + _bg_name))]
                hbox:
                    spacing 6
                    for _bg_id, _bg_name in ai_backend.BACKGROUND_OPTIONS[5:]:
                        textbutton _bg_name:
                            xpadding 10
                            ypadding 6
                            background Solid("#f2cde0")
                            hover_background Solid("#ff99cc")
                            text_size 14
                            text_color "#441133"
                            action [Hide("ai_scene_jump_popup"), Return(("scene_jump", "all" if not ai_session.get("active_chars_override") else ai_session["active_chars_override"][0], _bg_id, None, "Moving to " + _bg_name))]

                $ _next_day = int(ai_session.get("day_number", 1)) + 1
                text ("Advance to Day %d (Next Club Day):" % _next_day) size 15 color "#552244" bold True
                hbox:
                    spacing 8
                    textbutton "Morning Walk to School":
                        xpadding 12
                        ypadding 7
                        background Solid("#77aacc")
                        hover_background Solid("#5588aa")
                        text_size 14
                        text_color "#ffffff"
                        action [Hide("ai_scene_jump_popup"), Return(("next_day", "bg residential_day", "t2", "Morning Walk to School"))]
                    textbutton "After-School Club":
                        xpadding 12
                        ypadding 7
                        background Solid("#ff77bb")
                        hover_background Solid("#ee5599")
                        text_size 14
                        text_color "#ffffff"
                        action [Hide("ai_scene_jump_popup"), Return(("next_day", "bg club_day", "t3", "After-School Literature Club"))]
                    textbutton "Weekend Hangout":
                        xpadding 12
                        ypadding 7
                        background Solid("#66bb88")
                        hover_background Solid("#449966")
                        text_size 14
                        text_color "#ffffff"
                        action [Hide("ai_scene_jump_popup"), Return(("next_day", "bg house", "t8", "Weekend Hangout"))]


screen ai_notebook_popup():
    modal True
    zorder 200
    style_prefix "ai_ui"
    add Solid("#00000088")

    frame:
        xalign 0.5
        yalign 0.5
        xsize 780
        ysize 560
        padding (2, 2)
        background Solid("#c8b698")
        frame:
            xfill True
            yfill True
            xpadding 24
            ypadding 18
            background Solid("#fdf8ec")

            vbox:
                spacing 10
                hbox:
                    xfill True
                    text ("%s's Worn Notebook  (Day %d)" % (ai_safe_ui(ai_persona.get("name", "Maya")), int(ai_session.get("day_number", 1)))) size 21 color "#4a3828" bold True
                    hbox:
                        xalign 1.0
                        spacing 8
                        textbutton "+ Write Entry":
                            xpadding 12
                            ypadding 5
                            background Solid("#7799bb")
                            hover_background Solid("#557799")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_notebook_write)
                        textbutton "Pin Last Line":
                            xpadding 12
                            ypadding 5
                            background Solid("#cc88aa")
                            hover_background Solid("#aa6688")
                            text_size 13
                            text_color "#ffffff"
                            action Function(ai_notebook_pin_last)
                        textbutton "Close":
                            xpadding 12
                            ypadding 5
                            background Solid("#a89478")
                            hover_background Solid("#887458")
                            text_size 13
                            text_color "#ffffff"
                            action Hide("ai_notebook_popup")

                frame:
                    xfill True
                    xpadding 12
                    ypadding 8
                    background Solid("#f6efe0")
                    hbox:
                        spacing 16
                        for _cid in ("sayori", "natsuki", "yuri", "monika"):
                            $ _sc = int(ai_session["affinities"].get(_cid, 50))
                            text ("%s: %s" % (_cid.capitalize(), ai_backend.affinity_label(_sc))) size 13 color "#5a4636"

                viewport:
                    ysize 385
                    scrollbars "vertical"
                    mousewheel True
                    vbox:
                        spacing 8
                        text "Personal Entries:" size 15 color "#4a3828" bold True
                        if not ai_session.get("notebook_notes"):
                            text "No entries yet. Click '+ Write Entry' to jot down private thoughts or share a page with the club." size 13 color "#7a6656"
                        for _nidx, _note in enumerate(ai_session.get("notebook_notes", [])):
                            frame:
                                xfill True
                                xpadding 12
                                ypadding 8
                                background Solid("#ffffff")
                                hbox:
                                    xfill True
                                    vbox:
                                        xsize 520
                                        spacing 2
                                        text ("Day %d" % int(_note.get("day", 1))) size 12 color "#887766"
                                        text ai_safe_ui(_note.get("text", "")) size 14 color "#332820"
                                    hbox:
                                        xalign 1.0
                                        yalign 0.5
                                        spacing 6
                                        textbutton "Share":
                                            xpadding 10
                                            ypadding 4
                                            background Solid("#ff77bb")
                                            text_size 12
                                            text_color "#ffffff"
                                            action [Hide("ai_notebook_popup"), Return(("share_notebook", _note.get("text", "")))]
                                        textbutton "x":
                                            xpadding 8
                                            ypadding 4
                                            background Solid("#d0c0aa")
                                            text_size 12
                                            text_color "#4a3828"
                                            action Function(ai_notebook_delete, _nidx)

                        null height 6
                        text "Pinned Quotes:" size 15 color "#4a3828" bold True
                        if not ai_session.get("pinned_quotes"):
                            text "Click 'Pin Last Line' to save favorite moments from the club." size 13 color "#7a6656"
                        for _pidx, _pq in enumerate(ai_session.get("pinned_quotes", [])):
                            frame:
                                xfill True
                                xpadding 12
                                ypadding 7
                                background Solid("#f8f2e4")
                                hbox:
                                    xfill True
                                    text ("Day %d - %s" % (int(_pq.get("day", 1)), ai_safe_ui(_pq.get("line", "")))) size 13 color "#4a3828" xsize 620
                                    textbutton "x":
                                        xalign 1.0
                                        xpadding 8
                                        ypadding 3
                                        background Solid("#d0c0aa")
                                        text_size 12
                                        text_color "#4a3828"
                                        action Function(ai_pin_delete, _pidx)


screen ai_timeline_popup():
    modal True
    zorder 200
    style_prefix "ai_ui"
    add Solid("#00000088")

    frame:
        xalign 0.5
        yalign 0.5
        xsize 760
        ysize 540
        padding (2, 2)
        background Solid("#d88bb8")
        frame:
            xfill True
            yfill True
            xpadding 22
            ypadding 18
            background Solid("#fff7fb")

            vbox:
                spacing 10
                hbox:
                    xfill True
                    text "Story Timeline (Branch From Any Turn)" size 21 color "#552244" bold True
                    textbutton "Close":
                        xalign 1.0
                        xpadding 12
                        ypadding 5
                        background Solid("#cc77aa")
                        text_size 14
                        text_color "#ffffff"
                        action Hide("ai_timeline_popup")

                text "Jump back to any earlier point in this story to explore a different path." size 14 color "#664455"

                viewport:
                    ysize 400
                    scrollbars "vertical"
                    mousewheel True
                    vbox:
                        spacing 8
                        $ _tl = ai_session.get("timeline", [])
                        if not _tl:
                            text "Turns will appear here as the story progresses." size 14 color "#775566"
                        for _tidx, _snap in enumerate(_tl):
                            frame:
                                xfill True
                                xpadding 12
                                ypadding 8
                                background Solid("#ffeef7")
                                hbox:
                                    xfill True
                                    vbox:
                                        xsize 540
                                        spacing 2
                                        text ("Turn %d (Day %d) - %s" % (_snap.get("turn_num", _tidx + 1), int(_snap.get("day", 1)), ai_safe_ui(_snap.get("prompt_label", "")))) size 14 color "#441133" bold True
                                        if _snap.get("reply_snippet"):
                                            text ai_safe_ui(_snap.get("reply_snippet", "")) size 13 color "#664455"
                                    textbutton "Branch Here":
                                        xalign 1.0
                                        yalign 0.5
                                        xpadding 12
                                        ypadding 6
                                        background Solid("#ff77bb")
                                        hover_background Solid("#ee5599")
                                        text_size 13
                                        text_color "#ffffff"
                                        action [Hide("ai_timeline_popup"), Return(("branch_turn", _tidx))]


screen ai_player_turn_overlay():
    modal True
    zorder 120
    style_prefix "ai_ui"
    key "game_menu" action ShowMenu("save")

    if ai_session.get("last_error"):
        frame:
            xalign 0.5
            yalign 0.10
            xsize 680
            padding (2, 2)
            background Solid("#cc5566")
            frame:
                xfill True
                xpadding 16
                ypadding 12
                background Solid("#fff0f2f5")
                vbox:
                    spacing 4
                    text "API Error" size 16 color "#991122" bold True
                    text ai_safe_ui(ai_session["last_error"]) size 14 color "#551122"

    vbox:
        xalign 0.5
        yalign 0.58
        spacing 12

        if ai_cfg.get("allow_suggested_choices", True) and ai_session.get("last_choices"):
            for ch in ai_session["last_choices"]:
                textbutton ai_safe_ui(ch):
                    xalign 0.5
                    xsize 520
                    xpadding 24
                    ypadding 10
                    background _ai_choice_idle_bg
                    hover_background _ai_choice_hover_bg
                    text_xalign 0.5
                    text_size 17
                    text_color "#221118"
                    action Return(("say", ch))

        hbox:
            xalign 0.5
            spacing 10
            textbutton "Write your own response...":
                xsize 360
                ypadding 10
                xpadding 16
                background Solid("#ff77bb")
                hover_background Solid("#ee5599")
                text_xalign 0.5
                text_size 16
                text_color "#ffffff"
                action Return(("custom_input",))

            textbutton "Continue":
                xsize 150
                ypadding 10
                xpadding 16
                background Solid("#a67cb8")
                hover_background Solid("#8a5ea0")
                text_xalign 0.5
                text_size 16
                text_color "#ffffff"
                action Return(("continue_scene",))

    frame:
        xalign 0.5
        yalign 0.965
        padding (1, 1)
        background Solid("#d890b8aa")
        frame:
            xpadding 14
            ypadding 5
            background Solid("#fff5fad8")
            hbox:
                spacing 14
                if ai_session.get("undo_stack"):
                    textbutton "Undo":
                        text_size 14
                        text_color "#663355"
                        text_hover_color "#ff4499"
                        action Return(("undo",))
                if ai_session.get("last_user_prompt"):
                    textbutton "Retry":
                        text_size 14
                        text_color "#663355"
                        text_hover_color "#ff4499"
                        action Return(("retry",))
                textbutton "Direct":
                    text_size 14
                    text_color "#663355"
                    text_hover_color "#ff4499"
                    action Return(("direct_scene",))
                textbutton "Scene/Day":
                    text_size 14
                    text_color "#663355"
                    text_hover_color "#ff4499"
                    action Show("ai_scene_jump_popup")
                textbutton "Notebook":
                    text_size 14
                    text_color "#663355"
                    text_hover_color "#ff4499"
                    action Show("ai_notebook_popup")
                textbutton "Timeline":
                    text_size 14
                    text_color "#663355"
                    text_hover_color "#ff4499"
                    action Show("ai_timeline_popup")
                textbutton "Settings":
                    text_size 14
                    text_color "#663355"
                    text_hover_color "#ff4499"
                    action Return(("open_hub", "general"))
