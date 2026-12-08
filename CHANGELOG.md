# Changelog

## 1.1.0, 8 December 2026

- Works with other AI tools: `persona.py prompt --target plain|json|agents|modelfile` writes the persona as a system prompt for ChatGPT, Custom GPTs, Gemini Gems, Open WebUI, LM Studio, any chat API, AGENTS.md style agent files, or an Ollama Modelfile, at the tier the record gives it.
- Hand in hand with AI Observer 2.1: its MCP server can serve a `persona` tool, and its chat bridge keeps the persona in the system prompt and rebuilds it as the record grows.
- The card's heading reads "a persona that grows" instead of naming one model.
- 6 tests.

## 1.0.0, 8 December 2026

- First release as its own skill, named `personality` (skill names cannot contain "claude"), split out of AI Observer.
- Two personas, Bao the giant panda and Wick the tawny owl, and a template for new ones.
- Growth from the AI Observer record (`state.json`): titles and traits by tier, event lines for saves, relapses, amends, level and tier changes.
- `voice` prints the few lines Claude keeps for a chat; `card` draws a hand-inked card whose portrait grows with the tier (bamboo leaves, lantern light, laurel at tier 4, halo at tier 5).
- 5 tests.
