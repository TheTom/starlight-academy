"""One shared chessboard for the family, independent of lesson rounds and points."""
import json

import chess_finish
import chess_rules


SCHEMA = """
CREATE TABLE IF NOT EXISTS chess_matches (
    id INTEGER PRIMARY KEY, version INTEGER NOT NULL, state TEXT NOT NULL,
    white TEXT NOT NULL, ready TEXT, shared INTEGER NOT NULL, moves TEXT NOT NULL,
    offer TEXT, winner TEXT, reason TEXT, updated REAL NOT NULL
);
"""


class Conflict(Exception):
    """The current board doesn't allow the requested action."""


def require(ok, message='The game changed. Check the board and try again.'):
    if not ok:
        raise Conflict(message)


def other(kid):
    return 'bear' if kid == 'fox' else 'fox'


def _empty(white, match_id=0, version=0):
    return dict(id=match_id, version=version, state='idle', white=white, ready=None,
                shared=False, moves=[], offer=None, winner=None, reason=None)


def _latest(db):
    row = db.execute('SELECT * FROM chess_matches ORDER BY id DESC LIMIT 1').fetchone()
    if not row:
        return _empty('bear')
    match = dict(row)
    del match['updated']
    match['shared'] = bool(row['shared'])
    match['moves'] = json.loads(row['moves'])
    if row['offer']:
        match['offer'] = json.loads(row['offer'])
    return match


def _save(db, match, now):
    # Finished rows never change. Only the current board can be updated.
    match['version'] += 1
    record = dict(match, updated=now, moves=json.dumps(match['moves']),
                  offer=json.dumps(match['offer']) if match['offer'] else None)
    if not match['id']:
        entry = db.execute("""
            INSERT INTO chess_matches(version,state,white,ready,shared,moves,updated)
            VALUES (:version,:state,:white,:ready,:shared,:moves,:updated)""", record)
        match['id'] = entry.lastrowid
    else:
        db.execute("""
            UPDATE chess_matches SET version=:version,state=:state,ready=:ready,shared=:shared,
            moves=:moves,offer=:offer,winner=:winner,reason=:reason,updated=:updated
            WHERE id=:id""", record)


def _play(match, kid, action, data):
    moves = match['moves']
    offer = match['offer']
    if offer:
        if action == 'decline':
            match['offer'] = None
            return match
        require(action == 'accept' and kid != offer['kid'], 'Both players need to agree.')
        if offer['kind'] == 'stop':
            return _empty(match['white'], match['id'], match['version'])
        match.update(state='finished', reason='agreement', offer=None)
    elif action == 'offer':
        kind = data.get('kind')
        require(kind == 'stop' or (kind == 'draw' and len(moves) >= 2))
        match['offer'] = dict(kid=kid, kind=kind)
    elif action == 'resign':
        require(len(moves) >= 2, 'Give both players a turn first.')
        match.update(state='finished', reason='resign', winner=other(kid))
    else:
        require(action == 'move')
        turn = match['white'] if len(moves) % 2 == 0 else other(match['white'])
        require(kid == turn, 'It’s the other player’s turn.')
        move = data.get('move')
        require(isinstance(move, str), 'Choose a move.')
        try:
            reason = chess_rules.after_move(moves, move)
        except ValueError:
            raise Conflict('Try a move marked with a blue ring.') from None
        moves.append(move)
        if reason:
            match.update(state='finished', reason=reason, winner=kid if reason == 'checkmate' else None)
    return match


def _apply(match, data):
    # Reject delayed taps (including ones from a previous game) and expired
    # confirmations. The Site transaction serializes requests from both screens.
    require(all(type(data.get(k)) is int and data[k] == match[k] for k in ('id', 'version')))
    kid, action = data.get('kid'), data.get('action')
    require(kid in ('fox', 'bear'), 'Choose a player.')
    # Older browser tabs offered to join for the other player on one screen.
    require(data.get('shared', False) is False, 'Please join from your own device.')
    if match['state'] == 'playing':
        return _play(match, kid, action, data)
    if match['state'] == 'waiting':
        if action == 'cancel':
            return _empty(match['white'], match['id'], match['version'])
        require(action == 'ready' and kid != match['ready'], 'Wait for the other player.')
        match.update(state='playing', ready=None)
    else:
        require(action == 'ready')
        if match['state'] == 'finished':
            match = _empty(other(match['white']))
        match.update(state='waiting', ready=kid)
    return match


def board(db, now, data=None):
    match = _latest(db)
    finishing = chess_finish.status(db)
    if data is not None:
        # Check on both invites and joins, in the same transaction as the
        # match update. Never interrupt moves in a game already underway.
        if data.get('action') == 'ready':
            require(all(finishing.values()), 'Both players need to finish the chess review first. Refresh to see it.')
        match = _apply(match, data)
        _save(db, match, now)
    match['finishing'] = finishing
    # The scoreboard is derived from actual results. Reloading the winning
    # move or returning to the result page cannot add another win.
    match['score'] = dict(db.execute("""
        SELECT count(CASE WHEN winner='fox' THEN 1 END) AS fox,
               count(CASE WHEN winner='bear' THEN 1 END) AS bear,
               count(CASE WHEN winner IS NULL THEN 1 END) AS draws
        FROM chess_matches WHERE state='finished'""").fetchone())
    return match
