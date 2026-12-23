# Starlight Academy

A learning game you can run at home. Pick a woodland guide, try a five-question round, or play chess together on two devices. Write a lesson in JSON and it appears alongside the built-in activities.

[Run locally](#run-locally) · [Write a lesson](docs/CONTENT.md) · [Example packs](packs) · [Guide for coding agents](AGENTS.md)

![Starlight Academy player selection with Bear for kindergarten and Fox for grade 3](docs/welcome.jpg)

## Run locally

Use Python 3.9 or newer with SQLite and a modern browser. The server uses the Python standard library. The fonts, artwork and browser code are included.

```sh
git clone https://github.com/TheTom/starlight-academy.git
cd starlight-academy
python3 content.py check
python3 server.py
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Choose **Bear → Lesson packs → Pack the sled** for a quick first lesson. Stop the server with Ctrl+C. On Windows, use `py -3` in place of `python3`.

## Two ways to play

| Guide | Built-in activities | Example pack |
| --- | --- | --- |
| Bear · Kindergarten | Picture math, letters, short stories, home row and first chess moves | [Snow Camp](packs/kindergarten/pack.json) · 4 lessons, 17 cards |
| Fox · Grade 3 | Multiplication, fractions, dictionary skills, touch typing and chess puzzles | [Winter Fair](packs/grade-3/pack.json) · 4 lessons, 20 cards |

Each guide has a separate progress record. The two player slots and their grade tracks are fixed in this version. You can use either slot on its own. Head-to-head chess and shared goals use both. A physical keyboard works best for typing. Listen buttons use a local English voice when available.

- **Practice** with daily quests, chests, achievements and a points shop. A parent can set rewards and a shared goal.
- **Play chess** on two devices connected to one server. Select a piece to see its moves and captures. Review the finish before the next game.
- **Try a weekly quiz** once starred lessons provide enough questions. Passing earns a one-hour game-time pass. A player or parent marks the pass used. Starlight never launches games or controls other devices.

## Make a lesson

```sh
python3 content.py new forest-math --track kindergarten
python3 content.py check
```

Edit `packs/forest-math/pack.json`, run the check again, then restart the server and refresh the browser. Choose **Bear → Lesson packs → Forest Math**. Use `--track grade-3` for Fox or `--track all` for both.

The [content guide](docs/CONTENT.md) includes a complete example, point rules, private packs and a prompt for an AI coding agent. These packs add multiple-choice lessons. The built-in exercises and chess engine live in the [application code](AGENTS.md).

## Set up your own game

The server creates `data/` on first launch. Open **Parents** with the six-digit PIN stored in `data/parent-pin.txt`. From there, review progress and adjust rewards. [Reward defaults](reward-defaults.json) apply only when creating a new database.

To change the display names, save this as `data/players.json` and restart. These labels are visible to everyone who can open the app. Use short nicknames, 1–14 characters each. Changing labels keeps the same progress.

```json
{"bear": "Pip", "fox": "Scout"}
```

| Server option | Effect |
| --- | --- |
| `--data-dir PATH` | Keep progress, nicknames and the parent PIN in a separate folder. Use a fresh folder for demos. |
| `--packs PATH` | Read packs from this folder in place of the included examples. |
| `--quiz-mode challenge` | Default. Pass with 22 of 25 correct. Retry immediately. |
| `--quiz-mode guided` | Pass with 20 of 25. Up to three attempts with practice and a one-hour wait before each retry. |
| `--quiz-mode off` | Hide the weekly quiz. |

### Play on a trusted home network

By default, only the computer running the server can connect. For two devices, replace the example values below with the host computer’s private IPv4 address and its network range.

```sh
python3 server.py --host 192.168.1.20 --lan 192.168.1.0/24
```

Open the address printed by the server on each device. Use a different player on each. The server uses plain HTTP and anyone on the allowed network can play as either guide. **Keep it off the public internet.** Avoid port forwarding, public tunnels and untrusted networks.

Progress lives in `data/starlight.sqlite3`. Stop the server before backing up the entire data folder. Keep it private, including the PIN, profiles and backups. The repository ignores the default data folder. Store custom data folders outside the checkout and outside `public/`.

## Contribute

Run `python3 -m unittest discover` and `python3 content.py check` from the project root. Use original examples and disposable progress for tests and screenshots. See [AGENTS.md](AGENTS.md) for a map of the code and a checklist for changes.

## License

Starlight Academy and the example lesson packs are licensed under the [Apache License, Version 2.0](LICENSE). See [NOTICE](NOTICE) for attribution. The [bundled fonts and chess library](THIRD_PARTY.md) retain their own licenses.
