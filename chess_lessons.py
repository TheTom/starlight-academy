"""Short, illustrated chess lessons and server-side practice cards for Starlight."""
from copy import deepcopy
import random


# White starts at the bottom. A diagram like "Rd4 pf4" puts a white rook
# on d4 and a black pawn on f4. Movement drills can isolate just one piece.
def _board(position):
    return {token[1:]: token[0] for token in position.split()}


def _demo(position, to=None):
    demo = dict(board=_board(position))
    if to:
        demo.update({"from": position.split()[0][1:], "to": to})
    return demo


def _card(prompt, choices, hint, explain, position=None, **image):
    # Keep the answer first in the bank only. Each play reshuffles the buttons.
    if position:
        image.update(_demo(position))
    return dict(prompt=prompt, answer=choices[0], choices=list(choices),
                hint=hint, explain=explain, **image)


def _move(position, targets, prompt, hint, explain):
    return _card(prompt, targets.split(), hint, explain, position,
                 **{"from": position.split()[0][1:]})


def _lesson(title, skill, lesson, demo, *cards):
    return dict(title=title, skill=skill, lesson=lesson, demo=demo, cards=cards)


_NAMES = dict(R="Rook", B="Bishop", Q="Queen", K="King", N="Knight", P="Pawn")
_CLUES = dict(R="Look for the top of a tower.", B="Look for a tall hat with a cut in it.",
              Q="Look for the crown with points.", K="Look for a cross on top.",
              N="Look for a horse.", P="Look for a little round head.")


def _name(pieces, prompt="What is this piece called?"):
    names = [_NAMES[p.upper()] for p in pieces]
    return _card(prompt, names, _CLUES[pieces[0].upper()],
                 f"This is a {names[0].lower()}.", piece=pieces[0])


def _find(pieces):
    name = _NAMES[pieces[0].upper()].lower()
    return _card(f"Tap the {name}.", pieces, _CLUES[pieces[0].upper()],
                 f"This is the {name}.", symbols=True)


def _piece(kid, pieces, lesson, demo, *moves):
    name = _NAMES[pieces[0]].lower()
    intro = kid == "bear"
    title = f"Meet the {name}" if intro else f"The {name}"
    if intro:
        cards = [_name(pieces), _find(pieces.lower()), *moves]
    else:
        # Include both challenge diagrams on Fox's first visit. Keep one
        # simple move in reserve for replay and review.
        review = 0 if name == "pawn" else 2
        cards = [_name(pieces.lower()), *moves[:review], *moves[review + 1:], moves[review]]
    return _lesson(title, f"Moving the {name}", lesson, demo, *cards)


def _pieces(kid):
    return [
        _piece(kid, "RPN",
               "The rook looks like a tower. Slide it up, down or sideways. Stop before a friend. "
               "Take an enemy piece by landing on it.",
               _demo("Rc3", "c7"),
               _move("Rd4", "d7 g7 b3", "Slide the rook up.", "Go straight up.",
                     "The rook slides up in a straight line."),
               _move("Re5", "b5 b2 d3", "Slide the rook left.", "Stay in the same row.",
                     "The rook can slide sideways."),
               _move("Rb7", "b3 d5 a5", "Move the rook down.", "Look below the tower.",
                     "A rook can slide down several squares."),
               _move("Rb3 Pd3", "b6 f3 d3", "Where can this rook go?", "White pieces are friends.",
                     "The rook can go up. The white pawn blocks its way to the right."),
               _move("Re4 pe6", "e6 e7 g6", "Take the pawn.", "Stop on the pawn.",
                     "The rook takes the pawn and stops there.")),
        _piece(kid, "BRP",
               "A bishop slides on a slant. This is called a diagonal. Touch the corners of "
               "the squares as you go. The bishop stays on one color.",
               _demo("Bb2", "f6"),
               _move("Bc3", "f6 c6 f3", "Slide the bishop up the slant.", "Go corner to corner.",
                     "Three steps up and three across make a diagonal."),
               _move("Bg7", "c3 g3 d6", "Slide down the slant.", "Keep touching corners.",
                     "The bishop can slide back along a diagonal."),
               _move("Bd5", "e4 d4 f4", "Take one diagonal step.", "Go one across and one down.",
                     "The bishop can go just one square on a slant."),
               _move("Bc1 Pe3", "b2 g5 e3", "Which path is clear?", "A bishop cannot jump.",
                     "The white pawn blocks the long diagonal. The other side is open."),
               _move("Be4 pb7", "b7 a8 c7", "Take the black pawn.", "Stop on the pawn.",
                     "The bishop can take the pawn but cannot slide through it.")),
        _piece(kid, "QKR",
               "The queen wears a crown. She can slide straight like a rook or on a slant "
               "like a bishop. She cannot turn a corner or jump.",
               _demo("Qd4", "g7"),
               _move("Qd2", "d8 f6 b5", "Slide the queen straight up.", "Use the rook move.",
                     "A queen can slide straight up a clear path."),
               _move("Qf4", "c7 b7 e6", "Move the queen on a slant.", "Use the bishop move.",
                     "A queen can slide diagonally too."),
               _move("Qb5", "h5 e4 c3", "Slide the queen sideways.", "Stay in one row.",
                     "The queen can go all the way across the board."),
               _move("Qc6 Pd5", "f6 e4 d5", "Find a clear path.", "Can she cross her own pawn?",
                     "The side is clear. The white pawn blocks the diagonal."),
               _move("Qe4 rb4", "b4 a4 c5", "Take the black rook.", "Look along the row.",
                     "The queen can take the rook by sliding left.")),
        _piece(kid, "KQP",
               "The king has a cross on top. He takes one step in any direction. Keep him "
               "safe. He cannot step into danger. Attack their king with no escape to win by checkmate.",
               _demo("Ke3", "f4"),
               _move("Kd4", "d5 d6 e6", "Step up with the king.", "Just one step.",
                     "The king moves one square up."),
               _move("Kf5", "e4 d3 f2", "Step on a slant.", "Touch the next corner.",
                     "The king can step one square diagonally."),
               _move("Kb3", "c3 e3 d5", "Step to the side.", "Look right next door.",
                     "A single step to the right works."),
               _move("Ke3 kh8 rd8", "f3 d3 d4", "Stay out of the rook’s path.",
                     "Trace the black rook’s line down the board.",
                     "The rook guards the squares straight below it. Step away from that line."),
               _move("Kd4 kf5 pb7", "c4 e5 e4", "Keep the kings apart.",
                     "The black king guards the squares next to him.",
                     "Kings cannot stand side by side or touch corners.")),
        _piece(kid, "NBP",
               "The knight looks like a horse. It jumps in an L. Count two squares one way "
               "and one to the side. It can jump over other pieces.",
               _demo("Nb1 Pa2 Pb2 Pc2", "c3"),
               _move("Nd3", "e5 d5 f5", "Jump two up and one right.", "Count two, then turn.",
                     "Two up and one right makes an L."),
               _move("Ne6", "c5 c6 d5", "Jump two left and one down.", "Start by counting left.",
                     "The L can lie on its side."),
               _move("Nf7", "e5 f5 d5", "Jump two down and one left.", "Turn after two.",
                     "A knight can jump back too."),
               _move("Ng1 Pf2 Pg2 Ph2", "f3 g3 h2", "Jump over the pawns.", "Look for an L.",
                     "A knight can hop over a full row of pawns."),
               _move("Ne4 rc5", "c5 e6 c6", "Catch the rook.", "Jump two left and one up.",
                     "A knight takes a piece by landing on it.")),
        _piece(kid, "PNB",
               "Pawns walk forward one square. A pawn can go two on its first move if both squares "
               "are clear. It takes a piece one step forward on a slant. White goes up. Black goes down.",
               _demo("Pd4 pc5", "c5"),
               _move("Pd3", "d4 d2 c4", "Walk the white pawn forward.", "White goes up.",
                     "The pawn goes one square straight ahead."),
               _move("Pe2", "e4 e5 f3", "Take two steps on the first turn.", "Count two straight up.",
                     "Both squares are clear. This pawn can go two on its first move."),
               _move("Pc4 pd5 pc5", "d5 c5 b5", "Which pawn can White take?", "Take on a slant.",
                     "The pawn takes diagonally. The pawn straight ahead blocks the way."),
               _move("pg6", "g5 g7 g4", "Move the black pawn.", "Black walks down.",
                     "This black pawn has left its starting row. It can move down one."),
               _move("pf5 Pe4 Pf4", "e4 f4 g4", "Which pawn can Black take?", "Look one down on a slant.",
                     "Black can take the white pawn diagonally below it.")),
    ]


_START = {file + rank: piece
          for rank, pieces in (("1", "RNBQKBNR"), ("2", "PPPPPPPP"), ("7", "pppppppp"), ("8", "rnbqkbnr"))
          for file, piece in zip("abcdefgh", pieces)}

_NAMES_LESSON = _lesson(
    "Name the pieces", "All six chess pieces",
    "Win by checkmate. Attack the other king and leave no way out. Find the king’s cross, "
    "the queen’s crown and the bishop’s tall hat. Knights look like horses, rooks like towers. "
    "The little pawns stand in front.",
    dict(board=_START),
    _name("KQB", "Which piece has a cross?"),
    _find("qkb"),
    _name("bnr", "Name this tall piece."),
    _find("NRB"),
    _name("rpb", "What is this tower called?"),
    _find("PQK"))

_SETUP = _lesson(
    "Set up and start", "The board and turns",
    "Put a light square at your right hand, near you. Pawns stand in front. Rooks take the corners. "
    "The queen starts on her own color next to the king. White moves first. Then take turns.",
    dict(board=_START),
    _card("Who moves first?", ["White", "Black"], "Look at the light pieces.",
          "White moves first in a new game."),
    _find("PRN"),
    _card("What goes in the corners?", ["Rooks", "Kings", "Bishops"], "Look for towers.",
          "Each side starts with a rook in each corner.", piece="R"),
    _card("White just moved. Who goes next?", ["Black", "White"], "Take turns.",
          "Each player gets one move per turn."),
    _card("Where does the white queen start?", ["A light square", "A dark square"],
          "Match her color.", "Each queen starts on her own color.", piece="Q"),
    _card("Which corner near you is light?", ["Right", "Left"], "Think of your right hand.",
          "Light on the right helps you turn the board the right way."),
    _card("What sits next to the white queen?", ["The king", "A rook", "A knight"],
          "Look in the middle of the back row.", "The king and queen start side by side.",
          "Ra1 Nb1 Bc1 Qd1 Ke1 Bf1 Ng1 Rh1"))


_CAPTURES = _lesson(
    "Stop or take?", "Captures and blocked paths",
    "Your pieces work together. You cannot land on your own team. To take a piece, "
    "land on its square and remove it. Only the knight can jump over a piece on its own.",
    _demo("Rc4 nf4", "f4"),
    _move("Rd2 bd6", "d6 d7 e6", "Take the bishop.", "Stop on the black piece.",
          "The rook takes the bishop and stays on its square."),
    _move("Ba1 Pc3", "b2 d4 c3", "Where must the bishop stop?", "Leave room for your pawn.",
          "The bishop can go one step. Its own pawn blocks the path."),
    _move("Nc3 Pd3 Pd4 Pe3 re4", "e4 c5 d4", "Jump to take the rook.", "Make an L.",
          "The knight can jump over friends and land on the black rook."),
    _move("Qf5 pg6", "g6 h7 g7", "Catch the pawn.", "Move one step on a slant.",
          "The queen can take the pawn but cannot slide through it."),
    _move("Pe4 pd5 re5", "d5 e5 e6", "Take a piece with your pawn.", "A pawn takes on a slant.",
          "The rook blocks the way ahead. The black pawn is one diagonal step away."),
    _card("Which piece can jump?", ["Knight", "Bishop", "Queen"], "Think of a horse.",
          "The knight can jump over other pieces."))

_CHECK = _lesson(
    "Watch your king", "Spotting check",
    "When a piece attacks your king, you are in check. Find the piece with a path to your king. "
    "You must get out of check right away.",
    _demo("Ke1 kh8 re7"),
    _card("Is White in check?", ["Yes", "No"], "Follow the rook straight down.",
          "Yes. The rook has a clear path to the king.", "Ke2 kh8 re8"),
    _card("What attacks the white king?", ["A bishop", "A rook"], "Look on a slant.",
          "The bishop points at the king along a diagonal.", "Kc2 ka8 bg6 ra5"),
    _card("Is the white king safe?", ["Yes", "No"], "The pawn is in the way.",
          "The white pawn blocks the black rook.", "Kd1 kh8 rd7 Pd3"),
    _card("Who gives check?", ["The knight", "The pawn"], "Look for an L.",
          "The knight can jump to the king’s square.", "Ke1 kh8 nc2 pa4"),
    _card("I am in check. What now?", ["Get safe now", "Wait a turn"],
          "Your king needs you.", "You must get out of check on this turn."),
    _card("Does the pawn give check?", ["Yes", "No"], "Black takes one step down on a slant.",
          "The black pawn attacks the white king diagonally.", "Kf3 ka8 pe4"))

_ESCAPES = _lesson(
    "Find a way out", "Escaping check",
    "Check means your king is under attack. Move the king to safety, take the attacker, "
    "or block the attack. A knight jumps, so you cannot block a knight’s check.",
    _demo("Rd2 Ke1 kh8 re8", "e2"),
    _move("Ke1 kh8 re8 pg3", "d1 e2 f2", "Move the king out of check.",
          "Stay off the rook’s line. Watch the pawn too.",
          "The king steps left. The rook guards the way up and the pawn guards the other diagonal."),
    _move("Bc3 Ke1 ka8 re8", "e5 d4 b4", "Block the rook.", "Slide between the rook and your king.",
          "The bishop slides onto the rook’s line. Now the king is safe."),
    _move("Nf3 Ke1 kh8 re5", "e5 g5 h4", "Take the piece giving check.",
          "Jump in an L to the rook.", "The knight takes the rook. That ends the check."),
    _move("Ke1 kh8 re2", "e2 d2 f2", "Take the rook with your king.",
          "Look for a piece guarding the rook.",
          "The rook has no guard. The king can take it safely."),
    _card("Can you block a knight’s check?", ["No", "Yes"], "The knight jumps.",
          "A knight jumps over a block. Move the king or take the knight.", "Ke1 kh8 nc2"),
    _move("Rf4 Ka1 kh8 bg7", "d4 f5 g4", "Block the bishop’s check.",
          "Trace a diagonal from the bishop to the king.",
          "The rook cuts across the bishop’s diagonal and protects the king."))


def _mate(kid):
    goal = _card("How do you win on the board?", ["Checkmate", "Take the queen", "Give one check"],
                 "The other king must be in check with no way out.",
                 "Checkmate wins. You never take the king.")
    spot = _card("Black to move. Is this checkmate?", ["Yes", "No"],
                 "The white king guards the queen.",
                 "The queen gives check and covers both exits. The king protects her.",
                 "Kf6 Qg7 kh8")
    queen = _move("Qg6 Kf6 kh8", "g7 g5 f5", "Give checkmate with the queen.",
                  "Put her beside your king and one step from the black king.",
                  "The queen gives check. She covers both exits and the white king protects her.")
    rook = _move("Ra1 Kg6 kh8", "a8 a7 a5", "Give checkmate with the rook.",
                 "The white king already guards both ways down.",
                 "The rook checks along the top row. The white king guards both ways down.")
    mirror = _move("Qb6 Kc6 ka8", "b7 b5 c5", "Trap the king in the left corner.",
                   "Keep the queen next to your king.",
                   "The queen attacks the king and covers both exits. Her king guards her.")
    back = _move("Re2 Kd1 kh8 pf7 pg7 ph7", "e8 e7 e6", "Use the pawns to trap the king.",
                 "The black pawns block the king’s way down. Check along the top.",
                 "The rook controls the top row. Black’s own pawns seal the exits.")
    if kid == "bear":
        cards = [goal, spot, queen,
                 _card("Is one check always a win?", ["No", "Yes"], "Look for a way out.",
                       "The black king can step down and get out of check.", "Ra8 Kc2 kh8"),
                 mirror, rook]
    else:
        cards = [queen, rook, back, mirror, goal, spot]
    return _lesson("Checkmate!" if kid == "bear" else "Mate in one", "How to win",
                   "Checkmate wins the game. The king is in check. No move, capture or block "
                   "can save him. Watch the queen give check while her king guards her.",
                   _demo("Qg6 Kf6 kh8", "g7"), *cards)


_DRAW = _lesson(
    "Is it a draw?", "Stalemate and checkmate",
    "Black must move here but has no safe move. The king is not in check. That is stalemate, "
    "a draw. Nobody wins. With no moves left, always ask if the king is in check.",
    _demo("Kf6 Qg6 kh8"),
    _card("Who wins a stalemate?", ["Nobody", "White", "Black"], "A draw is a tie.",
          "In stalemate the game ends in a draw."),
    _card("Black to move. Mate or stalemate?", ["Stalemate", "Checkmate"],
          "Does the queen attack the king’s square?",
          "The queen covers every exit but does not give check. It is a draw.", "Kf6 Qg6 kh8"),
    _card("Black to move. Does White win?", ["Yes", "No"], "The queen is one step closer.",
          "The king is in check with no escape. White wins by checkmate.", "Kf6 Qg7 kh8"),
    _card("Can Black still move?", ["Yes", "No"], "Look one step down.",
          "Black can step down a square. The game goes on.", "Kc2 Qg4 kh8"),
    _card("Black to move. Win or draw?", ["Draw", "White wins"], "Check the left corner.",
          "The king has no safe move but is not in check. That is stalemate.", "Kc6 Qb6 ka8"),
    _card("Black to move. What happened?", ["Checkmate", "Stalemate", "Keep playing"],
          "Trace the rook along the top row.",
          "The rook gives check. The white king covers both exits below. White wins.", "Kg6 Ra8 kh8"))


_PROMOTE = _lesson(
    "A pawn grows up", "Promotion",
    "When your pawn reaches the far row, trade it right away for a queen, rook, bishop or knight "
    "of your color. You can even have two queens. This is called promotion.",
    dict(_demo("Pd7 Kh1 ka6"), special="promotion"),
    _card("Which piece can grow up?", ["Pawn", "Rook", "King"], "It walks one way.",
          "Only a pawn can promote."),
    _card("When does this pawn change?", ["On the last row", "In the middle"],
          "White walks up.", "White promotes on the top row.", "Pd7 Kh1 ka6"),
    _card("Which one can you pick?", ["Knight", "King"], "You only get one king.",
          "You may choose a knight, bishop, rook or queen."),
    _card("Can you have two queens?", ["Yes", "No"], "You can choose a piece you already have.",
          "You can promote to another queen while your first queen is still playing."),
    _card("Can a pawn stay a pawn at the end?", ["No", "Yes"], "It has reached the far row.",
          "Promotion is part of the move. You must choose a new piece right away."),
    _card("Where can Black promote?", ["Bottom row", "Top row"], "Black walks down.",
          "The bottom row is the far row for Black.", "pd2 Kh2 ka6"))

_CASTLE = _lesson(
    "Castle the king", "Castling",
    "In one turn, move the king two squares toward a rook. The rook hops over to stand beside him. "
    "Neither may have moved. Clear the path. The king cannot start in check, cross danger or land in danger.",
    dict(_demo("Ke1 Rh1 ke8"), special="castle"),
    _card("Who can castle together?", ["King and rook", "King and queen", "Queen and rook"],
          "Think of a tower.", "In castling, your king and one rook move together."),
    _card("How far does the king move to castle?", ["Two squares", "One square", "Three squares"],
          "It is his special long move.", "He moves two squares toward the rook."),
    _card("Is this path clear for castling?", ["No", "Yes"], "Look between the king and rook.",
          "The knight is in the way. Every square between the king and rook must be empty.",
          "Ke1 Ng1 Rh1 ke8"),
    _card("Can you castle out of check?", ["No", "Yes"], "The king starts in danger.",
          "You cannot castle while in check.", "Ke1 Rh1 ka8 re8"),
    _card("The king moved and came back. Can he castle?", ["No", "Yes"],
          "Remember the king’s first move.", "A king loses the right to castle as soon as he moves."),
    _card("Can White castle past this rook’s attack?", ["No", "Yes"],
          "Look at the square the king must cross.",
          "The black rook attacks the square just right of the white king. He cannot cross it.",
          "Ke1 Rh1 ka8 rf8"),
    _card("The king and rook never moved. Can they castle here?", ["Yes", "No"],
          "Check the path and the king’s safety.",
          "The path is clear and safe. The king goes two steps right. The rook lands just left of him.",
          "Ke1 Rh1 ka8"))

_PASS = _lesson(
    "Catch a passing pawn", "En passant",
    "A black pawn takes two steps and lands beside your white pawn. On your very next move, "
    "your pawn may take it as if it had moved just one step. Land on the square it passed. "
    "This special catch is called en passant.",
    dict(_demo("pd7 Pe5 Kh1 ka8", "d5"), special="pass"),
    _card("Which piece can make this catch?", ["Pawn", "Knight", "Bishop"],
          "Look at the two neighbors.", "Only a pawn can take another pawn this way.",
          "pd5 Pe5 Kh1 ka8"),
    _card("How many steps did Black just take for this catch?", ["Two", "One", "Three"],
          "It moved past a square.", "The black pawn must have just moved two squares."),
    _card("Can you wait a turn to make this catch?", ["No", "Yes"],
          "The chance lasts one move.", "Use the chance right away or it is gone."),
    _card("Black just moved two. Which way can White take?", ["Up and left", "Straight up"],
          "Go to the square the black pawn passed.",
          "White takes one diagonal step up and left. Remove the black pawn.",
          "pd5 Pe5 Kh1 ka8"),
    _card("Black moved just one step. Can White take en passant?", ["No", "Yes"],
          "Count the steps Black took.", "One step does not give White this special chance.",
          "pd5 Pe5 Kh1 ka8"),
    _card("Can White make another move instead?", ["Yes", "No"], "Look one step up.",
          "White can walk straight ahead here. The chance to take en passant is then gone.",
          "pd5 Pe5 Kh1 ka8"))

_RECAP = _lesson(
    "Ready to play", "Pieces, moves and the goal",
    "Name a piece and trace its move. Is your king safe? Can you put the other king in check? "
    "Look for checkmate, where the king is in check and no move can help.",
    _demo("Nb1 Pa2 Pb2 Pc2 Pd2", "c3"),
    _find("KQB"),
    _name("brn", "Which piece slides on a slant?"),
    _move("Nc3 Pe3 pd5", "d5 e3 d4", "Jump to take the pawn.", "Try two up and one right.",
          "The knight jumps in an L and takes the black pawn."),
    _move("Rd2 Ke1 kh8 re8", "e2 d5 c2", "Save your king.", "Stop the black rook’s attack.",
          "The white rook moves between the attacker and the king."),
    _card("Black to move. What is this?", ["Checkmate", "Stalemate", "Keep playing"],
          "Check the queen’s attack and her guard.",
          "Checkmate! The queen checks the king. The white king guards her. There is no escape.",
          "Qb7 Kc6 ka8"),
    _move("Qf2 Bf4", "c5 f6 d3", "Where can the queen go?", "Look for a clear diagonal.",
          "The bishop blocks the straight path. The queen can slide diagonally."),
    _move("Pg4 ph5", "h5 h4 f5", "Take with the pawn.", "Take one step on a slant.",
          "White takes the black pawn one square diagonally ahead."),
    _card("White has just moved. Whose turn is it?", ["Black", "White"],
          "Take turns.", "Each player gets one turn, then the other player moves."))


# Fox's next steps. Each blue ring in these puzzles offers a legal move.
# Pick the one that achieves the goal, even when several moves look tempting.
_CENTER = _lesson(
    "Find the center", "The four middle squares",
    "Find the little box of four squares right in the middle of the board. "
    "A knight there can jump in eight directions. Watch it hop into the center.",
    _demo("Nc3 Kg1 ka8 ph7", "e4"),
    _card("How many squares make up the center?", ["Four", "Two", "Eight"],
          "Picture a box two squares wide and two tall.", "Two rows of two make four squares."),
    _move("Nf3 Kh1 ka8 pa7", "d4 h4 g5", "Jump into the center.", "Look for the middle two columns.",
          "Jump two left and one up into the middle."),
    _move("Bb2 Kg1 kc8 pa7", "e5 a3 f6", "Slide the bishop into the center.",
          "Follow the long diagonal.", "The bishop stops on one of the four middle squares."),
    _move("Re2 Kh1 kb8", "e4 a2 e6", "Park the rook in the center.",
          "Go straight up and count two steps.", "The rook lands in the middle of the board."),
    _card("On an empty board, where does a knight have more jumps?", ["In the center", "In a corner"],
          "A corner cuts off most jumps.", "A knight has eight jumps in the center and two in a corner."))

_DEVELOP = _lesson(
    "Bring out your team", "Developing knights and bishops",
    "To develop a piece, move it from its starting square to a useful spot. "
    "Bring out knights and bishops early. Watch the knight jump out and aim at two center squares.",
    _demo("Ng1 Ke1 Pf2 Pg2 Ph2 ke8", "f3"),
    _card("Which pair should you try to bring out early?", ["Knights and bishops", "King and queen", "Both rooks"],
          "Think of a jumper and a diagonal slider.", "Your knights and bishops can help control the middle."),
    _move("Nb1 Ke1 Pa2 Pb2 Pc2 ke8", "c3 a3 d2", "Aim the knight at two center squares.",
          "From each ring, picture another L jump.", "From here the knight can hop to two squares in the middle."),
    _move("Bf1 Ke1 Pg2 kg8", "c4 e2 b5", "Bring out the bishop to aim at the center.",
          "Look for a ring one diagonal step from the center.", "The bishop now points up and right into the center."),
    _card("What blocks this bishop at the start?", ["Its own pawns", "The king", "The rook"],
          "Look at both diagonals in front of the bishop.", "Moving a pawn can open a path for the bishop.",
          "Bc1 Ra1 Ke1 Pb2 Pd2 ke8"),
    _card("Both moves are safe. Which develops a new piece?", ["Bring out a bishop", "Move the same knight again"],
          "Which piece is still at home?", "Bringing out another piece gives you a bigger team in play.",
          "Kg1 Bc1 Nc3 Pa2 Pb2 kg8"))

_VALUES = _lesson(
    "What is it worth?", "Piece values and fair trades",
    "A pawn is worth about 1 point, a knight or bishop 3, a rook 5 and a queen 9. "
    "Use these numbers to compare trades. The goal is still checkmate!",
    _demo("Rc2 Kg1 kg8 qc6 pa2", "c6"),
    _card("Which piece is worth about 5 points?", ["Rook", "Bishop", "Queen"],
          "Look for a tower.", "A rook is worth about five pawns."),
    _card("What is a fair trade for one bishop?", ["One knight", "One rook", "One pawn"],
          "Look for another piece worth 3.", "A knight and a bishop are each worth about 3 points."),
    _move("Nd4 Kh1 kh8 qb5 rf5 pc6", "b5 f5 c6", "Take the most valuable piece.",
          "Look for the crown.", "The knight takes a queen worth about 9 points."),
    _move("Rd3 Kg1 kh8 bd7 rh3 pb3", "h3 d7 b3", "Which catch is worth the most points?",
          "Compare the tower, the bishop and the pawn.", "A rook is worth about 5, a bishop 3 and a pawn 1."),
    _card("You take a rook and lose a bishop. How many points did you gain?", ["2", "3", "5"],
          "Start with 5 and take away 3.", "You gained about 2 points in that trade."))

_GUARD = _lesson(
    "Guard a friend", "Defending a piece",
    "A guard protects a teammate’s square. Imagine Black takes your piece. "
    "Can a friend take back? Watch the rook slide behind the pawn to guard it.",
    _demo("Ra2 Pd5 Kg1 kh8 nc7", "d2"),
    _card("Which white piece guards the pawn?", ["The bishop", "The knight", "The king"],
          "Trace a diagonal from the pawn.", "The bishop could take back along the diagonal.",
          "Kg1 Bb2 Pd4 Na3 kh7"),
    _move("Rh2 Pc5 Kg1 kb8", "c2 h4 f2", "Line up the rook to guard the pawn.",
          "Slide to the same column as the pawn.", "The rook guards the pawn straight up the board."),
    _move("Bc1 Re5 Kh1 kg8", "f4 d2 a3", "Guard the rook with the bishop.",
          "Find a ring one diagonal step from the rook.", "The bishop now protects the rook on a slant."),
    _move("Nb1 Pd5 Kg1 kh8", "c3 a3 d2", "Jump where the knight can guard the pawn.",
          "Which ring is an L away from the pawn?", "Jump up two and right one to take back."),
    _card("Can this white pawn guard the bishop?", ["Yes", "No"],
          "White pawns take up the board on a slant.", "Yes. The bishop sits one step diagonally ahead of the pawn.",
          "Kg1 Pc3 Bd4 kb8"))

_LOOSE = _lesson(
    "Spot a free catch", "Finding undefended pieces",
    "A hanging piece is under attack and can be taken for free. Before you grab it, "
    "look for a defender. Watch the rook take a knight that nobody guards.",
    _demo("Rd3 Kh1 kb8 nd6 pg3", "d6"),
    _card("Which black piece guards the knight?", ["Pawn", "Rook", "King"],
          "Black pawns take downward on a slant.", "The black pawn could take back if White took the knight.",
          "Rd2 Kg1 kh8 nd5 pe6 ra7"),
    _move("Rd4 Kh1 kf8 rd6 nb4 nh4 pc7 pg5", "b4 d6 h4", "Take the piece that has no guard.",
          "Check where the two black pawns can take.", "The pawns guard both other pieces. The left knight is free."),
    _move("Nc3 Kg1 kh8 pb5 pd5 pe4 rd8 re8", "b5 d5 e4", "Which pawn can you take for free?",
          "Trace each black rook straight down.", "The left pawn has no rook behind it to take back."),
    _move("Be4 Ka1 kh8 pg6 pc6 pg2 pf7 pb7", "g2 g6 c6", "Take a pawn without losing the bishop.",
          "Which pawn has no teammate diagonally above it?", "The two high pawns have guards. The low pawn is alone."),
    _card("What should you ask before a capture?", ["Can they take back?", "Is my piece tall?", "Did I move last?"],
          "Imagine your piece on its new square.", "Look for any enemy piece that could take you there."))

_KNIGHT_FORK = _lesson(
    "The knight fork", "Attacking two targets with a knight",
    "A fork attacks two pieces at once. Watch the knight check the king and attack the queen. "
    "Black must deal with check first. Then the knight can take the queen!",
    _demo("Nf3 Ka1 kc6 qg6", "e5"),
    _card("How many targets do you need for a fork?", ["At least two", "Just one", "Exactly four"],
          "A fork has more than one point.", "One piece attacks two or more targets at the same time."),
    _move("Nc3 Kg1 kc7 re7", "d5 b5 e4", "Fork the king and rook.",
          "Find a ring two rows below both pieces.", "From the middle the knight can jump to either target in an L."),
    _move("Nd4 Ka1 kg7 qh6", "f5 b5 e6", "Check the king and attack the queen.",
          "Look for a ring an L away from both.", "The knight gives check. The queen is the other target."),
    _card("A knight forks your king and rook. What now?", ["Get out of check", "Save only the rook", "Skip a turn"],
          "Your king is under attack.", "You must make the king safe on this turn."),
    _move("Ne4 Kg1 kh8 rc8 rf7", "d6 f6 c5", "Fork both rooks.",
          "Look for a ring an L away from each rook.", "The knight attacks one rook to the left and one to the right."))

_DOUBLE = _lesson(
    "More ways to fork", "Pawn and queen forks",
    "Other pieces can fork too. A white pawn attacks both diagonals just ahead. "
    "Watch it step between two rooks. A queen can reach two targets from farther away.",
    _demo("Pc4 Kh1 kh8 rb6 pc6 rd6", "c5"),
    _card("Where does a white pawn attack?", ["Up left and up right", "Straight ahead", "Side to side"],
          "Picture the two ways a pawn can take.", "Both diagonals just ahead are targets.", piece="P"),
    _move("Pe2 Ka1 kh8 rd5 nf5 pd3", "e4 e3 d3", "Fork the rook and knight.",
          "The pawn can go two steps on its first move.", "Both black pieces are one diagonal step ahead now."),
    _move("Qd1 Ka1 kh8 rb7 rg2", "d5 d2 d3", "Use the queen to attack both rooks.",
          "Find two diagonals from one ring.", "The queen can slide up to the left or down to the right."),
    _move("Pe4 Kg1 kh8 rc6 ne6 pd5 pf5", "d5 f5 e5", "Take a pawn and fork two pieces.",
          "Find the gap between the rook and knight.", "The pawn takes to the left and attacks both pieces."),
    _card("Which two pieces does the white pawn attack?", ["Rook and bishop", "Rook and knight", "Knight and bishop"],
          "The piece straight ahead is safe from the pawn.", "The pawn points at the two side pieces on a slant.",
          "Kf1 Pb5 ra6 bc6 nb6 kh8"))

_PIN = _lesson(
    "Pin it in place", "Pinning a piece to the king",
    "A pin lines up an attacker, a piece and the king behind it. "
    "Watch the rook pin the knight. If the knight jumped away, its king would be in check. "
    "That makes the jump illegal.",
    _demo("Ra2 Kh1 kd8 nd6", "d2"),
    _card("Which black piece is pinned to the king?", ["Knight", "Bishop", "Rook"],
          "Follow the white rook’s line to the king.", "The knight stands between the rook and the black king.",
          "Rf2 Kg1 kf8 nf5 bb5 ra7"),
    _move("Rh3 Kg1 kc8 nc5", "c3 h4 f3", "Pin the knight with your rook.",
          "Line up under the knight and king.", "The knight must stay between the rook and king."),
    _move("Ba5 Kb1 kh8 ne5", "c3 b4 e1", "Slide the bishop to pin the knight.",
          "Trace the diagonal down and left from the black king.", "The bishop points through the knight at the king."),
    _card("Black to move. Can the knight jump away?", ["No", "Yes"],
          "Imagine the board with the knight gone.", "No. The rook would give check, so the knight must stay.",
          "Rb1 Kh1 kb8 nb5"),
    _move("Qf2 Ka1 kh6 nh4", "h2 f4 b2", "Pin the knight with your queen.",
          "Find a ring in the same column as both black pieces.", "The queen uses a straight line, just like a rook."))

_SKEWER = _lesson(
    "The skewer", "Checking the king with a piece behind it",
    "A skewer puts the king in front. Give check along a line with another piece behind the king. "
    "Watch the rook check. When the king steps aside, the rook can take the queen.",
    _demo("Ra2 Kh1 kd5 qd8", "d2"),
    _card("Which target comes first in this skewer?", ["King", "Rook", "Pawn"],
          "Start at the bishop and follow its diagonal.", "The bishop checks the king first. The rook is behind it.",
          "Bb2 Kg1 ke5 rh8"),
    _move("Rb1 Kh2 ke5 qe8", "e1 c1 b3", "Check the king with the queen behind it.",
          "Find the column both targets share.", "The rook checks straight up the board. The queen is next in line."),
    _move("Be1 Ka2 ke5 rh8", "c3 d2 f2", "Skewer the king and rook.",
          "Trace a slant down and left from the rook.", "The bishop checks along the diagonal that leads to the rook."),
    _card("How does this skewer help White?", ["It uncovers a rook", "It promotes a pawn", "It lets White castle"],
          "Picture the black king moving off the diagonal.", "Once the king moves, the bishop can take the rook.",
          "Bg2 Kh1 kd5 ra8"),
    _move("Rh2 Kc1 kd6 qa6", "h6 h4 g2", "Check along the row to skewer the queen.",
          "Look from the queen through the king.", "The king must leave the row, clearing the path to the queen."))

_DISCOVER = _lesson(
    "Uncover a check", "Discovered checks",
    "One piece moves and a teammate gives check. That’s a discovered check. "
    "Watch the king step sideways. The rook behind it now gives check.",
    _demo("Kd4 Rd1 kd8", "c4"),
    _card("Which white piece blocks the rook’s path to the king?", ["Bishop", "Knight", "King"],
          "Look straight up from the rook.", "The bishop can step aside and let the rook give check.",
          "Rc1 Bc4 Ne2 Kg1 kc8"),
    _move("Ke4 Re1 ke8", "f4 e5 e3", "Open a path for the bottom rook to check.",
          "Leave the column.", "The king steps right. The rook on the bottom row gives check."),
    _move("Kd4 Ba1 kh8 pa7", "e3 e5 c3", "Uncover check from the corner bishop.",
          "Get off the line from corner to corner.", "The bishop on the bottom left can now see the black king."),
    _card("Who gives check after the white knight moves away?", ["The rook", "The white king", "The pawn"],
          "Look behind the knight.", "The knight clears the way for the rook on the left.",
          "Ra5 Nd5 Kh1 Pa2 kh5"),
    _move("Nc5 Rc1 Kh1 kc8 rf8", "e6 a6 b3", "Uncover check and attack the black rook with your knight.",
          "Which ring is an L away from the black rook?", "The knight attacks the rook. Its teammate gives check."))

_BACK_RANK = _lesson(
    "Back row trap", "Back rank checkmate",
    "The back rank is the row where a king starts. Sometimes a king’s own pawns block every escape. "
    "Watch the rook check along the back row. No way out means checkmate!",
    _demo("Re1 Kg1 kg8 pf7 pg7 ph7", "e8"),
    _card("What blocks the black king’s way forward?", ["Its own pawns", "A white bishop", "A black knight"],
          "Look just below the black king.", "The three black pawns fill the squares in front of the king.",
          "Ra1 Kh1 kg8 pf7 pg7 ph7"),
    _move("Rc2 Kg1 kg8 pf7 pg7 ph7", "c8 c7 h2", "Trap the king with a rook checkmate.",
          "Aim across the very top row.", "The rook covers the row and the pawns block every exit."),
    _move("Qf3 Kg1 kb8 pa7 pb7 pc7", "f8 e4 f7", "Checkmate on the back row with the queen.",
          "Use the queen like a rook.", "The queen checks sideways. The king cannot slip past its pawns."),
    _card("If the rook goes to the top row, can this king escape?", ["Yes", "No"],
          "Find the gap in the pawns.", "Yes. The king can step straight down through the gap.",
          "Ra1 Kf1 kg8 pf7 ph7"),
    _move("Rg1 Ka1 kb8 pa7 pb7 pc7 rg8", "g8 g6 e1", "Take the last defender and give mate.",
          "Look for the rook on the back row.", "The white rook takes the black rook and checks along the row."))

_FINISH = _lesson(
    "Finish with a team", "King and queen checkmate",
    "At the edge, try putting your queen right next to the enemy king. "
    "Use your king to guard her. Check every escape square. Watch the two pieces work together to give mate.",
    _demo("Qg2 Kf6 kh8", "g7"),
    _card("Why is the queen safe if she moves up one square?",
          ["White’s king guards her", "Queens are untouchable", "Kings cannot take"],
          "Look for the queen’s teammate.", "White’s king protects the queen when she steps up one square.",
          "Qb6 Kc6 ka8"),
    _move("Qb2 Kc6 ka8", "b7 b5 a2", "Find the guarded queen move that gives mate.",
          "Look one step diagonally from both kings.", "The queen covers all three exits. Her king guards her."),
    _move("Qh7 Kd6 kd8", "d7 h6 f7", "Put the queen between the kings for mate.",
          "Find the square just below the black king.", "The queen covers both sides and the white king guards her."),
    _card("Black has no moves and is safe from check. What is it?", ["Stalemate", "Checkmate", "White moves again"],
          "A win needs check.", "Stalemate is a draw. Look for a move that gives check and covers every exit.",
          "Kf6 Qg6 kh8"),
    _move("Qd7 Kf4 kh4", "g4 d4 e7", "Give checkmate on the right edge.",
          "Aim between the two kings.", "The queen gives check and covers the edge. Her king guards her."))


_FOX_STRATEGY = [
    _CENTER, _DEVELOP, _VALUES, _GUARD, _LOOSE, _KNIGHT_FORK,
    _DOUBLE, _PIN, _SKEWER, _DISCOVER, _BACK_RANK, _FINISH,
]


def _course(kid):
    if kid not in ("bear", "fox"):
        raise ValueError("Unknown player")
    start = [*_pieces(kid), _SETUP, _CAPTURES, _CHECK] if kid == "bear" else [
        _NAMES_LESSON, _SETUP, *_pieces(kid), _CAPTURES]
    basics = [*start, _ESCAPES, _mate(kid), _DRAW, _PROMOTE, _CASTLE, _PASS, _RECAP]
    return basics + _FOX_STRATEGY if kid == "fox" else basics


_COURSES = {kid: _course(kid) for kid in ("bear", "fox")}


def levels(kid):
    return [dict(id=i, title=item["title"], skill=item["skill"], lesson=item["lesson"],
                 demo=deepcopy(item["demo"]))
            for i, item in enumerate(_COURSES[kid], 1)]


def questions(kid, level, history, count):
    """Use the current diagrams even when revisiting an older miss."""
    if not 1 <= level <= len(_COURSES[kid]):
        raise ValueError("Unknown chess level")
    item = _COURSES[kid][level - 1]
    results = {}
    for event in history:  # newest first
        q = event["question"]
        if q.get("kind") == "chess" and q.get("level") == level:
            results.setdefault(q["prompt"], []).append(event["correct"])

    def priority(card):
        recent = results.get(card["prompt"], [])[:8]
        misses = 0 if recent[:2] == [True, True] else recent.count(False)
        return misses, not recent

    cards = list(item["cards"])
    batch = []
    while len(batch) < count:
        if batch or results:
            random.shuffle(cards)
        cards.sort(key=priority, reverse=True)
        for card in cards[:count - len(batch)]:
            q = deepcopy(card)
            if kid == "bear":
                q["choices"] = q["choices"][:2]
            random.shuffle(q["choices"])
            q.update(kind="chess", skill=item["skill"], level=level)
            batch.append(q)
    return batch
