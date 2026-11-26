-- StarterPlayerScripts/VanVoteUI
-- Компактная панель голосования за точку входа (для Воров во время закупки в магазине)

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("GameConfig"))
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local RoundStateChanged = Remotes:WaitForChild("RoundStateChanged")
local VoteEntryPoint = Remotes:WaitForChild("VoteEntryPoint")
local VanVoteUpdated = Remotes:WaitForChild("VanVoteUpdated")

local gui = Instance.new("ScreenGui")
gui.Name = "VanVoteUI"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.Enabled = false
gui.Parent = playerGui

local panel = Instance.new("Frame")
panel.Name = "VotePanel"
panel.AnchorPoint = Vector2.new(0.5, 1)
panel.Position = UDim2.new(0.5, 0, 1, -88) -- выше стандартного Backpack хотбара
panel.Size = UDim2.new(0.88, 0, 0, 96)
panel.BackgroundColor3 = Color3.fromRGB(15, 23, 42)
panel.BackgroundTransparency = 0.1
panel.Parent = gui

local panelLimit = Instance.new("UISizeConstraint")
panelLimit.MaxSize = Vector2.new(600, 102)
panelLimit.MinSize = Vector2.new(300, 90)
panelLimit.Parent = panel

local corner = Instance.new("UICorner")
corner.CornerRadius = UDim.new(0, 14)
corner.Parent = panel

local stroke = Instance.new("UIStroke")
stroke.Color = Color3.fromRGB(139, 92, 246)
stroke.Thickness = 2
stroke.Parent = panel

local title = Instance.new("TextLabel")
title.BackgroundTransparency = 1
title.Position = UDim2.new(0, 12, 0, 6)
title.Size = UDim2.new(1, -24, 0, 20)
title.Font = Enum.Font.GothamBold
title.TextSize = 13
title.TextXAlignment = Enum.TextXAlignment.Left
title.TextColor3 = Color3.fromRGB(255, 255, 255)
title.Text = "ГОЛОСОВАНИЕ ВОРОВ: Откуда вламываемся в дом?"
title.Parent = panel

local entryRow = Instance.new("Frame")
entryRow.BackgroundTransparency = 1
entryRow.Position = UDim2.new(0, 10, 0, 30)
entryRow.Size = UDim2.new(1, -20, 0, 56)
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
	btn.TextSize = 12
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

VanVoteUpdated.OnClientEvent:Connect(function(payload)
	local counts = payload.counts or {}
	for _, entry in ipairs(GameConfig.EntryPoints) do
		local btn = entryButtons[entry.Id]
		if btn then
			btn.Text = string.format("%s\n(%d)", entry.Label, counts[entry.Id] or 0)
			local isMine = (payload.myVote == entry.Id)
			btn.BackgroundColor3 = isMine and Color3.fromRGB(37, 99, 235) or Color3.fromRGB(30, 41, 59)
			local st = btn:FindFirstChild("BtnStroke")
			if st and st:IsA("UIStroke") then
				st.Color = isMine and Color3.fromRGB(147, 197, 253) or Color3.fromRGB(71, 85, 105)
			end
		end
	end
end)

RoundStateChanged.OnClientEvent:Connect(function(data)
	gui.Enabled = (data.phase == GameConfig.Phases.Prep and data.role == "Thief")
end)
