-- ServerScriptService/Core/ShopService
-- Серверная логика физического магазина (отдельно для Защитника и отдельно для Воров)

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

local lastBuyAt: { [Player]: number } = {}

Players.PlayerRemoving:Connect(function(p)
	lastBuyAt[p] = nil
end)

-- Создаём наглядный Tool в хотбаре игрока (дальше Бекзод повесит на них логику использования)
local function giveItemTool(player: Player, itemData, shopRole: string)
	local backpack = player:FindFirstChildOfClass("Backpack")
	if not backpack then return end

	local tool = Instance.new("Tool")
	tool.Name = itemData.Name
	tool.RequiresHandle = true
	tool.CanBeDropped = false
	tool:SetAttribute("ItemId", itemData.Id)
	tool:SetAttribute("ShopRole", shopRole)
	if itemData.SlotType then
		tool:SetAttribute("SlotType", itemData.SlotType)
	end

	local handle = Instance.new("Part")
	handle.Name = "Handle"
	handle.Size = Vector3.new(1.2, 1.2, 1.2)
	handle.Color = itemData.Color or Color3.fromRGB(200, 200, 200)
	handle.Material = Enum.Material.SmoothPlastic
	handle.CanCollide = false
	handle.Parent = tool

	tool.Parent = backpack
end

local function hookShopStand(stand: Instance)
	local prompt = stand:FindFirstChildOfClass("ProximityPrompt")
	if not prompt then return end

	local shopRole = stand:GetAttribute("ShopRole") -- "Defender" | "Thief"
	local itemId = stand:GetAttribute("ItemId")
	if typeof(shopRole) ~= "string" or typeof(itemId) ~= "string" then return end

	local catalog = if shopRole == "Defender" then GameConfig.DefenderShopItems else GameConfig.ThiefShopItems
	local itemData = catalog and catalog[itemId]
	if not itemData then return end

	prompt.Triggered:Connect(function(player: Player)
		local now = os.clock()
		if lastBuyAt[player] and (now - lastBuyAt[player]) < 0.35 then
			return
		end
		lastBuyAt[player] = now

		local phase = workspace:GetAttribute("RoundPhase") or "Lobby"
		local role = player:GetAttribute("Role") or "Lobby"

		-- В Studio позволяем тестить покупки и в Лобби (если игрок зашёл осмотреть оба магазина)
		local isStudioPreview = RunService:IsStudio() and phase == GameConfig.Phases.Lobby
		if not isStudioPreview then
			if phase ~= GameConfig.Phases.Prep then return end
			if role ~= shopRole then return end
		end

		local budget = player:GetAttribute("ShopBudget") or 0
		if isStudioPreview and budget < itemData.Cost then
			budget = 300
		end

		if budget < itemData.Cost then
			return
		end

		player:SetAttribute("ShopBudget", budget - itemData.Cost)
		giveItemTool(player, itemData, shopRole)
	end)
end

-- Подключаем все стенды в Workspace.Map.Shops
task.spawn(function()
	local map = workspace:WaitForChild("Map", 15)
	if not map then return end
	local shops = map:WaitForChild("Shops", 15)
	if not shops then return end

	for _, desc in ipairs(shops:GetDescendants()) do
		if desc:GetAttribute("ItemId") ~= nil then
			hookShopStand(desc)
		end
	end
end)
