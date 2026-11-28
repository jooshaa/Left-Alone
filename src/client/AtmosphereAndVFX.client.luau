-- StarterPlayerScripts/AtmosphereAndVFX
-- Атмосфера зимнего вечера (снег на улице, мягкая тряска камеры от ловушек,
-- плавное ослепление перьями и эффект напряжения при погоне Воров).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local TrapEffect = Remotes:WaitForChild("TrapEffect") :: RemoteEvent
local TrapFeedback = Remotes:WaitForChild("TrapFeedback") :: RemoteEvent

local snowHost = Instance.new("Part")
snowHost.Name = "ClientWinterSnow"
snowHost.Size = Vector3.new(68, 1, 68)
snowHost.Anchored = true
snowHost.CanCollide = false
snowHost.CanTouch = false
snowHost.CanQuery = false
snowHost.Transparency = 1
snowHost.Parent = workspace

local snow = Instance.new("ParticleEmitter")
snow.Name = "WinterSnowflakes"
snow.Color = ColorSequence.new(Color3.fromRGB(238, 245, 255))
snow.LightEmission = 0.25
snow.Size = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.22),
	NumberSequenceKeypoint.new(0.8, 0.28),
	NumberSequenceKeypoint.new(1, 0.05),
})
snow.Transparency = NumberSequence.new({
	NumberSequenceKeypoint.new(0, 0.9),
	NumberSequenceKeypoint.new(0.2, 0.25),
	NumberSequenceKeypoint.new(0.85, 0.3),
	NumberSequenceKeypoint.new(1, 1),
})
snow.Lifetime = NumberRange.new(4.5, 7.0)
snow.Rate = 55
snow.Speed = NumberRange.new(5.5, 9.0)
snow.EmissionDirection = Enum.NormalId.Bottom
snow.SpreadAngle = Vector2.new(16, 16)
snow.Acceleration = Vector3.new(1.8, -1.2, 0.6)
snow.RotSpeed = NumberRange.new(-45, 45)
snow.Parent = snowHost

local fxGui = Instance.new("ScreenGui")
fxGui.Name = "AtmosphereFX"
fxGui.ResetOnSpawn = false
fxGui.IgnoreGuiInset = true
fxGui.DisplayOrder = 5
fxGui.Parent = playerGui

local tensionFrame = Instance.new("Frame")
tensionFrame.Name = "ChaseTension"
tensionFrame.Size = UDim2.fromScale(1, 1)
tensionFrame.BackgroundColor3 = Color3.fromRGB(160, 20, 24)
tensionFrame.BackgroundTransparency = 1
tensionFrame.BorderSizePixel = 0
tensionFrame.Active = false
tensionFrame.Parent = fxGui

local tensionStroke = Instance.new("UIStroke")
tensionStroke.Color = Color3.fromRGB(220, 38, 38)
tensionStroke.Thickness = 18
tensionStroke.Transparency = 1
tensionStroke.Parent = tensionFrame

local shakeIntensity = 0
local function addShake(amount: number)
	shakeIntensity = math.clamp(shakeIntensity + amount, 0, 1.2)
end

TrapEffect.OnClientEvent:Connect(function(payload)
	if typeof(payload) ~= "table" then return end
	if payload.kind == "Blind" then
		addShake(0.65)
	elseif payload.kind == "Blocked" then
		addShake(0.45)
	end
end)

TrapFeedback.OnClientEvent:Connect(function(payload)
	if typeof(payload) ~= "table" then return end
	if payload.kind == "Coins" or payload.kind == "TestHit" then
		addShake(0.35)
	end
end)

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Exclude

local clockAcc = 0
RunService.RenderStepped:Connect(function(dt)
	clockAcc += dt
	local char = player.Character
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	local cam = workspace.CurrentCamera

	if hrp and hrp:IsA("BasePart") then
		snowHost.CFrame = CFrame.new(hrp.Position.X, hrp.Position.Y + 30, hrp.Position.Z)
		rayParams.FilterDescendantsInstances = { char, snowHost }
		local roofHit = workspace:Raycast(hrp.Position + Vector3.new(0, 2, 0), Vector3.new(0, 40, 0), rayParams)
		snow.Enabled = (roofHit == nil)
	else
		snow.Enabled = false
	end

	if cam and shakeIntensity > 0.01 then
		local ox = (math.noise(clockAcc * 28, 1.3) * 2) * shakeIntensity * 0.45
		local oy = (math.noise(clockAcc * 28, 7.9) * 2) * shakeIntensity * 0.45
		cam.CFrame = cam.CFrame * CFrame.new(ox, oy, 0)
		shakeIntensity = math.max(0, shakeIntensity - dt * 2.6)
	end

	local targetAlpha = 1
	if hrp and hrp:IsA("BasePart")
		and player:GetAttribute("Role") == "Defender"
		and workspace:GetAttribute("RoundPhase") == "Invasion"
	then
		local nearest = 999
		for _, other in ipairs(Players:GetPlayers()) do
			if other ~= player and other:GetAttribute("Role") == "Thief" and other.Character then
				local oHrp = other.Character:FindFirstChild("HumanoidRootPart")
				if oHrp and oHrp:IsA("BasePart") then
					local d = (oHrp.Position - hrp.Position).Magnitude
					if d < nearest then nearest = d end
				end
			end
		end
		if nearest < 24 then
			local closeness = 1 - (nearest / 24)
			local pulse = 0.5 + 0.5 * math.sin(clockAcc * (5 + closeness * 6))
			targetAlpha = 1 - (closeness * 0.22 * (0.45 + 0.55 * pulse))
		end
	end
	tensionFrame.BackgroundTransparency = tensionFrame.BackgroundTransparency + (targetAlpha - tensionFrame.BackgroundTransparency) * math.min(1, dt * 8)
	tensionStroke.Transparency = math.clamp(tensionFrame.BackgroundTransparency - 0.15, 0.35, 1)
end)
