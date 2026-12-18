"""The Hushwater narration, one script per theme, and the timeline that spaces it out.

Everything here is plain Python (no third-party packages) so the timeline maths
can be tested on its own: see tests/test_timeline.py.

Each cue is one spoken line. After it comes a silence of at least `gap` seconds;
the spare time in a session is shared out between cues in proportion to their
`weight`, so a 30-minute sit has the same shape as a 5-minute one, only roomier.
A cue with `min_minutes` is only used in sessions at least that long, and one
with `max_minutes` only in sessions at most that long.

The scripts are original to this project. They follow the general shapes of
guided meditation (settling in, body awareness, breath counting, open
awareness, relaxation for sleep), which are common to many traditions.
"""

SESSION_MINUTES = (5, 10, 15, 20, 30)

START_LEAD = 5.0   # the opening bell rings this long before the first word
END_TAIL = 14.0    # the closing bell (or, for sleep, plain silence) fills the last seconds


def cue(phase, text, gap, weight=0, min_minutes=0, max_minutes=None):
    c = dict(phase=phase, text=text, gap=gap, weight=weight, min_minutes=min_minutes)
    if max_minutes is not None:
        c["max_minutes"] = max_minutes
    return c


# ---------------------------------------------------------------- shared parts

ARRIVE = [
    cue("Arrive", "Welcome. Find a comfortable place to sit, with your back upright but not stiff, "
        "and let your hands rest in your lap, or on your knees.", 3),
    cue("Arrive", "For now, keep your eyes open, and let your gaze rest softly on a spot in front of you.",
        3, min_minutes=10),
    cue("Arrive", "Let's begin with a few deeper breaths. Breathe in through the nose... "
        "and slowly out through the mouth.", 5),
    cue("Arrive", "Again. In through the nose, filling the chest and the belly... and slowly let it go.", 6),
    cue("Arrive", "One more time. Breathe in... and as you breathe out, gently let your eyes close.", 6),
    cue("Arrive", "Now let the breath return to its own natural rhythm, in and out through the nose.", 5, 0.5),
]

SETTLE = [
    cue("Settle", "Notice the weight of your body, pressing down into the chair, or the cushion beneath you.", 5, 0.5),
    cue("Settle", "Notice where your feet meet the floor, and where your hands are resting.", 5, 0.5, min_minutes=10),
    cue("Settle", "Now turn your attention to the sounds around you. Near or far, loud or quiet. "
        "There's no need to name them. Just let them come, and let them go.", 6, 1, min_minutes=10),
    cue("Settle", "Take a moment to scan down through the body, from head to toe, "
        "noticing how it feels, without trying to change anything.", 8, 1, max_minutes=5),
    cue("Settle", "Starting at the top of your head, we'll slowly move down through the body. "
        "Notice any places that feel tight or tense, and any that feel relaxed. "
        "You don't need to change anything. Just notice.", 6, 1, min_minutes=10),
    cue("Settle", "The forehead, the eyes, the jaw... and the shoulders.", 5, 1, min_minutes=10),
    cue("Settle", "Down through the chest, the stomach, the arms, and the hands.", 5, 1, min_minutes=10),
    cue("Settle", "And down through the hips, the legs, all the way to the toes.", 5, 1, min_minutes=10),
]

RETURN = [
    cue("Return", "Gently bring your attention back to the body. Notice the chair or cushion beneath you, "
        "and your feet on the floor.", 5),
    cue("Return", "Become aware of the sounds around you once again.", 4, min_minutes=10),
    cue("Return", "And whenever you're ready, slowly open your eyes.", 5),
]

# ---------------------------------------------------------------- calm

CALM = ARRIVE + SETTLE + [
    cue("Breathe", "Now bring your attention to the breath. Notice where you feel it most clearly. "
        "Perhaps the rise and fall of the belly, or the chest, or the cool air at the tip of the nose.", 6, 1),
    cue("Breathe", "There's no need to control the breath in any way. Just watch it, as it is.", 6, 1, min_minutes=10),
    cue("Breathe", "If it helps, count the breaths silently. One as you breathe in, two as you breathe out, "
        "and so on, up to ten. Then begin again at one.", 12, 4),
    cue("Breathe", "If you notice the mind has wandered off, that's completely normal. "
        "As soon as you notice, gently come back to the breath, and start again at one.", 10, 4),
    cue("Breathe", "There's no right or wrong way for this to feel. Each time you come back is the practice.",
        10, 4, min_minutes=10),
    cue("Breathe", "See if you can notice the small pause at the top of each breath, and again at the bottom.",
        10, 4, min_minutes=15),
    cue("Breathe", "If you've lost count, that's fine. Simply return to the breath, and begin again at one.",
        10, 4, min_minutes=20),
    cue("Breathe", "Let the shoulders soften, let the face relax, and keep resting with the breath.",
        10, 4, min_minutes=30),
    cue("Rest", "Now let go of the counting, and let go of any focus at all. "
        "If thoughts come, let them come. If the mind is quiet, let it be quiet. "
        "There's nothing to do here but sit.", 15, 5),
    cue("Rest", "Just sitting. Nowhere to go, and nothing to fix.", 10, 4, min_minutes=15),
] + RETURN + [
    cue("Return", "Take a moment before you move on. Notice how you feel right now, "
        "and see if you can carry a little of this calm into the rest of your day.", 3),
]

# ---------------------------------------------------------------- focus

FOCUS = ARRIVE + SETTLE + [
    cue("Focus", "In this session, we'll practise steadying the attention. "
        "Bring your focus to the breath, wherever you feel it most clearly.", 6, 1),
    cue("Focus", "Begin counting the breaths. One as you breathe in, two as you breathe out, "
        "all the way up to ten. Then start again at one.", 12, 4),
    cue("Focus", "When the mind wanders, notice where it went. You might silently say, thinking, or planning, "
        "or remembering. Then come back to the breath, and start again at one.", 10, 4),
    cue("Focus", "Each time you notice and come back, it's like one repetition for the mind. "
        "That's how focus grows.", 10, 4, min_minutes=10),
    cue("Focus", "See if you can stay with the whole of each breath, from the very beginning of the in breath, "
        "to the very end of the out breath.", 10, 4, min_minutes=15),
    cue("Focus", "If the mind feels restless, that's fine. Simply notice the restlessness, "
        "and return to the count.", 10, 4, min_minutes=20),
    cue("Focus", "Keep a light touch. Steady, but not strained.", 10, 4, min_minutes=30),
    cue("Steady", "Now let go of the counting. Rest your attention on the breath without counting at all, "
        "and notice how steady the mind feels.", 15, 5),
    cue("Steady", "Before we finish, think of one thing you'd like to give your full attention to today.", 8, 1),
] + RETURN + [
    cue("Return", "Take that steadiness with you, into whatever comes next.", 3),
]

# ---------------------------------------------------------------- ease (stress)

EASE = ARRIVE + SETTLE + [
    cue("Soften", "Now notice how you're feeling, right at this moment. "
        "There's no need to change it. Just see what's here.", 8, 2),
    cue("Soften", "If there's tension anywhere in the body, imagine breathing into that place. "
        "And as you breathe out, let it soften, just a little.", 10, 3),
    cue("Soften", "If you notice worry or stress, see if you can simply let it be here, "
        "without pushing it away, and without getting caught up in it.", 10, 3),
    cue("Soften", "It can help to picture thoughts like clouds, passing across the sky. "
        "You don't have to follow them. You can just watch them go by.", 10, 4, min_minutes=10),
    cue("Soften", "Come back to the breath. Each out breath is a chance to let go, a little more.",
        10, 4, min_minutes=15),
    cue("Soften", "Remember, you don't have to solve anything right now. For these few minutes, you can just rest.",
        10, 4, min_minutes=20),
    cue("Soften", "Feel the steady rhythm of the breath, moving in and out, all on its own.",
        10, 4, min_minutes=30),
    cue("Rest", "Now let go of any effort. Let thoughts come and go, let feelings come and go, "
        "and just rest.", 15, 5),
] + RETURN + [
    cue("Return", "Notice how you feel now, compared with when you began. "
        "Whatever is waiting for you, you can meet it one breath at a time.", 3),
]

# ---------------------------------------------------------------- sleep

SLEEP = [
    cue("Arrive", "Welcome. Get comfortable in bed, lying on your back if you can, "
        "with your arms resting by your sides.", 4),
    cue("Arrive", "Let's take a few deeper breaths. Breathe in through the nose... "
        "and slowly out through the mouth.", 5),
    cue("Arrive", "Again. A long, slow breath in... and a long, slow breath out.", 6),
    cue("Arrive", "One more. Breathe in... and as you breathe out, let your eyes close, if they aren't closed already.", 6),
    cue("Settle", "Notice the weight of your body sinking into the bed. Let the bed hold you completely.", 6, 1),
    cue("Settle", "Notice the places where your body touches the mattress. The back of the head, "
        "the shoulders, the back, the legs, the heels.", 6, 1, min_minutes=10),
    cue("Unwind", "Bring your attention to the face. Let the forehead smooth out, "
        "let the eyes rest heavy, and let the jaw go loose.", 6, 1),
    cue("Unwind", "Let the shoulders drop away from the ears, and let the arms grow heavy.", 6, 1),
    cue("Unwind", "Let the chest and the belly soften, rising and falling with each breath.", 6, 1),
    cue("Unwind", "Let the hips, the legs, and the feet grow heavy and warm, "
        "as if they're sinking deeper into the bed.", 6, 1, min_minutes=10),
    cue("Unwind", "Now, if you'd like, count the breaths slowly backwards from fifty. "
        "If you lose your place, don't worry. Just start again, or let the counting go.", 12, 4),
    cue("Unwind", "There's nothing left to do today. Whatever happened, you can set it down for now.",
        10, 4, min_minutes=15),
    cue("Unwind", "Let each breath be a little slower, and a little softer, than the one before.",
        10, 4, min_minutes=20),
    cue("Unwind", "If thoughts drift in, let them drift out again, like leaves on slow water.",
        10, 4, min_minutes=30),
    cue("Drift", "Now you can let go completely. There's no need to stay awake for the rest of this. "
        "Just let yourself drift, and let sleep come whenever it's ready.", 10, 6),
    cue("Drift", "Sleep well.", 3, 1),
]

THEMES = {
    "calm": dict(title="Calm", blurb="Settle the mind", cues=CALM, end_bell=True,
                 phases=("Arrive", "Settle", "Breathe", "Rest", "Return")),
    "focus": dict(title="Focus", blurb="Steady attention", cues=FOCUS, end_bell=True,
                  phases=("Arrive", "Settle", "Focus", "Steady", "Return")),
    "ease": dict(title="Ease", blurb="Let stress soften", cues=EASE, end_bell=True,
                 phases=("Arrive", "Settle", "Soften", "Rest", "Return")),
    "sleep": dict(title="Sleep", blurb="Drift off in bed", cues=SLEEP, end_bell=False,
                  phases=("Arrive", "Settle", "Unwind", "Drift")),
}


def all_texts():
    return {c["text"] for t in THEMES.values() for c in t["cues"]}


def cues_for(theme, minutes):
    """The cues used in a session of this theme and length, in order."""
    return [c for c in THEMES[theme]["cues"]
            if c["min_minutes"] <= minutes <= c.get("max_minutes", minutes)]


class TimelineError(ValueError):
    pass


def plan_timeline(theme, minutes, voice_seconds):
    """Place every cue in a `minutes`-minute session of `theme`.

    `voice_seconds` maps a cue's text to the length of its spoken audio.
    Returns the session length, the start time of each cue, the bell times and
    the start time of each phase. Raises TimelineError if the spoken lines and
    minimum gaps do not fit.
    """
    total = float(minutes * 60)
    cues = cues_for(theme, minutes)
    spoken = sum(voice_seconds[c["text"]] for c in cues)
    fixed = START_LEAD + spoken + sum(c["gap"] for c in cues) + END_TAIL
    slack = total - fixed
    if slack < 0:
        raise TimelineError(f"{theme} {minutes}-minute session is {-slack:.1f}s too long")
    weights = sum(c["weight"] for c in cues)

    placed, phases = [], []
    t = START_LEAD
    for c in cues:
        if not phases or phases[-1]["name"] != c["phase"]:
            phases.append({"name": c["phase"], "at": round(0.0 if not phases else t, 2)})
        placed.append({"text": c["text"], "phase": c["phase"], "at": t})
        t += voice_seconds[c["text"]] + c["gap"] + slack * c["weight"] / weights
    bells = [0.0] + ([total - END_TAIL] if THEMES[theme]["end_bell"] else [])
    return {
        "theme": theme,
        "minutes": minutes,
        "duration": total,
        "cues": placed,
        "bells": bells,
        "phases": phases,
        "end_of_speech": t,
    }
