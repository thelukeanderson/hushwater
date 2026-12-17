"""The Hushwater narration and the timeline that spaces it across a session.

Everything here is plain Python (no third-party packages) so the timeline maths
can be tested on its own: see tests/test_timeline.py.

Each cue is one spoken line. After it comes a silence of at least `gap` seconds;
the spare time in a session is shared out between cues in proportion to their
`weight`, so a 30-minute sit has the same shape as a 5-minute one, only roomier.
A cue with `min_minutes` is only used in sessions at least that long, and one
with `max_minutes` only in sessions at most that long.

The script is original to this project. It follows the general shape of a
guided sit (arrive, settle into the body, rest with the breath, let the mind
go free, return), which is common to most breath-awareness meditation.
"""

SESSION_MINUTES = (5, 10, 15, 20, 30)

START_LEAD = 5.0   # the opening bell rings this long before the first word
END_TAIL = 14.0    # the closing bell rings this long before the track ends

PHASES = ("Arrive", "Settle", "Breathe", "Rest", "Return")

CUES = [
    # --- Arrive ------------------------------------------------------------
    dict(phase="Arrive", gap=3, weight=0, text=(
        "Welcome. Find a comfortable place to sit, with your back upright but not stiff, "
        "and let your hands rest in your lap, or on your knees.")),
    dict(min_minutes=10, phase="Arrive", gap=3, weight=0, text=(
        "For now, keep your eyes open, and let your gaze rest softly on a spot in front of you.")),
    dict(phase="Arrive", gap=5, weight=0, text=(
        "Let's begin with a few deeper breaths. Breathe in through the nose... "
        "and slowly out through the mouth.")),
    dict(phase="Arrive", gap=6, weight=0, text=(
        "Again. In through the nose, filling the chest and the belly... and slowly let it go.")),
    dict(phase="Arrive", gap=6, weight=0, text=(
        "One more time. Breathe in... and as you breathe out, gently let your eyes close.")),
    dict(phase="Arrive", gap=5, weight=0.5, text=(
        "Now let the breath return to its own natural rhythm, in and out through the nose.")),

    # --- Settle ------------------------------------------------------------
    dict(phase="Settle", gap=5, weight=0.5, text=(
        "Notice the weight of your body, pressing down into the chair, or the cushion beneath you.")),
    dict(min_minutes=10, phase="Settle", gap=5, weight=0.5, text=(
        "Notice where your feet meet the floor, and where your hands are resting.")),
    dict(min_minutes=10, phase="Settle", gap=6, weight=1, text=(
        "Now turn your attention to the sounds around you. Near or far, loud or quiet. "
        "There's no need to name them. Just let them come, and let them go.")),
    dict(max_minutes=5, phase="Settle", gap=8, weight=1, text=(
        "Take a moment to scan down through the body, from head to toe, "
        "noticing how it feels, without trying to change anything.")),
    dict(min_minutes=10, phase="Settle", gap=6, weight=1, text=(
        "Starting at the top of your head, we'll slowly move down through the body. "
        "Notice any places that feel tight or tense, and any that feel relaxed. "
        "You don't need to change anything. Just notice.")),
    dict(min_minutes=10, phase="Settle", gap=5, weight=1, text="The forehead, the eyes, the jaw... and the shoulders."),
    dict(min_minutes=10, phase="Settle", gap=5, weight=1, text="Down through the chest, the stomach, the arms, and the hands."),
    dict(min_minutes=10, phase="Settle", gap=5, weight=1, text="And down through the hips, the legs, all the way to the toes."),

    # --- Breathe -----------------------------------------------------------
    dict(phase="Breathe", gap=6, weight=1, text=(
        "Now bring your attention to the breath. Notice where you feel it most clearly. "
        "Perhaps the rise and fall of the belly, or the chest, or the cool air at the tip of the nose.")),
    dict(min_minutes=10, phase="Breathe", gap=6, weight=1, text=(
        "There's no need to control the breath in any way. Just watch it, as it is.")),
    dict(phase="Breathe", gap=12, weight=4, text=(
        "If it helps, count the breaths silently. One as you breathe in, two as you breathe out, "
        "and so on, up to ten. Then begin again at one.")),
    dict(phase="Breathe", gap=10, weight=4, text=(
        "If you notice the mind has wandered off, that's completely normal. "
        "As soon as you notice, gently come back to the breath, and start again at one.")),
    dict(phase="Breathe", gap=10, weight=4, min_minutes=10, text=(
        "There's no right or wrong way for this to feel. Each time you come back is the practice.")),
    dict(phase="Breathe", gap=10, weight=4, min_minutes=15, text=(
        "See if you can notice the small pause at the top of each breath, and again at the bottom.")),
    dict(phase="Breathe", gap=10, weight=4, min_minutes=20, text=(
        "If you've lost count, that's fine. Simply return to the breath, and begin again at one.")),
    dict(phase="Breathe", gap=10, weight=4, min_minutes=30, text=(
        "Let the shoulders soften, let the face relax, and keep resting with the breath.")),

    # --- Rest --------------------------------------------------------------
    dict(phase="Rest", gap=15, weight=5, text=(
        "Now let go of the counting, and let go of any focus at all. "
        "If thoughts come, let them come. If the mind is quiet, let it be quiet. "
        "There's nothing to do here but sit.")),
    dict(phase="Rest", gap=10, weight=4, min_minutes=15, text=(
        "Just sitting. Nowhere to go, and nothing to fix.")),

    # --- Return ------------------------------------------------------------
    dict(phase="Return", gap=5, weight=0, text=(
        "Gently bring your attention back to the body. Notice the chair or cushion beneath you, "
        "and your feet on the floor.")),
    dict(min_minutes=10, phase="Return", gap=4, weight=0, text="Become aware of the sounds around you once again."),
    dict(phase="Return", gap=5, weight=0, text="And whenever you're ready, slowly open your eyes."),
    dict(phase="Return", gap=3, weight=0, text=(
        "Take a moment before you move on. Notice how you feel right now, "
        "and see if you can carry a little of this calm into the rest of your day.")),
]


def cues_for(minutes):
    """The cues used in a session of this many minutes, in order."""
    return [c for c in CUES
            if c.get("min_minutes", 0) <= minutes <= c.get("max_minutes", minutes)]


class TimelineError(ValueError):
    pass


def plan_timeline(minutes, voice_seconds):
    """Place every cue in a session of `minutes` minutes.

    `voice_seconds` maps a cue's text to the length of its spoken audio.
    Returns a dict with the session length, the start time of each cue, the
    time of each bell and the start time of each phase. Raises TimelineError if
    the spoken lines and minimum gaps do not fit.
    """
    total = float(minutes * 60)
    cues = cues_for(minutes)
    spoken = sum(voice_seconds[c["text"]] for c in cues)
    fixed = START_LEAD + spoken + sum(c["gap"] for c in cues) + END_TAIL
    slack = total - fixed
    if slack < 0:
        raise TimelineError(f"{minutes}-minute session is {-slack:.1f}s too long")
    weights = sum(c["weight"] for c in cues)

    placed, phases = [], []
    t = START_LEAD
    for c in cues:
        if not phases or phases[-1]["name"] != c["phase"]:
            phases.append({"name": c["phase"], "at": round(0.0 if not phases else t, 2)})
        placed.append({"text": c["text"], "phase": c["phase"], "at": t})
        t += voice_seconds[c["text"]] + c["gap"] + slack * c["weight"] / weights
    return {
        "minutes": minutes,
        "duration": total,
        "cues": placed,
        "bells": [0.0, total - END_TAIL],
        "phases": phases,
        "end_bell_at": t,
    }
