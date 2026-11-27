-- ServerScriptService/Core/AntiGlitchService
-- Защита от прохода сквозь стены (стакинг 2 игроков, /e dance, corner-clip) и читов камеры.

local Players = game:GetService("Players")
local PhysicsService = game:GetService("PhysicsService")
local RunService = game:GetService("RunService")

pcall(function()
	PhysicsService:RegisterCollisionGroup("Players")
	PhysicsService:CollisionGroupSetCollidable("Players", "Players", false)
end)

local function setCharacterGroup(char: Model)
	for _, d in ipairs(char:GetDescendants()) do
		if d:IsA("BasePart") then d.CollisionGroup = "Players" end
	end
	char.DescendantAdded:Connect(function(d)
		if d:IsA("BasePart") then d.CollisionGroup = "Players" end
	end)
end

local lastSafePos: { [Player]: Vector3 } = {}
local lastTeleportAt: { [Player]: number } = {}

local function onPlayerAdded(player: Player)
	player.CharacterAdded:Connect(function(char)
		lastSafePos[player] = nil
		lastTeleportAt[player] = os.clock()
		setCharacterGroup(char)
	end)
	if player.Character then setCharacterGroup(player.Character) end
end

Players.PlayerAdded:Connect(onPlayerAdded)
Players.PlayerRemoving:Connect(function(p) lastSafePos[p] = nil; lastTeleportAt[p] = nil end)
for _, p in ipairs(Players:GetPlayers()) do onPlayerAdded(p) end

local accum = 0
RunService.Heartbeat:Connect(function(dt)
	accum += dt
	if accum < 0.2 then return end
	accum = 0

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude

	for _, player in ipairs(Players:GetPlayers()) do
		local char = player.Character
		local hrp = char and char:FindFirstChild("HumanoidRootPart")
		local hum = char and char:FindFirstChildOfClass("Humanoid")
		if not (hrp and hrp:IsA("BasePart") and hum and hum.Health > 0) then
			lastSafePos[player] = nil
			continue
		end

		local curPos = hrp.Position
		local prevPos = lastSafePos[player]
		if not prevPos then lastSafePos[player] = curPos; continue end

		local delta = curPos - prevPos
		local dist = delta.Magnitude
		if dist > 28 then
			lastSafePos[player] = curPos
			lastTeleportAt[player] = os.clock()
			continue
		end

		if dist > 1.2 and (os.clock() - (lastTeleportAt[player] or 0)) > 0.6 then
			local exclude = { char }
			for _, other in ipairs(Players:GetPlayers()) do
				if other.Character then table.insert(exclude, other.Character) end
			end
			params.FilterDescendantsInstances = exclude

			local hit = workspace:Raycast(prevPos, delta, params)
			if hit and hit.Instance and hit.Instance.CanCollide and hit.Instance.Transparency < 0.5 then
				if math.abs(hit.Normal.Y) < 0.45 and hit.Instance.Size.Y >= 5 then
					hrp.CFrame = CFrame.new(prevPos) * (hrp.CFrame - hrp.CFrame.Position)
					hrp.AssemblyLinearVelocity = Vector3.zero
					continue
				end
			end
		end

		lastSafePos[player] = curPos
	end
end)
