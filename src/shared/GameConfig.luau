-- ReplicatedStorage/Shared/GameConfig
-- Единый конфиг проекта Left Alone! (1 vs 9 House Traps)

local GameConfig = {}

GameConfig.Phases = {
	Lobby = "Lobby",
	Prep = "Prep",
	Invasion = "Invasion",
	End = "End",
}

GameConfig.Durations = {
	LobbyWait = 6,
	PrepDuration = 30,      -- 30 сек на закупку в магазине (Защитник и Воры в разных комнатах)
	InvasionDuration = 180, -- 3 минуты на штурм дома
	EndDuration = 7,
}

GameConfig.MinPlayers = 2
GameConfig.StudioSoloTest = true

GameConfig.EntryPoints = {
	{ Id = "FrontDoor", Label = "Парадная дверь" },
	{ Id = "Garage", Label = "Гараж" },
	{ Id = "Basement", Label = "Подвал" },
	{ Id = "Chimney", Label = "Дымоход / Задний" },
}

-- Товары в Магазине Защитника (6 базовых ловушек)
GameConfig.DefenderShopItems = {
	PaintCan = { Id = "PaintCan", Name = "Банка краски", Cost = 50, SlotType = "Stairs", Color = Color3.fromRGB(220, 38, 38), Desc = "Сбивает воров с лестницы" },
	MiniToys = { Id = "MiniToys", Name = "Маленькие игрушки", Cost = 30, SlotType = "Floor", Color = Color3.fromRGB(59, 130, 246), Desc = "Воры падают в ragdoll" },
	FanFeathers = { Id = "FanFeathers", Name = "Вентилятор и пух", Cost = 45, SlotType = "Door", Color = Color3.fromRGB(241, 245, 249), Desc = "Ослепляет и сдувает пухом" },
	MiniFirecrackers = { Id = "MiniFirecrackers", Name = "Мини-петарды", Cost = 40, SlotType = "Floor", Color = Color3.fromRGB(249, 115, 22), Desc = "Взрыв и паника на 3 сек" },
	SuperGlue = { Id = "SuperGlue", Name = "Суперклей", Cost = 35, SlotType = "Floor", Color = Color3.fromRGB(250, 204, 21), Desc = "Приклеивает вора на 4 сек" },
	Nails = { Id = "Nails", Name = "Гвозди", Cost = 35, SlotType = "Floor", Color = Color3.fromRGB(148, 163, 184), Desc = "Урон и замедление воров" },
}

-- Товары в Магазине Воров (4 стартовых инструмента)
GameConfig.ThiefShopItems = {
	Crowbar = { Id = "Crowbar", Name = "Лом", Cost = 40, Color = Color3.fromRGB(185, 28, 28), Desc = "Взлом дверей x2 быстрее" },
	Screwdriver = { Id = "Screwdriver", Name = "Отвёртка", Cost = 35, Color = Color3.fromRGB(234, 179, 8), Desc = "Обезвреживает ловушки" },
	Bandage = { Id = "Bandage", Name = "Бинт", Cost = 30, Color = Color3.fromRGB(248, 250, 252), Desc = "Лечит +45 HP при ранении" },
	HardHat = { Id = "HardHat", Name = "Каска-щит", Cost = 50, Color = Color3.fromRGB(250, 204, 21), Desc = "Блок 1 удара сверху" },
}

-- Обратная совместимость для UI фургона
GameConfig.Gadgets = GameConfig.ThiefShopItems
GameConfig.Traps = GameConfig.DefenderShopItems

-- Автобаланс бюджета закупки, HP и скорости под количество воров (1..9)
function GameConfig.GetScaling(thiefCount: number)
	local clamped = math.clamp(thiefCount, 1, 9)
	return {
		DefenderShopBudget = 200 + clamped * 40,
		ThiefShopBudget = 110,
		MaxTrapsPlaced = 5 + math.ceil(clamped * 0.6),
		DefenderMaxHealth = 100 + clamped * 15,
		ThiefMaxHealth = math.max(65, 110 - clamped * 5),
		ThiefWalkSpeed = 16,
		DefenderWalkSpeed = 17.5,
	}
end

GameConfig.Rewards = {
	DefenderWinCoins = 100,
	ThiefWinCoins = 60,
	ParticipationCoins = 20,
}

return GameConfig
