-- StarterPlayerScripts/VanVoteUI
-- Этап 2 (Lead Dev): Мобильное окно в Фургоне для Воров (голосование за вход + выбор гаджета)

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("GameConfig"))
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local RoundStateChanged = Remotes:WaitForChild("RoundStateChanged")
local VoteEntryPoint = Remotes:WaitForChild("VoteEntryPoint")
local SelectGadget = Remotes:WaitForChild("SelectGadget")
local VanVoteUpdated = Remotes:WaitForChild("VanVoteUpdated")

local gui = Instance.new("ScreenGui")
gui.Name = "VanVoteUI"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.Enabled = false
gui.Parent = playerGui

local panel = Instance.new("Frame")
panel.Name = "VanPanel"
panel.AnchorPoint = Vector2.new(0.5, 1)
panel.Position = UDim2.new(0.5, 0, 1, -18)
panel.Size = UDim2.new(0.92, 0, 0, 200)
panel.BackgroundColor3 = Color3.fromRGB(15, 23, 42)
panel.BackgroundTransparency = 0.08
panel.Parent = gui

local panelLimit = Instance.new("UISizeConstraint")
panelLimit.MaxSize = Vector2.new(640, 210)
panelLimit.MinSize = Vector2.new(310, 185)
panelLimit.Parent = panel

local corner = Instance.new("UICorner")
corner.CornerRadius = UDim.new(0, 16)
corner.Parent = panel

local stroke = Instance.new("UIStroke")
stroke.Color = Color3.fromRGB(139, 92, 246)
stroke.Thickness = 2
stroke.Parent = panel

local title = Instance.new("TextLabel")
title.BackgroundTransparency = 1
title.Position = UDim2.new(0, 14, 0, 8)
title.Size = UDim2.new(1, -28, 0, 22)
title.Font = Enum.Font.GothamBold
title.TextSize = 15
title.TextXAlignment = Enum.TextXAlignment.Left
title.TextColor3 = Color3.fromRGB(255, 255, 255)
title.Text = "ФУРГОН ВОРОВ: Выбери вход и гаджет до штурма!"
title.Parent = panel

-- Секция 1: 4 кнопки голосования за точку входа (крупные под палец >= 56px)
local entryRow = Instance.new("Frame")
entryRow.BackgroundTransparency = 1
entryRow.Position = UDim2.new(0, 12, 0, 36)
entryRow.Size = UDim2.new(1, -24, 0, 64)
entryRow.Parent = panel

local entryLayout = Instance.new("UIListLayout")
entryLayout.FillDirection = Enum.FillDirection.Horizontal
entryLayout.Padding = UDim.new(0, 8)
entryLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
entryLayout.Parent = entryRow

local entryButtons: { [string]: TextButton } = {}
for _, entry in ipairs(GameConfig.EntryPoints) do
	local btn = Instance.new("TextButton")
	btn.Name = "Vote_" .. entry.Id
	btn.Size = UDim2.new(0.25, -6, 1, 0)
	btn.BackgroundColor3 = Color3.fromRGB(30, 41, 59)
	btn.Font = Enum.Font.GothamBold
	btn.TextSize = 13
	btn.TextWrapped = true
	btn.TextColor3 = Color3.fromRGB(241, 245, 249)
	btn.Text = entry.Label .. "\n(0)"
	btn.Parent = entryRow

	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, 10)
	c.Parent = btn

	local s = Instance.new("UIStroke")
	s.Name = "BtnStroke"
	s.Color = Color3.fromRGB(71, 85, 105)
	s.Thickness = 1.5
	s.Parent = btn

	btn.Activated:Connect(function()
		VoteEntryPoint:FireServer(entry.Id)
	end)

	entryButtons[entry.Id] = btn
end

-- Секция 2: 3 кнопки выбора гаджета
local gadgetTitle = Instance.new("TextLabel")
gadgetTitle.BackgroundTransparency = 1
gadgetTitle.Position = UDim2.new(0, 14, 0, 106)
gadgetTitle.Size = UDim2.new(1, -28, 0, 18)
gadgetTitle.Font = Enum.Font.GothamBold
gadgetTitle.TextSize = 12
gadgetTitle.TextXAlignment = Enum.TextXAlignment.Left
gadgetTitle.TextColor3 = Color3.fromRGB(167, 139, 250)
gadgetTitle.Text = "Твой гаджет на этот раунд:"
gadgetTitle.Parent = panel

local gadgetRow = Instance.new("Frame")
gadgetRow.BackgroundTransparency = 1
gadgetRow.Position = UDim2.new(0, 12, 0, 128)
gadgetRow.Size = UDim2.new(1, -24, 0, 60)
gadgetRow.Parent = panel

local gadgetLayout = Instance.new("UIListLayout")
gadgetLayout.FillDirection = Enum.FillDirection.Horizontal
gadgetLayout.Padding = UDim.new(0, 8)
gadgetLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
gadgetLayout.Parent = gadgetRow

local gadgetOrder = { "Crowbar", "HardHat", "SmokeBomb" }
local gadgetButtons: { [string]: TextButton } = {}

for _, gId in ipairs(gadgetOrder) do
	local g = GameConfig.Gadgets[gId]
	local btn = Instance.new("TextButton")
	btn.Name = "Gadget_" .. gId
	btn.Size = UDim2.new(0.333, -6, 1, 0)
	btn.BackgroundColor3 = Color3.fromRGB(30, 41, 59)
	btn.Font = Enum.Font.GothamBold
	btn.TextSize = 13
	btn.TextWrapped = true
	btn.TextColor3 = Color3.fromRGB(241, 245, 249)
	btn.Text = g.Name .. "\n" .. g.Desc
	btn.Parent = gadgetRow

	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, 10)
	c.Parent = btn

	local s = Instance.new("UIStroke")
	s.Name = "BtnStroke"
	s.Color = Color3.fromRGB(71, 85, 105)
	s.Thickness = 1.5
	s.Parent = btn

	btn.Activated:Connect(function()
		SelectGadget:FireServer(gId)
	end)

	gadgetButtons[gId] = btn
end

-- Обновляем подсветку и счётчики голосов
VanVoteUpdated.OnClientEvent:Connect(function(payload)
	local counts = payload.counts or {}
	for _, entry in ipairs(GameConfig.EntryPoints) do
		local btn = entryButtons[entry.Id]
		if btn then
			local n = counts[entry.Id] or 0
			btn.Text = string.format("%s\n(%d)", entry.Label, n)
			local isMine = (payload.myVote == entry.Id)
			btn.BackgroundColor3 = isMine and Color3.fromRGB(37, 99, 235) or Color3.fromRGB(30, 41, 59)
			local st = btn:FindFirstChild("BtnStroke")
			if st and st:IsA("UIStroke") then
				st.Color = isMine and Color3.fromRGB(147, 197, 253) or Color3.fromRGB(71, 85, 105)
			end
		end
	end

	for gId, btn in pairs(gadgetButtons) do
		local isMine = (payload.myGadget == gId)
		btn.BackgroundColor3 = isMine and Color3.fromRGB(109, 40, 217) or Color3.fromRGB(30, 41, 59)
		local st = btn:FindFirstChild("BtnStroke")
		if st and st:IsA("UIStroke") then
			st.Color = isMine and Color3.fromRGB(196, 181, 253) or Color3.fromRGB(71, 85, 105)
		end
	end
end)

-- Показываем панель ТОЛЬКО Ворам во время фазы Prep
RoundStateChanged.OnClientEvent:Connect(function(data)
	gui.Enabled = (data.phase == GameConfig.Phases.Prep and data.role == "Thief")
end)
