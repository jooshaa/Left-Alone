-- StarterPlayerScripts/TrapAnimator
-- Плавные 60-FPS клиентские анимации срабатывания ВСЕХ 10 ловушек,
-- мультяшные эффекты для всех возрастов (0 крови: звёздочки над головой, брызги краски,
-- облако перьев, 3-серийные петарды, язык пламени, кольцо клея, таблички "ОЙ!"/"БОНК!")
-- и плавная клиентская синхронизация импульса ragdoll без лагов сети.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local player = Players.LocalPlayer
local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local TrapEffect = Remotes:WaitForChild("TrapEffect") :: RemoteEvent

local function spawnComicPopText(worldPos: Vector3, text: string, color: Color3)
	local holder = Instance.new("Part")
	holder.Name = "ComicPopHolder"
	holder.Size = Vector3.new(0.2, 0.2, 0.2)
	holder.Position = worldPos + Vector3.new(0, 2.2, 0)
	holder.Transparency = 1; holder.Anchored = true; holder.CanCollide = false; holder.CanQuery = false
	holder.Parent = workspace

	local bb = Instance.new("BillboardGui")
	bb.Size = UDim2.new(0, 150, 0, 44); bb.AlwaysOnTop = true; bb.MaxDistance = 70; bb.Parent = holder

	local lbl = Instance.new("TextLabel")
	lbl.Size = UDim2.fromScale(1, 1); lbl.BackgroundTransparency = 1
	lbl.Font = Enum.Font.FredokaOne; lbl.TextScaled = true; lbl.Text = text; lbl.TextColor3 = color
	lbl.TextStrokeColor3 = Color3.fromRGB(20, 20, 24); lbl.TextStrokeTransparency = 0.1; lbl.Parent = bb

	TweenService:Create(holder, TweenInfo.new(1.1, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
		Position = worldPos + Vector3.new(0, 4.8, 0),
	}):Play()
	task.delay(0.65, function()
		if lbl.Parent then
			TweenService:Create(lbl, TweenInfo.new(0.45), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
		end
	end)
	task.delay(1.15, function() if holder.Parent then holder:Destroy() end end)
end

local function spawnDizzyStars(targetChar: Model?, duration: number)
	if not targetChar then return end
	local head = targetChar:FindFirstChild("Head")
	if not head or not head:IsA("BasePart") then return end

	local stars: { BasePart } = {}
	for i = 1, 4 do
		local star = Instance.new("Part")
		star.Name = "DizzyStar"; star.Shape = Enum.PartType.Ball; star.Size = Vector3.new(0.38, 0.38, 0.38)
		star.Color = if i % 2 == 0 then Color3.fromRGB(255, 224, 54) else Color3.fromRGB(255, 255, 255)
		star.Material = Enum.Material.Neon; star.Anchored = true; star.CanCollide = false; star.CanQuery = false; star.CastShadow = false
		star.Parent = workspace
		table.insert(stars, star)
	end

	local startT = os.clock()
	local conn: RBXScriptConnection
	conn = RunService.RenderStepped:Connect(function()
		local elapsed = os.clock() - startT
		if elapsed >= duration or not head.Parent then
			conn:Disconnect()
			for _, s in ipairs(stars) do if s.Parent then s:Destroy() end end
			return
		end
		for i, s in ipairs(stars) do
			local ang = elapsed * 5.2 + (i - 1) * (math.pi * 0.5)
			s.CFrame = CFrame.new(head.Position + Vector3.new(math.cos(ang) * 1.15, 1.15 + math.sin(elapsed * 8 + i) * 0.14, math.sin(ang) * 1.15))
		end
	end)
end

local function spawnShockRing(cf: CFrame, color: Color3, startSize: number, endSize: number, dur: number)
	local ring = Instance.new("Part")
	ring.Name = "TrapShockRing"; ring.Shape = Enum.PartType.Cylinder; ring.Size = Vector3.new(0.14, startSize, startSize)
	ring.CFrame = cf * CFrame.Angles(0, 0, math.rad(90)); ring.Color = color; ring.Material = Enum.Material.Neon
	ring.Transparency = 0.25; ring.Anchored = true; ring.CanCollide = false; ring.CanQuery = false; ring.CastShadow = false
	ring.Parent = workspace
	TweenService:Create(ring, TweenInfo.new(dur, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Size = Vector3.new(0.06, endSize, endSize), Transparency = 1,
	}):Play()
	task.delay(dur + 0.05, function() if ring.Parent then ring:Destroy() end end)
end

local function animatePivotSmooth(model: Model, duration: number, stepFn: (alpha: number) -> CFrame, onDone: (() -> ())?)
	local startT = os.clock()
	local conn: RBXScriptConnection
	conn = RunService.RenderStepped:Connect(function()
		if not model.Parent then conn:Disconnect(); return end
		local alpha = math.clamp((os.clock() - startT) / duration, 0, 1)
		model:PivotTo(stepFn(alpha))
		if alpha >= 1 then
			conn:Disconnect()
			if onDone then onDone() end
		end
	end)
end

local function playSmoothTrapAnimation(trapModel: Model?, trapId: string, anchorCF: CFrame, targetPos: Vector3, victimChar: Model?)
	local trapMesh = trapModel and trapModel:FindFirstChild("TrapMesh")
	local hasMesh = trapMesh and trapMesh:IsA("Model")

	if trapId == "PaintCan" then
		spawnComicPopText(targetPos, "БОНК!", Color3.fromRGB(255, 72, 72))
		spawnDizzyStars(victimChar, 2.6)
		spawnShockRing(CFrame.new(targetPos + Vector3.new(0, 1.2, 0)), Color3.fromRGB(235, 48, 48), 0.8, 5.2, 0.35)
		local splat = Instance.new("Part")
		splat.Name = "ClientPaintSplat"; splat.Shape = Enum.PartType.Cylinder; splat.Size = Vector3.new(0.06, 0.6, 0.6)
		splat.CFrame = CFrame.new(anchorCF.Position + Vector3.new(0, 0.06, 0)) * CFrame.Angles(0, 0, math.rad(90))
		splat.Color = Color3.fromRGB(225, 36, 36); splat.Material = Enum.Material.SmoothPlastic
		splat.Anchored = true; splat.CanCollide = false; splat.CanQuery = false; splat.CastShadow = false
		splat.Parent = workspace
		TweenService:Create(splat, TweenInfo.new(0.28, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Size = Vector3.new(0.06, 5.0, 5.0) }):Play()
		task.delay(9, function()
			if splat.Parent then
				TweenService:Create(splat, TweenInfo.new(1.0), { Transparency = 1 }):Play()
				task.delay(1.05, function() if splat.Parent then splat:Destroy() end end)
			end
		end)
		if hasMesh then
			local m = trapMesh :: Model; local startPivot = m:GetPivot(); local baseRot = startPivot - startPivot.Position
			local hitPos = Vector3.new(targetPos.X, targetPos.Y + 1.3, targetPos.Z)
			animatePivotSmooth(m, 0.20, function(a)
				local ease = a * a
				return CFrame.new(startPivot.Position:Lerp(hitPos, ease)) * baseRot * CFrame.Angles(math.rad(-42 * ease), 0, 0)
			end, function()
				task.delay(0.35, function()
					if not m.Parent then return end
					local cur = m:GetPivot()
					animatePivotSmooth(m, 0.55, function(a) return cur:Lerp(startPivot, 1 - (1 - a) * (1 - a)) end)
				end)
			end)
		end
	elseif trapId == "FallingIron" then
		spawnComicPopText(targetPos, "БЗДЫНЬ!", Color3.fromRGB(255, 212, 59))
		spawnDizzyStars(victimChar, 2.8)
		spawnShockRing(CFrame.new(anchorCF.Position + Vector3.new(0, 0.15, 0)), Color3.fromRGB(255, 215, 70), 0.6, 5.6, 0.35)
		if hasMesh then
			local m = trapMesh :: Model; local startPivot = m:GetPivot(); local baseRot = startPivot - startPivot.Position
			local dropPos = Vector3.new(anchorCF.Position.X, anchorCF.Position.Y + 0.5, anchorCF.Position.Z)
			animatePivotSmooth(m, 0.16, function(a)
				return CFrame.new(startPivot.Position:Lerp(dropPos, a * a * a)) * baseRot
			end, function()
				task.delay(0.55, function()
					if not m.Parent then return end
					local cur = m:GetPivot()
					animatePivotSmooth(m, 0.7, function(a) return cur:Lerp(startPivot, 1 - (1 - a) * (1 - a)) end)
				end)
			end)
		end
	elseif trapId == "SpringGlove" then
		spawnComicPopText(targetPos, "БУМ!", Color3.fromRGB(255, 82, 82))
		spawnShockRing(anchorCF * CFrame.new(0, 1.8, -1.8) * CFrame.Angles(math.rad(90), 0, 0), Color3.fromRGB(255, 235, 130), 0.5, 4.4, 0.25)
		if hasMesh then
			local m = trapMesh :: Model; local startPivot = m:GetPivot(); local punchVec = anchorCF.LookVector * 4.8
			animatePivotSmooth(m, 0.10, function(a)
				return startPivot + punchVec * (1 - (1 - a) * (1 - a))
			end, function()
				task.delay(0.15, function()
					if not m.Parent then return end
					animatePivotSmooth(m, 0.42, function(a)
						local bounce = (1 - a) + math.sin(a * math.pi * 2.5) * 0.12 * (1 - a)
						return startPivot + punchVec * math.max(0, bounce)
					end, function() if m.Parent then m:PivotTo(startPivot) end end)
				end)
			end)
		end
	elseif trapId == "FanFeathers" then
		spawnComicPopText(targetPos, "ПУХ!", Color3.fromRGB(245, 248, 255))
		if hasMesh then
			local m = trapMesh :: Model; local startPivot = m:GetPivot()
			animatePivotSmooth(m, 1.2, function(a)
				return startPivot * CFrame.Angles(0, math.sin(a * 48) * math.rad(7) * (1 - a), 0)
			end, function() if m.Parent then m:PivotTo(startPivot) end end)
		end
	elseif trapId == "MiniToys" then
		spawnComicPopText(targetPos, "ОП!", Color3.fromRGB(96, 165, 250))
		spawnShockRing(CFrame.new(anchorCF.Position + Vector3.new(0, 0.1, 0)), Color3.fromRGB(96, 165, 250), 0.5, 3.8, 0.3)
	elseif trapId == "IceStairs" then
		spawnComicPopText(targetPos, "СКОЛЬЗКО!", Color3.fromRGB(125, 211, 252))
		spawnShockRing(CFrame.new(anchorCF.Position + Vector3.new(0, 0.12, 0)), Color3.fromRGB(147, 224, 255), 0.8, 5.0, 0.35)
	elseif trapId == "MiniFirecrackers" then
		spawnComicPopText(targetPos, "БАБАХ!", Color3.fromRGB(251, 146, 60))
		for i = 0, 2 do
			task.delay(i * 0.14, function()
				local rnd = Vector3.new((math.random() - 0.5) * 1.8, 0.25, (math.random() - 0.5) * 1.8)
				spawnShockRing(CFrame.new(anchorCF.Position + rnd), Color3.fromRGB(255, 190, 50), 0.4, 3.6, 0.22)
			end)
		end
	elseif trapId == "SuperGlue" then
		spawnComicPopText(targetPos, "ПРИКЛЕИЛСЯ!", Color3.fromRGB(250, 204, 21))
		local goo = Instance.new("Part")
		goo.Name = "ClientGlueRing"; goo.Shape = Enum.PartType.Cylinder; goo.Size = Vector3.new(0.22, 0.6, 0.6)
		goo.CFrame = CFrame.new(targetPos.X, anchorCF.Position.Y + 0.12, targetPos.Z) * CFrame.Angles(0, 0, math.rad(90))
		goo.Color = Color3.fromRGB(250, 215, 60); goo.Material = Enum.Material.Glass; goo.Transparency = 0.25
		goo.Anchored = true; goo.CanCollide = false; goo.CanQuery = false; goo.CastShadow = false; goo.Parent = workspace
		TweenService:Create(goo, TweenInfo.new(0.25, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Size = Vector3.new(0.22, 3.6, 3.6) }):Play()
		task.delay(3.8, function()
			if goo.Parent then
				TweenService:Create(goo, TweenInfo.new(0.35), { Transparency = 1 }):Play()
				task.delay(0.4, function() if goo.Parent then goo:Destroy() end end)
			end
		end)
	elseif trapId == "DoorTorch" then
		spawnComicPopText(targetPos, "ГОРЯЧО!", Color3.fromRGB(255, 130, 40))
		local jet = Instance.new("Part")
		jet.Name = "ClientFlameJet"; jet.Shape = Enum.PartType.Ball; jet.Size = Vector3.new(0.6, 0.6, 1.0)
		jet.CFrame = anchorCF * CFrame.new(0, 2.2, -1.8); jet.Color = Color3.fromRGB(255, 150, 36)
		jet.Material = Enum.Material.Neon; jet.Transparency = 0.15
		jet.Anchored = true; jet.CanCollide = false; jet.CanQuery = false; jet.CastShadow = false; jet.Parent = workspace
		TweenService:Create(jet, TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = Vector3.new(2.2, 2.2, 4.6) }):Play()
		task.delay(0.22, function()
			if jet.Parent then
				TweenService:Create(jet, TweenInfo.new(0.38), { Size = Vector3.new(0.3, 0.3, 0.3), Transparency = 1 }):Play()
				task.delay(0.4, function() if jet.Parent then jet:Destroy() end end)
			end
		end)
	elseif trapId == "Nails" then
		spawnComicPopText(targetPos, "ОЙ!", Color3.fromRGB(226, 232, 240))
		spawnShockRing(CFrame.new(anchorCF.Position + Vector3.new(0, 0.1, 0)), Color3.fromRGB(226, 232, 240), 0.4, 2.8, 0.25)
	end
end

TrapEffect.OnClientEvent:Connect(function(payload)
	if typeof(payload) ~= "table" then return end
	if payload.kind == "AnimateTrap" then
		playSmoothTrapAnimation(payload.trapModel, tostring(payload.trapId or ""), payload.anchorCF or CFrame.new(), payload.targetPos or Vector3.zero, payload.victimChar)
	elseif payload.kind == "RagdollImpulse" then
		local char = player.Character
		local hrp = char and char:FindFirstChild("HumanoidRootPart")
		if hrp and hrp:IsA("BasePart") then
			if typeof(payload.velocity) == "Vector3" then hrp.AssemblyLinearVelocity = payload.velocity end
			if typeof(payload.spin) == "Vector3" then hrp.AssemblyAngularVelocity = payload.spin end
		end
	end
end)
