screen navigation():
    vbox:
        style_prefix "navigation"

        xpos getattr(gui, "navigation_xpos", 80)
        yalign 0.8
        spacing getattr(gui, "navigation_spacing", 4)

        if main_menu:
            if ai_cfg.get("new_game_is_ai", True):
                $ _mm_story = ai_backend.render_persona_placeholders(ai_story.get("title", "Custom Story"), ai_persona)
                if len(_mm_story) > 34:
                    $ _mm_story = _mm_story[:31] + "..."
                $ _mm_persona = "%s (%s)" % (ai_persona.get("name", "Alex"), ai_persona.get("pronouns", ""))
                frame:
                    style_prefix "ai_ui"
                    xmaximum 340
                    padding (1, 1)
                    background Solid("#d88bb8cc")
                    frame:
                        xpadding 12
                        ypadding 7
                        background Solid("#fff7fbe8")
                        vbox:
                            spacing 3
                            textbutton ("Story: " + ai_safe_ui(_mm_story)):
                                text_size 14
                                text_color "#552244"
                                text_hover_color "#ff4499"
                                action [Function(ai_set_pref_tab, "stories"), ShowMenu("preferences")]
                            textbutton ("Persona: " + ai_safe_ui(_mm_persona)):
                                text_size 13
                                text_color "#773355"
                                text_hover_color "#ff4499"
                                action [Function(ai_set_pref_tab, "personas"), ShowMenu("preferences")]
                null height 4

            textbutton _("New Game"):
                action (Start("ai_mod_start_story") if ai_cfg.get("new_game_is_ai", True) else Start())
            if ai_cfg.get("new_game_is_ai", True) and ai_backend.has_autosave():
                textbutton _("Continue (Autosave)"):
                    action [Function(ai_menu_prepare_load, ai_backend.AUTOSAVE_FILENAME), Start("ai_mod_resume_loaded")]
        else:
            textbutton _("History") action ShowMenu("history")
            textbutton _("Save Game") action ShowMenu("save")

        textbutton _("Load Game") action ShowMenu("load")
        textbutton _("Settings") action ShowMenu("preferences")

        if not main_menu:
            textbutton _("Main Menu") action MainMenu()

        textbutton _("Help") action ShowMenu("help")
        textbutton _("Quit") action Quit(confirm=not main_menu)


screen preferences():
    tag menu

    use game_menu(_("Settings"), scroll="viewport"):
        vbox:
            spacing 14

            hbox:
                style_prefix "ai_ui"
                spacing 6

                textbutton "General":
                    xpadding 12
                    ypadding 7
                    background (Solid("#ff66aa") if _ai_pref_tab == "general" else Solid("#f2cde0"))
                    hover_background Solid("#ff88c2")
                    text_size 14
                    text_color ("#ffffff" if _ai_pref_tab == "general" else "#552244")
                    action Function(ai_set_pref_tab, "general")

                textbutton "Story & Prompt":
                    xpadding 12
                    ypadding 7
                    background (Solid("#ff66aa") if _ai_pref_tab == "stories" else Solid("#f2cde0"))
                    hover_background Solid("#ff88c2")
                    text_size 14
                    text_color ("#ffffff" if _ai_pref_tab == "stories" else "#552244")
                    action Function(ai_set_pref_tab, "stories")

                textbutton "Personas":
                    xpadding 12
                    ypadding 7
                    background (Solid("#ff66aa") if _ai_pref_tab == "personas" else Solid("#f2cde0"))
                    hover_background Solid("#ff88c2")
                    text_size 14
                    text_color ("#ffffff" if _ai_pref_tab == "personas" else "#552244")
                    action Function(ai_set_pref_tab, "personas")

                textbutton "AI API":
                    xpadding 12
                    ypadding 7
                    background (Solid("#ff66aa") if _ai_pref_tab == "api" else Solid("#f2cde0"))
                    hover_background Solid("#ff88c2")
                    text_size 14
                    text_color ("#ffffff" if _ai_pref_tab == "api" else "#552244")
                    action Function(ai_set_pref_tab, "api")

                textbutton "Saves":
                    xpadding 12
                    ypadding 7
                    background (Solid("#ff66aa") if _ai_pref_tab == "saves" else Solid("#f2cde0"))
                    hover_background Solid("#ff88c2")
                    text_size 14
                    text_color ("#ffffff" if _ai_pref_tab == "saves" else "#552244")
                    action Function(ai_set_pref_tab, "saves")

            if _ai_pref_tab == "general":
                hbox:
                    box_wrap True

                    if renpy.variant("pc"):
                        vbox:
                            style_prefix "radio"
                            label _("Display")
                            textbutton _("Window") action Preference("display", "window")
                            textbutton _("Fullscreen") action Preference("display", "fullscreen")

                    vbox:
                        style_prefix "check"
                        label _("Skip")
                        textbutton _("Unseen Text") action Preference("skip", "toggle")
                        textbutton _("After Choices") action Preference("after choices", "toggle")
                        textbutton _("Transitions") action Preference("transitions", "toggle")

                null height (4 * getattr(gui, "pref_spacing", 10))

                hbox:
                    style_prefix "slider"
                    box_wrap True

                    vbox:
                        label _("Text Speed")
                        bar value Preference("text speed")

                        label _("Auto-Forward Time")
                        bar value Preference("auto-forward time")

                    vbox:
                        if config.has_music:
                            label _("Music Volume")
                            hbox:
                                bar value Preference("music volume")

                        if config.has_sound:
                            label _("Sound Volume")
                            hbox:
                                bar value Preference("sound volume")
                                if config.sample_sound:
                                    textbutton _("Test") action Play("sound", config.sample_sound)

                        if config.has_music or config.has_sound:
                            null height getattr(gui, "pref_spacing", 10)
                            textbutton _("Mute All"):
                                action Preference("all mute", "toggle")
                                style "mute_all_button"

                null height 6
                hbox:
                    style_prefix "ai_ui"
                    spacing 10
                    text "New Game Button Launches:" size 16 color "#552244" yalign 0.5
                    $ _ng_ai = bool(ai_cfg.get("new_game_is_ai", True))
                    textbutton ("RAImaginedStory" if _ng_ai else "Classic Vanilla DDLC"):
                        xpadding 14
                        ypadding 6
                        background (Solid("#ff66aa") if _ng_ai else Solid("#b06c90"))
                        hover_background Solid("#ee4499")
                        text_size 14
                        text_color "#ffffff"
                        action Function(ai_toggle_cfg_bool, "new_game_is_ai")

            elif _ai_pref_tab == "stories":
                use ai_pref_stories_panel

            elif _ai_pref_tab == "personas":
                use ai_pref_personas_panel

            elif _ai_pref_tab == "api":
                use ai_pref_api_panel

            elif _ai_pref_tab == "saves":
                use ai_pref_saves_panel


screen input(prompt):
    style_prefix "ai_ui"
    modal True
    zorder 250
    key "K_ESCAPE" action Return(False)
    key "ctrl_K_v" action Function(ai_input_paste)

    add Solid("#00000077")

    frame:
        xalign 0.5
        yalign 0.48
        xsize 780
        padding (2, 2)
        background Solid("#d88bb8")
        frame:
            xfill True
            xpadding 24
            ypadding 20
            background Solid("#fff8fc")
            vbox:
                spacing 14
                text ai_safe_ui(prompt) size 18 color "#552244" bold True

                frame:
                    xfill True
                    padding (2, 2)
                    background Solid("#e0a0c4")
                    frame:
                        xfill True
                        xpadding 14
                        ypadding 12
                        background Solid("#ffffff")
                        input id "input" style "ai_ui_input" xmaximum 695

                hbox:
                    xfill True
                    text "Enter to confirm  |  Ctrl+V to paste  |  Esc to cancel" size 13 color "#775566" yalign 0.5
                    hbox:
                        xalign 1.0
                        spacing 8
                        textbutton "Paste":
                            xpadding 14
                            ypadding 6
                            background Solid("#7799bb")
                            hover_background Solid("#557799")
                            text_size 14
                            text_color "#ffffff"
                            action Function(ai_input_paste)
                        textbutton "Confirm":
                            xpadding 14
                            ypadding 6
                            background Solid("#ff77bb")
                            hover_background Solid("#ee5599")
                            text_size 14
                            text_color "#ffffff"
                            action Function(ai_input_confirm)
                        textbutton "Cancel":
                            xpadding 14
                            ypadding 6
                            background Solid("#cc77aa")
                            hover_background Solid("#aa5588")
                            text_size 14
                            text_color "#ffffff"
                            action Return(False)
