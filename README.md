# Left Alone! (1 vs 9 House Traps)

Комедийная мультиплеерная игра на Roblox (1 Защитник с ловушками vs 1–9 Воров).

## Команда
- **Lead Dev:** `src/server/Core/` (`RoundManager`, `DataStore`, магазин, геймпасы)
- **Бекзод (Gameplay):** `src/server/Gameplay/` (`RagdollController`, `TrapService`, `GadgetService`, `ZiplineService`)
- **Саидаббос (Junior):** карта `Workspace.Map`, `TrapSlots`, UI в `StarterGui`, звуки SFX и QA
- **Камоли (Маркетолог):** упаковка, иконки/превью, TikTok / YouTube Shorts

## Запуск Rojo
```bash
rojo serve
```
Подключи плагин **Rojo** в Roblox Studio (все сервисы настроены с `"$ignoreUnknownInstances": true`, карта в Studio не удаляется).

## Документы команды
- Поэтапный план (PDF): `docs/Left_Alone_Traps_Roadmap_RU.pdf`
- Разбор идеи и 4 стоп-фильтра: `docs/12_left_alone_traps.md`
- Стандарты кода, Ragdoll и оптимизации: `docs/12_left_alone_dev_guide.md`
- AI-скилл для агентов: `.agents/skills/left-alone-dev-standards/SKILL.md`
