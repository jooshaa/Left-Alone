-- ReplicatedStorage/Shared/MotionPacks
-- Rasmiy Roblox katalog yurishlari. O'yinchi va NPC bir xil IDni o'qiydi.

export type Pack = {
	Idle: number,
	Idle2: number,
	Walk: number,
	Run: number,
	Jump: number,
	Fall: number,
	Climb: number,
	Swim: number,
	SwimIdle: number,
}

local MotionPacks = {
	-- Bola: yengil, sakrab yuradigan qadam.
	Kid = {
		Idle = 742637544,
		Idle2 = 742638445,
		Walk = 742640026,
		Run = 742638842,
		Jump = 742637942,
		Fall = 742637151,
		Climb = 742636889,
		Swim = 742639220,
		SwimIdle = 742639812,
	},
	-- Jingalak o'g'ri: ishonchli, keng qadam.
	ThiefBrown = {
		Idle = 616136790,
		Idle2 = 616138447,
		Walk = 616146177,
		Run = 616140816,
		Jump = 616139451,
		Fall = 616134815,
		Climb = 616133594,
		Swim = 616143378,
		SwimIdle = 616144772,
	},
	-- Shapkali o'g'ri: og'irroq, keng yurish.
	ThiefGray = {
		Idle = 750781874,
		Idle2 = 750782770,
		Walk = 750785693,
		Run = 750783738,
		Jump = 750782230,
		Fall = 750780242,
		Climb = 750779899,
		Swim = 750784579,
		SwimIdle = 750785176,
	},
}

return MotionPacks
