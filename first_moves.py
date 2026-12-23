"""Bear’s first chess moves. Show a small area of the board from White’s side."""

import random
import secrets


# Each example uses the first piece as the mover. The other pieces are either
# the black pawns in a capture exercise or the kings and rook in a real ending.
# The second column lists ALL destinations that solve the exercise.
_EXAMPLES = {
    "rook": (
        ("Rb2 pb4 pd4 pd3", "b4"),
        ("Rd4 pa4 pb2 pa3", "a4"),
        ("Ra4 pc4 pc2 pb2", "c4"),
        ("Rc5 pc2 pa3 pe3", "c2"),
        ("Rd2 pb2 pa3 pb4", "b2"),
        ("Rc3 pe3 pa2 pa5", "e3"),
        ("Re5 pe2 pb2 pc3", "e2"),
        ("Ra1 pa3 pc3 pc2", "a3"),
    ),
    "bishop": (
        ("Bb2 pd4 pb4 pd2", "d4"),
        ("Bd3 pb5 pb3 pd5", "b5"),
        ("Ba5 pd2 pd5 pa2", "d2"),
        ("Be5 pb2 pe2 pb5", "b2"),
        ("Bc3 pe5 pa3 pc5", "e5"),
        ("Bc4 pb3 pe4 pc2", "b3"),
        ("Bd4 pe3 pb4 pd2", "e3"),
        ("Bb1 pa2 pd2 pb3", "a2"),
    ),
    "queen": (
        ("Qb2 pb5 pc4 pd3", "b5"),
        ("Qe4 pb4 pc3 pd2", "b4"),
        ("Qc4 pc2 pb2 pa3", "c2"),
        ("Qa2 pc2 pc3 pb4", "c2"),
        ("Qd2 pb4 pb3 pc4", "b4"),
        ("Qb5 pe2 pc3 pd4", "e2"),
        ("Qc2 pe4 pb4 pa3", "e4"),
        ("Qe5 pc3 pc4 pd3", "c3"),
    ),
    "king": (
        ("Kb2 pc2 pa4 pd4", "c2"),
        ("Kd3 pd4 pb3 pb5", "d4"),
        ("Kc4 pb3 pe3 pc2", "b3"),
        ("Ka3 pa4 pc3 pc5", "a4"),
        ("Kc5 pc4 pa4 pe4", "c4"),
        ("Kd5 pe4 pb4 pd3", "e4"),
        ("Kc2 pb2 pe2 pc4", "b2"),
        ("Ke2 pd2 pc4 pe4", "d2"),
    ),
    "knight": (
        ("Nb2 pc4 pb4 pd4", "c4"),
        ("Nc5 pa4 pa3 pc3", "a4"),
        ("Nd2 pb3 pb2 pb4", "b3"),
        ("Nc3 pb5 pc5 pe5", "b5"),
        ("Ne4 pd2 pe2 pc2", "d2"),
        ("Nb4 pd3 pd4 pd2", "d3"),
        ("Nd5 pb4 pb5 pb3", "b4"),
        ("Na3 pc4 pc5 pc3", "c4"),
    ),
    "pawn": tuple((f"P{file}{rank}", file + str(rank+1))
                  for file in "abcde" for rank in (3, 4)),
    "capture": (
        ("Pb3 pa4 pb4", "a4"),
        ("Pc3 pd4 pc4", "d4"),
        ("Pd3 pc4 pd4", "c4"),
        ("Pd4 pe5 pd5", "e5"),
        ("Pc4 pb5 pc5", "b5"),
        ("Pb4 pc5 pb5", "c5"),
    ),
    "escape": (
        ("Kb1 rb5 ke5", "a1 a2 c1 c2"),
        ("Kd4 ra4 ka1", "c3 d3 e3 c5 d5 e5"),
        ("Kd1 rd5 ka5", "c1 c2 e1 e2"),
        ("Ka4 re4 kd1", "a3 b3 a5 b5"),
        ("Kb4 rb1 ke1", "a3 a4 a5 c3 c4 c5"),
        ("Kc1 ra1 ke5", "b2 c2 d2"),
    ),
    "mate": (
        ("Qc1 Kc2 ka2", "b2"),
        ("Qc2 Kc3 ka3", "b3"),
        ("Qc5 Kc3 ka4", "b4"),
        ("Qb1 Kc2 ka3", "b3"),
        ("Qa3 Kb3 kb1", "b2"),
        ("Qb3 Kc3 kc1", "c2"),
        ("Qe3 Kc3 kd1", "d2"),
        ("Qa2 Kb3 kc1", "c2"),
    ),
}
LESSONS = tuple(_EXAMPLES)

# Prompt to try alone, clue to use while demonstrating, reason it worked.
_COPY = {
    "rook": ("Which pawn can the rook take?", "Slide up, down or sideways.",
             "You went straight to the pawn!"),
    "bishop": ("Which pawn can the bishop take?", "Slide on a slant, corner to corner.",
               "You stayed on one color!"),
    "queen": ("Which pawn can the queen take?", "Slide straight or on a slant. No turns.",
              "One slide took the pawn!"),
    "king": ("Which pawn can the king take?", "Take just one safe step.",
             "One step and your king is safe!"),
    "knight": ("Which pawn can the knight take?", "Jump in an L. Two squares, then one to the side.",
               "Two and one. You made an L!"),
    "pawn": ("Move the pawn one step.", "Walk one square straight up.",
             "One step straight up!"),
    "capture": ("Which pawn can your pawn take?", "Take one step up on a slant.",
                "Your pawn took a pawn on a slant!"),
    "escape": ("Save your king!", "Check! Take one step off the rook’s line.",
               "Your king is out of check!"),
    "mate": ("Can your queen give checkmate?", "Slide next to their king. Your king guards the queen.",
             "Checkmate! Their king is in check and can’t escape."),
}


def _answers(task):
    if task["lesson"] == "escape":
        for position, options in _EXAMPLES["escape"]:
            if position.split()[0][1:] == task["from"]:
                return options.split()
    return [task["demo"]]


def _straight(start, end):
    return start[0] == end[0] or start[1] == end[1]


_FREE = {
    "rook": "A straight slide!",
    "bishop": "You moved on a slant!",
    "queen": "Your queen can slide that way!",
    "king": "Just one step!",
    "knight": "Two and one. You made an L!",
}


def new_task(lesson, previous=None, *, opening=False, played=None):
    """Vary both the starting square and the answer, even after a hint."""
    if lesson not in LESSONS:
        raise ValueError("Unknown lesson")
    positions = _EXAMPLES[lesson]
    if previous and previous["lesson"] == lesson:
        last = {played} if previous.get("free") and played else set(_answers(previous))
        positions = [(p, answers) for p, answers in positions
                     if p.split()[0][1:] != previous["from"] and last.isdisjoint(answers.split())]
        # A pair of queen moves should use both the rook and bishop ideas.
        if lesson == "queen":
            straight = _straight(previous["from"], played or previous["demo"])
            positions = [(p, end) for p, end in positions if _straight(p[1:3], end) != straight]
    position, answers = random.choice(positions)
    pieces = position.split()
    start = pieces[0][1:]
    random.shuffle(pieces)
    prompt, cue, _ = _COPY[lesson]
    board = {p[1:]: p[0] for p in pieces}
    free = opening and lesson in _FREE
    if free:
        board = {start: board[start]}
        prompt = f"Move the {lesson}. You pick the spot."
    return {"id": secrets.token_hex(12), "lesson": lesson, "from": start, "free": free,
            "board": board, "demo": random.choice(answers.split()), "prompt": prompt, "cue": cue}


def _free_move(lesson, start, end):
    # There are no blockers or threats in the first exercise.
    if start == end:
        return False
    x, y = abs(ord(start[0]) - ord(end[0])), abs(int(start[1]) - int(end[1]))
    return {"rook": min(x, y) == 0, "bishop": x == y, "queen": min(x, y) == 0 or x == y,
            "king": max(x, y) == 1, "knight": sorted((x, y)) == [1, 2]}[lesson]


def grade(task, square):
    lesson = task["lesson"]
    if task.get("free"):
        ok = _free_move(lesson, task["from"], square)
        return {"correct": ok, "feedback": _FREE[lesson] if ok else task["cue"]}
    if square in _answers(task):
        return {"correct": True, "feedback": _COPY[lesson][2]}
    feedback = task["cue"]
    if lesson == "capture" and square in task["board"] and square[0] == task["from"][0]:
        feedback = "That pawn blocks you. Take the one on a slant."
    elif lesson in ("rook", "bishop", "king", "queen", "knight") and square not in task["board"]:
        feedback = "Land on a black pawn to take it."
    elif lesson == "mate" and task["board"].get(square) == "k":
        feedback = "Trap their king. He stays on the board."
    return {"correct": False, "feedback": feedback}
