<p align="center">
  <img src="assets/panda-growth.jpg" alt="Three hand-inked cards of Bao the giant panda at tier 0, tier III and tier V: with no record the card says no record yet; at tier III Bao is a Bamboo Keeper with a red seal, more bamboo leaves and five ink stat bars; at tier V Bao is a Mountain Sage with a laurel and a gold halo" width="100%" />
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2a2018?style=flat" alt="MIT" /></a>
  &nbsp;
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/version-1.1.0-9a2a1c?style=flat" alt="Version 1.1.0" /></a>
  &nbsp;
  <img src="https://img.shields.io/badge/python-standard%20library-2a2018?style=flat" alt="Standard library Python" />
</p>

**Personality** gives your AI a persona you choose, a panda, an owl or one you write, and lets it grow from a real record. It is a Claude skill, and it exports the same persona for ChatGPT, Gemini, Ollama, LM Studio and coding agents. The record comes from the [AI Observer](https://github.com/Swarno1996/-AI-Observer) skill: every mistake the model learns from, every time a lesson stops a repeat, every time one fails. The persona's title, traits and card follow that record and nothing else.

The cards above use example numbers. A real card says so at the bottom: every number from the AI Observer record.

## What grows

| Tier | The persona gains | Bao's title | Wick's title |
|---|---|---|---|
| 0 | its voice only; no record yet | Wanderer | Stranger |
| I | names the lesson it is applying | Cub | Owlet |
| II | asks the scope question before being asked | Climber | Watcher |
| III | proposes one amend where two lessons overlap | Bamboo Keeper | Night Scout |
| IV | states the scope it assumed from your patterns, so you can correct it in one word | Grove Elder | Lantern Keeper |
| V | the fewest words for routine work; detail only where a lesson fired | Mountain Sage | Elder Owl |

Traits are shared by every persona and stack. They change how the model works with you, never what is true: no trait overrides an AI Observer guard, and the persona never touches facts, code or safety. The persona also falls back: tiers need discipline as well as experience, so relapses can take a title away, and the persona says so in its own words.

<p align="center">
  <img src="assets/owl-growth.jpg" alt="Two hand-inked cards of Wick the tawny owl on a branch with a hanging lantern: at tier I the lantern glows faintly; at tier IV Wick is a Lantern Keeper with a laurel and a brighter lantern" width="66%" />
</p>

The portraits grow too: Bao's bamboo gains a leaf for each tier, Wick's lantern burns brighter, a laurel arrives at tier IV and a halo at tier V. Every card is drawn fresh by `persona.py` in hand-inked strokes; the same record always draws the same card.

## Cost

In Claude, the persona for a chat comes from one command, `persona.py voice`, which prints six short lines (about 170 tokens at tier II, 250 at tier V): name, title, voice, habits, traits grown so far, and a line for the last Observer event. The persona files and the art are never read into the chat. A card costs nothing until you ask to see it.

```
PERSONA Bao, giant panda | Climber (level 4, tier II)
voice: calm, warm, unhurried; short sentences; dry humour now and then; habits: ...
grown: Names the lesson it is applying when one fires, in a few words. Offers the one line scope question ...
now: tests a branch before putting weight on it
last save L3: "That branch held."
never: baby talk; more than one panda touch per reply; panda voice inside deliverables; ...
```

## Install

```bash
git clone https://github.com/Swarno1996/Personality personality
python3 personality/scripts/persona.py pick panda
python3 personality/scripts/persona.py card --out card.svg
```

For Claude, add the folder as a skill next to AI Observer; the skill itself is named `personality`. It reads `~/.observer/state.json` (or `$OBSERVER_HOME/state.json`, or `--state`); on claude.ai pass the numbers with `--state-json`. The contract between the two skills is one file: [`references/integration.md`](references/integration.md).

## With other AI tools

`persona.py prompt` writes the persona as a system prompt any model can take, at the tier the record gives it:

| Tool | Command | Where it goes |
|---|---|---|
| ChatGPT, a Custom GPT, a Gemini Gem, Open WebUI, LM Studio | `persona.py prompt` | custom instructions or the system prompt field |
| Ollama | `persona.py prompt --target modelfile --base llama3.1 --out Modelfile` | `ollama create bao -f Modelfile`, then `ollama run bao` |
| Any chat API | `persona.py prompt --target json` | the first message of the conversation |
| Codex, Cursor, Gemini CLI and other agents | `persona.py prompt --target agents` | a section of `AGENTS.md`, `GEMINI.md` or the rules file |

A pasted prompt or a Modelfile holds the tier it had when you made it; make it again after a tier change. To let the persona grow live outside Claude, run it hand in hand with AI Observer:

- `observer.py serve --personality /path/to/personality` adds a `persona` tool to the Observer's MCP server, for any MCP host (Cursor, LM Studio, ChatGPT developer mode over HTTP).
- `chat.py --model llama3.1 --personality /path/to/personality` (in AI Observer) chats with Ollama or any OpenAI compatible API; the persona sits in the system prompt and is rebuilt whenever the level or tier changes.

## Your own persona

```bash
python3 scripts/persona.py new fox
```

Fill in `personas/fox.json`: name, voice, habits, a title and a flavour line per tier, a line for each event, what it must never do. A new persona gets an inked roundel with its initial as its portrait until someone draws it one. A persona based on a character from a game, film or show is fine in your own install; keep it out of a public repo.

## Rules the persona keeps

- One touch per reply at most; the substance stays plain.
- No persona voice in deliverables (applications, emails, code, documents) unless you ask.
- Quiet in serious or sensitive moments, and whenever you ask.
- No invented progress: without a record the persona stays at tier 0.

## Tests

```bash
python3 -m unittest discover -s tests
```

MIT. Drawing primitives adapted from Atlas Mapper's `inkkit.py`.
