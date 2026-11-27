-- StarterPlayerScripts/HotbarUI
-- Кастомный нижний хотбар с РЕАЛЬНЫМИ 3D-превью (ViewportFrame) каждого купленного Blender-предмета!

local Players = game:GetService("Players")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

task.spawn(function()
	for _ = 1, 10 do
		local ok = pcall(function()
			StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, false)
		end)
		if ok then break end
		task.wait(0.25)
	end
end)

local screenGui = Instance.new("ScreenGui")
screenGui.Name = "LeftAloneHotbar"
screenGui.ResetOnSpawn = false
screenGui.IgnoreGuiInset = true
screenGui.DisplayOrder = 15
screenGui.Parent = playerGui

local bar = Instance.new("Frame")
bar.Name = "HotbarContainer"
bar.AnchorPoint = Vector2.new(0.5, 1)
bar.Position = UDim2.new(0.5, 0, 1, -14)
bar.Size = UDim2.new(0, 0, 0, 74)
bar.AutomaticSize = Enum.AutomaticSize.X
bar.BackgroundTransparency = 1
bar.Parent = screenGui

local layout = Instance.new("UIListLayout")
layout.FillDirection = Enum.FillDirection.Horizontal
layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
layout.VerticalAlignment = Enum.VerticalAlignment.Center
layout.Padding = UDim.new(0, 8)
layout.Parent = bar

local currentTools: { Tool } = {}

local function getEquippedTool(): Tool?
	local char = player.Character
	return char and char:FindFirstChildOfClass("Tool") or nil
end

local function toggleEquip(tool: Tool)
	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	if not hum or not tool.Parent then return end
	if getEquippedTool() == tool then
		hum:UnequipTools()
	else
		hum:EquipTool(tool)
	end
end

local function populateViewport(vp: ViewportFrame, tool: Tool)
	local world = Instance.new("WorldModel")
	world.Parent = vp

	local vis = tool:FindFirstChild("VisualModel")
	local clone: Instance? = nil
	if vis and vis:IsA("Model") then
		clone = vis:Clone()
		for _, d in ipairs(clone:GetDescendants()) do
			if d:IsA("WeldConstraint") or d:IsA("Script") or d:IsA("LocalScript") then
				d:Destroy()
			elseif d:IsA("BasePart") then
				d.Anchored = true
			end
		end
	else
		local handle = tool:FindFirstChild("Handle")
		if handle and handle:IsA("BasePart") then
			local partClone = handle:Clone()
			partClone.Anchored = true
			clone = partClone
		end
	end

	if not clone then return end
	clone.Parent = world

	local cf, size
	if clone:IsA("Model") then
		cf, size = clone:GetBoundingBox()
		clone:PivotTo(clone:GetPivot() + (Vector3.new(0, 0, 0) - cf.Position))
		cf, size = clone:GetBoundingBox()
	elseif clone:IsA("BasePart") then
		clone.CFrame = CFrame.new(0, 0, 0)
		cf, size = CFrame.new(0, 0, 0), clone.Size
	else
		return
	end

	local maxDim = math.max(size.X, size.Y, size.Z, 0.5)
	local dist = maxDim * 1.45

	local cam = Instance.new("Camera")
	cam.FieldOfView = 42
	cam.CFrame = CFrame.lookAt(Vector3.new(dist * 0.72, dist * 0.52, dist * 0.92), cf.Position)
	cam.Parent = vp
	vp.CurrentCamera = cam
	vp.Ambient = Color3.fromRGB(220, 225, 235)
	vp.LightColor = Color3.fromRGB(255, 248, 232)
	vp.LightDirection = Vector3.new(-1, -1.2, -0.8)
end

local function rebuildHotbar()
	for _, child in ipairs(bar:GetChildren()) do
		if child:IsA("GuiObject") then child:Destroy() end
	end

	table.clear(currentTools)
	local equipped = getEquippedTool()
	if equipped then table.insert(currentTools, equipped) end
	local bp = player:FindFirstChildOfClass("Backpack")
	if bp then
		for _, t in ipairs(bp:GetChildren()) do
			if t:IsA("Tool") and t ~= equipped then table.insert(currentTools, t) end
		end
	end

	for idx = 1, math.min(#currentTools, 9) do
		local tool = currentTools[idx]
		local isEq = (tool == equipped)

		local slotBtn = Instance.new("TextButton")
		slotBtn.Name = "Slot_" .. idx
		slotBtn.Size = UDim2.new(0, 72, 0, 72)
		slotBtn.BackgroundColor3 = if isEq then Color3.fromRGB(30, 58, 138) else Color3.fromRGB(15, 23, 42)
		slotBtn.BackgroundTransparency = if isEq then 0.05 else 0.16
		slotBtn.Text = ""
		slotBtn.AutoButtonColor = true
		slotBtn.Parent = bar

		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0, 12)
		corner.Parent = slotBtn

		local stroke = Instance.new("UIStroke")
		stroke.Color = if isEq then Color3.fromRGB(250, 204, 21) else Color3.fromRGB(71, 85, 105)
		stroke.Thickness = if isEq then 2.5 else 1.5
		stroke.Parent = slotBtn

		local numLbl = Instance.new("TextLabel")
		numLbl.BackgroundTransparency = 1
		numLbl.Position = UDim2.new(0, 5, 0, 3)
		numLbl.Size = UDim2.new(0, 18, 0, 16)
		numLbl.Font = Enum.Font.GothamBlack
		numLbl.TextSize = 11
		numLbl.TextXAlignment = Enum.TextXAlignment.Left
		numLbl.TextColor3 = if isEq then Color3.fromRGB(250, 204, 21) else Color3.fromRGB(148, 163, 184)
		numLbl.Text = tostring(idx)
		numLbl.Parent = slotBtn

		local vp = Instance.new("ViewportFrame")
		vp.Name = "Icon3D"
		vp.BackgroundTransparency = 1
		vp.Position = UDim2.new(0, 4, 0, 4)
		vp.Size = UDim2.new(1, -8, 0.72, 0)
		vp.Parent = slotBtn
		populateViewport(vp, tool)

		local nameLbl = Instance.new("TextLabel")
		nameLbl.BackgroundTransparency = 1
		nameLbl.Position = UDim2.new(0, 3, 0.74, 0)
		nameLbl.Size = UDim2.new(1, -6, 0.24, 0)
		nameLbl.Font = Enum.Font.GothamBold
		nameLbl.TextSize = 10
		nameLbl.TextTruncate = Enum.TextTruncate.AtEnd
		nameLbl.TextColor3 = Color3.fromRGB(241, 245, 249)
		nameLbl.Text = tool.Name
		nameLbl.Parent = slotBtn

		slotBtn.Activated:Connect(function()
			toggleEquip(tool)
		end)
	end
end

local function hookContainer(container: Instance?)
	if not container then return end
	container.ChildAdded:Connect(function(c) if c:IsA("Tool") then task.defer(rebuildHotbar) end end)
	container.ChildRemoved:Connect(function(c) if c:IsA("Tool") then task.defer(rebuildHotbar) end end)
end

player.CharacterAdded:Connect(function(char)
	hookContainer(char)
	task.wait(0.2)
	hookContainer(player:FindFirstChildOfClass("Backpack"))
	rebuildHotbar()
end)

if player.Character then hookContainer(player.Character) end
hookContainer(player:WaitForChild("Backpack", 10))
rebuildHotbar()

local NUM_KEYS = {
	[Enum.KeyCode.One] = 1, [Enum.KeyCode.Two] = 2, [Enum.KeyCode.Three] = 3,
	[Enum.KeyCode.Four] = 4, [Enum.KeyCode.Five] = 5, [Enum.KeyCode.Six] = 6,
	[Enum.KeyCode.Seven] = 7, [Enum.KeyCode.Eight] = 8, [Enum.KeyCode.Nine] = 9,
}

UserInputService.InputBegan:Connect(function(input, processed)
	if processed then return end
	local idx = NUM_KEYS[input.KeyCode]
	if idx and currentTools[idx] then toggleEquip(currentTools[idx]) end
end)
