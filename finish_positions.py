"""Guided chess endings. The last challenge recalls each child's own game."""


def _puzzle(title, position, prompt, hint, answer, options, source=""):
    # The piece listed first is the one to move. Uppercase pieces are White.
    pieces = {token[1:]: token[0] for token in position.split()}
    return dict(title=title, source=source, pieces=pieces, origin=next(iter(pieces)),
                prompt=prompt, hint=hint, answer=answer, options=options)


FINISH = {
    "bear": [
        _puzzle(
            "Checkmate", "Qg5 Kf6 kh8",
            "Move the white queen. Can you give checkmate?",
            "Checkmate means check with no way out. Put the queen next to both kings.",
            "g7", {
                "g6": "The black king is stuck but safe. That’s stalemate, a draw.",
                "g7": "Checkmate! Your king guards the queen and the black king has no way out.",
            }),
        _puzzle(
            "Leave a way out", "Qg5 Kc3 kh8",
            "Your king is far away now. Leave one move for Black so you can keep playing.",
            "The black king needs room to step down. Move the queen back one square.",
            "g4", {
                "g4": "The black king can step to h7. Now you have time to bring your king closer.",
                "g6": "The queen blocks every exit without giving check. That’s a draw called stalemate.",
            }),
        _puzzle(
            "Save your rook", "Re3 Ka1 kf6",
            "Give check with your rook. Keep it safe!",
            "The black king can take a rook next to it. Try a check from far away.",
            "f3", {
                "e6": "The king can take your rook on e6. Two kings alone make a draw.",
                "f3": "Check! Your rook is too far away for the king to take it.",
            }),
        _puzzle(
            "Finish the game", "qh1 qb1 kg4 Kf2",
            "You’re Black. Move the queen in the corner to give checkmate.",
            "Put your queen next to the white king. Your black king can guard her there.",
            "f3", {
                "f3": "Checkmate! Your king guards the queen and your other queen blocks the way out.",
                "e4": "The white king has no move, but it’s safe. That’s stalemate.",
            }, source="Game 10 · Move 51"),
    ],
    "fox": [
        _puzzle(
            "Team checkmate", "Rf2 Kc6 kc8",
            "Use the rook and your king together to give checkmate in one move.",
            "Your king covers b7, c7 and d7. Which row does the rook need to cover?",
            "f8", {
                "d2": "The rook guards d8, but the black king can still move to b8.",
                "f8": "Checkmate! The rook checks along the back row and your king blocks every step forward.",
                "f7": "The rook and king both cover the seventh row. Black can still move along the eighth.",
            }),
        _puzzle(
            "Avoid stalemate", "Kg7 Qf3 kh4",
            "Your queen has left Black just one escape. Move your king and keep that escape open.",
            "The black king can only go to g5. Which move keeps your king out of reach of g5?",
            "f7", {
                "g6": "Your king covers g5 now. Black has no legal move and is safe from check, so it’s stalemate.",
                "h6": "Your king blocks g5 on a diagonal. That closes the last exit without giving check.",
                "f7": "Black can still move to g5. The game continues and you can work toward checkmate.",
            }, source="Game 6 · Move 73"),
        _puzzle(
            "Guard your queen", "Qf2 Kc3 kd5",
            "Both moves give check. Choose the one that keeps your last queen safe.",
            "A king can’t step onto a square your king guards. Look one step away from c3.",
            "d4", {
                "c5": "Black can take the queen on c5. Only the two kings would remain, so the game would be drawn.",
                "d4": "Your king protects the queen on d4. Black must move away to c6 or e6.",
            }),
        _puzzle(
            "Finish the game", "Bd6 Qf5 Bc6 Kd1 Na4 ke3",
            "Move the bishop on d6. Find checkmate in one move.",
            "Look for a diagonal that checks the king on e3 and also covers its escape on d4.",
            "c5", {
                "e5": "The bishop takes away d4 without attacking e3. Black has no move, so that’s stalemate.",
                "c5": "Checkmate! The bishop checks through d4 and the rest of your team covers every escape.",
                "f4": "That’s check, but Black can escape to d4 or f2.",
            }, source="Game 8 · Move 69"),
    ],
}
