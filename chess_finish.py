"""Personal finishing practice. The next match needs one completion per child."""
from finish_positions import FINISH


SCHEMA = """
CREATE TABLE IF NOT EXISTS chess_finishing (
    kid TEXT PRIMARY KEY, solved INTEGER NOT NULL, completed_at REAL
);
"""


class InvalidReview(Exception):
    pass


def progress(db, kid):
    row = db.execute('SELECT solved, completed_at FROM chess_finishing WHERE kid=?', (kid,)).fetchone()
    return dict(solved=row[0] if row else 0, total=len(FINISH[kid]),
                done=bool(row and row[1] is not None))


def status(db):
    completed = {r[0] for r in db.execute('SELECT kid FROM chess_finishing WHERE completed_at IS NOT NULL')}
    return {kid: kid in completed for kid in FINISH}


def review(db, kid, now, submission=None):
    puzzles = FINISH[kid]
    saved = progress(db, kid)
    # A new visit resumes at the first unsolved board. Replays never erase
    # completion and cannot earn points, stars or a match result.
    index = 0 if saved['done'] else saved['solved']
    result = dict(kid=kid, total=len(puzzles), done=saved['done'])
    if submission is not None:
        step, to = submission.get('index'), submission.get('to')
        if type(step) is not int or not 0 <= step < len(puzzles):
            raise InvalidReview('Choose a puzzle in the finishing review.')
        if not saved['done'] and step != index:
            raise InvalidReview('This puzzle changed. Open the finishing review again.')
        index = step
        puzzle = puzzles[index]
        if not isinstance(to, str) or to not in puzzle['options']:
            raise InvalidReview('Choose a marked square.')
        correct = to == puzzle['answer']
        result.update(correct=correct, explanation=puzzle['options'][to])
        if correct:
            index += 1
            if not saved['done']:
                result['done'] = index == len(puzzles)
                db.execute("""
                    INSERT INTO chess_finishing(kid,solved,completed_at) VALUES (?,?,?)
                    ON CONFLICT(kid) DO UPDATE SET solved=excluded.solved, completed_at=excluded.completed_at
                """, (kid, index, now if result['done'] else None))
    challenge = None
    if index < len(puzzles):
        puzzle = puzzles[index]
        challenge = {k: puzzle[k] for k in ('title','source','prompt','hint','pieces','origin')}
        challenge['targets'] = sorted(puzzle['options'])
    return dict(result, index=index, challenge=challenge)
