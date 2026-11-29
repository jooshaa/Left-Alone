-- StarterPlayerScripts/LookPreview
-- 1 / 2 / 3 / V / B. Kiyimni faqat server qo'yadi.

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Looks = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Looks"))

local CREAM = Color3.fromRGB(255, 244, 230)
local GOLD = Color3.fromRGB(232, 184, 74)
local PINE = Color3.fromRGB(16, 26, 22)
local MUTED = Color3.fromRGB(42, 56, 48)
local NAMES = { "1  мальчик", "2  кудри", "3  шапка" }

local current = 1
local lastSend = 0
local CycleLook: RemoteEvent? = nil

local gui = Instance.new("ScreenGui")
gui.Name = "LookPreview"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.DisplayOrder = 50
gui.Parent = playerGui

local nowLabel = Instance.new("TextLabel")
nowLabel.AnchorPoint = Vector2.new(0.5, 0)
nowLabel.Position = UDim2.new(0.5, 0, 0, 92)
nowLabel.Size = UDim2.new(0.62, 0, 0, 36)
nowLabel.BackgroundColor3 = PINE
nowLabel.Font = Enum.Font.GothamBlack
nowLabel.TextSize = 18
nowLabel.TextColor3 = GOLD
nowLabel.Text = "СЕЙЧАС: 1  мальчик"
nowLabel.Parent = gui
Instance.new("UICorner", nowLabel).CornerRadius = UDim.new(0, 10)

local bar = Instance.new("Frame")
bar.AnchorPoint = Vector2.new(0.5, 1)
bar.Position = UDim2.new(0.5, 0, 1, -16)
bar.Size = UDim2.new(0.74, 0, 0, 72)
bar.BackgroundColor3 = PINE
bar.Parent = gui
Instance.new("UICorner", bar).CornerRadius = UDim.new(0, 14)
local barStroke = Instance.new("UIStroke")
barStroke.Color = GOLD
barStroke.Thickness = 2
barStroke.Parent = bar

local row = Instance.new("Frame")
row.BackgroundTransparency = 1
row.Size = UDim2.fromScale(1, 1)
row.Parent = bar
local layout = Instance.new("UIListLayout")
layout.FillDirection = Enum.FillDirection.Horizontal
layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
layout.VerticalAlignment = Enum.VerticalAlignment.Center
layout.Padding = UDim.new(0, 8)
layout.Parent = row

local chips: { TextButton } = {}

local function paintChips()
	nowLabel.Text = string.format("СЕЙЧАС:  %d  %s", current, Looks.get(current).Label)
	for i, chip in ipairs(chips) do
		local on = i == current
		chip.BackgroundColor3 = if on then Color3.fromRGB(64, 48, 22) else MUTED
		chip.TextColor3 = if on then GOLD else CREAM
	end
end

local function wear(index: number)
	if index < 1 then
		index = 3
	elseif index > 3 then
		index = 1
	end
	local now = os.clock()
	if now - lastSend < 0.2 then
		return
	end
	lastSend = now
	current = index
	paintChips()
	if CycleLook then
		CycleLook:FireServer(index)
		task.delay(1.2, function()
			local confirmed = player:GetAttribute("LookIndex")
			if confirmed ~= index then
				nowLabel.Text = "Смена образа пока недоступна"
			end
		end)
	else
		nowLabel.Text = "Смена образа пока недоступна"
	end
end

local function nav(text: string, delta: number)
	local btn = Instance.new("TextButton")
	btn.Size = UDim2.fromOffset(56, 54)
	btn.BackgroundColor3 = MUTED
	btn.Font = Enum.Font.GothamBlack
	btn.TextSize = 22
	btn.TextColor3 = CREAM
	btn.Text = text
	btn.Parent = row
	Instance.new("UICorner", btn).CornerRadius = UDim.new(0, 10)
	btn.Activated:Connect(function()
		wear(current + delta)
	end)
end

nav("B", -1)
for index = 1, 3 do
	local chip = Instance.new("TextButton")
	chip.Size = UDim2.fromOffset(110, 54)
	chip.BackgroundColor3 = MUTED
	chip.Font = Enum.Font.GothamBold
	chip.TextSize = 16
	chip.TextColor3 = CREAM
	chip.Text = NAMES[index]
	chip.Parent = row
	Instance.new("UICorner", chip).CornerRadius = UDim.new(0, 10)
	chip.Activated:Connect(function()
		wear(index)
	end)
	chips[index] = chip
end
nav("V", 1)
paintChips()

player:GetAttributeChangedSignal("LookIndex"):Connect(function()
	local index = player:GetAttribute("LookIndex")
	if typeof(index) == "number" then
		current = index
		paintChips()
	end
end)

local function disableBackpack()
	pcall(function()
		StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, false)
	end)
end
disableBackpack()
task.spawn(function()
	while gui.Parent do
		disableBackpack()
		task.wait(2)
	end
end)

local function onKey(keyCode: Enum.KeyCode): boolean
	if keyCode == Enum.KeyCode.V then
		wear(current + 1)
		return true
	elseif keyCode == Enum.KeyCode.B then
		wear(current - 1)
		return true
	elseif keyCode == Enum.KeyCode.One or keyCode == Enum.KeyCode.KeypadOne then
		wear(1)
		return true
	elseif keyCode == Enum.KeyCode.Two or keyCode == Enum.KeyCode.KeypadTwo then
		wear(2)
		return true
	elseif keyCode == Enum.KeyCode.Three or keyCode == Enum.KeyCode.KeypadThree then
		wear(3)
		return true
	end
	return false
end

ContextActionService:BindActionAtPriority("LeftAloneLooks", function(_, state, input)
	if state ~= Enum.UserInputState.Begin then
		return Enum.ContextActionResult.Pass
	end
	if onKey(input.KeyCode) then
		return Enum.ContextActionResult.Sink
	end
	return Enum.ContextActionResult.Pass
end, false, 5000, Enum.KeyCode.V, Enum.KeyCode.B, Enum.KeyCode.One, Enum.KeyCode.Two, Enum.KeyCode.Three, Enum.KeyCode.KeypadOne, Enum.KeyCode.KeypadTwo, Enum.KeyCode.KeypadThree)

UserInputService.InputBegan:Connect(function(input)
	if input.UserInputType ~= Enum.UserInputType.Keyboard then
		return
	end
	onKey(input.KeyCode)
end)

task.spawn(function()
	local remotes = ReplicatedStorage:WaitForChild("Remotes", 12)
	local remote = remotes and remotes:WaitForChild("CycleLook", 12)
	if remote and remote:IsA("RemoteEvent") then
		CycleLook = remote
		local index = player:GetAttribute("LookIndex")
		if typeof(index) == "number" then
			current = index
			paintChips()
		end
	else
		nowLabel.Text = "Смена образа пока недоступна"
	end
end)
