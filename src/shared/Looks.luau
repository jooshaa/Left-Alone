-- ReplicatedStorage/Shared/Looks
-- 1 bola, 2 jingalak o'g'ri, 3 shapkali o'g'ri.
-- Faqat tekshirilgan katalog turlari: Shirt 11, Pants 12, Face 18, Hair 41, Hat 8, Neck 43.

export type Look = {
	Shirt: number,
	Pants: number,
	Hair: string,
	Hat: string,
	Neck: string,
	Height: number,
	Width: number,
	Depth: number,
	Head: number,
	Proportion: number,
	BodyType: number,
	Skin: Color3,
	Torso: Color3,
	Face: number,
	Label: string,
	Pack: string,
}

local Looks = {
	{
		Shirt = 7162315077,
		Pants = 398634487,
		Hair = "7193386173",
		Hat = "",
		Neck = "",
		Height = 0.78,
		Width = 0.74,
		Depth = 0.74,
		Head = 1.06,
		Proportion = 0,
		BodyType = 0,
		Skin = Color3.fromRGB(255, 224, 196),
		Torso = Color3.fromRGB(176, 42, 48),
		Face = 494291269,
		Label = "мальчик",
		Pack = "Kid",
	},
	{
		Shirt = 6282081300,
		Pants = 382537569,
		Hair = "7193451306",
		Hat = "",
		Neck = "",
		Height = 1.08,
		Width = 1.02,
		Depth = 1,
		Head = 1,
		Proportion = 0.2,
		BodyType = 0,
		Skin = Color3.fromRGB(236, 196, 164),
		Torso = Color3.fromRGB(118, 76, 46),
		Face = 86487700,
		Label = "кудри",
		Pack = "ThiefBrown",
	},
	{
		Shirt = 416685661,
		Pants = 382537569,
		Hair = "",
		Hat = "73332281982351",
		Neck = "14927394937",
		Height = 0.96,
		Width = 1.14,
		Depth = 1.08,
		Head = 0.98,
		Proportion = 0.15,
		BodyType = 0,
		Skin = Color3.fromRGB(214, 168, 140),
		Torso = Color3.fromRGB(168, 168, 172),
		Face = 86487700,
		Label = "шапка",
		Pack = "ThiefGray",
	},
}

local SCALE = {
	Height = "BodyHeightScale",
	Width = "BodyWidthScale",
	Depth = "BodyDepthScale",
	Head = "HeadScale",
	Proportion = "BodyProportionScale",
	BodyType = "BodyTypeScale",
}

function Looks.get(index: number): Look
	local look = rawget(Looks, index)
	if typeof(look) == "table" then
		return look
	end
	return Looks[1]
end

function Looks.count(): number
	return 3
end

local function setScale(humanoid: Humanoid, name: string, value: number)
	local node = humanoid:FindFirstChild(name)
	if node and node:IsA("NumberValue") then
		node.Value = value
	end
end

local function paintColors(character: Model, look: Look)
	local colors = character:FindFirstChildOfClass("BodyColors")
	if not colors then
		colors = Instance.new("BodyColors")
		colors.Parent = character
	end
	colors.HeadColor3 = look.Skin
	colors.LeftArmColor3 = look.Skin
	colors.RightArmColor3 = look.Skin
	colors.LeftLegColor3 = look.Skin
	colors.RightLegColor3 = look.Skin
	colors.TorsoColor3 = look.Torso
end

local function insertAsset(parent: Instance, assetId: number)
	if assetId <= 0 then
		return
	end
	local InsertService = game:GetService("InsertService")
	local ok, container = pcall(function()
		return InsertService:LoadAsset(assetId)
	end)
	if not ok or typeof(container) ~= "Instance" then
		warn("[Looks] LoadAsset " .. tostring(assetId) .. " " .. tostring(container))
		return
	end
	for _, child in ipairs(container:GetChildren()) do
		child.Parent = parent
	end
	container:Destroy()
end

local function stampFace(character: Model, faceId: number)
	local head = character:FindFirstChild("Head")
	if not head or not head:IsA("BasePart") then
		return
	end
	local face = head:FindFirstChild("face")
	if not (face and face:IsA("Decal")) then
		face = head:FindFirstChildOfClass("Decal")
	end
	if face and face:IsA("Decal") then
		local tex = face.Texture
		if tex ~= "" and tex ~= "rbxasset://textures/face.png" then
			return
		end
	end
	insertAsset(head, faceId)
end

function Looks.paint(humanoid: Humanoid, index: number)
	local look = Looks.get(index)
	local character = humanoid.Parent
	if not character or not character:IsA("Model") then
		return look
	end
	setScale(humanoid, SCALE.Height, look.Height)
	setScale(humanoid, SCALE.Width, look.Width)
	setScale(humanoid, SCALE.Depth, look.Depth)
	setScale(humanoid, SCALE.Head, look.Head)
	setScale(humanoid, SCALE.Proportion, look.Proportion)
	setScale(humanoid, SCALE.BodyType, look.BodyType)
	paintColors(character, look)
	stampFace(character, look.Face)
	humanoid.DisplayName = look.Label
	character:SetAttribute("MotionPack", look.Pack)
	character:SetAttribute("LeftAloneLook", index)
	return look
end

function Looks.description(index: number): HumanoidDescription
	local look = Looks.get(index)
	local desc = Instance.new("HumanoidDescription")
	desc:SetAccessories({}, true)
	desc.Shirt = look.Shirt
	desc.Pants = look.Pants
	desc.GraphicTShirt = 0
	desc.Face = look.Face
	desc.Head = 0
	desc.Torso = 0
	desc.LeftArm = 0
	desc.RightArm = 0
	desc.LeftLeg = 0
	desc.RightLeg = 0
	desc.HairAccessory = look.Hair
	desc.HatAccessory = look.Hat
	desc.NeckAccessory = look.Neck
	desc.FaceAccessory = ""
	desc.ShouldersAccessory = ""
	desc.FrontAccessory = ""
	desc.BackAccessory = ""
	desc.WaistAccessory = ""
	desc.HeadColor = look.Skin
	desc.TorsoColor = look.Torso
	desc.LeftArmColor = look.Skin
	desc.RightArmColor = look.Skin
	desc.LeftLegColor = look.Skin
	desc.RightLegColor = look.Skin
	desc.HeightScale = look.Height
	desc.WidthScale = look.Width
	desc.DepthScale = look.Depth
	desc.HeadScale = look.Head
	desc.ProportionScale = look.Proportion
	desc.BodyTypeScale = look.BodyType
	return desc
end

local function stripForeign(character: Model)
	for _, child in ipairs(character:GetChildren()) do
		if child:IsA("Accessory") or child:IsA("Hat") or child:IsA("ShirtGraphic") then
			child:Destroy()
		end
	end
end

local function applyPieces(character: Model, look: Look)
	stripForeign(character)
	local oldShirt = character:FindFirstChildOfClass("Shirt")
	if oldShirt then
		oldShirt:Destroy()
	end
	local oldPants = character:FindFirstChildOfClass("Pants")
	if oldPants then
		oldPants:Destroy()
	end
	insertAsset(character, look.Shirt)
	insertAsset(character, look.Pants)
	local hairId = tonumber(look.Hair)
	if hairId then
		insertAsset(character, hairId)
	end
	local hatId = tonumber(look.Hat)
	if hatId then
		insertAsset(character, hatId)
	end
	local neckId = tonumber(look.Neck)
	if neckId then
		insertAsset(character, neckId)
	end
	insertAsset(character:FindFirstChild("Head") or character, look.Face)
	stampFace(character, look.Face)
	paintColors(character, look)
end

function Looks.apply(humanoid: Humanoid, index: number)
	local look = Looks.get(index)
	local character = humanoid.Parent
	local desc = Looks.description(index)

	local ok = pcall(function()
		humanoid:ApplyDescriptionAsync(desc)
	end)
	if not ok then
		ok = pcall(function()
			humanoid:ApplyDescription(desc)
		end)
	end
	if not ok then
		warn("[Looks] ApplyDescription failed, inserting pieces")
		if character and character:IsA("Model") then
			applyPieces(character, look)
		end
	elseif character and character:IsA("Model") then
		stampFace(character, look.Face)
		paintColors(character, look)
	end

	Looks.paint(humanoid, index)
	return look
end

return Looks
