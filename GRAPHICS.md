# Left Alone! Graphics

## Current State

The winter house v1 is authored in Blender as a separate replacement candidate.
The visual target is the approved deep red-brick house concept with warm windows,
a snowy front garden, garage wing, and a lit side path. The existing Team Create
house remains the active map.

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

## Next Priorities

1. Validate both stair approaches, thresholds, and the garage-to-yard route
   with a Roblox avatar and its default chase camera.
2. Place the role spawns and trap slots against the tested routes. Check both
   exit routes when defenders and thieves split across floors.
