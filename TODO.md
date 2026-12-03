# Cube PSX - to do

## Move more work onto the GTE

The GTE already projects the world (`wquad`/`wtri`: RTPT/RTPS, AVSZ3/4), the monsters (`model_draw`: RTPS) and the
near-clip transform (`poly_slow`). Four jobs still run on the R3000A that the GTE has instructions for. Goal: more fps,
or more view distance at the same fps.

Measure each with the test rig before and after: `RIG_REAL=1 python3 rig/cmp.py base.elf new.elf` (ten slow views at
a fixed view distance: cycles per frame and pixels that differ) and `RIG_REAL=1 python3 rig/walk.py elf map 250`
(fps, time at 30 fps, median view distance). Keep a change only if it measures faster; note any pixel difference.

1. **Fog in hardware (DPCS / DPCT).** `fog_at()` + `fog_col()` compute each vertex's fade in C, per world vertex,
   per frame. Load the fog colour into the GTE's far colour (FC) and the per-vertex fade into IR0, and let DPCS/DPCT
   (DPCT does three colours at once) do the interpolation. Watch: the GTE's fade is toward FC, ours toward black -
   check the result is pixel-identical, or decide the difference is acceptable.

2. **Monster lighting in hardware (NCS / NCCS / NCDS).** `model_draw` computes the gouraud key light in C per vertex
   (dot product with the rest-pose normal, then three multiplies). Load the light direction into the light matrix,
   the colour into the light colour matrix, the square's light as the background colour, and use NCCS (or NCDS, which
   also applies fog in the same command) on each vertex normal; NCT variants do three vertices at once.

3. **Back-face test in hardware (NCLIP).** Only `model_draw` tests triangles for facing the camera, in C from the
   projected points (`(x1-x0)*(y2-y0) - (x2-x0)*(y1-y0)`, render.c ~line 1169); world faces need no test (the walk
   only draws faces that look at the camera). Vertices there are projected one at a time and stored, so NCLIP would
   mean loading three screen positions back into SXY0-2 per triangle - possibly no faster than two multiplies.
   Measure; it only pays if monster triangles are reorganised to project and test three vertices at a time.

4. **The first-person gun through the GTE (RTPT / MVMVA).** `gun_draw` projects every vertex in software with two
   divides each (~35 cycles apiece). Load the gun's matrix and its own projection distance (GUN_H) with SetGeomScreen
   for the gun pass (restore PROJ_H after), project with RTPT, and keep the software path only for vertices in front
   of GUN_NEAR that need clipping.

## Other open items

- **pig06 game logic:** about a quarter of the frame with 81 monsters (monster updates, `vlen3`, `yaw_of`,
  movement checks, twice a frame). Make it cheaper without changing behaviour (host test output must stay identical).
- **Instruction-cache layout:** the hot path (walk, `render_square`, `render_wall`, `wquad`) is far larger than the
  4 KB cache. Order the hottest functions together (linker script / `-ffunction-sections`) so they stop evicting each
  other.
- **Stacy's voice lines:** recordings coming; trim and level them to match Chad's and replace the pitch-shifted set.
- **Merged faces (Quake-style):** measured at about 4-6% of the frame on Cube's own maps; parked unless the above
  runs out.
