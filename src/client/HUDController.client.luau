-- StarterPlayerScripts/HUDController
-- Верхний HUD (фаза раунда, таймер, роль, мгновенный бюджет закупки / MM2 % шанс)

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local RoundStateChanged = ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("RoundStateChanged")

local screenGui = Instance.new("ScreenGui")
screenGui.Name = "LeftAloneHUD"
screenGui.ResetOnSpawn = false
screenGui.IgnoreGuiInset = true
screenGui.Parent = playerGui

local topBar = Instance.new("Frame")
topBar.Name = "TopBar"
topBar.AnchorPoint = Vector2.new(0.5, 0)
topBar.Position = UDim2.new(0.5, 0, 0, 12)
topBar.Size = UDim2.new(0.42, 0, 0, 74)
topBar.BackgroundColor3 = Color3.fromRGB(17, 24, 39)
topBar.BackgroundTransparency = 0.14
topBar.Parent = screenGui

local sizeConstraint = Instance.new("UISizeConstraint")
sizeConstraint.MinSize = Vector2.new(300, 68)
sizeConstraint.MaxSize = Vector2.new(480, 78)
sizeConstraint.Parent = topBar

local corner = Instance.new("UICorner")
corner.CornerRadius = UDim.new(0, 14)
corner.Parent = topBar

local stroke = Instance.new("UIStroke")
stroke.Color = Color3.fromRGB(59, 130, 246)
stroke.Thickness = 2
stroke.Parent = topBar

local phaseLabel = Instance.new("TextLabel")
phaseLabel.Name = "PhaseLabel"
phaseLabel.BackgroundTransparency = 1
phaseLabel.Position = UDim2.new(0, 14, 0, 6)
phaseLabel.Size = UDim2.new(0.7, -14, 0, 24)
phaseLabel.Font = Enum.Font.GothamBold
phaseLabel.TextSize = 17
phaseLabel.TextXAlignment = Enum.TextXAlignment.Left
phaseLabel.TextColor3 = Color3.fromRGB(255, 255, 255)
phaseLabel.Text = "ЛОББИ"
phaseLabel.Parent = topBar

local timerLabel = Instance.new("TextLabel")
timerLabel.Name = "TimerLabel"
timerLabel.BackgroundTransparency = 1
timerLabel.Position = UDim2.new(0.7, 0, 0, 6)
timerLabel.Size = UDim2.new(0.3, -14, 0, 24)
timerLabel.Font = Enum.Font.GothamBlack
timerLabel.TextSize = 19
timerLabel.TextXAlignment = Enum.TextXAlignment.Right
timerLabel.TextColor3 = Color3.fromRGB(250, 204, 21)
timerLabel.Text = "00:00"
timerLabel.Parent = topBar

local subLabel = Instance.new("TextLabel")
subLabel.Name = "SubLabel"
subLabel.BackgroundTransparency = 1
subLabel.Position = UDim2.new(0, 14, 0, 30)
subLabel.Size = UDim2.new(1, -28, 0, 18)
subLabel.Font = Enum.Font.GothamBold
subLabel.TextSize = 12
subLabel.TextXAlignment = Enum.TextXAlignment.Left
subLabel.TextColor3 = Color3.fromRGB(52, 211, 153)
subLabel.Text = "Шанс Защитника: 100%"
subLabel.Parent = topBar

local msgLabel = Instance.new("TextLabel")
msgLabel.Name = "MessageLabel"
msgLabel.BackgroundTransparency = 1
msgLabel.Position = UDim2.new(0, 14, 0, 48)
msgLabel.Size = UDim2.new(1, -28, 0, 22)
msgLabel.Font = Enum.Font.Gotham
msgLabel.TextSize = 12
msgLabel.TextTruncate = Enum.TextTruncate.AtEnd
msgLabel.TextXAlignment = Enum.TextXAlignment.Left
msgLabel.TextColor3 = Color3.fromRGB(203, 213, 225)
msgLabel.Text = "Подключение к раунду..."
msgLabel.Parent = topBar

local ROLE_NAMES = { Defender = "ЗАЩИТНИК", Thief = "ВОР", Lobby = "ЛОББИ" }
local PHASE_COLORS = {
	Lobby = Color3.fromRGB(59, 130, 246),
	Prep = Color3.fromRGB(245, 158, 11),
	Invasion = Color3.fromRGB(239, 68, 68),
	End = Color3.fromRGB(34, 197, 94),
}

local lastData = { phase = "Lobby", role = "Lobby", defenderChance = 100 }

local function refreshSubLabel()
	local budget = player:GetAttribute("ShopBudget") or 0
	if lastData.phase == "Prep" then
		subLabel.TextColor3 = Color3.fromRGB(250, 204, 21)
		subLabel.Text = string.format("Бюджет закупки: %d $  (подходи к полкам!)", budget)
	elseif lastData.role == "Defender" then
		subLabel.TextColor3 = Color3.fromRGB(250, 204, 21)
		subLabel.Text = string.format("Остаток бюджета: %d $", budget)
	else
		subLabel.TextColor3 = Color3.fromRGB(52, 211, 153)
		subLabel.Text = string.format("Шанс стать Защитником: %d%%", lastData.defenderChance or 0)
	end
end

player:GetAttributeChangedSignal("ShopBudget"):Connect(refreshSubLabel)

local function formatTime(sec: number)
	return string.format("%02d:%02d", math.floor(sec / 60), sec % 60)
end

RoundStateChanged.OnClientEvent:Connect(function(data)
	lastData = data
	local roleRu = ROLE_NAMES[data.role] or "ЛОББИ"
	phaseLabel.Text = string.format("%s  |  %s", string.upper(data.phase), roleRu)
	timerLabel.Text = formatTime(data.timeLeft or 0)
	msgLabel.Text = data.message or ""
	stroke.Color = PHASE_COLORS[data.phase] or Color3.fromRGB(59, 130, 246)
	refreshSubLabel()
end)
