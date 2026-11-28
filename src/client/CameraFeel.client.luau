-- StarterPlayerScripts/CameraFeel
-- Реалистичное 1-е лицо (с переключением 1-е ↔ 3-е на V или кнопкой),
-- живое движение камеры (дыхание, шаги, наклон при стрейфе, приземление, спринт FOV)
-- и плавный наклон корпуса персонажа R15 (Waist) в движении!

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")
local camera = workspace.CurrentCamera

local isFirstPerson = true
local bobPhase = 0
local currentBobOffset = Vector3.zero
local currentTilt = 0
local currentFov = 70
local landingDip = 0
local wasInAir = false

local camGui = Instance.new("ScreenGui")
camGui.Name = "CameraModeToggle"
camGui.ResetOnSpawn = false
camGui.IgnoreGuiInset = true
camGui.Parent = playerGui

local camBtn = Instance.new("TextButton")
camBtn.Name = "ToggleFPBtn"
camBtn.AnchorPoint = Vector2.new(1, 0)
camBtn.Position = UDim2.new(1, -16, 0, 122)
camBtn.Size = UDim2.new(0, 122, 0, 36)
camBtn.BackgroundColor3 = Color3.fromRGB(18, 24, 34)
camBtn.BackgroundTransparency = 0.18
camBtn.Font = Enum.Font.GothamBold
camBtn.TextSize = 13
camBtn.TextColor3 = Color3.fromRGB(245, 248, 255)
camBtn.Text = "1-е лицо (V)"
camBtn.Parent = camGui

local cCorner = Instance.new("UICorner")
cCorner.CornerRadius = UDim.new(0, 10)
cCorner.Parent = camBtn

local cStroke = Instance.new("UIStroke")
cStroke.Color = Color3.fromRGB(232, 184, 74)
cStroke.Thickness = 1.2
cStroke.Parent = camBtn

local function applyCameraMode()
	if isFirstPerson then
		player.CameraMode = Enum.CameraMode.LockFirstPerson
		player.CameraMinZoomDistance = 0.5
		player.CameraMaxZoomDistance = 0.5
		camBtn.Text = "1-е лицо (V)"
	else
		player.CameraMode = Enum.CameraMode.Classic
		player.CameraMinZoomDistance = 1.5
		player.CameraMaxZoomDistance = 14
		camBtn.Text = "3-е лицо (V)"
	end
end

applyCameraMode()

local function toggleCameraMode()
	isFirstPerson = not isFirstPerson
	applyCameraMode()
end

camBtn.Activated:Connect(toggleCameraMode)
UserInputService.InputBegan:Connect(function(input, processed)
	if processed then return end
	if input.KeyCode == Enum.KeyCode.V then
		toggleCameraMode()
	end
end)

local function updateFirstPersonBody(char: Model)
	if not isFirstPerson then return end
	for _, part in ipairs(char:GetDescendants()) do
		if part:IsA("BasePart") then
			local n = part.Name
			if n == "Head" or part:FindFirstAncestorOfClass("Accessory") then
				part.LocalTransparencyModifier = 1
			elseif n == "LeftUpperLeg" or n == "LeftLowerLeg" or n == "LeftFoot"
				or n == "RightUpperLeg" or n == "RightLowerLeg" or n == "RightFoot"
				or n == "LowerTorso" or n == "UpperTorso"
			then
				part.LocalTransparencyModifier = 0
			end
		end
	end
end

RunService:BindToRenderStep("LeftAloneCameraFeel", Enum.RenderPriority.Camera.Value + 1, function(dt)
	camera = workspace.CurrentCamera
	if not camera then return end

	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	if not (hum and hrp and hrp:IsA("BasePart") and hum.Health > 0) then
		return
	end

	if hum.PlatformStand then
		return
	end

	updateFirstPersonBody(char)

	local vel = hrp.AssemblyLinearVelocity
	local horizSpeed = Vector3.new(vel.X, 0, vel.Z).Magnitude
	local grounded = hum.FloorMaterial ~= Enum.Material.Air

	if grounded and wasInAir then
		landingDip = -0.34
	end
	wasInAir = not grounded
	landingDip = landingDip * math.exp(-10 * dt)

	local bobScale = if isFirstPerson then 0.72 else 1.0
	local targetBob = Vector3.zero
	if grounded and horizSpeed > 1.5 then
		local speedRatio = math.clamp(horizSpeed / 16, 0, 1.35)
		bobPhase += dt * (7.8 + speedRatio * 3.2)
		local bobX = math.cos(bobPhase * 0.5) * 0.10 * speedRatio * bobScale
		local bobY = math.sin(bobPhase) * 0.15 * speedRatio * bobScale
		targetBob = Vector3.new(bobX, bobY + landingDip, 0)
	else
		bobPhase += dt * 1.6
		targetBob = Vector3.new(0, math.sin(bobPhase) * 0.03 * bobScale + landingDip, 0)
	end

	local alpha = 1 - math.exp(-12 * dt)
	currentBobOffset = currentBobOffset:Lerp(targetBob, alpha)

	local localRightVel = camera.CFrame.RightVector:Dot(Vector3.new(vel.X, 0, vel.Z))
	local targetTilt = math.clamp(-localRightVel / 16, -1, 1) * math.rad(1.4)
	currentTilt = currentTilt + (targetTilt - currentTilt) * (1 - math.exp(-10 * dt))

	local targetFov = 70 + math.clamp((horizSpeed - 6) / 14, 0, 1) * 5.5
	currentFov = currentFov + (targetFov - currentFov) * (1 - math.exp(-6 * dt))
	camera.FieldOfView = currentFov

	local upperTorso = char:FindFirstChild("UpperTorso")
	local waist = upperTorso and upperTorso:FindFirstChild("Waist")
	if waist and waist:IsA("Motor6D") then
		local baseC0 = waist:GetAttribute("BaseC0")
		if typeof(baseC0) ~= "CFrame" then
			waist:SetAttribute("BaseC0", waist.C0)
			baseC0 = waist.C0
		end
		local charLocalVel = hrp.CFrame:VectorToObjectSpace(Vector3.new(vel.X, 0, vel.Z))
		local pitchLean = math.clamp(charLocalVel.Z / 22, -1, 1) * math.rad(8.5)
		local rollLean = math.clamp(-charLocalVel.X / 22, -1, 1) * math.rad(6.5)
		local targetC0 = (baseC0 :: CFrame) * CFrame.Angles(pitchLean, 0, rollLean)
		waist.C0 = waist.C0:Lerp(targetC0, math.min(1, dt * 10))
	end

	camera.CFrame = camera.CFrame * CFrame.new(currentBobOffset) * CFrame.Angles(0, 0, currentTilt)
end)
