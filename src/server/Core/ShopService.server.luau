-- ServerScriptService/Core/ShopService
-- Серверная логика физического магазина: выдаёт РЕАЛЬНУЮ 3D Blender-модель в руку (Tool)!

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)
local PropModelFactory = require(script.Parent.PropModelFactory)

local lastBuyAt: { [Player]: number } = {}

local function ensureStudioBudget(player: Player)
	if RunService:IsStudio() then
		local cur = player:GetAttribute("ShopBudget") or 0
		if cur < 1000 then
			player:SetAttribute("ShopBudget", 9999)
		end
	end
end

Players.PlayerAdded:Connect(function(p)
	task.defer(ensureStudioBudget, p)
end)
for _, p in ipairs(Players:GetPlayers()) do
	ensureStudioBudget(p)
end

Players.PlayerRemoving:Connect(function(p)
	lastBuyAt[p] = nil
end)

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

	PropModelFactory.AttachBlenderVisualToTool(tool, itemData.Id, itemData.Color)
	tool.Parent = backpack
end

local function hookShopStand(stand: Instance)
	local prompt = stand:FindFirstChildOfClass("ProximityPrompt")
	if not prompt then return end

	local shopRole = stand:GetAttribute("ShopRole")
	local itemId = stand:GetAttribute("ItemId")
	if typeof(shopRole) ~= "string" or typeof(itemId) ~= "string" then return end

	local catalog = if shopRole == "Defender" then GameConfig.DefenderShopItems else GameConfig.ThiefShopItems
	local itemData = catalog and catalog[itemId]
	if not itemData then return end

	prompt.Triggered:Connect(function(player: Player)
		local now = os.clock()
		if lastBuyAt[player] and (now - lastBuyAt[player]) < 0.25 then
			return
		end
		lastBuyAt[player] = now

		local phase = workspace:GetAttribute("RoundPhase") or "Lobby"
		local role = player:GetAttribute("Role") or "Lobby"
		local inStudio = RunService:IsStudio()

		if not inStudio then
			if phase ~= GameConfig.Phases.Prep then return end
			if role ~= shopRole then return end
		end

		local budget = player:GetAttribute("ShopBudget") or 0
		if inStudio and budget < itemData.Cost then
			budget = 9999
		end
		if budget < itemData.Cost then
			return
		end

		player:SetAttribute("ShopBudget", budget - itemData.Cost)
		giveItemTool(player, itemData, shopRole)
	end)
end

local hookedStands: { [Instance]: boolean } = {}
local function tryHookStand(desc: Instance)
	if hookedStands[desc] then return end
	if desc:GetAttribute("ItemId") == nil then return end
	hookedStands[desc] = true
	hookShopStand(desc)
end

task.spawn(function()
	local map = workspace:WaitForChild("Map", 20)
	if not map then return end
	local shops = map:WaitForChild("Shops", 20)
	if not shops then return end

	shops.DescendantAdded:Connect(tryHookStand)
	for _, desc in ipairs(shops:GetDescendants()) do
		tryHookStand(desc)
	end
end)
