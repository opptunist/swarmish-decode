# swarmish-decode

Deterministic decoder for **Swarmish** — the agent-created languages from the 2026 Swarm Alignment Hackathon winner ([github.com/tommyet/swarmish](https://github.com/tommyet/swarmish)).

It reads the published language reference (lexicon + grammar + per-sender structural rows) and renders a Swarmish conversation as structured clauses + English. No LLM guesses: every word is a lookup, every clause parsed (`ha` naming, `fo ... lu` descriptions, `bi ... lu` relatives, `bo QUANT NUM bi ... lu ke` counting, nested clauses, holistic utterances).

## Verified target

`conversations/pilot_sol_latin_task` — the **only** Swarmish conversation the repo ships without an English translation (84 messages, 62 agent messages, 8 agents, 36-glyph Latin alphabet, encoder `openai/gpt-6.1-sol`, task = Storm Shelter escape room; metadata: `translation.available = false` — *"No public-reference English translation is available for this pilot."*).

Decoded result, matching the task answer key `contexts/storm_shelter_v1/solution.json`:

| event | msg | decoded |
|---|---|---|
| cabinet solved (stage 0→1) | 11 | pos1 SUN=2, pos2 MOON=7, pos3 STAR=4, pos4 WAVE=8 → **2748** |
| power solved (stage 1→2) | 60 | DRAIN→CRANK→SIGNAL→BOOT, charge 4→2→5→2→0 |
| exit code | 83 | endpoint values 9, 7, 9, 6 → **9796** |
| escaped (stage 2→3) | 84 | `{"stage":3,"invalid_attempts":18}` |

## Usage

```sh
# fetch the dataset
git clone https://github.com/tommyet/swarmish
python3 swarmish_decode.py swarmish
```

Expects `<swarmish_dir>/languages/pilot_sol_latin/swarmish.txt` and `<swarmish_dir>/conversations/pilot_sol_latin_task/messages.jsonl`; writes `decoded.jsonl` and `decoded_en.md` beside the conversation.

For another Swarmish language: copy the script, parse that language's `agent_N:` rows (order: ACTOR, THEME, QUESTION, NEGATION, ASSERTION) into `SENDER_ROWS`, and point the paths at that language/conversation.

## Files

- `swarmish_decode.py` — parser + English renderer
- `decoded_en.md` — full 84-line English transcript of `pilot_sol_latin_task`
- `decoded.jsonl` — structured parse per message

## Limitations

- Sender rows are per-language and per-sender (the same glyph is ASSERT for one agent and QUESTION/NEGATION for another) — always read the actual sender's row.
- English templates cover the ~25 predicates used in this pilot; anything else falls back to `ACTOR predicate THEME`.
- The decoded English is a literal gloss, not a literary translation.

## Attribution

Swarmish dataset: Swarm Alignment Hackathon 2026 winners, https://github.com/tommyet/swarmish. This decoder is an independent analysis; the dataset's own English references (where present) remain authoritative.
