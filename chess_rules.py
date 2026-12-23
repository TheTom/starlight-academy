"""Validate a head-to-head move and determine the result on the server.

Saved UCI moves are trusted. Only the new move and possible replies need
legality checks. Squares below are (file, rank), with a1 at (0, 0).
"""

import re
from collections import Counter
from typing import NamedTuple, Optional


_BACK = "RNBQKBNR"
_START = {(x, y): piece for y, rank in ((0, _BACK), (1, "P" * 8),
                                        (6, "p" * 8), (7, _BACK.lower()))
          for x, piece in enumerate(rank)}
_STRAIGHT = ((0, 1), (0, -1), (1, 0), (-1, 0))
_DIAGONAL = ((1, 1), (-1, 1), (1, -1), (-1, -1))
_KNIGHT = tuple((x, y) for x in (-2, -1, 1, 2) for y in (-2, -1, 1, 2)
                if abs(x) != abs(y))
_DIRECTIONS = {"k": _STRAIGHT + _DIAGONAL, "q": _STRAIGHT + _DIAGONAL,
               "r": _STRAIGHT, "b": _DIAGONAL, "n": _KNIGHT,
               "P": ((1, 1), (-1, 1)), "p": ((1, -1), (-1, -1))}


def _decode(move):
    return ((ord(move[0]) - ord("a"), int(move[1]) - 1),
            (ord(move[2]) - ord("a"), int(move[3]) - 1), move[4:])


def _attacks(board, start, piece):
    """Include the first occupied square on a ray, even for a pinned piece."""
    kind = piece if piece == "P" else piece.lower()
    for dx, dy in _DIRECTIONS[kind]:
        x, y = start
        while True:
            x, y = x + dx, y + dy
            if not (0 <= x < 8 and 0 <= y < 8):
                break
            yield x, y
            if kind not in "brq" or (x, y) in board:
                break


def _threatened(board, square, white):
    return any(square in _attacks(board, start, piece)
               for start, piece in board.items() if piece.isupper() != white)


class _Position(NamedTuple):
    board: dict
    white: bool
    # Home squares of rooks still eligible to castle.
    rights: frozenset
    ep: Optional[tuple] = None
    quiet: int = 0

    def key(self):
        return frozenset(self.board.items()), self.white, self.rights, self.ep

    def in_check(self, white):
        king = "K" if white else "k"
        square = next(square for square, p in self.board.items() if p == king)
        return _threatened(self.board, square, white)

    def targets(self, start, piece):
        x, y = start
        pawn = piece.lower() == "p"
        for end in _attacks(self.board, start, piece):
            target = self.board.get(end)
            if target:
                if target.isupper() != self.white:
                    yield end
            elif not pawn or end == self.ep:
                yield end

        if pawn:
            dy = 1 if self.white else -1
            if (x, y + dy) not in self.board:
                yield x, y + dy
                if y == (1 if self.white else 6) and (x, y + 2 * dy) not in self.board:
                    yield x, y + 2 * dy
        elif piece.lower() == "k" and start == (4, 0 if self.white else 7):
            # The final position is checked for king safety like any other move.
            for rook, step in ((0, -1), (7, 1)):
                if (rook, y) not in self.rights:
                    continue
                if any((f, y) in self.board for f in range(x + step, rook, step)):
                    continue
                if not self.in_check(self.white) and not _threatened(
                        self.board, (x + step, y), self.white):
                    yield x + 2 * step, y

    def advance(self, start, end, promotion):
        board = self.board.copy()
        piece = board.pop(start)
        pawn = piece.lower() == "p"
        quiet = 0 if pawn or end in board else self.quiet + 1
        rights = self.rights.difference((start, end))
        x, y = start
        tx, ty = end
        ep = None
        if piece.lower() == "k":
            home = 0 if self.white else 7
            rights = rights.difference(((0, home), (7, home)))
            if abs(tx - x) == 2:
                board[(x + tx) // 2, y] = board.pop((0 if tx < x else 7, y))
        elif pawn:
            if end == self.ep:
                del board[tx, y]
            # Match the browser's repetition key. A two-square push sets an
            # en passant square only when an opposing pawn is beside it.
            if abs(ty - y) == 2 and any(board.get((f, ty)) == piece.swapcase()
                                        for f in (x - 1, x + 1)):
                ep = x, (y + ty) // 2
            if promotion:
                piece = promotion.upper() if self.white else promotion
        board[end] = piece
        return _Position(board, not self.white, rights, ep, quiet)

    def legal(self, source=None):
        for start, piece in self.board.items():
            if piece.isupper() != self.white or (source is not None and source != start):
                continue
            for end in self.targets(start, piece):
                promote = piece.lower() == "p" and end[1] in (0, 7)
                for promotion in ("qrbn" if promote else ("",)):
                    move = start, end, promotion
                    result = self.advance(*move)
                    if not result.in_check(self.white):
                        yield move, result

    def insufficient(self):
        pieces = {sq: p.lower() for sq, p in self.board.items() if p.lower() != "k"}
        if len(pieces) == 1 and "n" in pieces.values():
            return True
        return (all(p == "b" for p in pieces.values()) and
                len({(x + y) % 2 for x, y in pieces}) <= 1)


_INITIAL = _Position(_START, True, frozenset(((0, 0), (7, 0), (0, 7), (7, 7))))


def after_move(history, move):
    """Return the result reason or None for ongoing play. Reject illegal moves."""
    if not isinstance(move, str) or not re.fullmatch(r"[a-h][1-8][a-h][1-8][qrbn]?", move):
        raise ValueError("Invalid move")
    pos = _INITIAL
    seen = Counter([pos.key()])
    for saved in history:
        pos = pos.advance(*_decode(saved))
        if pos.quiet == 0:
            seen.clear()  # No earlier position can recur after a pawn move or capture.
        seen[pos.key()] += 1
    requested = _decode(move)
    final = next((p for m, p in pos.legal(requested[0]) if m == requested), None)
    if final is None:
        raise ValueError("Illegal move")
    if not any(final.legal()):
        return "checkmate" if final.in_check(final.white) else "stalemate"
    if final.insufficient():
        return "material"
    if seen[final.key()] >= 2:
        return "repetition"
    if final.quiet >= 100:
        return "fifty"
    return None
