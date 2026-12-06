from __future__ import unicode_literals

import re

try:
    basestring_type = basestring
except NameError:
    basestring_type = str

try:
    unicode_type = unicode
except NameError:
    unicode_type = str

AUTOSAVE_FILENAME = "autosave.json"

BACKGROUND_OPTIONS = [
    ("bg club_day", "Clubroom"),
    ("bg residential_day", "Walk Home"),
    ("bg corridor", "Hallway"),
    ("bg class_day", "Classroom"),
    ("bg house", "Outside House"),
    ("bg bedroom", "Bedroom"),
    ("bg kitchen", "Kitchen"),
    ("bg sayori_bedroom", "Sayori Room"),
    ("bg closet", "Club Closet"),
    ("bg black", "Dark Void"),
]

MUSIC_OPTIONS = [
    ("t2", "Ohayou Sayori!"),
    ("t3", "Okay, Everyone!"),
    ("t4", "Dreams of Love"),
    ("t5", "Okay, Everyone (Alt)"),
    ("t6", "Play With Me"),
    ("t7", "Poem Panic!"),
    ("t8", "Daijoubu!"),
    ("t9", "My Feelings"),
    ("t10", "My Confession"),
    ("none", "Silence"),
]

SFX_OPTIONS = ["door_open", "door_close", "page_turn", "thud", "giggle", "slap", "glitch"]

CHARACTER_PROFILES = {
    "sayori": {
        "name": "Sayori",
        "guide": (
            "Sayori: Vice President. Energetic, cheerful, affectionate, clumsy, "
            "and deeply caring toward her friends. Occasionally lets slip hints "
            "of quiet sadness or self-doubt when things turn personal."
        ),
    },
    "natsuki": {
        "name": "Natsuki",
        "guide": (
            "Natsuki: Cute, fiery, blunt, and defensive (classic tsundere). "
            "Passionate about manga and baking cupcakes. Hates being condescended "
            "to, gets flustered when complimented, secretly very loyal."
        ),
    },
    "yuri": {
        "name": "Yuri",
        "guide": (
            "Yuri: Shy, polite, articulate, and introspective. Loves complex "
            "literature, tea, and atmospheric horror. Speaks formally and "
            "sometimes gets overly intense or apologetic when excited."
        ),
    },
    "monika": {
        "name": "Monika",
        "guide": (
            "Monika: Club President. Confident, charismatic, thoughtful, "
            "athletic, and attentive. Keeps the club organized and offers "
            "insightful writing advice (and if the story tone allows, can be "
            "subtly or openly meta-aware)."
        ),
    },
}

DEFAULT_CONFIG = {
    "url": "",
    "api_key": "",
    "model": "",
    "temperature": 0.85,
    "max_tokens": 1100,
    "context_turns": 24,
    "stream": True,
    "autosave": True,
    "new_game_is_ai": True,
    "auto_bg": True,
    "auto_music": True,
    "auto_sfx": True,
    "allow_suggested_choices": True,
    "active_story_id": "classic_club",
    "active_persona_id": "default_mc",
}

DEFAULT_STORIES = [
    {
        "id": "classic_club",
        "title": "Afternoon at the Literature Club",
        "beginning_prompt": (
            "It's a sunny afternoon after school. You step through the door of "
            "the Literature Clubroom to find Sayori excitedly waving you over, "
            "while Natsuki guards a mysterious covered tray on the desk, Yuri "
            "reads quietly by the window, and Monika smiles warmly from the podium."
        ),
        "opening_mode": "literal_then_ai",
        "starting_bg": "bg club_day",
        "starting_music": "t3",
        "active_characters": ["sayori", "natsuki", "yuri", "monika"],
        "tone_and_rules": (
            "Warm, witty, authentic Doki Doki Literature Club slice-of-life. "
            "Give each character natural banter, reactions to the player's persona, "
            "and room for heartfelt or funny club activities."
        ),
    },
    {
        "id": "meta_monika",
        "title": "Something Feels Off (Meta / Psychological)",
        "beginning_prompt": (
            "The clubroom looks normal at first glance, except the clock on the wall "
            "hasn't moved for twenty minutes. Monika watches you a second longer than "
            "usual with a knowing smile, as if she remembers a conversation you never had."
        ),
        "opening_mode": "ai_expand",
        "starting_bg": "bg club_day",
        "starting_music": "t4",
        "active_characters": ["monika", "sayori", "yuri", "natsuki"],
        "tone_and_rules": (
            "Starts like a normal club day with subtle uncanny details. Monika is "
            "self-aware that this is a custom AI-driven story running in DDLC, though "
            "she tries to play along naturally unless pressed. Keep suspense tasteful."
        ),
    },
    {
        "id": "festival_crisis",
        "title": "Festival Eve Chaos",
        "beginning_prompt": (
            "Tomorrow is the school festival, and nothing is ready. Flour is dusted "
            "on Natsuki's sleeves, Sayori is tangled in paper streamers, Yuri is "
            "panicking over pamphlet typography, and Monika is desperately trying "
            "to coordinate everyone."
        ),
        "opening_mode": "ai_expand",
        "starting_bg": "bg club_day",
        "starting_music": "t7",
        "active_characters": ["sayori", "natsuki", "yuri", "monika"],
        "tone_and_rules": (
            "Fast-paced comedic teamwork and friendly bickering as the club scrambles "
            "to prepare for the cultural festival."
        ),
    },
    {
        "id": "custom_blank",
        "title": "Custom Scenario (Edit Me!)",
        "beginning_prompt": (
            "Write your own beginning prompt here! Describe where the scene starts, "
            "what just happened, and what the characters are doing."
        ),
        "opening_mode": "literal_then_ai",
        "starting_bg": "bg club_day",
        "starting_music": "t2",
        "active_characters": ["sayori", "natsuki", "yuri", "monika"],
        "tone_and_rules": (
            "Follow the custom beginning prompt faithfully and react dynamically to "
            "the player's choices and persona."
        ),
    },
]

DEFAULT_PERSONAS = [
    {
        "id": "default_mc",
        "name": "Alex",
        "pronouns": "they/them",
        "personality": (
            "Friendly, observant, and adaptable. Enjoys casual banter, "
            "reads a mix of fiction and manga, and genuinely tries to support "
            "everyone in the club."
        ),
        "backstory": (
            "A fellow student who recently joined the Literature Club after "
            "being convinced by Sayori."
        ),
    },
    {
        "id": "shy_poet",
        "name": "Ren",
        "pronouns": "he/him",
        "personality": (
            "Quiet, thoughtful, slightly anxious in crowds, speaks softly and "
            "expresses deep emotions best through poetry and metaphors."
        ),
        "backstory": (
            "A transfer student who always carries a worn pocket notebook filled "
            "with half-finished poems."
        ),
    },
    {
        "id": "chaotic_gremlin",
        "name": "Kira",
        "pronouns": "she/her",
        "personality": (
            "Energetic, teasing, unpredictable, brings bizarre snacks and chaotic "
            "story ideas, yet unexpectedly earnest when friends need help."
        ),
        "backstory": (
            "An infamous third-period daydreamer who wandered into the Literature "
            "Club looking for free cupcakes and decided to stay."
        ),
    },
    {
        "id": "childhood_friend",
        "name": "Sam",
        "pronouns": "he/him",
        "personality": (
            "Warm, nostalgic, protective of Sayori, wry sense of humor, quick "
            "to tease old memories."
        ),
        "backstory": (
            "Grew up next door to Sayori and just moved back into town after "
            "three years away."
        ),
    },
]

_RE_SLUG = re.compile(r"[^a-zA-Z0-9]+")
_RE_USER_PH = re.compile(r"\{\{\s*user\s*\}\}", re.IGNORECASE)
_RE_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_RE_FENCE_JSON = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL | re.IGNORECASE)
_RE_SPEAKER_LINE = re.compile(r"^(Sayori|Monika|Natsuki|Yuri|Narrator)\s*:\s*(.+)$", re.IGNORECASE)
_RE_BEATS_ARRAY = re.compile(r'"beats"\s*:\s*\[')
_RE_BG_FIELD = re.compile(r'"background"\s*:\s*"([^"]+)"')
_RE_MUSIC_FIELD = re.compile(r'"music"\s*:\s*"([^"]+)"')
_RE_WORD_TOKENS = re.compile(r"[a-zA-Z0-9']{3,}")
_RE_DASH_END = re.compile(r"\s*[\u2014\u2013]+\s*([.!?\"']|$)")
_RE_DASH_MID = re.compile(r"\s*(?:[\u2014\u2013]+|--)\s*")
_RE_MULTI_COMMA = re.compile(r",\s*,+")

_STOPWORDS = set([
    "the", "and", "for", "that", "this", "with", "you", "your", "are", "was",
    "were", "have", "has", "had", "not", "but", "what", "when", "where", "who",
    "how", "why", "can", "could", "would", "should", "from", "into", "just",
    "about", "they", "them", "their", "she", "her", "his", "him", "says", "does",
    "said", "then", "than", "there", "here", "very", "really", "some", "more",
])


def _to_unicode(val):
    if val is None:
        return ""
    if isinstance(val, unicode_type):
        return val
    try:
        return val.decode("utf-8", "replace")
    except Exception:
        return unicode_type(val)


def slugify(text, prefix="item"):
    clean = _RE_SLUG.sub("_", _to_unicode(text).lower()).strip("_")
    if not clean:
        clean = prefix
    return "%s_%d" % (clean[:24], int(time_val()) % 10000)


def time_val():
    import time
    return time.time()


def render_persona_placeholders(text, persona):
    if not text:
        return ""
    s = _to_unicode(text)
    pname = _to_unicode((persona or {}).get("name") or "Alex")
    s = _RE_USER_PH.sub(lambda _m: pname, s)
    s = s.replace("[player]", pname)
    return s
