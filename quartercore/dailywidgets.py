# What the XENEON EDGE widgets 114 and 115 show: a quote or word of the day, and a web page
# Author: wwoutt (2026-12-24), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# The quotes are short sayings of writers and thinkers who died long ago, and proverbs; the
# words and their meanings were written for Quartercore. Your own file (one per line) can be
# used instead. The same day always shows the same text, on every computer. Nothing is fetched.

import hashlib
import os
import re
from datetime import date
from pathlib import Path

QUOTES = [
    ("The unexamined life is not worth living.", "Socrates"),
    ("Know thyself.", "Inscription at Delphi"),
    ("Well begun is half done.", "Aristotle"),
    ("The whole is more than the sum of its parts.", "Aristotle"),
    ("Pleasure in the job puts perfection in the work.", "Aristotle"),
    ("We suffer more often in imagination than in reality.", "Seneca"),
    ("Difficulties strengthen the mind, as labour does the body.", "Seneca"),
    ("While we are postponing, life speeds by.", "Seneca"),
    ("The journey of a thousand miles begins with a single step.", "Laozi"),
    ("Waste no more time arguing about what a good man should be. Be one.", "Marcus Aurelius"),
    ("The happiness of your life depends upon the quality of your thoughts.", "Marcus Aurelius"),
    ("Dwell on the beauty of life. Watch the stars, and see yourself running with them.", "Marcus Aurelius"),
    ("No man ever steps in the same river twice.", "Heraclitus"),
    ("First say to yourself what you would be; and then do what you have to do.", "Epictetus"),
    ("Wealth consists not in having great possessions, but in having few wants.", "Epictetus"),
    ("Time is the wisest counsellor of all.", "Pericles"),
    ("Fortune favours the bold.", "Virgil"),
    ("Brevity is the soul of wit.", "William Shakespeare"),
    ("All the world's a stage.", "William Shakespeare"),
    ("Well done is better than well said.", "Benjamin Franklin"),
    ("Lost time is never found again.", "Benjamin Franklin"),
    ("I think, therefore I am.", "René Descartes"),
    ("Knowing is not enough; we must apply.", "Johann Wolfgang von Goethe"),
    ("Music is the universal language of mankind.", "Henry Wadsworth Longfellow"),
    ("Our life is frittered away by detail. Simplify, simplify.", "Henry David Thoreau"),
    ("Nothing great was ever achieved without enthusiasm.", "Ralph Waldo Emerson"),
    ("The only way to have a friend is to be one.", "Ralph Waldo Emerson"),
    ("Hope is the thing with feathers that perches in the soul.", "Emily Dickinson"),
    ("He who has a why to live can bear almost any how.", "Friedrich Nietzsche"),
    ("Genius is one per cent inspiration, ninety-nine per cent perspiration.", "Thomas Edison"),
    ("Do what you can, with what you have, where you are.", "Theodore Roosevelt"),
    ("The best way out is always through.", "Robert Frost"),
    ("Fall seven times, stand up eight.", "Japanese proverb"),
    ("Rome wasn't built in a day.", "Proverb"),
    ("Little by little, one travels far.", "Spanish proverb"),
    ("A smooth sea never made a skilled sailor.", "English proverb"),
    ("Where there is a will, there is a way.", "Proverb"),
    ("Many hands make light work.", "Proverb"),
]

WORDS = {
    "en": [
        ("serendipity", "finding something good without looking for it"),
        ("ephemeral", "lasting for a very short time"),
        ("petrichor", "the pleasant smell of rain on dry earth"),
        ("halcyon", "calm, peaceful and happy, often of a time long ago"),
        ("eloquent", "able to say things clearly and movingly"),
        ("resilient", "able to recover quickly from difficulty"),
        ("ubiquitous", "found everywhere"),
        ("mellifluous", "sweet and smooth to hear"),
        ("quintessential", "the most typical example of something"),
        ("luminous", "giving off light; bright and shining"),
        ("wanderlust", "a strong wish to travel and see the world"),
        ("sanguine", "hopeful and confident, even when things look bad"),
        ("ebullient", "full of cheerful energy"),
        ("laconic", "using very few words"),
        ("candour", "being open and honest"),
        ("meticulous", "very careful about every detail"),
        ("verdant", "green with plants and grass"),
        ("zenith", "the highest point, the top"),
        ("nadir", "the lowest point"),
        ("gregarious", "liking to be with other people"),
        ("tenacious", "not giving up easily"),
        ("whimsical", "playful and unusual in a light-hearted way"),
        ("solace", "comfort in a time of sadness"),
        ("labyrinth", "a maze; something very complicated"),
        ("epiphany", "a sudden moment of understanding"),
        ("cogent", "clear, logical and convincing"),
        ("ineffable", "too great to be described in words"),
        ("liminal", "at a threshold, between one state and the next"),
        ("perennial", "lasting a long time, or coming back every year"),
        ("aplomb", "calm self-confidence in a difficult situation"),
        ("effervescent", "bubbly; lively and enthusiastic"),
        ("magnanimous", "generous and forgiving, especially to a rival"),
        ("pensive", "thinking deeply, often a little sadly"),
        ("quixotic", "idealistic in a way that is not practical"),
        ("reverie", "a pleasant daydream"),
        ("vivid", "very bright, clear and full of life"),
    ],
    "nl": [
        ("gezellig", "prettig, knus en ontspannen samen"),
        ("uitwaaien", "in de wind een frisse neus halen om je hoofd leeg te maken"),
        ("weemoed", "zacht verdriet om iets dat voorbij is"),
        ("levenslust", "zin in het leven"),
        ("volharding", "blijven doorgaan ondanks tegenslag"),
        ("vergezicht", "een wijd uitzicht over het landschap"),
        ("schemering", "het halfdonker vlak na zonsondergang of voor zonsopgang"),
        ("sprankelend", "levendig en fris, vol energie"),
        ("geborgenheid", "het gevoel veilig en beschermd te zijn"),
        ("eigenwijs", "overtuigd van je eigen gelijk, ook als anderen iets anders zeggen"),
        ("verwondering", "het gevoel dat iets je verrast en boeit"),
        ("dauw", "druppels water die 's nachts op koude oppervlakken neerslaan"),
        ("nieuwsgierig", "graag iets willen weten of ontdekken"),
        ("behoedzaam", "voorzichtig en oplettend"),
        ("sereen", "rustig en vredig"),
        ("vindingrijk", "goed in het bedenken van oplossingen"),
        ("luchtkasteel", "een droom of plan dat niet te verwezenlijken is"),
        ("bedachtzaam", "rustig nadenkend voordat je iets doet"),
        ("doorzetter", "iemand die niet snel opgeeft"),
        ("heimwee", "verlangen naar huis"),
        ("ontluiken", "opengaan, beginnen te bloeien"),
        ("fonkelen", "met korte flitsen schitteren"),
        ("gemoedsrust", "innerlijke rust"),
        ("mijmeren", "dromerig nadenken"),
        ("onverstoorbaar", "door niets van de wijs te brengen"),
        ("spitsvondig", "slim en scherp bedacht"),
        ("vergankelijk", "niet blijvend"),
        ("zielsgelukkig", "heel erg gelukkig"),
        ("wolkenkrabber", "een heel hoog gebouw"),
        ("zonnestraal", "een straal zonlicht; ook: iemand die vrolijkheid brengt"),
    ],
}


def _pick(count, day, salt):
    """The same index for the same day and kind, a different one the next day."""
    digest = hashlib.sha256(("%s:%s" % (salt, day.isoformat())).encode()).digest()
    return int.from_bytes(digest[:4], "big") % count


def own_lines(path_text):
    """Lines of the user's own file: "text — author" or "word: meaning"; None when it can't be read."""
    path = Path(os.path.expanduser((path_text or "").strip()))
    try:
        if path.stat().st_size > 1 << 20:
            return None
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return [line.strip()[:400] for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]


def split_quote(line):
    for mark in (" — ", " – ", " - ", " ~ "):
        if mark in line:
            text, author = line.rsplit(mark, 1)
            return text.strip().strip('"“”'), author.strip()
    return line.strip('"“”'), ""


def split_word(line):
    word, sep, meaning = line.partition(":")
    return (word.strip(), meaning.strip()) if sep else (line, "")


def daily_view(settings, language, day=None, own=None):
    day = day or date.today()
    kind = settings.get("kind") or "both"
    if kind == "both":
        kind = "quote" if day.toordinal() % 2 == 0 else "word"
    if (settings.get("ownFile") or "").strip():
        if own is None:
            return {"available": False, "reason": "noFile", "file": settings["ownFile"].strip()}
        if not own:
            return {"available": False, "reason": "emptyFile", "file": settings["ownFile"].strip()}
        line = own[_pick(len(own), day, "own")]
        if kind == "word" and ":" in line:
            word, meaning = split_word(line)
            return {"available": True, "kind": "word", "word": word, "meaning": meaning}
        text, author = split_quote(line)
        return {"available": True, "kind": "quote", "text": text, "author": author}
    if kind == "word":
        words = WORDS.get(language) or WORDS["en"]
        word, meaning = words[_pick(len(words), day, "word-" + language)]
        return {"available": True, "kind": "word", "word": word, "meaning": meaning}
    text, author = QUOTES[_pick(len(QUOTES), day, "quote")]
    return {"available": True, "kind": "quote", "text": text, "author": author}


# --- web page (115) ---

def page_url(text):
    """Only http and https pages; "homeassistant.local:8123" gets http:// in front."""
    text = (text or "").strip()
    if not text:
        return ""
    if re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:(?!\d)", text) and "://" not in text:
        return ""                                   # javascript:, data:, mailto: …
    if not re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*://", text):
        text = "http://" + text
    return text if re.match(r"https?://[^\s/]+", text) and len(text) <= 2000 else ""


def page_view(settings, web_views):
    url = page_url(settings.get("url"))
    if not url:
        return {"available": False, "reason": "notSet"}
    if not web_views:
        return {"available": False, "reason": "noWebEngine"}
    host = re.match(r"https?://([^/?#]+)", url).group(1).lower()
    return {"available": True, "url": url, "host": host, "zoom": max(25, min(300, int(settings.get("zoom") or 100))) / 100,
            "reloadMinutes": max(0, int(settings.get("reloadMinutes") or 0)), "stayOnSite": settings.get("stayOnSite", True),
            "touch": settings.get("touch", True)}
