-- StarterPlayerScripts/CameraFeel
-- Реалистичное, плавное движение камеры (лёгкий head-bob при ходьбе/беге, наклон при стрейфе,
-- мягкая просадка при приземлении и динамический FOV — без укачивания, 60 FPS на мобильных!)

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local player = Players.LocalPlayer
local camera = workspace.CurrentCamera

local bobPhase = 0
local currentBobOffset = Vector3.zero
local currentTilt = 0
local currentFov = 70
local landingDip = 0
local wasInAir = false

RunService:BindToRenderStep("LeftAloneCameraFeel", Enum.RenderPriority.Camera.Value + 1, function(dt)
	camera = workspace.CurrentCamera
	if not camera then return end

	local char = player.Character
	local hum = char and char:FindFirstChildOfClass("Humanoid")
	local hrp = char and char:FindFirstChild("HumanoidRootPart")
	if not (hum and hrp and hrp:IsA("BasePart") and hum.Health > 0) then return end

	local vel = hrp.AssemblyLinearVelocity
	local horizSpeed = Vector3.new(vel.X, 0, vel.Z).Magnitude
	local grounded = hum.FloorMaterial ~= Enum.Material.Air

	if grounded and wasInAir then landingDip = -0.32 end
	wasInAir = not grounded
	landingDip = landingDip * math.exp(-10 * dt)

	local targetBob = Vector3.zero
	if grounded and horizSpeed > 1.5 then
		local speedRatio = math.clamp(horizSpeed / 16, 0, 1.35)
		bobPhase += dt * (7.5 + speedRatio * 3.2)
		targetBob = Vector3.new(math.cos(bobPhase * 0.5) * 0.11 * speedRatio, math.sin(bobPhase) * 0.16 * speedRatio + landingDip, 0)
	else
		bobPhase += dt * 1.4
		targetBob = Vector3.new(0, math.sin(bobPhase) * 0.025 + landingDip, 0)
	end

	local alpha = 1 - math.exp(-12 * dt)
	currentBobOffset = currentBobOffset:Lerp(targetBob, alpha)

	local localRightVel = camera.CFrame.RightVector:Dot(Vector3.new(vel.X, 0, vel.Z))
	local targetTilt = math.clamp(-localRightVel / 16, -1, 1) * math.rad(1.15)
	currentTilt = currentTilt + (targetTilt - currentTilt) * (1 - math.exp(-10 * dt))

	local targetFov = 70 + math.clamp((horizSpeed - 6) / 14, 0, 1) * 4.5
	currentFov = currentFov + (targetFov - currentFov) * (1 - math.exp(-6 * dt))
	camera.FieldOfView = currentFov

	camera.CFrame = camera.CFrame * CFrame.new(currentBobOffset) * CFrame.Angles(0, 0, currentTilt)
end)
