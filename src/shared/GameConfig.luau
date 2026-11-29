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
	PrepDuration = 35,      -- 35 сек на закупку в большом магазине (10 ловушек / 8 инструментов)
	InvasionDuration = 180,
	EndDuration = 7,
}

GameConfig.MinPlayers = 2
GameConfig.StudioSoloTest = true

GameConfig.EntryPoints = {
	{ Id = "FrontDoor", Label = "Парадная дверь" },
	{ Id = "Garage", Label = "Гараж" },
	{ Id = "Basement", Label = "Боковой вход" },
	{ Id = "Chimney", Label = "Задняя дверь" },
}

-- 10 ловушек в Магазине Защитника
GameConfig.DefenderShopItems = {
	PaintCan         = { Id = "PaintCan",         Name = "Банка краски",      Cost = 50, SlotType = "Stairs",  Color = Color3.fromRGB(220, 38, 38),  Desc = "Сбивает воров с лестницы" },
	MiniToys         = { Id = "MiniToys",         Name = "Маленькие игрушки", Cost = 30, SlotType = "Floor",   Color = Color3.fromRGB(59, 130, 246), Desc = "Воры падают в ragdoll" },
	FanFeathers      = { Id = "FanFeathers",      Name = "Вентилятор и пух",  Cost = 45, SlotType = "Door",    Color = Color3.fromRGB(241, 245, 249),Desc = "Ослепляет и сдувает пухом" },
	MiniFirecrackers = { Id = "MiniFirecrackers", Name = "Мини-петарды",      Cost = 40, SlotType = "Floor",   Color = Color3.fromRGB(249, 115, 22), Desc = "Взрыв и паника на 3 сек" },
	SuperGlue        = { Id = "SuperGlue",        Name = "Суперклей",         Cost = 35, SlotType = "Floor",   Color = Color3.fromRGB(250, 204, 21), Desc = "Приклеивает вора на 4 сек" },
	Nails            = { Id = "Nails",            Name = "Гвозди",            Cost = 35, SlotType = "Floor",   Color = Color3.fromRGB(148, 163, 184),Desc = "Урон и хромота -40%" },
	IceStairs        = { Id = "IceStairs",        Name = "Лёд на ступеньках", Cost = 45, SlotType = "Stairs",  Color = Color3.fromRGB(125, 211, 252),Desc = "Скольжение назад по лестнице" },
	DoorTorch        = { Id = "DoorTorch",        Name = "Горелка на двери",  Cost = 55, SlotType = "Door",    Color = Color3.fromRGB(37, 99, 235),  Desc = "Поджигает шапку на 3 сек" },
	SpringGlove      = { Id = "SpringGlove",      Name = "Пружинная перчатка",Cost = 55, SlotType = "Floor",   Color = Color3.fromRGB(220, 38, 38),  Desc = "Боковой нокаут в ragdoll" },
	FallingIron      = { Id = "FallingIron",      Name = "Падающий утюг",     Cost = 65, SlotType = "Ceiling", Color = Color3.fromRGB(71, 85, 105),  Desc = "Удар сверху (контрит Каска)" },
}

-- 8 инструментов в Лавке Воров
GameConfig.ThiefShopItems = {
	Crowbar          = { Id = "Crowbar",          Name = "Лом",               Cost = 40, Color = Color3.fromRGB(185, 28, 28),  Desc = "Взлом дверей x2 быстрее" },
	Screwdriver      = { Id = "Screwdriver",      Name = "Отвёртка",          Cost = 35, Color = Color3.fromRGB(234, 179, 8),  Desc = "Обезвреживает ловушки" },
	Bandage          = { Id = "Bandage",          Name = "Бинт",              Cost = 30, Color = Color3.fromRGB(248, 250, 252),Desc = "Лечит +45 HP и хромоту" },
	HardHat          = { Id = "HardHat",          Name = "Каска-щит",         Cost = 50, Color = Color3.fromRGB(250, 204, 21), Desc = "Блок 1 удара сверху" },
	SpikedBoots      = { Id = "SpikedBoots",      Name = "Шипованные ботинки",Cost = 45, Color = Color3.fromRGB(120, 82, 48),  Desc = "Анти-лёд, клей и гвозди" },
	FireExtinguisher = { Id = "FireExtinguisher", Name = "Огнетушитель",      Cost = 40, Color = Color3.fromRGB(220, 38, 38),  Desc = "Тушит огонь и смывает пух" },
	SmokeBomb        = { Id = "SmokeBomb",        Name = "Дымовая шашка",     Cost = 35, Color = Color3.fromRGB(71, 85, 105),  Desc = "Дымовая завеса на 6 сек" },
	GrappleHook      = { Id = "GrappleHook",      Name = "Крюк-кошка",        Cost = 70, Color = Color3.fromRGB(148, 163, 184),Desc = "Перелёт на 2-й этаж (1x)" },
}

GameConfig.Gadgets = GameConfig.ThiefShopItems
GameConfig.Traps = GameConfig.DefenderShopItems

function GameConfig.GetScaling(thiefCount: number)
	local clamped = math.clamp(thiefCount, 1, 9)
	return {
		DefenderShopBudget = 240 + clamped * 45,
		ThiefShopBudget = 130,
		MaxTrapsPlaced = 6 + math.ceil(clamped * 0.6),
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
