-- StarterPlayerScripts/CharacterMotion
-- O'yinchining default Animate skriptini katalogdagi chiroyli yurishga almashtiradi.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local player = Players.LocalPlayer
local MotionPacks = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("MotionPacks"))

local function packFor(character: Model)
	local name = character:GetAttribute("MotionPack")
	if name == "ThiefBrown" then
		return MotionPacks.ThiefBrown
	elseif name == "ThiefGray" then
		return MotionPacks.ThiefGray
	end
	return MotionPacks.Kid
end

local function findAnim(root: Instance, ...: string): Animation?
	for _, name in ipairs({ ... }) do
		local node = root:FindFirstChild(name, true)
		if node and node:IsA("Animation") then
			return node
		end
	end
	return nil
end

local function apply(character: Model)
	local humanoid = character:WaitForChild("Humanoid", 8)
	local animate = character:WaitForChild("Animate", 8)
	if not humanoid or not humanoid:IsA("Humanoid") or not animate then
		return
	end

	local pack = packFor(character)
	local animator = humanoid:FindFirstChildOfClass("Animator")
	if animator then
		for _, track in ipairs(animator:GetPlayingAnimationTracks()) do
			track:Stop(0.12)
		end
	end

	local idle1 = findAnim(animate, "Animation1")
	local idle2 = findAnim(animate, "Animation2")
	local walk = findAnim(animate, "WalkAnim")
	local run = findAnim(animate, "RunAnim")
	local jump = findAnim(animate, "JumpAnim")
	local fall = findAnim(animate, "FallAnim")
	local climb = findAnim(animate, "ClimbAnim")
	local swim = findAnim(animate, "Swim")
	local swimIdle = findAnim(animate, "SwimIdle")

	if idle1 then
		idle1.AnimationId = "rbxassetid://" .. pack.Idle
	end
	if idle2 then
		idle2.AnimationId = "rbxassetid://" .. pack.Idle2
	end
	if walk then
		walk.AnimationId = "rbxassetid://" .. pack.Walk
	end
	if run then
		run.AnimationId = "rbxassetid://" .. pack.Run
	end
	if jump then
		jump.AnimationId = "rbxassetid://" .. pack.Jump
	end
	if fall then
		fall.AnimationId = "rbxassetid://" .. pack.Fall
	end
	if climb then
		climb.AnimationId = "rbxassetid://" .. pack.Climb
	end
	if swim then
		swim.AnimationId = "rbxassetid://" .. pack.Swim
	end
	if swimIdle then
		swimIdle.AnimationId = "rbxassetid://" .. pack.SwimIdle
	end

	if animate:IsA("LocalScript") or animate:IsA("Script") then
		animate.Enabled = false
		task.wait()
		animate.Enabled = true
	end
end

local function watch(character: Model)
	task.delay(0.45, apply, character)
	character:GetAttributeChangedSignal("MotionPack"):Connect(function()
		task.delay(0.2, apply, character)
	end)
end

if player.Character then
	watch(player.Character)
end
player.CharacterAdded:Connect(watch)
