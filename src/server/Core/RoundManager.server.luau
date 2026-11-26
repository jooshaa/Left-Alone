-- ServerScriptService/Core/RoundManager
-- Главный цикл раунда:
-- Lobby -> Prep (Защитник в DefenderShopRoom, Воры в ThiefShopRoom) -> Invasion (Дом) -> End

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local Remotes = ReplicatedStorage.Remotes
local RoundStateChanged = Remotes.RoundStateChanged
local VoteEntryPoint = Remotes.VoteEntryPoint
local SelectGadget = Remotes.SelectGadget
local VanVoteUpdated = Remotes.VanVoteUpdated

local currentPhase = GameConfig.Phases.Lobby
local currentDefender: Player? = nil
local roundEndedReason: string? = nil

local entryVotes: { [Player]: string } = {}
local validEntries: { [string]: string } = {}
for _, e in ipairs(GameConfig.EntryPoints) do
	validEntries[e.Id] = e.Label
end

local function setupPlayer(player: Player)
	local ls = Instance.new("Folder")
	ls.Name = "leaderstats"
	ls.Parent = player

	local coins = Instance.new("IntValue")
	coins.Name = "Coins"
	coins.Value = 100
	coins.Parent = ls

	local streak = Instance.new("IntValue")
	streak.Name = "WinStreak"
	streak.Value = 0
	streak.Parent = ls

	player:SetAttribute("Role", "Lobby")
	player:SetAttribute("DefenderWeight", 1)
	player:SetAttribute("ShopBudget", 300) -- стартовый тестовый бюджет для осмотра
	player:SetAttribute("SelectedGadget", "Crowbar")
end

Players.PlayerAdded:Connect(setupPlayer)
Players.PlayerRemoving:Connect(function(player)
	entryVotes[player] = nil
end)
for _, p in ipairs(Players:GetPlayers()) do
	if not p:FindFirstChild("leaderstats") then
		setupPlayer(p)
	end
end

local function clearTools(player: Player)
	local bp = player:FindFirstChildOfClass("Backpack")
	if bp then
		for _, t in ipairs(bp:GetChildren()) do
			if t:IsA("Tool") then t:Destroy() end
		end
	end
	if player.Character then
		for _, t in ipairs(player.Character:GetChildren()) do
			if t:IsA("Tool") then t:Destroy() end
		end
	end
end

local function getDefenderChancePercent(targetPlayer: Player): number
	local list = Players:GetPlayers()
	if #list == 0 then return 100 end
	local totalWeight = 0
	for _, p in ipairs(list) do
		totalWeight += (p:GetAttribute("DefenderWeight") or 1)
	end
	if totalWeight <= 0 then return 100 end
	local myWeight = targetPlayer:GetAttribute("DefenderWeight") or 1
	return math.floor((myWeight / totalWeight) * 100 + 0.5)
end

local function broadcastVanVotes()
	local counts: { [string]: number } = {}
	for _, e in ipairs(GameConfig.EntryPoints) do
		counts[e.Id] = 0
	end
	for voter, entryId in pairs(entryVotes) do
		if voter.Parent and counts[entryId] ~= nil then
			counts[entryId] += 1
		end
	end
	for _, p in ipairs(Players:GetPlayers()) do
		if p:GetAttribute("Role") == "Thief" then
			VanVoteUpdated:FireClient(p, {
				counts = counts,
				myVote = entryVotes[p],
				myGadget = p:GetAttribute("SelectedGadget") or "Crowbar",
			})
		end
	end
end

VoteEntryPoint.OnServerEvent:Connect(function(player: Player, entryId: any)
	if currentPhase ~= GameConfig.Phases.Prep then return end
	if player:GetAttribute("Role") ~= "Thief" then return end
	if typeof(entryId) ~= "string" or not validEntries[entryId] then return end
	entryVotes[player] = entryId
	broadcastVanVotes()
end)

SelectGadget.OnServerEvent:Connect(function(player: Player, gadgetId: any)
	if currentPhase ~= GameConfig.Phases.Prep then return end
	if player:GetAttribute("Role") ~= "Thief" then return end
	if typeof(gadgetId) ~= "string" or not GameConfig.ThiefShopItems[gadgetId] then return end
	player:SetAttribute("SelectedGadget", gadgetId)
	broadcastVanVotes()
end)

local function resolveWinningEntry(): string
	local counts: { [string]: number } = {}
	for _, e in ipairs(GameConfig.EntryPoints) do
		counts[e.Id] = 0
	end
	for voter, entryId in pairs(entryVotes) do
		if voter.Parent and counts[entryId] ~= nil then
			counts[entryId] += 1
		end
	end
	local bestScore = -1
	local winners = {}
	for _, e in ipairs(GameConfig.EntryPoints) do
		local c = counts[e.Id]
		if c > bestScore then
			bestScore = c
			winners = { e.Id }
		elseif c == bestScore then
			table.insert(winners, e.Id)
		end
	end
	if bestScore <= 0 then return "FrontDoor" end
	return winners[math.random(1, #winners)]
end

local function broadcastState(phase: string, timeLeft: number, message: string)
	currentPhase = phase
	workspace:SetAttribute("RoundPhase", phase)
	workspace:SetAttribute("RoundTimeLeft", timeLeft)
	workspace:SetAttribute("DefenderName", currentDefender and currentDefender.Name or "")
	for _, player in ipairs(Players:GetPlayers()) do
		RoundStateChanged:FireClient(player, {
			phase = phase,
			timeLeft = timeLeft,
			role = player:GetAttribute("Role") or "Lobby",
			defenderName = currentDefender and currentDefender.Name or "",
			defenderChance = getDefenderChancePercent(player),
			trapBudget = player:GetAttribute("ShopBudget") or 0,
			message = message,
		})
	end
end

local function applyCharacterStats(player: Player, maxHealth: number, walkSpeed: number)
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	if hum then
		hum.MaxHealth = maxHealth
		hum.Health = maxHealth
		hum.WalkSpeed = walkSpeed
	end
end

local function teleportPlayer(player: Player, targetPart: BasePart?)
	if not targetPart then return end
	local char = player.Character
	if not char then return end
	local hrp = char:FindFirstChild("HumanoidRootPart")
	if hrp and hrp:IsA("BasePart") then
		hrp.CFrame = targetPart.CFrame + Vector3.new(math.random(-2, 2), 3.5, math.random(-2, 2))
	end
end

local function getSpawns()
	local map = workspace:FindFirstChild("Map")
	return map and map:FindFirstChild("Spawns")
end

local function pickDefender(playerList: { Player }): Player
	local totalWeight = 0
	for _, p in ipairs(playerList) do
		totalWeight += (p:GetAttribute("DefenderWeight") or 1)
	end
	local roll = math.random() * totalWeight
	local acc = 0
	for _, p in ipairs(playerList) do
		acc += (p:GetAttribute("DefenderWeight") or 1)
		if roll <= acc then return p end
	end
	return playerList[1]
end

local function addCoins(player: Player, amount: number)
	local ls = player:FindFirstChild("leaderstats")
	local coins = ls and ls:FindFirstChild("Coins")
	if coins and coins:IsA("IntValue") then coins.Value += amount end
end

local function setWinStreak(player: Player, won: boolean)
	local ls = player:FindFirstChild("leaderstats")
	local streak = ls and ls:FindFirstChild("WinStreak")
	if streak and streak:IsA("IntValue") then
		streak.Value = won and (streak.Value + 1) or 0
	end
end

-- Подключаем триггер Тарзанки и тестовые телепорты в Лобби (чтобы сразу осмотреть оба магазина)
local function hookWorldTriggers()
	local map = workspace:FindFirstChild("Map")
	if not map then return end

	local zones = map:FindFirstChild("Zones")
	local attic = zones and zones:FindFirstChild("Zone4_AtticAndTreehouse")
	local goal = attic and attic:FindFirstChild("ZiplineGoal")
	if goal and goal:IsA("BasePart") then
		goal.Touched:Connect(function(hit)
			if currentPhase ~= GameConfig.Phases.Invasion or roundEndedReason ~= nil then return end
			local char = hit.Parent
			local player = char and Players:GetPlayerFromCharacter(char)
			if player and player == currentDefender then
				roundEndedReason = "DefenderEscaped"
			end
		end)
	end

	-- Тестовые порталы осмотра магазинов из Лобби
	local shops = map:FindFirstChild("Shops")
	local spawns = map:FindFirstChild("Spawns")
	if shops and spawns then
		local function hookPortal(portalName: string, targetSpawnName: string)
			local portal = shops:FindFirstChild(portalName)
			local target = spawns:FindFirstChild(targetSpawnName)
			if portal and portal:IsA("BasePart") and target and target:IsA("BasePart") then
				local prompt = portal:FindFirstChildOfClass("ProximityPrompt")
				if prompt then
					prompt.Triggered:Connect(function(player)
						teleportPlayer(player, target)
					end)
				end
			end
		end
		hookPortal("Portal_ToDefenderShop", "DefenderShopSpawn")
		hookPortal("Portal_ToThiefShop", "ThiefShopSpawn")
		hookPortal("Exit_FromDefenderShop", "LobbySpawn")
		hookPortal("Exit_FromThiefShop", "LobbySpawn")
	end
end

local function runCountdown(phase: string, seconds: number, message: string, shouldStopFn: (() -> boolean)?): boolean
	for t = seconds, 1, -1 do
		if shouldStopFn and shouldStopFn() then return true end
		broadcastState(phase, t, message)
		task.wait(1)
	end
	return false
end

task.spawn(function()
	task.wait(1)
	hookWorldTriggers()

	while true do
		-- 1. LOBBY
		currentDefender = nil
		roundEndedReason = nil
		table.clear(entryVotes)

		local spawns = getSpawns()
		local lobbySpawn = spawns and spawns:FindFirstChild("LobbySpawn")

		for _, p in ipairs(Players:GetPlayers()) do
			p:SetAttribute("Role", "Lobby")
			p:SetAttribute("ShopBudget", 300)
			clearTools(p)
			applyCharacterStats(p, 100, 16)
			if lobbySpawn and lobbySpawn:IsA("BasePart") then
				teleportPlayer(p, lobbySpawn)
			end
		end

		local minRequired = (RunService:IsStudio() and GameConfig.StudioSoloTest) and 1 or GameConfig.MinPlayers
		while #Players:GetPlayers() < minRequired do
			broadcastState(GameConfig.Phases.Lobby, 0, string.format("Ждём игроков (%d/%d)...", #Players:GetPlayers(), minRequired))
			task.wait(1)
		end

		runCountdown(GameConfig.Phases.Lobby, GameConfig.Durations.LobbyWait, "Скоро ЗАКУПКА в магазине!")

		-- 2. PREP PHASE: Закупка в 2 раздельных магазинах (Защитник отдельно, Воры отдельно)
		local participants = Players:GetPlayers()
		if #participants < minRequired then continue end

		currentDefender = pickDefender(participants)
		local thiefCount = math.max(1, #participants - 1)
		local scaling = GameConfig.GetScaling(thiefCount)

		local defShopSpawn = spawns and spawns:FindFirstChild("DefenderShopSpawn")
		local thiefShopSpawn = spawns and spawns:FindFirstChild("ThiefShopSpawn")

		for _, p in ipairs(participants) do
			clearTools(p)
			if p == currentDefender then
				p:SetAttribute("Role", "Defender")
				p:SetAttribute("DefenderWeight", 1)
				p:SetAttribute("ShopBudget", scaling.DefenderShopBudget)
				applyCharacterStats(p, scaling.DefenderMaxHealth, scaling.DefenderWalkSpeed)
				if defShopSpawn and defShopSpawn:IsA("BasePart") then
					teleportPlayer(p, defShopSpawn)
				end
			else
				p:SetAttribute("Role", "Thief")
				p:SetAttribute("DefenderWeight", (p:GetAttribute("DefenderWeight") or 1) + 1)
				p:SetAttribute("ShopBudget", scaling.ThiefShopBudget)
				applyCharacterStats(p, scaling.ThiefMaxHealth, scaling.ThiefWalkSpeed)
				if thiefShopSpawn and thiefShopSpawn:IsA("BasePart") then
					teleportPlayer(p, thiefShopSpawn)
				end
			end
		end

		broadcastVanVotes()
		runCountdown(
			GameConfig.Phases.Prep,
			GameConfig.Durations.PrepDuration,
			"ЗАКУПКА! Подходи к полкам и покупай ловушки / инструменты!"
		)

		-- 3. INVASION PHASE: Защитник в дом, Воры на выбранный вход
		local defSpawn = spawns and spawns:FindFirstChild("DefenderSpawn")
		local winningEntryId = resolveWinningEntry()
		local winningLabel = validEntries[winningEntryId] or "Парадная дверь"
		local entrySpawns = spawns and spawns:FindFirstChild("EntrySpawns")
		local targetEntryPart = (entrySpawns and entrySpawns:FindFirstChild(winningEntryId)) or (entrySpawns and entrySpawns:FindFirstChild("FrontDoor"))

		for _, p in ipairs(participants) do
			if p.Parent then
				if p == currentDefender and defSpawn and defSpawn:IsA("BasePart") then
					teleportPlayer(p, defSpawn)
				elseif p:GetAttribute("Role") == "Thief" and targetEntryPart and targetEntryPart:IsA("BasePart") then
					teleportPlayer(p, targetEntryPart)
				end
			end
		end

		local defenderDeathConn: RBXScriptConnection? = nil
		if currentDefender and currentDefender.Character then
			local hum = currentDefender.Character:FindFirstChildOfClass("Humanoid")
			if hum then
				defenderDeathConn = hum.Died:Connect(function()
					if currentPhase == GameConfig.Phases.Invasion and roundEndedReason == nil then
						roundEndedReason = "DefenderCaught"
					end
				end)
			end
		end

		runCountdown(
			GameConfig.Phases.Invasion,
			GameConfig.Durations.InvasionDuration,
			string.format("ШТУРМ через «%s»! Защитник бежит к тарзанке на чердаке!", winningLabel),
			function()
				if roundEndedReason ~= nil then return true end
				if not currentDefender or not currentDefender.Parent then
					roundEndedReason = "DefenderLeft"
					return true
				end
				return false
			end
		)

		if defenderDeathConn then defenderDeathConn:Disconnect() end

		-- 4. END PHASE
		local endMsg = "Время вышло! Защитник победил!"
		local defenderWon = true
		if roundEndedReason == "DefenderEscaped" then
			endMsg = "Защитник сбежал по тарзанке! Победа Защитника!"
			defenderWon = true
		elseif roundEndedReason == "DefenderCaught" then
			endMsg = "Воры поймали Защитника! Победа Воров!"
			defenderWon = false
		elseif roundEndedReason == "DefenderLeft" then
			endMsg = "Защитник вышел из игры. Победа Воров!"
			defenderWon = false
		end

		for _, p in ipairs(participants) do
			if p.Parent then
				local isDef = (p == currentDefender)
				if (isDef and defenderWon) or ((not isDef) and (not defenderWon)) then
					addCoins(p, isDef and GameConfig.Rewards.DefenderWinCoins or GameConfig.Rewards.ThiefWinCoins)
					setWinStreak(p, true)
				else
					addCoins(p, GameConfig.Rewards.ParticipationCoins)
					setWinStreak(p, false)
				end
			end
		end

		runCountdown(GameConfig.Phases.End, GameConfig.Durations.EndDuration, endMsg)
	end
end)
