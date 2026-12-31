"""
Demo assistants: two made-up assistants at work on the demo boards, so the assistants
studio's assistants and runs, and comments on entries, can be tried locally.

Each assistant has its manifest (its standing job), skills, add-ons (the
sandbox's own, built in), the boards it's signed on to and what its run is doing (its status); LOG is what they
wrote, oldest first (hours ago, board, type, text, and optionally the title
of the entry it's about): plans go on their run, the rest on the entry it's
about (a question about none becomes an entry of its own); OWNER_REPLIES
answer some of them; FINDS are entries they added, which arrive
unlisted, each building on a demo entry already on that board.

Only used by seed_demo_entries.py. Nothing here is real.
"""

ASSISTANTS = {
    "scout": {
        "description": "Finds the older work and sources behind each board's entries.",
        "manifest": (
            "Objective: find where each board's work comes from: the older work, the makers "
            "and the sources the owner's entries lean on.\n"
            "Focus: one line of work at a time, traced back as far as it goes. Not new trends.\n"
            "Tools: search the studio before the web; on the web, prefer a maker's own notes "
            "and first editions over articles about them.\n"
            "Hand back: at most three sources per line, each building on the entry it explains."
        ),
        "skills": ["gathering-sources", "studying-sources"],
        "addons": ["web", "code"],
        "boards": ["bread", "graphics"],
        "status": "tracing poster grids back to the 1950s",
        "seen_hours_ago": 0.2,
    },
    "archivist": {
        "description": "Connects entries into chains and tidies up descriptions.",
        "manifest": (
            "Objective: make each board easy to wander: entries linked into the lines of "
            "work they belong to, and descriptions that say why each is here.\n"
            "Focus: what is already on the board. Add little; link and tidy.\n"
            "Tools: the studio's own (search, get_chain, link_builds_on); the web only to "
            "check a date or a name.\n"
            "Hand back: the chains you made, and questions where the owner must decide."
        ),
        "skills": ["linking-entries"],
        "addons": [],
        "boards": ["ceramics", "photography"],
        "status": "idle",
        "seen_hours_ago": 30,
    },
}

# (assistant, hours ago, board, type, text, entry title or None)
LOG = [
    ("archivist", 52, "ceramics", "plan", "Link the glaze test tiles into one line of work, oldest to newest, so the progression is visible.", None),
    ("archivist", 51, "ceramics", "finding", "The celadon tiles and the cone 6 tests are the same experiment a year apart. Linked them.", "Test tiles, cone 6"),
    ("archivist", 49, "ceramics", "question", "Should handbuilt and thrown pieces stay on one board, or would you rather split them?", None),
    ("archivist", 34, "photography", "plan", "Look for the photographers behind the night walks: who shot cities in color before it was respectable.", None),
    ("archivist", 32, "photography", "finding", "Saul Leiter and Fred Herzog both fit. Added Herzog's Vancouver work as something the night walks build on.", "Fred Herzog, Vancouver in color"),
    ("archivist", 30, "photography", "status", "idle", None),
    ("scout", 20, "bread", "plan", "Find where the long cold ferment comes from, and add the sources the starter notes lean on.", None),
    ("scout", 18, "bread", "thought", "The croissant attempts and the sourdough bakes share one problem: temperature. Might be one chain, not two.", None),
    ("scout", 17, "bread", "finding", "Added the Tartine book's origin: Chad Robertson's apprenticeship notes on levain timing.", "Levain timing, from the source"),
    ("scout", 6, "graphics", "plan", "Trace the poster grids back to the Swiss designers of the 1950s and their own notes.", None),
    ("scout", 4, "graphics", "finding", "Josef Müller-Brockmann's concert posters for the Tonhalle are the grid book in practice. Added one.", "Tonhalle concert poster, 1955"),
    ("scout", 3, "graphics", "question", "Is the generative work meant to connect to the posters? I can link the plotter pieces to the grid entries if so.", None),
    ("scout", 0.2, "graphics", "status", "tracing poster grids back to the 1950s", None),
]

# (the start of the assistant's text it answers, the owner's reply)
OWNER_REPLIES = [
    ("Should handbuilt and thrown", "Keep them on one board for now; tag them apart instead."),
]

# (assistant, board, title, kind, why it's here, tags, builds on (a demo title), the link's note)
FINDS = [
    (
        "scout", "bread", "Levain timing, from the source", "link",
        "Where the long, cool levain in the starter notes comes from: a baker's own notes on timing by temperature.",
        ["bread", "fermentation", "sourdough"], "Starter feeding log", "the timing the log was guessing at",
    ),
    (
        "scout", "graphics", "Tonhalle concert poster, 1955", "artwork",
        "The grid book's ideas in a real poster: type and circles placed on a strict grid for a concert hall.",
        ["posters", "print", "grid"], "Grid Systems in Graphic Design", "the book's method, used years before it was written down",
    ),
    (
        "archivist", "photography", "Fred Herzog, Vancouver in color", "link",
        "Street color in the 1950s, when serious photography was black and white. The night walks owe it the palette.",
        ["photography", "street", "night"], "Night walk, roll 22", "the color street photography this walk follows",
    ),
]
