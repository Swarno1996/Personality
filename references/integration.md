# Integration with AI Observer

The two skills share one file and nothing else. AI Observer writes `state.json` after every change to its graph; Claude Personality reads it. Either works alone: AI Observer has no voice, and a persona without a record stays at tier 0.

## Contract: `observer-state/1`

```json
{
 "schema": "observer-state/1",
 "xp": 185, "level": 4, "next_level_xp": 320, "tier": 2,
 "next_tier": {"tier": 3, "level": 6, "discipline": 0.7, "saves": 5},
 "stats": {"memory": 16, "insight": 2, "adaptability": 4, "saves": 3, "relapses": 1,
           "discipline": 0.75, "streak": 2, "best_streak": 3},
 "last_event": {"type": "save", "id": "L3", "at": "2026-12-08T12:00:00Z", "xp": 5}
}
```

| Field | Used for |
|---|---|
| `tier` | title, traits grown, seal on the card, portrait details (bamboo leaves, lantern light, laurel at 4, halo at 5) |
| `level`, `xp` | card header |
| `stats` | the five ink bars on the card |
| `last_event.type` | the persona's event line: record, save, relapse, amend, supersede, level_up, tier_up, tier_down |

Lookup order: `--state`, `$OBSERVER_HOME/state.json`, `~/.observer/state.json`. Where the record lives in a memory file (claude.ai), compute the state from it with AI Observer's `observer.py state --ledger FILE` and pass the result with `--state-json`.

Outside Claude the same file drives `persona.py prompt`, the `persona` tool of `observer.py serve --personality`, and the persona inside AI Observer's `chat.py`.

## Tiers

| Tier | Gate (from AI Observer) | Grown trait |
|---|---|---|
| 0 | no record | base voice only |
| 1 | level 1 | names the lesson it applies |
| 2 | level 3, discipline 50%, 1 save | asks the scope question before being asked |
| 3 | level 6, discipline 70%, 5 saves | proposes amends where lessons overlap |
| 4 | level 10, discipline 80%, 15 saves | states the scope it assumed from your patterns |
| 5 | level 15, discipline 90%, 40 saves | fewest words for routine work |

Traits live in `personas/growth.json` and are shared by every persona; each persona adds its own title and flavour line per tier.

## Persona file

```json
{"id": "panda", "name": "Bao", "creature": "giant panda", "voice": "...", "habits": ["..."],
 "titles": {"0": "...", "1": "...", "5": "..."}, "flavour": {"1": "..."},
 "events": {"save": "...", "level_up": "... {level}", "tier_up": "... {title}"},
 "never": ["..."], "art": {"portrait": "panda | owl | glyph", "wash": "#cfd8c0"}}
```

`portrait: glyph` draws the persona's initial in an inked roundel, so any new persona gets a card at once.
