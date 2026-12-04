# Left Alone! Graphics

## Current State

The winter house v1 is authored in Blender as a separate replacement candidate.
The visual target is the approved deep red-brick house concept with warm windows,
a snowy front garden, garage wing, and a lit side path. V5 is active in
the Left Alone Team Create editor. Local Studio `Place1` has a scaled, recolored,
collision-equipped candidate named `Workspace.LeftAloneHolidayHouse`.
A second layout, `Workspace.LeftAloneChaseLayoutV2`, is staged beside it. The
first manual test found the 60 × 70 stud interior too cramped for trap placement
during a chase. Eight interior wall intersections and six exterior side
segments in the v2 blockout now use edge-to-edge joins. The local blockout
has a playable attic, a continuous exterior shell at the original corners,
eight extra room connections, and ten furniture-cover previews.
The small winter house Blender source and GLB now have corrected garage, main
wall, and roof seams. The existing Studio import still uses the previous GLB.
The furnished candidate installed in Team Create is
`blender/left_alone_holiday_house_v5.blend`.
It follows the approved three-level composition in
`docs/concepts/holiday_house_interior_cutaway_v2.png` and uses the measured
stepped footprint under `docs/concepts/holiday_house_blueprint/`. The exterior
garden stair is on the right, as in the cutaway. Unsaved local Studio
`Place1` now contains `Workspace.LeftAloneHolidayHouseV5Test` with the
imported model, collision, restored materials, and a spawn in the front yard.
The previous Team Create house, slot folder, yard decoration and attic zone
are under `ServerStorage.LeftAloneHouseBeforeV5`.
The attic roof is visible from inside in the Team Create version.
Solo Studio play starts with a character and follows the normal shop-to-house round flow.
The Blender v7 review candidate implements the six ground-floor room sheets
of the approved blueprint PDF. The shell and upper floors use the v6
geometry. The new right-hand lounge arch joins the rear dining-side
circulation band. Team Create still uses v5.
V8 is the separate first-floor study measured against the frontal concept
crop. It has a shallower rebuilt ground plan, a new rear arcade, a garage
arch visible from the comparison camera, and two-stage stairs to the
existing 14-stud upper floor datum.
V9 assembles the V8 first floor with the furnished second-floor reference.
It includes paired indoor connections, four rear rooms, the gallery, and
the right-side balcony stair. V10 extends that scene with a furnished attic,
two interior stair connections, and a complete slate hip roof with front
and rear dormers. V11 finishes the assembled model's junctions, eaves,
garage and rear wing roofs, and supports beneath the upper projections.
V12 fits the interior walls to their ceilings on the assembled house.
Its Blender scene and GLB are ready for an isolated Studio import.
V13 adds a bathroom, guest room, linen room and winding front passage
upstairs. V14 carries that layout forward and adds two pass-through trunk
rooms and a winding front passage in the attic. Team Create uses V5.
V15 Workshop is a separate one-room review candidate based on V14. It
refines the garage workshop and clears the existing service doorway.
V16 Mudroom carries forward the approved V15 workshop and adds the room
finish for the ground-floor coat entry. V17 Foyer carries both rooms
forward, adds the main entrance hall finish, and clears the two upper
stair openings. V18 adds the kitchen finish. V19 adds the dining room
finish, restores the floor seam to the lounge, and finishes the rear
French door assembly. V20 finishes the fireplace lounge, garden
threshold, second floor and attic. V21 replaces the winding indoor
stairs with four straight flights. V22 is the first-floor reference review candidate.
It opens on a cutaway and also contains the full assembled house. V23 extends
the garden hall walls to the rear door and adds open side doors into the
kitchen and dining room in the existing V22 model.

## Implementation Notes

- Editable scene: `blender/left_alone_holiday_house_v1.blend`. Regenerate from
  the repository root with Blender in background mode and
  `-P blender/build_holiday_house.py`.
- Main shell: 16.8 m wide by 19.6 m deep, about 60 by 70 studs at 0.28 m/stud.
  The scale is a design target. Measure the imported shell and calibrate with
  the observed width before positioning it in Studio.
- Front faces negative Blender Y. The garage sits to the left of the front
  entrance. Front, service, rear, and garage-to-house openings are modeled.
  Opposite stairs at X ±6.54 m join the two walkable floors.
- `exports/left_alone_holiday_house_v1.glb` includes packed brick color and
  tangent-space normal textures. Visible meshes are grouped for export by
  material and spatial cell. Blender-only lighting stays in the source.
- Use separate Studio collision proxies for floors, walls, thresholds, and
  stair ramps. Keep decorative geometry noncollidable; the joined visual meshes
  span multiple components and should not own doorway or stair collision.

- Studio transfer: copy `Workspace.LeftAloneHolidayHouse` as a unit. It owns
  its anchored visuals, invisible `Collision` proxies, and `Windows and Lanterns`
  point lights. Global Lighting values are separate: ClockTime 18.75,
  Brightness 2, ExposureCompensation 0.05, Ambient (78, 85, 118),
  OutdoorAmbient (95, 108, 146).

- Run `tools/studio/build_house_chase_layout.luau` in an unpublished test
  place's Edit DataModel to rebuild v2. It creates a 108 × 120 stud footprint,
  two indoor ramps, a garden balcony ramp, and 14 placeholder trap markers.
  The script adds a test spawn and disables the original root-level spawn.
  Crosswalls and side walls stop at adjoining faces to avoid overlapping
  coplanar surfaces. Layout point lights use brightness 0.78 and range 30.

- After building v2, run `tools/studio/extend_house_chase_attic.luau` in the
  same Edit DataModel. It adds the attic and finishes the blockout corners and
  the lower-to-upper exterior seam.

- Furnished cutaway art direction for the 108 × 120 stud blockout:
  ground floor foyer, living room with fireplace, dining room, kitchen,
  mudroom and garage workshop; upstairs blue and green bedrooms,
  playroom and library; 76 × 96 stud attic with storage and hobby area.
  Match the actual stair openings and balcony to the Studio blockout.
  Keep main passages 10–12 studs clear of furniture and leave turn space
  beside the placement markers. Dimensions and routes come from the blockout.

- After adding the attic, run `tools/studio/add_house_chase_shortcuts.luau`
  to add eight 10-stud links and ten two-sided hiding spots to the blockout.

- The furnished 108 × 120 stud house is
  `blender/left_alone_holiday_house_v2.blend` and
  `exports/left_alone_holiday_house_v2.glb`. Rebuild with
  `blender/build_holiday_house_v2.py` using its versioned layout JSON
  captured from local `Place1`. Blender Z-up, entrance faces negative Y,
  0.28 m per stud. Visual mesh collections correspond to the separate floors,
  facade, joinery, roof, and yard. Retain blockout-derived Roblox collision
  proxies and stage the GLB independently before updating the live game.

- `blender/build_holiday_house_v3.py` builds the detailed art pass using the
  v2 layout and exports `left_alone_holiday_house_v3.blend` and GLB. V2 can
  still be rebuilt separately. V3 retains 0.28 m per stud and the same wall,
  room, stair, and hideout coordinates. Seven packed textures are included.

- `blender/build_holiday_house_v4.py` builds the facade and interior pass
  on the measured layout. Each clear opening remains connected to the
  blockout route. The transparent panes are single surfaces, separate from
  frames. The GLB uses alpha blending for the new glass. Check visual
  materials and lighting separately when staging the Roblox import.

- Rebuild v5 with `blender --background --factory-startup -P blender/build_holiday_house_v5.py`.
  The principal footprint is 108 × 120 studs at 0.28 m/stud. Street is
  negative Y. The garage front is at Y −45, the outer wings at −52, and the
  projecting hall at −60. The rear wings end at +54 and the center at +60.
  The source scene is assembled. The exploded render is generated after the
  source and GLB are saved.
- V5 uses the cutaway's room placement and stair positions. The foyer double
  stairs are centered at X ±17, the loft stairs at X ±30, and the exterior
  stair lands along the eastern path at X 62.3. The four rear upper rooms
  share a front gallery and six openings through room dividers. Existing
  Studio blockout collision was authored for a different layout. Use the
  v5 playtest helpers for this model's own floors, walls and stairs.
- In the local test place, import the v5 GLB with Add to Workspace enabled
  and Upload to Roblox disabled. From the repo root, run Blender in
  background mode on `blender/left_alone_holiday_house_v5.blend` with
  `-P tools/studio/export_house_v5_playtest.py`. Pass the decoded
  `/tmp/left-alone-v5-playtest.json` table to
  `tools/studio/stage_house_v5_playtest.luau` in the Edit DataModel.
  The helper identifies the import by mesh names and counts, calibrates
  scale and orientation, and stages it separately from both earlier layouts.
  It restores solid colors and glass opacity from the GLB and checks that
  textured parts received texture IDs.
- Team Create avatar setup uses `ReplicatedStorage.Shared.Looks` and
  `ServerScriptService.Core.OutfitService`. If the HUD advances over a
  gray view, check player character creation and the client camera target.
- Rebuild the ground-floor art pass using
  `blender --background --factory-startup -P blender/build_holiday_house_v6.py`.
  The supplied ground-floor close-up is the reference for the workshop,
  mudroom, double-stair foyer, kitchen, dining room and fireplace lounge.
  Blender exports the complete assembled house. The floor cutaway is
  rendered after save and export, and temporarily removes its ceiling.
- Rebuild the six ground-floor room sheets with Blender in background mode
  using `-P blender/build_holiday_house_v7.py`. It composes the v6 pass and
  a ground-floor refinement. Source basis: the seven-sheet
  `Left-Alone-ground-floor-blueprints.pdf` and the supplied ground-floor
  close-up of `docs/concepts/holiday_house_interior_cutaway_v2.png`.
  The principal 108 × 120 stud footprint is 30.24 × 33.60 m. Negative Y
  faces the street. The room renders are at player height. The separate
  section view omits the ceiling and upper floors for inspection.
- Rebuild targeted Studio collision before testing v7. The 7.7-stud right
  lounge opening is centered at (X 46.6, Y 9) in Blender plan coordinates,
  next to the existing left opening. The garage route goes around the end
  of the workbench screen, and both garden door leaves are fixed partially
  open in the GLB. Roblox collision should use separate floor, wall, stair
  and furnishing proxies. Decorative meshes should use no collision.
- Rebuild v8 with Blender in background mode and
  `-P blender/build_holiday_house_v8.py`. It reads v7 as a palette and
  furniture library and constructs its own room geometry. The reference
  is the seven-sheet `Left-Alone-ground-floor-blueprints.pdf` and its
  1710 × 598 source crop. The comparison camera uses a 58 mm lens at
  (0, −230, 115) looking at (0, 0, 8), all positions in studs. The
  principal facade is 121 studs wide and 91 studs deep. The garage extends
  24 more studs left. Scale is 0.28 m per stud, and the street faces
  negative Y. The visible stair flights end at Z 9.95, continuing to Z 14
  in the assembled asset. Use separate collision proxies if staged.
- Rebuild the combined V9 with Blender in background mode and
  `-P blender/build_holiday_house_v9.py`. The second-floor source is
  `Left-Alone-second-floor-reference.pdf`, with the split cutaway crop
  captured 2026-11-30 at 01:57. Second-floor walking level is Z 14 studs.
  Upper overview camera: 54 mm at (7.5, −205, 117) looking at
  (7.5, 32.5, 17.2). The photographed gallery deck is about
  139.3 × 46.85 studs before the balcony, or 39.0 × 13.12 m at 0.28 m/stud.
  The exterior shell extends the closure to the V8 stepped façade.
- The V9 lower flights remain at X −21.2 and +21.2. Each meets a crossover
  at Z 9.95 and Y 20.55–27.74, then turns toward the rooms on a seven-tread
  flight at X −48 or +54.1. The top lands on the gallery at Y 36.3.
  Rebuild stair, aperture and balcony collision proxies for Studio using
  these coordinates. The glazed side door is a separate mesh collection.
- Rebuild V10 with Blender in background mode and
  `-P blender/build_holiday_house_v10.py`. It reads the V9 .blend and uses
  the six-sheet `Left-Alone-third-floor-reference.pdf`. The attic deck
  is Z 27.78 studs. From the second floor at Z 14, the lower flights
  start at X ±17.2 and Y 11.44, turn at X ±43.5 and Z 21.28, and reach
  the deck at Y −6.05. The two rectangular openings span X ±3.95 studs
  around each stair center and Y −6.05 to 7.945. Step rise reaches
  0.65 studs and the shortest step run is 1.391 studs.
- V10 reuses the V8 geometry and export helpers in
  `blender/holiday_house_geometry.py`. Positive Y faces the rear
  dormer. Slate and fir share the analytically clipped roof footprint
  with separate top and underside faces. The illustrated section has
  a retained slate strip and fill for the stairwells in the disabled
  `III Section detail` collection. The editable scene and GLB use the
  assembled roof. Pendant lights are Blender scene lights.
- Rebuild V11 from the saved V10 with Blender in background mode and
  `-P blender/build_holiday_house_v11.py`. The roof drip edge runs along
  a 142.61 × 88.81 stud plan (39.93 × 24.87 m at 0.28 m/stud). The
  entrance faces negative Y. V11 extends the brick fascia between Z 13.45
  and Z 14, fits the attic wall to the roof underside, and adds separate
  shed roofs over the lower projections. New geometry is grouped under
  `Facade and wall junctions`, `Main roof eave joinery`,
  `Garage, rear and side roofs`, and `Joined upper decks`.
- When staging the assembled house, rebuild collision proxies for the
  joined decks, the four rear piers and each exterior route as
  well as the previously documented stair openings. The GLB carries
  visual batches and packed textures. Restore local lights during staging.
- Rebuild V12 from the saved V11 with Blender in background mode and
  `-P blender/build_holiday_house_v12.py`. The first-floor ceiling
  underside is Z 13.22 studs. Its layout follows the lower walls and
  keeps the six existing stair shaft rectangles. The lower approach
  ceiling ends at Y 13.73 in both stair slots. Upper walls at the three
  room arches meet the second-floor ceiling underside at Z 27.10.
  The coat-niche wall extends along the edge of the left crossover to
  Z 14.02. Both crossover centerlines remain open at Y 24.

- Rebuild V13 from V12 with `-P blender/build_holiday_house_v13.py`, then
  rebuild V14 from V13 with `-P blender/build_holiday_house_v14.py`.
  V13 adds `II Front rooms and winding passage` at Z 14 studs with
  7-stud door openings and three sightline turns. Railings, rear rooms and
  the gallery keep their existing plan. The right turn wall sits at X 38.8
  to clear the attic shaft. V14 adds `III Front trunk rooms and winding
  passage` at Z 27.78 studs. The pine walls follow the front roof lining
  and the central cabinet blocks the straight line between stair landings.
  Facade-facing window casing and review lights are Blender details.
  Use separate Studio wall, floor, stair, and furnishing collision proxies.
  The checked GLBs and shape reports are under `exports/`.

- Rebuild the V15 room review with `-P blender/build_holiday_house_v15_workshop.py`.
  It reads V14 and stages the garage workshop in a new assembled Blender file.
  Its added mesh details are grouped under `01 Workshop` →
  `V15 Workshop woodworking details`. The service door opening and indoor
  arch remain at their V14 coordinates.

- Rebuild V16 with `-P blender/build_holiday_house_v16_mudroom.py`. It
  reads the assembled V15 scene and adds the finishes under `02 Mudroom` →
  `V16 Mudroom fitted joinery and accessories`. Keep the kitchen bypass
  beside the bench and the thresholds of the garage and hall arches clear.
  Small accessories and wall trim are visual layers. Use the structural
  walls and furniture bodies for Studio collision.

- Rebuild V17 with `-P blender/build_holiday_house_v17_foyer.py`. The
  script reads the assembled V16 scene, finishes `03 Entrance hall`,
  and cuts the underside boards around the existing two upper stair
  shafts. The soffits are in `Facade and wall junctions`. Keep their
  openings aligned with the `V12 FIRST_STAIR_SHAFTS` coordinates.

- Rebuild V18 with `-P blender/build_holiday_house_v18_kitchen.py`.
  The script reads V17 and finishes `04 Kitchen`. The island and stools
  retain their positions. Counter accessories, tile and lamp diffusers
  are visual layers, with separate cabinet and island collision planned
  for Studio.

- Rebuild V19 with `-P blender/build_holiday_house_v19_dining.py`. It
  reads V18 and finishes `05 Dining`. The location of `Tongue and groove
  main floor.002` must stay at the authored origin to join the rear
  room floor at Y = 33.8 studs. Keep the rear doors' narrow stiles with
  their leaves in Studio and use a separate floor collider at the
  threshold.

- Rebuild V20 with `-P blender/build_holiday_house_v20_interiors.py`.
  The script adds the remaining interior details to V19 and preserves
  the source architecture. To generate the review frames, run the same
  script with `-- --render` after a successful build. The GLB is the
  geometry and material transfer. Recreate the local lights in Studio
  around the existing furniture collider layout.

- Rebuild V21 with `-P blender/build_holiday_house_v21_straight_stairs.py`.
  The ground-floor flights run through the original left and right hall
  stair entries to the second floor. The attic flights begin at the
  original upper gallery approaches and continue straight to their new
  landings. Use the V21 floor holes and railing bounds when matching
  the stair and deck collision proxies in Studio.

- Rebuild V22 with `blender -b -P blender/build_holiday_house_v22_reference_floor.py`.
  It uses the assembled V21 and saves the reference review and the full house
  in separate Blender scenes. The first-floor cutaway uses a Y = 20.58 stud
  section through copies of the visible stairs. Ground-floor room assets
  are shared between the scenes. Use the assembled scene for traversal.

- Rebuild V23 with `blender -b -P blender/build_holiday_house_v23_garden_hall.py`.
  The continuous garden hall walls run at X ±8.65 studs to Y 56.50.
  The 8.45-stud side openings have pivoted door leaves in an open review
  pose. The existing kitchen tiles end under the west wall and meet the
  hall at the door threshold.

## Audit Log

### 2026-11-29 — Winter house Blender v1

- **Scope:** Added the Christmas house exterior, snowy yard, and two-floor
  circulation candidate for Left Alone!
- **Implementation:** `blender/build_holiday_house.py` builds the BLEND,
  GLB, mesh report, and four views. Added textured masonry, slate courses,
  portico, garage, window joinery, paths and holiday foliage.
- **Verification:** Blender geometry checks require finite vertices, positive
  polygon area and nonzero edge lengths. Front, right-front, left-front and
  rear images were rendered and reviewed. Blender ray casts passed through the
  front, side, rear, both garage connections and both stair openings.
  The GLB contains 154 meshes, 124,310 triangles (maximum 9,468 per mesh),
  and two embedded textures. It is 4,410,560 bytes.
  SHA-256: `db93f6174a4f860f4965fc69de2481b8eb9b6dfbe9976149ac9fd5a55020c0e5`.
- **Performance:** Not measured.
- **Limitations:** The image is an art reference. Minor facade, snow and
  foliage shapes differ. The interior has basic furniture and partitions.
  Studio scale, collision and chase balance are unverified.
- **Next:** Import into a separate test place, calibrate scale, build collision
  proxies, and test 1 defender versus 4 thieves.

### 2026-11-29 — Local Studio house setup

- **Scope:** Local unsaved `Place1`, imported winter house and test spawn.
- **Implementation:** Scaled the imported model by 3.5714286. Recolored 154
  anchored visual meshes by source material, disabled their collision, built
  176 collision proxies from the source geometry, and added 15 warm lights.
  Set evening Lighting and moved the test spawn to the front path.
- **Verification:** Captured the evening exterior in Studio. Ray checks
  cleared five doorways and both stair openings. In Play, spawn worked and
  PathfindingService returned Success for the front entry, both stairs, and
  the route from the yard through the garage to the house.
- **Performance:** Not measured.
- **Limitations:** Studio requires the initial Save to File dialog for Place1.
  Manual chase and mobile FPS remain untested. Global Lighting and spawn
  must be applied separately if the house is moved to another place.
- **Next:** Save Place1 locally, test actual gameplay and mobile FPS, then
  transfer the model after map alignment and spawn review.

### 2026-11-29 — Chase layout v2 blockout

- **Scope:** Added a standalone chase blockout in local `Place1` at X=260.
  The previous winter house remains available for comparison.
- **Implementation:** `tools/studio/build_house_chase_layout.luau` creates
  108 × 120 stud floors, 12-stud-wide routes between floors, alternating
  doorways, side yard paths, and 14 visible trap placement markers.
- **Verification:** Captured the layout in Studio and checked Play Mode spawn.
  A 5-stud-high, 1.5-stud-radius pathfinding agent with jumping disabled used
  all three ramps directly (40, 40, and 26 studs respectively). The foyer to
  rear hall route measured 114 studs and the side-to-rear yard route 176.
- **Performance:** Not measured.
- **Limitations:** Primitives are a playable layout preview; traps are
  markers only. Multiplayer pursuit balance and mobile performance are untested.
- **Next:** Run one defender versus four thieves on this layout and compare
  placement opportunities and escape routes before rebuilding the facade.

### 2026-11-29 — Blockout wall seams and lighting

- **Scope:** Local `Place1`, `LeftAloneChaseLayoutV2.Architecture`.
- **Implementation:** Split eight overlapping crosswall joints at X=241/279
  and trimmed six exterior side segments to Z ±59.5. Reduced ten layout
  PointLights to brightness 0.78 and range 30. Updated the blockout script.
- **Verification:** Studio capture showed the upper hall after light adjustment.
  Checked all pairs of 54 wall segments for volume overlap. None were found.
  All three stair routes still passed jump-disabled pathfinding.
- **Performance:** Not measured.
- **Limitations:** Checked the blockout walls; the final Blender shell and
  interior materials are pending.
- **Next:** Build the final facade and interior modules around the tested
  footprint, keeping visible joins and collision proxies separate.

### 2026-11-29 — Playable attic and exterior seams

- **Scope:** Local `Place1`, `LeftAloneChaseLayoutV2` only.
- **Implementation:** `tools/studio/extend_house_chase_attic.luau` adds a
  76 × 96 stud attic, two 10-stud-wide ramps, storage partitions, guardrails,
  and six markers (20 total). Extended front/rear corners by 0.5 stud and
  closed the 0.5-stud horizontal band on nine lower exterior segments.
- **Verification:** Captured attic and shell in Studio. Twelve corner/band
  ray probes hit the exterior. Play Mode pathfinding with jumping disabled
  confirmed routes up both attic ramps and between both landings.
- **Performance:** Not measured.
- **Limitations:** First house remains a reference. The updated blockout
  still awaits the final roof and Blender finishing, plus a 1v4 playtest.
- **Next:** Compare attic and yard escape routes in pursuit before committing
  the final roof, floor materials, and trap locations.

### 2026-11-29 — Brick garage and roof z-fighting

- **Scope:** Original 60 × 70 stud winter house Blender source and GLB.
- **Implementation:** In `blender/build_holiday_house.py`, shortened the
  garage west wall to 6.83 m and the main side walls to 19.3 m. Rebuilt garage
  front and rear spans at 6.65 m, aligned brick UVs in world space, and fit
  adjacent slate courses edge-to-edge with 0.09 m clearance at ridge courses.
- **Verification:** Comparison of coplanar face pairs on the selected wall and
  slate modules found 317 overlaps before and zero after. Reviewed the garage
  render and reimported the GLB: 154 meshes, 124,310 triangles, two brick maps,
  and seven clear geometry probes. GLB: 4,410,548 bytes.
  SHA-256: `0a1916bcf7a152169dc1d76bf8b7fb5118e8ec2fb7dd480b8018f06b7b7c7cbe`.
- **Performance:** Not measured.
- **Limitations:** The corrected GLB has yet to be swapped into Studio and
  checked from the reported play camera angle.
- **Next:** Reimport the corrected visual mesh and check the west garage
  corner while moving the play camera along the exterior.

### 2026-11-29 — Furnished chase-house cutaway

- **Scope:** Visual reference for exterior character and three furnished levels.
- **Implementation:** Generated the concept with ImageGen and saved it to
  `docs/concepts/holiday_house_interior_cutaway.png`.
- **Verification:** Reviewed the visible floor count, room identities, garage
  and attic access against the layout brief.
- **Performance:** Not measured.
- **Limitations:** The cutaway is illustrative. Exact stair and balcony
  positions come from the playable blockout. Studio and Blender scenes were
  not modified.
- **Next:** Lay out the furnished modules over the blockout dimensions and
  retain tested escape routes.

### 2026-11-29 — Room shortcuts and hiding cover

- **Scope:** Local `Place1`, `LeftAloneChaseLayoutV2`.
- **Implementation:** `tools/studio/add_house_chase_shortcuts.luau` cuts eight
  10-stud passages through West/East rooms partitions and adds ten physical
  L-shaped cover pieces across both main levels and the attic.
- **Verification:** Captured the upstairs shortcut. Play Mode ray probes
  cleared all eight openings, confirmed direct cover from the front and two
  clear directions at each nook, and all five stair paths succeeded.
- **Performance:** Not measured.
- **Limitations:** Cover is blockout furniture. Human playtest and timed
  1v4 balance are pending.
- **Next:** Playtest hiding and room transitions, then match the tested cover
  and clearances in the furnished model.

### 2026-11-29 — Furnished larger winter house Blender v2

- **Scope:** New standalone Blender scene and GLB for the 108 × 120 stud
  house, 76 × 96 stud attic, garage wing, garden, fence, and winter street.
- **Implementation:** `blender/build_holiday_house_v2.py` reads
  `blender/holiday_house_v2_layout.json`. Added distinct furnished rooms,
  five stairs, warm architectural lights, window and garage joinery,
  perimeter routes, trees, and a rear pergola. Window grids use horizontal
  bars segmented at mullions. Export batches evaluated geometry by floor,
  material and spatial cell. Simplified small snow and bulb meshes.
- **Verification:** Rendered front, rear, both three-quarter views and the
  furnished cutaway. Audited 6,924 faces on selected facade, window, roof
  course and path objects with zero overlapping same-facing coplanar pairs.
  Clear centerline probes at eight room links and six shell openings.
  Counted 20 steps on each of five stairs. Reimported 272 meshes, 196,408
  triangles, max 9,288 per mesh, and two packed brick textures. GLB size
  9,321,008 bytes. SHA-256
  `2480de5da8fa3364d670b423fb7ad540e958b45b44f59dad0eed24e9c029239d`.
- **Performance:** Not measured.
- **Limitations:** The furnished scene approximates the approved art, with
  simplified silhouettes and props. Collision, camera and mobile performance
  of the exported visuals are not verified in Studio.
- **Next:** Import the v2 visuals into the separate test place, align to the
  blockout, then playtest with the existing collision and trap marker layout.

### 2026-11-29 — Winter house v3 reference art pass

- **Scope:** Standalone Blender v3 house, ground-floor interiors, and winter
  street set. Roblox scenes were not modified.
- **Implementation:** `blender/build_holiday_house_v3.py` reuses the
  measured v2 structure. Added central gable, entrance garland, textured
  slate, oak, tartan, carpet and checker tile, wainscot, lamp and fireplace
  accents, neighboring houses, plowed snow banks, and street lamps.
- **Verification:** Captured exterior, exploded cutaway, living room, and
  kitchen. Audited 6,876 selected structural faces with zero matching
  same-facing overlaps. All eight room-link and six exterior centerline
  probes cleared. Five stairs have 20 treads each. Validated 306 GLB
  meshes, 228,052 triangles, largest 9,288, and seven packed images.
  GLB: 11,385,856 bytes. SHA-256
  `ff8c79ebd7f83cc37a3bc66d66284093df58ed39bf71e02a47caaae6d3c10171`.
- **Performance:** Not measured.
- **Limitations:** Stylized geometry and simplified props differ from the
  illustrative cutaway. Mobile performance and avatar clearances after
  import have yet to be tested.
- **Next:** Stage this visual set in the local test scene and repeat
  camera, collision, and mobile checks.

### 2026-11-29 — Winter house v4 facade and room finish

- **Scope:** Editable Blender v4 scene, GLB, and render set. Added projecting
  masonry bays, stone corners, roof caps, arch geometry, windows, lamps,
  curtains, bedside cabinets, and small room and yard dressing.
- **Implementation:** `blender/build_holiday_house_v4.py` builds on the
  v3 material pass. Two wings project 1.27 m from the base front wall. Replaced
  46 opaque pane boxes with single-sheet glazing and built 14 interior
  openings with curved casing, spandrels, and separate jambs.
- **Verification:** Audited 6,762 selected structural faces with zero
  overlapping same-facing coplanar pairs. Checked 24 width rays in eight
  shortcuts, four attic arches, six shell openings, and five stair assemblies.
  Rendered exterior, cutaway, living room, kitchen and arches. Reimport
  confirmed 347 meshes and 285,556 triangles. Maximum mesh 9,288 triangles.
  GLB contains seven packed images and an alpha-blended glass material.
  GLB: 14,110,188 bytes. SHA-256
  `b33ba45c6632ee0fc37f29c0023644fda458d3505b3dc6596163a80b6abda114`.
- **Performance:** Not measured.
- **Limitations:** Furniture and room lighting still have stylized detail.
  Roblox look, glass sorting, collision, and mobile performance are untested.
- **Next:** Stage the visuals in a separate Studio test place and compare
  exterior window views and chase-camera behavior against this render set.

### 2026-11-29 — Stepped-house modeling reference

- **Scope:** Reference drawings only. Blender and Studio scene geometry
  were not changed.
- **Implementation:** Added `floor_plans.png`, `elevations.png`,
  `massing.png`, and shared `geometry.json` under
  `docs/concepts/holiday_house_blueprint/`. Corrected the earlier recessed
  center interpretation using the close-up cutaway. The center projects
  8 studs from the front wings and 6 from the rear wings. The garage front
  is a further 7 studs back from the front wings. Two entry treads are shown
  separately from the horizontal footprint steps.
- **Verification:** Inspected all drawing sheets and checked the shared
  108 × 120 stud outline, the stepped wall depths, eight retained room
  openings, garage-to-mudroom connection, and ten retained cover positions
  against the source layout.
- **Performance:** Not measured.
- **Limitations:** Step depths, rear openings, terrace and roof intersections
  are working design decisions based on the cutaway and tested layout.
  Future geometry and avatar clearance remain untested.
- **Next:** Build the house envelope to the coordinate sheet, compare the
  front and rear silhouettes, then apply the render materials and dressing.

### 2026-11-29 — Three-level winter house Blender v5

- **Scope:** Standalone Blender scene, GLB, mesh report, and seven review renders.
  The approved house cutaway supplies the room layout and exterior composition.
- **Implementation:** `blender/build_holiday_house_v5.py` builds the stepped
  masonry envelope, paired dormers, arched openings, clear glazing, furnished
  rooms, five stair flights, and winter street. The facade and garage wall
  courses use butt joints. The gallery slab and wall bands have different
  surface heights at their intersection. Small beveled details use one segment.
- **Verification:** 81 clear ray probes across 27 openings and 20 overhead
  samples across five flights. No overlapping same-facing coplanar pairs
  among 1,128 selected wall, floor and roof faces. Blender GLB reimport
  confirmed 354 meshes, 252,138 triangles, maximum 9,284 per mesh, eight
  embedded images, and alpha-blended glazing. GLB: 12,578,412 bytes.
  SHA-256 `97295e79e298c84d42efae7353ac304e9fae526357868edb008681405dd32ec6`.
- **Performance:** Not measured.
- **Limitations:** Furniture, materials and lighting are simplified relative
  to the illustration. Studio collision, night lighting, mobile rendering
  and chase balance are pending.
- **Next:** Stage v5 in a separate Studio place, fit collision to the new
  layout, and test escape routes and trap placement in a 1v4 round.

### 2026-11-29 — V5 Studio walkthrough preparation

- **Scope:** Local test-place staging tools for the v5 winter house.
- **Implementation:** `tools/studio/export_house_v5_playtest.py` derives
  314 boxes, five ramps and 63 preview lights from the authored layout.
  `tools/studio/stage_house_v5_playtest.luau` calibrates the local import
  from GLB landmarks, anchors its meshes, and prepares collision and a
  front-yard spawn at the v5 staging area near world X 620.
- **Verification:** Ran 101 ray probes in Place1 Edit against 329 temporary
  collision parts. All 81 doorway samples and all 20 ramp samples passed.
  Removed the temporary instance. The staging script loaded and reported
  that the v5 mesh was still pending.
- **Performance:** Not measured.
- **Limitations:** Combined mesh alignment, imported materials, runtime
  movement and multiplayer balance still require the actual GLB import.
- **Next:** Complete the local GLB import, run staging, and walk the routes
  as a Roblox avatar.

### 2026-11-29 — V5 staged in local Place1

- **Scope:** Local Studio `Place1`, model `Workspace.LeftAloneHolidayHouseV5Test`.
- **Implementation:** The importer placed the 354 meshes under `Scene` in
  Edit. Staging corrected scale by 3.571428, placed the house at
  (620, 0.35, 0), and added 329 collision parts and 63 local lights.
  The front-yard spawn is at (620, 0.77, 84). Extended the export and stage
  helpers to restore 296 solid colors and 14 transparent glass meshes.
- **Verification:** All 24 calibration landmarks aligned within 0.001 stud.
  All 58 textured meshes have their expected color texture references and
  all 354 meshes matched their GLB materials. Reviewed the restored exterior
  with a Studio capture. The test player spawned in the front yard. With
  jumping disabled, pathfinding passed the front entrance and all five
  stair flights.
- **Performance:** Not measured.
- **Limitations:** The place is unsaved and local. Human chase balance and
  mobile performance remain untested.
- **Next:** Walk the rooms and escapes with the player camera, save the test
  place locally, and set up a five-minute 1v4 test.

### 2026-11-29 — V5 replaces the house in Left Alone Team Create

- **Scope:** Left Alone `placeId 110357968543226`, Edit. House, adjacent yard
  dressing, the house spawn markers, trap slots, and escape goal.
- **Implementation:** Transferred 354 existing mesh references and their
  appearance from Place1. `tools/studio/install_house_v5.luau` installed them
  at (0, 1.65, -22) as `Workspace.Map.McCallisterHouse`, with 329 collision
  parts and 63 lights. Preserved the lobby, shops and thief van. Migrated
  72 typed trap slots, the defender spawn and four existing entry IDs.
  The former basement and chimney choices lead to the side and rear doors.
  The escape trigger now marks the rear-yard refuge.
- **Verification:** Captured the house and lobby in Studio. Server Play
  pathfinding with jumping disabled passed all four entries, all five
  stairs, the route to the rear refuge, and the lobby-to-porch route.
  All 64 floor, doorway and stair trap markers had collision beneath them.
  A solo round entered Prep at the shop, teleported the defender to the v5
  foyer for Invasion, and reached End when the player walked into the refuge.
- **Performance:** Not measured.
- **Limitations:** Only the Team Create edit was updated. The Roblox release
  and human multiplayer balance were not tested.
- **Next:** Play a full 1v4 round on the new map and profile on mobile.

### 2026-11-29 — Attic roof interior rendering

- **Scope:** Five slate roof meshes in `Workspace.Map.McCallisterHouse.House visuals`.
- **Implementation:** Set `MeshPart.DoubleSided` to true for the
  `House shell Hand-laid slate courses` meshes. Preserved the setting in
  `tools/studio/stage_house_v5_playtest.luau` and
  `tools/studio/install_house_v5.luau`.
- **Verification:** Before-and-after Studio captures from inside the attic
  show the sky replaced by the slate roof beneath the ridge.
- **Performance:** Not measured.
- **Limitations:** The interior uses the slate underside material. Wood
  lining and attic finishing remain future art work.
- **Next:** Review attic finish when work resumes.

### 2026-11-30 — Studio gray screen during round startup

- **Scope:** Left Alone Team Create avatar setup, local character animations,
  and the outfit selector's status text.
- **Implementation:** Corrected `ShouldersAccessory` in
  `ReplicatedStorage.Shared.Looks`. The failed description used to stop
  the custom spawn while `CharacterAutoLoads` was disabled. Fixed the
  `CharacterMotion` statement error and removed the Rojo instruction from
  `LookPreview`. Mirrored the three scripts and their `MotionPacks`
  dependency under `src/shared/` and `src/client/`.
- **Verification:** Reproduced a running Prep phase with no character.
  After the fix, all three descriptions constructed, the camera followed
  the spawned defender in the shop, Invasion moved the defender into the
  v5 house, and changing to look 3 restored the character at its location.
  A fresh Play also loaded the corrected `CharacterMotion` without the
  ambiguous-statement error.
- **Performance:** Not measured.
- **Limitations:** Tested one local Studio player.
- **Next:** Include initial spawn and outfit switching in the multiplayer test.

### 2026-11-30 — Ground-floor furnishings Blender v6

- **Scope:** Ground-floor interior art only. Existing silhouette, openings,
  stairs and upper floors provide the base for this revision.
- **Implementation:** `blender/build_holiday_house_v6.py` adds interior
  plaster and a painted ceiling, refined foyer stairs and arch molding,
  a pedestal table and patterned rugs, workshop bench hardware and
  tiles, coat storage, sage kitchen and fixtures, dining drapery and
  hutch, rear glazed leaves and a dressed mantel. Saved
  `blender/left_alone_holiday_house_v6.blend` and
  `exports/left_alone_holiday_house_v6.glb`.
- **Verification:** Rendered the ground-floor cutaway and six room views.
  All 81 opening rays and all five stair checks passed. The overlap audit
  passed for 1,128 selected structural faces. Matched 295 non-ground-floor
  GLB meshes to v5 by triangle positions and material name. Blender reimport
  confirmed 407 meshes, 280,570 triangles, 9,284 maximum per mesh, and 10
  embedded images. The GLB is 14,154,596 bytes, SHA-256
  `9149b49507a1edae04d643fd7e80d31d955e17452f2d786260adaacf81567a3d`.
- **Performance:** Not measured.
- **Limitations:** Furnishings and unseen surfaces are interpreted from the
  illustration. Studio material appearance and furniture collision were
  not tested in this pass.
- **Next:** Review the first-floor renders before the upper-floor pass.
  When staging v6, align new furnishing proxies with the preview and
  playtest the preserved routes.

### 2026-11-30 — Blueprint room reconstruction Blender v7

- **Scope:** First-floor garage workshop, mudroom, foyer, kitchen, dining
  room and fireplace lounge. Added a new editable v7 and GLB candidate.
- **Implementation:** `blender/build_holiday_house_v7.py` adds a supported
  workshop tool wall, tiled floor, arched coat niche, continuous stair
  runners, turned ivory balusters, paneled wall trim, loaded kitchen
  shelves, porcelain dining hutch, angled French leaves, and a freestanding
  bookcase between the two lounge arches. The sofa faces the coffee table
  and fireplace. Saved `blender/left_alone_holiday_house_v7.blend` and
  `exports/left_alone_holiday_house_v7.glb`.
- **Verification:** Captured six room views, a first-floor section, and four
  exterior angles for comparison. All 90 doorway rays and 20 extended
  route rays passed. Checked all five stair flights and 1,128 selected walls,
  floor and roof faces for coplanar overlap. Matched 5,175 source meshes
  outside the ground floor to v6 by transform, vertices, face topology and
  material. The GLB reimport contains 426 meshes, 318,898 triangles, at
  most 9,284 per mesh, and 10 embedded images. GLB: 15,513,428 bytes.
  SHA-256 `b206843b1679c975871d74ecc404ae6992de2fc41d0325acdbb3604c8edaf5d3`.
- **Performance:** Not measured.
- **Limitations:** The right lounge arch continues into the existing
  dining-side rear zone in this candidate. Its continuation is hidden in
  the reference. Furniture proportions and materials use modeled
  approximations of the illustration. Roblox import and collisions are
  untested for v7.
- **Next:** Review the six room renders, confirm the rear passage
  connection, then set up collision for v7 in a separate Studio place.

### 2026-11-30 — Reference-matched first-floor reconstruction Blender v8

- **Scope:** Rebuilt all six first-floor rooms with independent architecture,
  facade, entry and a small winter setting. Left the v7 candidate available.
- **Implementation:** `blender/build_holiday_house_v8.py` builds
  `blender/left_alone_holiday_house_v8.blend` and
  `exports/left_alone_holiday_house_v8.glb`. Reprojected the source's
  facade steps, workshop arch and furniture anchors. Made arched partitions
  and new stair geometry, built a new fireplace seating group, aligned
  the kitchen sink with the rear window, and moved the foyer table to
  Y 6.25, about 10 studs in front of the central arcade. Reused finished
  v7 furniture meshes where their shapes served the new layout.
- **Verification:** Rendered the reference view and six eye-level room
  views. Checked 44 clear opening rays and 12 tread and landing samples.
  Measured the main facade step, garage arch crown and foyer table against
  the source crop. Source and export were checked for finite vertices and
  degenerate faces or edges. Reimported 157 meshes, 179,644 triangles,
  maximum 9,292 per mesh, and eight embedded images. GLB: 8,073,028 bytes.
  SHA-256 `45c001e0de4abab9498d648828896f88b2d012c05ff31150b40ce9618a441baf`.
- **Performance:** Not measured.
- **Limitations:** The far sides of rooms and continuation of the stairs
  are designed from the visible geometry. Render ornament and lighting vary
  from the illustration. The cutaway shows the closed door pose and omits
  the ceiling and short upper stair segments. The Blender scene contains
  those parts. V8 is a first-floor study. Upper-floor connection and
  Roblox collision are yet to be staged.
- **Next:** Review the comparison, then align the second-floor geometry and
  run a separate Studio traversal test when the layout is approved.

### 2026-11-30 — Furnished second floor and connected stairs in Blender v9

- **Scope:** Blue bedroom, green bedroom, playroom, library, gallery, three
  arch passages, and the right-side balcony and garden stair. Combined
  with the existing first floor in a separate candidate.
- **Implementation:** `blender/build_holiday_house_v9.py` builds
  `blender/left_alone_holiday_house_v9.blend` and
  `exports/left_alone_holiday_house_v9.glb`. Added paneled walls, curtains,
  distinct bed fabrics, toy cubbies, a blue-roof dollhouse, rocking horse,
  circular rug, red chair and bookcases, and gallery runners and consoles.
  Cut the V8 ceiling for the upper stair connections. Both ground-floor
  flights and their visible architecture were retained. The photo cutaway
  omits the exterior shell, ceiling and ground-floor rooms for review.
- **Verification:** Rendered the frontal second-floor cutaway, six room
  views and the assembled model. Passed 36 upper opening rays, 34 stair
  and landing samples, and two horizontal crossover probes. Matched
  3,074 protected V8 mesh transforms, vertices, faces and materials.
  The GLB reimport contained 275 meshes, 326,255 triangles, a maximum
  of 9,292 triangles per mesh and 14 embedded images. GLB: 15,300,156
  bytes. SHA-256
  `bf2436e7b585f2019b7490561f2a3319e5ba2de384a8642d3b8c3db31b784e71`.
- **Performance:** Not measured.
- **Limitations:** The hidden stair approach and side passage depths are
  modeled from the two-floor connection. The exposed rail pattern and
  some furniture proportions differ from the concept. Studio collision,
  stair traversal with avatars and mobile performance are pending.
- **Next:** Compare the photo and second-floor render, then stage the
  accepted two-floor asset and verify stairs and balcony with an avatar.

### 2026-11-30 — Furnished attic and complete slate roof in Blender v10

- **Scope:** Built the third floor above V9 with two stairs, four arched
  storage entrances, a shared model workshop, gallery furnishings, and the
  complete exterior roof. Revised the second-floor ceiling at the stair
  shafts in the new file.
- **Implementation:** `blender/build_holiday_house_v10.py` builds
  `blender/left_alone_holiday_house_v10.blend` and
  `exports/left_alone_holiday_house_v10.glb`. New scene collections are
  prefixed `III`. The roof has two dormers, dark slate, timber lining and
  snow at the eaves. The attic has a divided blue rear window, hobby
  worktable with scale models, desk, globe, sailboat, racks, boxes and rugs.
- **Verification:** Reviewed the attic cutaway, exterior, workshop and
  two storage views. Passed 24 arch rays, 20 tread and landing samples,
  12 landing approach rays and 9 roof underside rays. Matched 5,977 V9
  mesh transforms, vertices, faces, materials and UVs across 21 protected
  collections. V8 still passes its 44 opening rays and 12 stair samples.
  The GLB reimport contained 358 meshes, 425,035 triangles, up to 9,292
  triangles per mesh, and 17 embedded images. No zero-length edges or
  degenerate faces. GLB: 20,069,136 bytes. SHA-256
  `6c3e232423bee4788446fb025e4adc0fb9df146720730e198f0e83d19853c6a6`.
- **Performance:** Not measured.
- **Limitations:** The illustration supplies one view of the attic.
  The stair routes and hidden roof slopes are reconstructed. Textures and
  accessory silhouettes are simplified. The section uses a render-only
  roof strip and stairwell backing. Studio lighting, collisions, avatar
  movement and mobile performance are pending.
- **Next:** Review V10 and test an isolated Studio import, both flights,
  room connections and the new roof from inside.

### 2026-11-30 — Close the assembled house junctions in Blender v11

- **Scope:** Finished the wall, floor and roof junctions on the complete
  three-level V10 house. Added exterior support beneath the rear projections.
- **Implementation:** `blender/build_holiday_house_v11.py` reads the V10
  scene and builds `blender/left_alone_holiday_house_v11.blend` and
  `exports/left_alone_holiday_house_v11.glb`. Added mitered fascia, timber
  soffits, the slate drip edge, and slate roofs and flashing at the garage,
  rear projection and east step. Replaced the dark section caps with a brick
  course, fitted brick and timber walls to the eaves, leveled deck edges,
  and added four brick piers and exterior rear window trim.
- **Verification:** Checked 491 samples in Blender across roof edges,
  wall junctions, roof covers, rear supports and passage, floor contacts,
  stairs and attic arches. The overlap audit found zero same-facing
  coplanar overlaps involving new geometry among 14,444 inspected
  triangles. Matched 8,148 protected V10 mesh transforms, faces,
  materials and UVs across 33 collections. Reviewed five assembled
  views. GLB reimport: 369 meshes, 429,199 triangles, at most 9,292 per
  mesh, and 17 embedded images. GLB: 20,311,000 bytes. SHA-256
  `428bc6914f12baf53820256e4e441acf0ccfd7881513b469d3c676c15d61f448`.
- **Performance:** Not measured.
- **Limitations:** Roblox material appearance, collision and avatar
  traversal require a Studio test. The side and rear supports are
  modeled from the assembled geometry.
- **Next:** Stage the new GLB in an isolated Studio place and confirm
  scale, route clearance, shadowing and materials at the finished joints.

### 2026-11-30 — Fit interior walls and stair ceilings in Blender v12

- **Scope:** Closed unintended ceiling gaps on the first floor and above
  the three second-floor room arches found during an interior walkthrough.
- **Implementation:** `blender/build_holiday_house_v12.py` reads V11
  and saves `blender/left_alone_holiday_house_v12.blend` and
  `exports/left_alone_holiday_house_v12.glb`. Rebuilt the ground-floor
  ceiling to the actual footprint. Added 42 wall heads in eight room
  collections and closed two 0.05-stud joints at the lounge arch jambs.
  Used separate fits near the garage, coat niche, foyer, dining room,
  lounge and the three upstairs arches.
- **Verification:** Compared V11 and V12 from the same inside views.
  Closed all 14 previously open wall lines in a 15-line sample.
  Passed 23 ceiling checks, 6 shaft probes, 30 stair headroom probes,
  72 opening probes, 2 crossover probes and the 491 V11 regressions.
  Zero same-facing overlaps involving the new surfaces among 13,752
  selected triangles. Matched 8,270 protected V11 meshes in 37 groups.
  GLB reimport found 382 meshes, 429,859 triangles, up to 9,292 per mesh,
  and 17 embedded images. GLB: 20,344,976 bytes. SHA-256
  `3a48f56ed1c957fdf594f0fff085c92ff8f814cd01b689343504158763909293`.
- **Performance:** Not measured.
- **Limitations:** Studio avatar movement, lights and collision proxies
  still require testing. Intentional stairwell openings remain visible
  from the stairs and their landings.
- **Next:** Import V12 into the isolated test place and repeat the
  interior walkthrough with Roblox collisions.

### 2026-12-02 — Furnished winding second-floor passage in Blender V13

- **Scope** — Bathroom, guest room, linen room and front passage inside the
  assembled house, with a separate editable scene, GLB and five captures.
- **Implementation** — Added full-height plaster partitions, timber door
  casings and open guest leaves, interior window trim, floor runners, wall
  sconces, tile, furnishings and lights in `blender/build_holiday_house_v13.py`.
  Recessed five overlapping second-floor section rim caps by 0.018 stud.
  Saved `blender/left_alone_holiday_house_v13.blend` and
  `exports/left_alone_holiday_house_v13.glb`.
- **Verification** — All 60 door rays, four sightline blockers, three ceiling
  contacts and six traversals passed in Blender. Clearance sampled with
  a 1.45-stud radius. The rear bypass and both attic approaches passed.
  Compared 8,314 local V12 meshes by coordinates, faces, materials and UVs.
  Only the five intended rim caps changed. The build used the local V12 that
  already had a user change to `Tongue and groove main floor.002`.
  GLB reimport found 418 meshes, 451,793 triangles, up to 9,292 per mesh, and
  17 packed textures. GLB size 21,425,740 bytes. SHA-256
  `05be694e03624bc0c626b1cac0da7188ecf62bc894bc4704378741a2cec300ba`.
- **Performance** — Not measured.
- **Limitations** — Furnishings, lighting and camera angles approximate the
  approved concept. Guest leaves are in an open review pose. Physical
  collisions and trap placement require a Studio playtest.
- **Next** — Stage the V14 assembled version, then walk the new turns and
  both room shortcuts with an avatar.

### 2026-12-02 — Winding attic route and trunk rooms in Blender V14

- **Scope** — Two attic trunk rooms and a new route around the center cabinet,
  assembled with the completed V13 second floor.
- **Implementation** — `blender/build_holiday_house_v14.py` fits the timber
  partitions to the existing roof lining and adds four arched openings,
  crates, lanterns, and a central sightline break. Recessed six attic section
  rim caps by 0.018 stud to clear the deck surfaces. Saved
  `blender/left_alone_holiday_house_v14.blend` and
  `exports/left_alone_holiday_house_v14.glb`.
- **Verification** — Passed 48 door rays, three sightline blockers, eight
  roof contacts, both stair landings and six attic traversals. The front
  route between landings measured 99.28 studs. The workshop bypass measured
  102.07 studs between its room anchors. V13 clearance checks passed again.
  Compared 8,720 V13 meshes by coordinates, faces, materials and UVs.
  Only the six intended rim caps changed. Inspected the assembled exterior,
  floor cutaways and inside views. GLB reimport found 434 meshes,
  461,309 triangles, up to 9,292 per mesh, and 17 packed textures. GLB size
  21,897,416 bytes. SHA-256
  `cca1deb1dcf2853011df62438ccac1ed667d30036039b1a832a2f0c50fa7eb6e`.
- **Performance** — Not measured.
- **Limitations** — Blender validation covers rendered geometry. Studio
  collision, material appearance and chase balance are unverified.
- **Next** — Stage V14 in an isolated Roblox Studio place and verify the
  two front routes and rear bypasses with avatar collisions.

### 2026-12-02 — Garage workshop review in Blender V15

- **Scope** — First-room art pass on the garage workshop in a separate
  assembled scene, with entrance, workbench and service-door renders.
- **Implementation** — `blender/build_holiday_house_v15_workshop.py` shifts
  the rear bench 1.63 studs toward the wall and the west shelf 5.65 studs
  toward the garage to clear the existing door. Added a pegboard frame and
  pattern, stock shelf, bench tools and supplies, warm task lighting and
  cool light at the service opening. Saved
  `blender/left_alone_holiday_house_v15_workshop.blend` and its review GLB.
- **Verification** — Clear service-door span increased from 3.625 to
  8 studs in the sampled range. Nine rays passed through the indoor arch.
  All three floor routes passed body probes at radius 1.45 studs.
  Compared protected V14 geometry and reimported the GLB in Blender.
  GLB size 22,122,092 bytes with 444 meshes, 465,809 triangles and 17
  embedded images. SHA-256
  `11ec51cb7325e8ca90008557eba8921fd39e4e20547d8e76cd7f53aa0d2a6708`.
- **Performance** — Not measured.
- **Limitations** — The workshop is awaiting visual approval.
  Character collisions and light intensity still require a Studio test.
- **Next** — Review the workshop with the owner before editing the entry
  mudroom.

### 2026-12-02 — Entry mudroom review in Blender V16

- **Scope** — Ground-floor room 1.2, the mudroom and coat niche between
  the workshop, entrance hall and kitchen.
- **Implementation** — `blender/build_holiday_house_v16_mudroom.py`
  adds ivory wainscot, an oak shelf and bench trim, baskets and
  accessories. It matches the four coat colors to the reference and adds
  warmer local lighting. The assembled scene is
  `blender/left_alone_holiday_house_v16_mudroom.blend`.
- **Verification** — Measured nine clear rays at each of the three arches.
  All three floor route samples matched V15 at 45.63, 13.0 and 23.9 studs,
  with a sample radius of 1.45 studs. Mesh geometry, transforms and UVs
  match V15 for all 8,978 existing meshes. Nine coat meshes have updated
  materials. Reimported the GLB in Blender and verified 458 meshes with
  470,969 triangles. The GLB contains 17 embedded images in 22,361,388
  bytes. SHA-256
  `1cf96ff0c5afd538677d1117d4731f24059afdabd88b80461469d4c1c85e1973`.
- **Performance** — Not measured.
- **Limitations** — Character collisions and light intensity still
  require a Studio playtest.
- **Next** — Review the mudroom renders before editing the entrance hall.

### 2026-12-02 — Main entrance hall review in Blender V17

- **Scope** — Ground-floor room 1.3, with the central arch, two stair
  entries and upper stair opening clearance.
- **Implementation** — `blender/build_holiday_house_v17_foyer.py` adds
  ivory pilasters, crown and wainscot, stair-newel trim and poinsettias.
  It raises the existing chandelier canopy 0.822 studs to the ceiling
  and cuts the two existing soffits at the stair openings. The assembled
  scene is `blender/left_alone_holiday_house_v17_foyer.blend`.
- **Verification** — Before the soffit cut, six samples on the
  penultimate upper treads hit trim before the treads. After the cut,
  all 162 stair and crossover samples reach their surfaces with 5.25
  studs of sampled headroom. Five floor routes match V16, and the V12
  assembly and V16 mudroom probes pass. Compared 9,020 unaffected source
  meshes and inspected three foyer renders. Reimported the GLB in Blender
  and verified 465 meshes and 477,675 triangles. The file contains
  17 embedded images in 22,689,176 bytes. SHA-256
  `874fcf0ddf6095c46513fb4bc1c420118f38fdb922e58b9ae8ccace6cae4046a`.
- **Performance** — Not measured.
- **Limitations** — Actual character clearances, lighting and performance
  still require Roblox Studio testing.
- **Next** — Review the hall in V17 before starting the kitchen.

### 2026-12-02 — Kitchen review in Blender V18

- **Scope** — Ground-floor room 1.4, including the L-shaped worktop,
  sink, stove, pantry shelves and island pendant.
- **Implementation** — `blender/build_holiday_house_v18_kitchen.py` adds
  a glazed tile backsplash, finishes the worktop corner, and fits a new
  brass tap, sink lining, oven, spice shelf and countertop details. The
  island pendant canopy was raised 0.28 studs. The assembled scene is
  `blender/left_alone_holiday_house_v18_kitchen.blend`.
- **Verification** — All six kitchen route samples match V17 using
  1.45-stud clearance offsets. V17 foyer, stair and mudroom checks also
  pass. Compared 9,127 unaffected source meshes, inspected three renders,
  and checked the four lower spice labels for occlusion. The GLB
  reimported with 481 meshes and 486,703 triangles. It includes 17
  embedded images in 23,098,732 bytes. SHA-256
  `e4f0cd75068b466b9bd9317ded422279b81139b533f3ded3435b772fe55e71d4`.
- **Performance** — Not measured.
- **Limitations** — Character collision, working door states and lighting
  are still unverified in Roblox Studio.
- **Next** — Review the kitchen in V18 before starting the dining room.

### 2026-12-02 — Dining room review in Blender V19

- **Scope** — Ground-floor room 1.5, the adjoining rear door threshold
  and the shared floor joint on the route to the lounge.
- **Implementation** — `blender/build_holiday_house_v19_dining.py`
  adds buffet molding, side wall panels, table linen and a winter
  centerpiece. Adjusts the rug edge and connects the chandelier to
  the ceiling. Restores `Tongue and groove main floor.002` to its
  authored origin and adds the rear French door casing and leaf stiles.
  The assembled scene is `blender/left_alone_holiday_house_v19_dining.blend`.
- **Verification** — Twenty floor seam samples now hit the floor.
  The previously interrupted lounge route measures 22.14 studs and
  the other four dining and six kitchen samples match V18. All nine
  closed-door seam rays meet trim. Fifteen rays through the opening
  pass with the leaves hidden. Inspected three renders and compared
  9,231 unaffected source meshes. The GLB reimported with 496 meshes
  and 491,663 triangles. It includes 17 embedded images in 23,331,692
  bytes. SHA-256
  `fed429fb949550187f75f42cde7f472910c11bd03290b34727e5c25cb3350d70`.
- **Performance** — Not measured.
- **Limitations** — Character collision and interactive door behavior
  still require Studio testing.
- **Next** — Review the dining room in V19 before finishing the lounge.

### 2026-12-03 — Complete three-floor interior review in Blender V20

- **Scope** — Room 1.6, the rear garden threshold, second-floor rooms
  and balcony, and the attic workshop, storage rooms and passage.
- **Implementation** — `blender/build_holiday_house_v20_interiors.py`
  adds fireside mantel trim, artwork, layered flames, shelf and table
  details, two exterior threshold steps and three glazed rear door
  leaves. Adds upstairs finish details and attic workshop and trunk
  fittings. The room layout and opening dimensions are retained. Saved
  `blender/left_alone_holiday_house_v20_interiors.blend`.
- **Verification** — The V19 sampled circulation results match on all
  three floors. Verified eight lounge routes, 18 rays through its paired
  arches, 15 rays through the rear opening with the leaves hidden and
  12 rear stair samples. Six samples hit the recessed rear door panes
  from the exterior. The V13 and V14 hallway, shortcut, landing and
  roof-fit checks pass. Inspected the exterior and room renders across
  three review sheets. Reimported the GLB in Blender and validated its
  567 meshes, 508,591 triangles and rear glass alpha. The GLB contains
  17 embedded images in 24,078,188 bytes. SHA-256
  `1cea21366e1f350c07ab84ac79c9aea642eb9c687f33c9a04c37c3f0332868fe`.
- **Performance** — Not measured.
- **Limitations** — Roblox avatar collisions, interactive door behavior,
  lighting parity and live round balance require Studio testing.
- **Next** — Review the completed house, then stage V20 in an isolated
  Roblox Studio place for scale and traversal checks.

### 2026-12-03 — Straight indoor stairs in Blender V21

- **Scope** — Both ground-to-second-floor and both second-floor-to-attic
  stairs, their ceiling and deck openings, and their landing guards.
- **Implementation** — `blender/build_holiday_house_v21_straight_stairs.py`
  removes the lateral crossovers and attic elbows. It installs four
  straight, 22-step flights, closes the superseded openings, and trims
  the decks and ceilings at the new shafts. Two attic runners were
  moved clear of the openings, and two local lights mark the attic
  landings. Saved `blender/left_alone_holiday_house_v21_straight_stairs.blend`.
- **Verification** — All 264 tread probes, 72 approach clearance rays
  and eight rail probes passed. Minimum sampled headroom was 6.836
  studs. Each attic exit connects to the front passage and workshop.
  Ground-floor room routes and second-floor and attic shortcuts passed.
  Compared 7,686 unchanged meshes to V20 and reimported the GLB in
  Blender. It contains 547 meshes, 426,311 triangles and 17 embedded
  images in 21,635,076 bytes. SHA-256
  `a6414e4a870a06a01002126a3cfbdf48f70296168d03846d6f9cd675ac3bc515`.
- **Performance** — Not measured.
- **Limitations** — Player collision, two-way rush traffic and how the
  shorter interior stairs affect chase balance require Studio playtesting.
- **Next** — Review the four stair views and stage V21 for an isolated
  Studio traversal test.

### 2026-12-04 — First-floor reference revision in Blender V22

- **Scope:** First-floor visual review on the V21 assembly.
- **Implementation:** `blender/build_holiday_house_v22_reference_floor.py`
  replaces the opaque front sash material with tinted glazing, adds five
  sash reveals and curtains, centers the existing fireplace-room bookcase
  by 1.12 studs, and finishes the stair skirting. The separate first-floor
  scene matches the reference camera and clips only its visible stair
  sections. Saved `blender/left_alone_holiday_house_v22_reference_floor.blend`
  and `exports/left_alone_holiday_house_v22_reference_floor_cutaway.png`.
- **Verification:** Reviewed the front section in Blender and reopened
  the file. Six kitchen routes, eight lounge routes, 18 lounge opening
  probes, 12 garden step probes, 264 stair tread probes and 72 approach
  rays passed. Minimum sampled headroom was 6.836 studs.
- **Performance:** Not measured.
- **Limitations:** Textures, fixtures and landscape approximate the
  reference illustration. This is a Blender review. Studio has not
  been updated or playtested.
- **Next:** Review the first-floor section against the reference and walk
  the complete assembly in Blender.

### 2026-12-04 — Garden hall walls and doors in Blender V23

- **Scope:** First-floor passage from the central arch to the garden doors.
- **Implementation:** `blender/build_holiday_house_v23_garden_hall.py` extends
  both existing return walls to the rear facade. Added an open paneled
  side door to the kitchen and another to the dining room. Trimmed the
  existing tile mesh at the west doorway, fit the pantry beside the
  kitchen counter and moved the potted plant into the dining room.
  Saved `blender/left_alone_holiday_house_v23_garden_hall.blend`.
- **Verification:** Checked 24 opening rays, six wall rays, 20 wood floor
  samples and four routes in Blender, including a kitchen-to-dining
  connection. Reopened V23 and inspected the interior and cutaway renders.
- **Performance:** Not measured.
- **Limitations:** The new door leaves are editable meshes in an open pose.
  Character collision and door interaction have not been tested in Studio.
- **Next:** Review the garden hall and kitchen threshold in Blender.

## Next Priorities

1. Review the V23 garden hall and both side doors with the owner.
2. Stage the V21 GLB in an isolated Studio place and confirm its
   scale and materials.
3. Build collision proxies, restore local lights, and walk both new front
   routes, the rear bypasses, the stairs and the exterior balcony route.
4. Test a five-minute 1v4 round and profile on mobile before publication.
