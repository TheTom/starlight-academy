# Write a lesson pack

A **pack** is a folder with one JSON file. A **lesson** has an introduction and a list of cards. Each **card** asks one question, offers two to four choices and explains the answer. The app supplies the buttons, read-aloud option, retries, progress and points.

See the [kindergarten](../packs/kindergarten/pack.json) and [grade 3](../packs/grade-3/pack.json) examples. For interactive chess, keyboard drills or generated math, see the [code map](../AGENTS.md#code-map).

## Try it in five minutes

1. From the repository root, run `python3 content.py new forest-math --track kindergarten`. This creates `packs/forest-math/pack.json`. The command refuses to overwrite an existing folder.
2. Keep the generated example or replace the file with the example below. Save it as UTF-8 JSON.
3. Run `python3 content.py check`. Check that **forest-math** appears in the output. The validator lists each pack with its track and counts.
4. Start a test instance with `python3 server.py --port 8766 --data-dir .local/preview`. Open [the preview](http://127.0.0.1:8766) and choose **Bear → Lesson packs → Forest Math**. Open **Count together** for the generated starter or **Count the acorns** for the example below.
5. Try a wrong answer and then a correct one. Leave and return to check progress. Open **Parents → Progress → Points by activity** to verify the credit. The preview PIN lives in `.local/preview/parent-pin.txt`.

The server reads packs on startup. After any edit, check the files, restart the preview and reload the page. Reuse the same preview folder to keep progress or choose a new one to start fresh.

## A complete pack

```json
{
  "id": "forest-math",
  "track": "kindergarten",
  "title": "Forest Math",
  "lessons": [
    {
      "id": "count-acorns",
      "title": "Count the acorns",
      "intro": "Hold up one finger for each acorn.",
      "cards": [
        {
          "id": "one-more",
          "prompt": "A squirrel has two acorns. It finds one more. How many now?",
          "choices": ["2", "3", "4"],
          "answer": "3",
          "explain": "Hold up two fingers. Lift one more. Now you have three."
        },
        {
          "id": "one-less",
          "prompt": "A squirrel has four acorns. It buries one. How many are still in its paws?",
          "choices": ["3", "4"],
          "answer": "3",
          "explain": "Start with four fingers. Fold one down. Three fingers are still up."
        }
      ]
    }
  ]
}
```

## Format

All fields in the example are required. Use only the fields shown. Write plain text on a single line with no leading or trailing whitespace. The app treats markup as text. Keep each file at or below 1,000,000 bytes.

| Field | Rules |
| --- | --- |
| `id` | Start with a lowercase English letter. Use lowercase letters, digits and single hyphens between words, up to 40 characters. The pack ID must equal the directory name. Lesson IDs must be unique within a pack, and card IDs within a lesson. |
| `track` | `kindergarten` for Bear, `grade-3` for Fox, or `all` for both. This controls who sees the pack. |
| `title` | 1–50 characters for both pack and lesson titles. |
| `lessons`, `cards` | Each array holds 1–50 entries. The order in the file is the play order. |
| `intro` | 1–240 characters. Teach the idea or show a small example before asking for an answer. |
| `prompt`, `explain` | 1–180 characters each. The explanation appears after either answer, so give a useful way to solve it. |
| `choices` | 2–4 different strings, each 1–60 characters. Quote numbers too. |
| `answer` | A string that exactly matches one choice, including case and punctuation. |

Use one clear learning goal per lesson. Read the cards aloud, vary the position of the correct choice, and check the math yourself. The validator catches structural errors. It cannot tell whether a fact is true or a question is ambiguous.

## How progress works

- The first correct answer earns **2 points per player per card**. A wrong answer gives feedback and a retry. **Continue** skips solved cards. **Replay** offers every card for practice.
- Progress follows the player and the three IDs, such as `forest-math/count-acorns/one-more`. Keep those IDs when rewording or reordering. Use a new card ID for a different exercise. Moving a card to another lesson changes its identity.
- Removing a card keeps its prior credit. Restoring it with the same IDs restores its solved status. Changing a display name keeps the same player slot.
- Pack points appear in the shop balance and parent report. Packs are independent of the built-in rounds, stars, quests, shared goals and weekly quiz pool.

## Keep custom work private

Choose a separate folder for unpublished packs. The following commands use a folder ignored by Git. The custom folder replaces the example pack directory for this run.

```sh
python3 content.py --packs .local/packs new pond-life --track all
python3 content.py --packs .local/packs check
python3 server.py --port 8766 --packs .local/packs --data-dir .local/pond-preview
```

Any player on that server can see content assigned to their slot. Keep names, personal stories, records and publisher-owned material out of shared packs. For a public contribution, share just the original lesson files.

## Ask an agent to add a lesson

> Read AGENTS.md and docs/CONTENT.md. Create a grade-3 pack named garden-groups with one lesson on multiplying by seven. Include five original cards. Use equal groups, one missing factor and one short story. Give a different helpful explanation for each card. Keep existing packs unchanged. Run the validator and pack tests, then tell me the file path, how to open the lesson and which answers you checked. Use only disposable test data.

## Troubleshooting

- **Missing pack** — Check the selected track and path. The loader looks exactly one folder down for `pack.json`. Finish any timed round first. Restart the server after changing files.
- **Validation error** — Start at the file and field in the error message. `lessons[0].cards[1]` means the second card of the first lesson. Check for duplicate keys, trailing commas and unquoted numbers.
- **No new points** — Check for a solved card or a reused ID. Use a fresh preview directory for a new learner.
- **No narration** — The device needs a local English voice made available by the browser. Every card is readable without audio.
