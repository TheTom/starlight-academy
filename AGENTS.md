# Working on Starlight Academy

Start with [README.md](README.md). Run commands from the repository root. The Python standard library serves the browser app. No build or dependency installation is required.

## For a new lesson

1. Read [docs/CONTENT.md](docs/CONTENT.md) and one example in [packs](packs).
2. Prefer a data-only pack for multiple-choice practice. Run `python3 content.py new my-topic --track grade-3` or add a lesson to the intended pack. Other tracks are `kindergarten` and `all`.
3. Preserve existing pack, lesson and card IDs. They identify saved progress. Use original content with fictional examples.
4. Run `python3 content.py check` and `python3 -m unittest test_content`. Check that each answer is unambiguous and correct.
5. Verify the result in **Lesson packs** with fresh progress. Report the changed paths, track, lesson and card counts, and checks run.

## Code map

| Area | Start here |
| --- | --- |
| Pack format, generator, loading and aliases | `content.py`, `packs/*/pack.json`, `test_content.py` |
| Pack screens | `public/packs.js`, `public/packs.css` |
| HTTP, SQLite, scoring and parent sessions | `server.py` · `Site.request` routes calls, `Practice` handles state inside a transaction |
| Browser shell, navigation and regular rounds | `public/index.html`, `public/app.js`, `public/practice.js` |
| Built-in question generators | `curriculum.py`, `fraction_math.py`, `reading.py`, `literacy.py` |
| Lessons and skill practice | `public/lessons.js`, `public/workbook.js`, `public/times.js`, `public/fingers.js`, `public/dictionary*.js` |
| Chess lessons, games and finishing review | `chess_*.py`, `first_moves.py`, `finish_positions.py`, `public/chess*.js` |
| Quizzes, quests and achievements | `pop_quiz.py`, `quests.py`, `winter.py` and matching browser screens |
| Parent reporting and rewards | `public/parent.js`, `reward-defaults.json` and `Practice.report` |
| Regression coverage | `test_*.py` beside the modules |

Player IDs are `bear` and `fox`. Use the display names from `/api/players` for labels. Keep progress keyed by slot. Pack requests go through `GET /api/packs?kid=bear` and `POST /api/packs/answer`. The server checks choices and writes one credit per player and card. Keep scoring on the server and escape all content before rendering HTML.

## Verify a code change

```sh
python3 content.py check
python3 -m unittest discover
python3 server.py --port 0 --data-dir .local/preview
```

Open the loopback URL printed by the last command. For a fresh run, choose an unused directory under `.local/`. Verify the relevant controls with both players. Check a wrong answer, a correct answer, a replay and a restart for changes involving progress. Check the narrow screen layout for UI changes. Stop the preview when done.

Use disposable state only. Keep profiles, PINs, databases, backups, device addresses and private content out of commits, logs and screenshots. Preserve third-party notices. Check `git diff --cached --name-only` before sharing a change.
