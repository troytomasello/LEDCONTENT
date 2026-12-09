# Retro 70s Space Party: LED Content (handoff notes)

Everything a new chat needs to pick this project up. Last updated 2026-12-09.

> **2026-11-13: the client dropped screen C (house right, 1728 × 576).** Don't make content for it. The active package is **A (upstage), B (house left) and the ceiling**. C's files were removed from the repo (they remain in the git history).

---

## 0. Event content checklist (2026-12-01)
Clickable version, which Troy ticks off: [Space Party LED: Content Checklist](https://claude.ai/artifact/WqGq65ErSRH4v8izJGwWVX) (a claude.ai doc). Keep the two in step.
**Not in the event package:** lava (neon and classic), the Pillars of Creation and the nebula drift were cut from the show. Their files stay in the repo for reference only.

**Background loops (Claude), done:** 60 fps, H.265 10-bit, in `masters/star_flow` and `masters/warp`.
- [x] Star flow: main screen, house left, ceiling (24 s loops)
- [x] Warp V1: main screen, house left, ceiling (8.5 s, returns to star flow)
- [x] Warp V2: main screen, house left, ceiling (9.55 s, returns to star flow)
- [x] Warp Full: main screen, house left, ceiling (18 s, fades to black)

**Fast set (5× baseline), separate from the above:** in `masters/star_flow_fast` and `masters/warp_fast` (files named `*FAST5x*`).
- [x] Fast star flow: main screen, house left, ceiling (24 s loops at 5× speed)
- [x] Fast Warp V1: main screen, house left, ceiling (8.5 s, normal star flow → fast star flow)
- [x] Fast Warp V2: main screen, house left, ceiling (9.55 s, fast → fast)
- [x] Fast Warp Full: main screen, house left, ceiling (18 s, fast → black)

**Easter-egg overlays (Claude):** one-shot clips on their own layer over the star flow, cloud on black (Add or Screen blend).
- [x] Nebula ring fly-through, v04 with Troy's Nano Banana rings (39 s): approved 2026-12-02
- [x] Nebula ring masters: main screen, house left, ceiling, in `masters/nebula_ring/` (rendered 2026-12-02)
- [x] Wreckage drift-by 1, torn module (section 4i): v03 approved, masters in `masters/wreck_drift/` (fill + matte, 15 s; ProRes 4444 via `MAKE_PRORES_ALPHA.bat`), 2026-12-09
- [ ] More wreckage drift-bys: waiting on Troy's Flow clips
- [x] Floating helmet (section 4j): 9:16 portrait clip (1080 × 1920), rises bottom to top in 20 s, tumbling, never touches the sides; v02 masters in `masters/helmet_float/` (fill + matte; ProRes 4444 via `MAKE_PRORES_ALPHA.bat`), 2026-12-09
- [x] Floating astronaut (section 4k): house left, small (about 35% of B's height), right to left, 34.5 s, enters high and exits low; v02 masters in `masters/astro_float/` (fill + matte; ProRes 4444 via `MAKE_PRORES_ALPHA.bat`), 2026-12-09
- [x] Alien peek (section 4l): two gala aliens rise from the bottom edge, look in, sink away (15.5 s, any edge); v02 masters in `masters/alien_peek/` (1920 × 1080 fill + matte; ProRes 4444 via `MAKE_PRORES_ALPHA.bat`), 2026-12-09
- [x] Saucer fly-over (section 4m): original 70s cargo saucer from the distance on the main screen, over the top edge and along the ceiling (11.6 s, 30% faster); v02 masters in `masters/saucer_flyover/` (main screen + ceiling map, fill + matte; ProRes 4444 via `MAKE_PRORES_ALPHA.bat`; play both together), 2026-12-09
- [x] Floating helmet v03 (section 4j): right-to-left rise in a 16:9 frame; v03 masters in `masters/helmet_float/` (1920 × 1080 fill + matte; ProRes 4444 via `MAKE_PRORES_ALPHA.bat`), 2026-12-09
- [ ] Confirm with the operator: blend mode for overlays on black (Add or Screen) or alpha

**Helm overlays (Troy):** main screen only, ProRes 4444 with alpha, played as their own layer in disguise.
- [ ] Helm Loop Alpha – Basic Loop
- [ ] Helm Loop Alpha – People Loop 1
- [ ] Helm Loop Alpha – People Loop 2
- [ ] Helm Loop Alpha – People Warp Speed (18 s, matched to Warp Full; cabin blackout 13 s → 17.75 s, done with AE Exposure, not Opacity)

**Checks for each helm overlay:** 3840 × 1536, 60 fps (24 fps AI clips → interpolate in Topaz first, then key); transparent window (tested over a red solid); seamless loop; exported as .mov with the background layer hidden.

**Confirm with the operator:**
- [ ] Ceiling orientation: row 1 of each canvas piece is the upstage end
- [ ] Alpha type for the helm overlays: straight or premultiplied
- [ ] Formats: H.265 10-bit for backgrounds, ProRes 4444 for overlays
- [ ] Cueing: warp clips start exactly at the end of a 24 s star flow cycle; after V1/V2 resume star flow from frame 1; Warp Full and People Warp Speed start together; all screens switch together

## 1. The project
- **Event:** a space-station party themed on 70s retro NASA and Austin Powers. There's a DJ, and the AV is run by a disguise media server.
- **Client ask:** several looks, each mostly loops, for every LED surface.
- **Troy:** the content designer. He works in **C4D** for stills and room renders, uses **Google Flow** (Veo / Gemini Omni) for walk-throughs and AI video, and **Nano Banana** for image edits.
- **Repo:** private GitHub repo `troytomasello/LEDCONTENT`, where all masters, scripts and sources live. Attach it to the new chat with push access, then clone it.
- **Notes:** this file lives in the repo as the README and in the claude.ai Project **CONTENT** as `claude/PROJECT_NOTES.md`.

## 2. Working preferences (important)
- **Bandwidth:** Troy has very limited bandwidth.
  - Send previews only by default: H.264 about 1280 px on the long edge, 30 fps, CRF 24, usually 0.3–3 MB.
  - Never send masters in chat unless asked; masters go to the GitHub repo.
  - Render the full master only after the preview is approved. (Once a look is approved, rendering every screen at once is fine.)
- **Loop length:** every loop is exactly **24 s** and seamless.
- **Frame rate:** **60 fps** for masters (1440 frames). Previews are 30 fps.
- **Operator format (updated 2026-11-14):** the disguise operator wants **H.265 10-bit** instead of ProRes. Masters are rendered straight from the float pipeline to HEVC Main 10, 4:2:0, BT.709 limited range, 60 fps, 1 s closed GOPs, tagged hvc1 (`scripts/enc10.py`: libx265 preset fast, CRF 14, aq-mode 3, 10-bit dither). No conversion is needed on Troy's side. Use 4:2:2 only if the operator asks, since hardware decode support is limited.
- **Size limits:** GitHub refuses single files over 100 MB. Keep masters under about 95 MB (raise CRF slightly if needed).
- **Naming:** `LOOK_SCREEN_WxH_vNN_24s_60fps.mp4`.
- **Communication:** Troy wants honest assessments. He rejected weak results directly ("not cutting it"), so be candid about limits.

## 3. LED surfaces
| ID | Surface | Pixels | Notes |
|---|---|---|---|
| A | Upstage viewscreen, behind the DJ | 3840 × 1536 (2.5:1) | The DJ booth covers the lower centre. |
| B | Long porthole window, house left | 3648 × 576 | Framed by a portal facade. |
| ~~C~~ | ~~Short porthole window, house right~~ | ~~1728 × 576~~ | **Dropped by the client 2026-11-13. Not in the package.** |
| Ceiling | **2160 × 3840 canvas (map v2, 2026-11-30)** | 5 strips (FHL, CHL, Center, CHR, FHR), each 192 px wide × 4800 px long (25 tiles) | On the canvas each strip is split in two: the **downstage piece** (192 × 3840) at x = 192·i, y = 0, and the **upstage piece** (192 × 960) at x = 960 + 192·i, y = 0. The rest is unused/black. Raster: `source/ceiling_pixelmap_v2_2160x3840.png`; code: `scripts/ceiling_map.py`. Replaces the old 960 × 5760 map. |

- The LED floor was cut.
- **Ceiling (map v2):** content is made as a *physical* image (960 × 4800: x = strip FHL→FHR, y = distance from the upstage end), then packed into the canvas. Assumption to confirm with the operator: canvas row 1 is the upstage end of both pieces, and the upstage piece continues straight into the downstage one. Test pattern: `stills/CEILING_map_v2_test_pattern_2160x3840.png` (tiles numbered 1–25 per strip).
- **Pixel pitch:** assumed equal on every screen, which the classic lava's "same physical size" relies on. To confirm.

## 4. Look direction and palette
- **Style:** clean, bright 70s space station with shiny plastic and pops of colour. For LED, cap peaks at about 92% (soft highlight shoulder) and avoid full-white flashes and fine pinstripes, which cause moiré.
- **Space palette (nebula):**
  - void (.022, .010, .055)
  - sky (.26, .22, .58)
  - magenta (.70, .12, .52)
  - pink (1.0, .38, .72)
  - cyan (.30, .80, .95)
  - lilac (.78, .62, .92)
- **Neon lava:**
  - pink (1.0, .10, .62)
  - blue (.08, .52, 1.0)
  - background (.012, .006, .035) to (.06, .02, .12)
- **Classic lava** (sampled from Troy's lamp photo, `source/lava_lamp_color_reference.png`):
  - wax edge (.78, 0, .14)
  - wax mid (.96, .22, .22)
  - wax core (.99, .45, .32)
  - wax hot (1, .60, .41)
  - background (.17, .12, .30) to (.30, .25, .58)
- **Pillars of Creation:** ESA/Hubble heic1501a, CC BY 4.0. Credit **"NASA, ESA/Hubble and the Hubble Heritage Team"**. Hi-res source is in `source/`.

### 4b. Creative direction and decisions (as of 2026-12-02)
- **Show backbone:** star flow loops on every screen, with warp clips as the event moments. Two separate systems that never mix:
  - **Normal set** (`masters/star_flow`, `masters/warp`): calm, slow drift. Troy: "nice and calming". House left and the ceiling run at half the main screen's speed, because matched speed felt twice as fast on the side screen.
  - **Fast set, 5×** (`masters/star_flow_fast`, `masters/warp_fast`): a faster cruising baseline, closer to warp. 3× was too slow; 5× was approved. Fast Warp V1 is the bridge from the normal set into the fast set.
- **Direction of travel:** the main screen flies forward from the centre; house left moves right to left; the ceiling moves away from the DJ (upstage → downstage).
- **Warp look:** blue, white and teal streaks; the backdrop blurs, dims and cools toward blue; the main screen has a central glow. Full warp (V3) ends in pure black. Troy loved it ("fantastic"). Keep this look for any new warp work.
- **Backdrop:** Troy's Gemini nebula image (`source/starfield_nebula_bg_2576x1029.jpg`), purple, magenta and blue, nearly still, with gentle cloud churn.
- **What Troy liked and disliked:** he likes slow, smooth, believable motion and real AI-video cloud evolution. He rejected procedural "smear" warps of stills and glossy, artificial looks (see section 6).
- **LED safety and brightness:** no full-screen flashes faster than about 3 per second (photosensitivity); fast blinking only on small areas. Avoid large areas of pure white: cap highlights at about 90% (in AE, Levels Output White about 230), and the operator can also cap brightness in disguise. Small bright points such as stars are fine.

### 4c. Helm overlays (Troy's side, After Effects)
- **What they are:** a 70s spaceship helm with a transparent window, laid over the star flow and warp on the main screen only. AI-animated in Kling or Flow from Troy's C4D render, then keyed in AE. Four clips: Basic Loop, People Loop 1, People Loop 2 and People Warp Speed (18 s, matched to Warp Full).
- **Crew:** sleek white retro uniforms and retro sailor-style captain's hats; one woman has a ponytail. Placement: three seated figures at 90% of life size with chairs 1 ft up the screen, one alone on the left and two together on the right. Guides: `stills/HELM_people_placement_guide_32ft*.png` (head width about 58 px at 3840 wide). Troy's first helm render made the crew about 1.5× life size.
- **AE workflow that worked:**
  - Comp at 3840 × 1536, 60 fps. Interpolate 24 fps AI clips to 60 fps in Topaz first, then key.
  - Key the window with Keylight only; don't put a Subtract mask on the keyed layer (it cut out the crew's heads). If needed, protect areas with a duplicate layer.
  - Draw masks with the Pen tool with the layer selected (otherwise AE makes shape layers).
  - Cabin lighting changes use Exposure effects with expressions, not Opacity: strobe-style whole-room flicker, random blinking for small lights, the light floor raised about 50%, and very dark a couple of seconds before the end. In People Warp Speed the cabin blacks out from 13 s to 17.75 s.
  - Export ProRes 4444 with RGB + Alpha as .mov, with the background layer hidden. Test over a red solid. Straight vs premultiplied alpha is still to confirm with the operator.
- **People Warp Speed changes discussed 2026-12-08 (Troy's side, not verified by Claude):** Troy rendered a new base video and swapped it into the existing comp (Alt/Option-drag onto the layer keeps Keylight, masks and expressions). He has one overlay layer that follows the base layer's Exposure through Edit › Copy with Property Links (a plain paste would flicker on a different random pattern); it needed its own extra Exposure keyframed to about −10 to reach black. He asked for the cabin to go dark about 1.5 s earlier (**11.5 s instead of 13 s**) and the flicker peaks at 90% (−0.15 stops). The original expression was never saved, so Claude supplied a replacement (flicker 3 changes/s between −1.0 and +0.15 stops, 0.5 s fall to −12 at 11.5 s, stays dark to the end). Whether Troy used it or edited his own is unknown: ask before assuming the blackout time.
- **Prompts:** keep the camera locked off; animate only the crew (subtle), the lights and the screens; for warp moments, screens and lights go "crazy" and the cabin lights go dark at the end.

### 4d. File transfer
- The repo is the delivery point for masters. The Google Drive connector can only send files up to about 3 MB, so it can't move masters; Troy downloads from GitHub instead. A "LED Content Masters" folder exists in Drive but is empty.

### 4e. Easter-egg overlays (started 2026-12-02)
- **Idea (Troy):** small surprises laid over the star flow. First one: a "tunnel" nebula ring that starts far away on the main screen, grows until it overtakes it, then passes over the ceiling and house left.
- **Nebula ring v01 (preview only, not yet approved):** `scripts/nebula_ring.py`. Troy's brief: about 24 s to arrive, very wispy, several layers of depth for a tunnel feel, peachy orange, gentle rotation.
  - 8 procedural wispy rings (log-polar noise textures, 8192 texels around, mip-mapped), 1.1 s apart, each turning 1.3–2.8°/s the same way. True perspective (size ∝ 1 / time to arrival), so it moves in step with the stars.
  - Timing: the leading ring's hole clears the corners of A at 24 s (`T_ARRIVE`); the rest of the tunnel streams past until about 31 s; clip is 34 s. `GAP` (2 s) sets how small it starts (about 14% of A's width) versus how sudden the final rush is.
  - **One 3D scene, three windows:** every surface is drawn from one assumed viewer (centre line, 6000 px downstage of A), so cloud leaving the top of A continues on the ceiling and cloud leaving the left of A continues on B (right to left). The room geometry in `GEO` is **assumed** (ceiling at the top edge of A with strips touching, house-left wall 2400 px off centre); replace with real C4D numbers if Troy sends them.
  - Output is premultiplied cloud on black, meant for an Add or Screen layer in disguise (no alpha needed, stays H.265 10-bit). `alpha` flag writes a matte as a second file if the operator wants true alpha.
  - Preview: `nebula_ring.py OUT allscreens BG_A BG_B BG_CEIL` (screen-blended over the star flow previews; about 5.5 min). Measured: mean brightness of A peaks at 0.32 (24.7 s), brightest pixels about 0.81, no flashes.
  - Masters not rendered. Usage: `nebula_ring.py OUT A 3840 1536`, `... B 3648 576`, `... CEILMAP 960 4800` (packs map v2). Expect a long render at full res (not yet timed); set `RING_CACHE=dir` to reuse the ring textures.
- **v02 (start fix, approved idea):** the ring now emerges from a speck (about 0.3% of A's width at 0 s, fading in over 2.5 s) and grows at a constant zoom rate; the last 8 s of each ring's approach are unchanged from v01 (`KEEP`, `KZ` in the script). Preview: `previews/NEBULA_RING_v02_startfix_A_0-20s_PREVIEW_1280x512.mp4`.
- **v03 (Troy's Nano Banana rings):** `images=a.jpg,b.jpg,c.jpg` swaps the procedural clouds for Troy's three rings on black (`source/nebula_rings/`, 2576 × 1438). Each image is unwrapped into a log-polar RGBA texture (centre = brightness centroid, unit = the hole), reused across the 8 layers with different rotation, mirroring and size; alpha from brightness. `IMG_GAIN = 0.7`. Main-screen mean brightness peaks at 0.43 (v01: 0.31), brightest pixels 0.88. Preview: `previews/NEBULA_RING_v03_images_allscreens_PREVIEW.mp4`. Delivery agreed: H.265 10-bit on black, Screen/Add layer in disguise (no ProRes).
- **v04 (Troy's rings + slower side pass, 2026-12-02):** Troy: the ceiling is about 60 ft, so the pass along it was too fast, and the cloud reached house left too late. The ceiling and B are now "linearised strips" that watch the tunnel on a clock that slows by `SIDE_SLOW = 1.8` once a ring's hole leaves A's top edge (eased over 1.5 s). Until then they see exactly what A's top edge sees, so the hand-off is seamless. The hole edge crosses the ceiling at constant speed in about 8.4 s (was about 4 s); B's upstage end lines up with 1/8 down the ceiling (`B_START`), so B starts about 0.7 s after the ceiling. A is unchanged. Clip is 39 s. Preview: `previews/NEBULA_RING_v04_images_slowsides_allscreens_PREVIEW.mp4`.
- **Render time (timed 2026-12-02, image version):** about 2.1 s per frame for A, 1.5 s for the ceiling, 0.4 s for B at 60 fps, so 2340 frames ≈ 80 + 60 + 16 min CPU. With two jobs in parallel, about 1.5–2 h wall time. The procedural version is about 1.5× slower.
- **Masters (2026-12-02, approved v04):** `masters/nebula_ring/NEBULA_RING_{A_Upstage_3840x1536,B_HouseLeft_3648x576,CEILING_2160x3840map}_v04_39s_60fps_HEVC10.mp4` (13, 3 and 8 MB), 2340 frames each, cloud on pure black for a Screen/Add layer. Checked: first and last frames pure black on every screen; ceiling unused area black; chunk joins seamless (only the normal sub-level keyframe ripple). Rendered with `scripts/render_ring_chunked.py` (60/120-frame chunks, resumable). A and the ceiling can't run together (memory: A + B peaked at 4.1 GB); about 1 h 20 min for A, 45 min for the ceiling, 20 min for B. **Playback:** start all three screens together, cued like the warps on a 24 s star flow boundary. Command per screen: `nebula_ring.py OUT A 3840 1536 images=SRC1,SRC2,SRC3` (also `B 3648 576`, `CEILMAP 960 4800`), with `lo=/hi=` frame ranges for resumable chunks.
- **Parallel chats:** two chats may work on this repo at once (e.g. one rendering the nebula ring masters, one on another Easter egg). Each new Easter egg gets its own script (`scripts/<name>.py`), its own `masters/<name>/` folder and `previews/<NAME>_*` files; reuse `nebula_ring.py`'s ideas (one 3D scene seen from one viewer on every surface, slowed linear pass on the ceiling and B, cloud on black for a Screen layer) by importing or copying, but don't edit `nebula_ring.py` from another chat. Before every push: `git fetch --depth=50 origin main` and rebase onto it. Edit the notes (`README.md` = `PROJECT_NOTES.md`) only in your own section and section 9, and re-upload `claude/PROJECT_NOTES.md` after the push so the Project copy matches.
- **Photoshop route (if Troy makes his own ring):** 8K square, 16-bit; build the ring from a horizontally tiling cloud strip with Filter › Distort › Polar Coordinates; soft S-curve alpha multiplied by cloud noise; keep colour under transparent areas; hole about 55–60% of the diameter.

### 4f. Easter egg 2: distant space station (planning, 2026-12-02)
- **Idea (Troy):** "nothing major": a distant space station gently floating and turning. Separate chat from the nebula ring. Files: `scripts/space_station.py`, `masters/space_station/`, `previews/SPACE_STATION_*`.
- **Proposed move (not yet agreed):** fades in small, ahead and up-left on A (clear of the DJ booth), slowly grows in true perspective with the star flow while the wheel spins and the station slowly yaws, then drifts out of A's left edge and glides along B right to left (same direction as everything else). The ceiling stays black unless Troy wants it to pass overhead. About 40–45 s; the largest it gets on A is about 25–30% of the screen height.
- **Look:** 70s retro NASA: white/off-white panels, orange, mustard and teal stripes, small warm window lights, one hard "sun" key from the side, peaks under about 90%.
- **Build options offered:** (1) Claude makes a procedural blockout (CPU renderer in Python, clean but simple CG) to lock path, size and timing first; (2) Troy renders the station in C4D and Claude does the placement, drift, fades and screen hand-off (best look); (3) Nano Banana still spun in 2D (only works for a face-on wheel; no real turning); (4) Flow/Veo video (not recommended: AI video warps rigid shapes when they rotate).
- **C4D spec, if Troy renders it:** PNG sequence, 16-bit RGBA, 60 fps, about 1600 × 1600, station centred, camera locked with a long lens (85–135 mm feel, little perspective), station's own spin and slow yaw baked in, length = the clip (about 45 s = 2700 frames, or one seamless spin cycle if the spin alone is enough). Claude adds the path, scale, fades and the B hand-off.
- **Known limit (Screen/Add on black):** a solid object laid over the stars with Screen or Add is see-through where it is dark: stars and nebula show through the shadow side. At distant size it is hard to notice, and a bright, side-lit design hides it more. Fix if needed: a second matte file (like the nebula ring's `alpha` flag) used as a mask in disguise; confirm with the operator.
- **Status:** waiting on Troy's choice of build route and path. No preview yet.

### 4g. Easter egg 3: ice nebula field (preview v02, 2026-12-08)
- **Idea (Troy):** like the nebula ring, but with his five icy blue Nano Banana nebulas (`source/ice_nebulas/ICE_NEBULA_src1-5.jpg`, 2576 × 1438, each a cloud cluster with a small tunnel hole): many tunnels appear all over, and we fly *between* four of them (above-left, above-right, below-right, below-left), not through the middle one.
- **v01 rejected (Troy: "so much worse than the nebula tunnel"):** one flat image per cluster read as cards, not tunnels, and the perspective-window model smeared off-axis clouds into streaks on the ceiling and house left. Don't repeat either.
- **v02, `scripts/ice_field.py`** (separate from `nebula_ring.py`):
  - **Every tunnel is a stack of 6 images in depth** (`NLAYER`, 0.9 s of flight apart), cycling the five images, each layer with its own angle, mirror and size, all turning the same way (1.3–2.8°/s), inner layers dimmer. Each image's small hole is opened into a real tunnel mouth (`HOLE`), otherwise the stack reads as a solid ball.
  - Field (seed 7): 14 tunnels = 84 layers. Four close tunnels at (±3000, ±1700), half-size about 2700, first layers reaching the viewer 0.8 s apart from `T_PASS = 26 s`; the middle tunnel straight ahead at 26 × V, never reached; 9 more scattered 4800–15000 off-axis. Camera `V = 3000`/s with the ring's speck-start clock (`KEEP 8`, `KZ 3`). 44 s, fades in 2.5 s and out over the last 3 s.
  - **Ceiling and house left are not perspective windows.** Each layer whose tunnel is above the flight path drifts down the ceiling, and each one to the left drifts along house left, as an undistorted cloud at `SIDE_SPEED = 520 px/s` (about 9 s to cross the ceiling, the pace approved for the ring), starting when its centre leaves A's top / left edge. B's upstage end lines up with 1/8 down the ceiling. Sizes `CEIL_R`, `B_R`.
  - Measured on the preview (over the star flow): mean luma peaks A 0.33, ceiling 0.32, B 0.25; no frame-to-frame jumps.
- **Preview:** `previews/ICE_FIELD_v02_tunnels_allscreens_PREVIEW.mp4` (render in two halves with `lo=`/`hi=`). Masters not rendered. **Full-res A is slow: about 13 s per frame at the pass (84 layers), roughly 9 h for 2640 frames as it stands; optimise before mastering** (skip layers hidden behind opaque nearer ones, crop work to the screen).

### 4h. Easter egg 4: ice cloud field fly-through (v04 masters done, 2026-12-08)
- **Sources:** two AI clips of teal ice clouds on black from Higgsfield (Veo kept zooming): `source/ice_cloud/ICE_CLOUD_morph_loop_1924x1076_24fps_8s.mp4` and `ICE_CLOUD2_morph_loop_1928x1076_24fps_8s.mp4` (193 frames each, 24 fps). Both checked: true black, cloud inside the frame, locked camera, last frame = first.
- **History:** v01 (one cloud): main screen fine, but on the ceiling and house left the whole small cloud read as a static PNG sliding by. v02 (seven clouds, zoomed soft mist on the sides): Troy then asked for clouds all over the screen from the start instead of everything emerging from the centre, filled out with procedural clouds so it doesn't take 100 video layers.
- **v03, `scripts/cloud_pass.py`** (`frames=DIR1,DIR2`, each clip as numbered PNGs; imports helpers from `ice_field.py`):
  - **A field, not a burst:** 75 clouds spread through depth; steady flight at `V = 3000`/s (no speck start). Clouds fade up out of the distance at `D_FAR = 42000` (14 s out), stream past, and nothing new arrives after `LAST_Z`, so the field thins before the fade-out. A lane down the middle is kept clear. 38 s.
  - **15 video clouds** in the main area (two placed far out), alternating the two clips, three loop offsets, random mirror / roll / size. **60 procedural puffs** (`puff()`: soft billows, teal palette, six textures made once, no thin ridge lines because those looked like fingerprints up close) in the outer areas and the distance. Each cloud is positioned for a random distance 9000–30000 (`Dref`), and far-placed ones are made bigger, so the outer screen and the distance are never empty.
  - A cloud we fly into thins out over about a second (`ss(300, 3300, D)`) so nothing blinks off.
  - **Ceiling and house left** as in v02 (inside the cloud: 3000 / 3800 px half-width, grows 45%, 900 px/s, softened), now only for clouds that leave the main screen through the top (ceiling) or left (house left); `SIDE_GAIN = 0.3`.
  - Measured over the star flow: mean luma A 0.40 at 3 s, peak 0.50 at 15 s; B peak 0.39; ceiling peak 0.31; largest frame-to-frame change 0.009.
- **v03 approved** (Troy: "looks fantastic"), with one change for **v04:** a gentler opening. `LEAD = 4 s`: the whole field starts 4 s of flight further away and the fade-in is 5 s (was 2 s), so it no longer bursts in; everything after is v03 shifted 4 s later. Clip is 42 s.
- **Masters (2026-12-08):** `masters/ice_cloud_field/ICE_CLOUD_FIELD_{A_Upstage_3840x1536,B_HouseLeft_3648x576,CEILING_2160x3840map}_v04_42s_60fps_HEVC10.mp4` (79, 4 and 7 MB), 2520 frames each, cloud on pure black for a Screen/Add layer; start together on a 24 s star flow boundary like the other overlays. Checked: first and last frames true black (10-bit luma 64), chunk joins seamless, ceiling unused area black (within 4 of 1023), main-screen mean brightness peaks 0.43 at 19 s, largest frame-to-frame change 0.004. Previews: `previews/CLOUD_PASS_v03_field_allscreens_PREVIEW.mp4` (v03, all screens) and `previews/ICE_CLOUD_FIELD_v04_A_opening_0-12s_frommaster_PREVIEW.mp4` (the new opening, from the master).
- **Rendering:** `scripts/render_cloud_chunked.py OUTDIR FRAMES1,FRAMES2 A CEIL B` (60-frame chunks, lock files, several workers at once, resumable). Renderer sped up about 4× for the masters: affine warps instead of per-pixel maps, soft layers drawn at half resolution, clip frames decoded once into a memory-mapped `.npy` shared between workers. Main screen about 3–5.5 s per frame; with two workers about 1.6 h for A, then about 50 min for ceiling + house left. **Only one ceiling worker at a time** (two 2160 × 3840 encoders ran out of memory and failed a chunk); a house-left worker can run beside it.
- **Limit:** the clips are 1924 px wide, so video clouds are soft when they fill the main screen; a Topaz upscale of the clips would fix it.

### 4i. Easter egg 5: wreckage drift-bys (torn module v03 masters done, 2026-12-09)
- **Idea (Troy):** Veo clips of space wreckage and debris floating past one window, launched as their own overlay. Simplest version first: one screen (main), top to bottom.
- **Route that worked:** Veo makes the object **tumbling in place on black** (camera locked, object fully in frame); Claude adds the move. Black is fine for bright, side-lit objects; green screen isn't needed. Letting Veo do the crossing itself was discussed but gives no control over speed, direction or a clean exit. Prompt rules: pure black background, no stars/nebula, object well inside the frame, hard white key from one side plus soft fill on the shadow side (dark areas go see-through under Screen), no sparks/smoke/flare/motion blur, very slow motion; extend to about 15 s.
- **First source:** `source/wreckage/WRECK_torn_module_1920x1080_24fps_15s.mp4` (Troy's Flow clip: torn white cylindrical module with loose debris, tumbling gently forward counterclockwise; 1080p, 24 fps, 14.9 s, 358 frames; background close to black, debris touches the frame edges throughout).
- **`scripts/wreck_drift.py`:** scales the clip so the module is `size` × screen height (`OBJ_FRAC = 0.67` = module / source frame height, measured), fades the source frame's borders (`EDGE`), removes the black floor (`BLACK`), soft shoulder to 0.90 (`PEAK`), stretches time by `slow` with DIS optical-flow in-betweens (as `flowloop.py`), and slides it at constant speed from fully above to fully below the screen. `start`/`aim` = path (see v02). Master: fill on black, H.265 10-bit, for a **Screen** layer (Screen rather than Add: Add clips the white hull over bright nebula); `matte` also writes a greyscale `_MATTE` file in case the operator can mask with it. True alpha (ProRes 4444 / HAP Alpha / NotchLC) can be made from the same render if asked.
- **v01 preview:** `size=0.40 xc=0.70 slow=2` → 29.75 s, about 82 px/s at 4K (the source's length sets the slowest drift: a longer Flow extend, or a higher `slow` with more interpolation risk, makes it slower). `previews/WRECK_DRIFT_v01_A_PREVIEW_1280x512.mp4` (Screen over the star flow). Masters not rendered; waiting on Troy's notes. Under Screen the dark interior of the torn end shows the nebula through it.
- **v02 (Troy's notes on v01: too slow, wants the full-speed tumble and a diagonal path):** `slow=1` (native tumble speed), straight path at constant speed from top right-of-centre (`start=0.58`, frame fully above the top) out through the bottom-right corner (`aim=1,1`; the frame centre line passes through the aim point; ends when fully off-screen). 14.9 s, about 210 px/s at 4K, on screen about 12 s. `previews/WRECK_DRIFT_v02_A_PREVIEW_1280x512.mp4`. **The source clip does not loop** (first vs last frame differ about 23× a normal frame step, no repeating frame found), so the clip length caps the time on screen at native speed; for a longer, slower pass, extend it in Flow.
- **v03 (Troy: add a gentle 2D spin; v02 too transparent):** `spin=3` (3°/s counterclockwise about the frame centre, about 45° over the pass). Transparency came from the Screen blend, so v03 is a **solid (over) composite with a matte**: a soft brightness key for debris and edges, plus a solid silhouette (threshold 0.035, morphological close, holes filled, slightly blurred) so the hull and its dark torn-open interior are opaque. The fill master stays premultiplied on black (still usable alone with Screen); `matte` writes the matching `_MATTE` file. Entry and exit now use the content radius, so the rotated frame is fully off-screen at both ends; path 57°, about 270 px/s at 4K. `comp=screen` previews the old see-through look. `previews/WRECK_DRIFT_v03_A_PREVIEW_1280x512.mp4`. **Delivery now needs a matte the operator can use** (fill + matte pair, or one file with alpha: ProRes 4444 / HAP Alpha / NotchLC).
- **Masters (approved v03, 2026-12-09):** `masters/wreck_drift/WRECK_DRIFT_TORN_MODULE_A_Upstage_3840x1536_v03_15s_60fps_HEVC10.mp4` (fill, premultiplied on black, 9.6 MB) and `..._HEVC10_MATTE.mp4` (matte, 5.7 MB), 892 frames each, main screen only. Command: `wreck_drift.py SRC OUT 3840 1536 matte` (defaults = v03: `size=0.40 start=0.58 aim=1,1 spin=3 slow=1`); about 9 min on the 2-core workspace, peak about 4 GB with both encoders (the source is decoded once to a memory-mapped temp file). Checked: first and last frames empty (fill and matte at 10-bit black 64), mid-clip solid area at full matte.
- **ProRes 4444 with alpha (Troy's ask):** the full-res .mov is about **440 MB** for 15 s, too big for GitHub (100 MB) or the Drive connector (3 MB), so it's built on Troy's machine from the fill + matte pair: double-click **`MAKE_PRORES_ALPHA.bat`** (Windows) or `bash scripts/make_prores_alpha.sh` (Mac); output in `prores_alpha/` (git-ignored). Straight alpha by default; `premult` argument for premultiplied. Verified here: 892 frames, ProRes 4444, alpha 0 → 1.0, solid colour matches the fill, composite over the star flow correct; about 5 min on 2 cores. ffmpeg notes: the matte's limited range is mapped explicitly (`extractplanes=y,lut=(val-64)*1023/876`), `alphamerge` on gbrp10le (on gbrp16le the alpha topped out at 0.996), and the alpha is re-merged after `unpremultiply` (which trims it to 1020/1023). `MAKE_PRORES.bat` would also turn these two files into separate ProRes 422 files; not needed.
- **More prompts given to Troy (2026-12-09):** damaged 70s satellite with gold foil, torn solar array, abandoned 70s capsule, small debris cluster. Each new clip: measure `OBJ_FRAC`, then the same script.
- **Matte fix explored, then dropped (2026-12-09):** Troy saw black fringes and black debris bits in the v03 ProRes over blue; `wreck_drift.py` gained `klo/khi/thr/choke` and `solid=all|module|none` (`klo=0.05 khi=0.20 thr=0.06 choke=3 solid=module` cleared them in stills), but Troy then dropped the torn module re-render. v03 stays the delivered master.

### 4j. Easter egg 6: floating helmet (v02 masters done, 2026-12-09)
- **Idea (Troy):** a NASA helmet with its air hose, tumbling, gently floating bottom to top through a **9:16 frame**, never touching the frame's left or right edge, so the operator can place and scale that frame anywhere on the main screen or house left.
- **Source:** `source/helmet/HELMET_tumble_loop_greenscreen_1920x1080_24fps_7.9s.mp4` (Troy's clip, **green screen**, 190 frames, locked camera). It loops: the jump from the last frame to the first (1.5) is smaller than a normal frame step (1.8), so the tumble can run any length.
- **`scripts/helmet_float.py`** (new; borrows ideas from `wreck_drift.py`, which it doesn't edit): green-difference key (`g - max(r, b)`, solid at 0.06 or below, clear at 0.17 or above; the backdrop measures 0.22–0.30), despill, soft shoulder to 0.90. Only the object's own connected shape is kept: a 4 px speck in the backdrop's bottom-left corner was keyed in and shrank the fit. Keyed frames are cached once (float16 memmap in `/tmp`). The tumble runs at source speed (`slow=1`) with DIS optical-flow in-betweens for 60 fps, wrapping frame 189 → 0. The object rises at constant speed from fully below the frame to fully above it over `dur` (20 s), with a slow side-to-side S (`sway` 0.035 W) and a gentle rock (`roll` ±5°). **The size is fitted automatically** so that on every frame, at every rotation, the object stays inside `margin` (6% of W) on both sides. At 720 × 1280: scale 0.878, up to 601 px wide, about 105 px/s; columns used over the whole clip 49–672 of 0–719 (measured); first and last frames empty.
- **v01 preview:** `previews/HELMET_FLOAT_v01_9x16_PREVIEW_720x1280.mp4` (solid over a crop of the star flow A preview, upscaled, so the background is soft). Masters not rendered; waiting on Troy's notes.
- **v02 (Troy: v01 far too big, wants about 15% of that):** new `size` setting = fraction of the largest size that fits the margins; `size=0.15` → scale 0.132, helmet up to 90 px wide in the 720 px frame (about 12.5% of the width), columns used 294–426, rise about 70 px/s at 720 × 1280 (105 px/s at 1080 × 1920), 20 s. Sway (±3.5% of W) and rock (±5°) unchanged, so the sway is now large relative to the helmet. `previews/HELMET_FLOAT_v02_size15_9x16_PREVIEW_720x1280.mp4`. At this size the source has detail to spare (shown at about 0.2× source size in a 1080-wide master).
- **Masters (v02, 2026-12-09):** `masters/helmet_float/HELMET_FLOAT_9x16_1080x1920_v02_20s_60fps_HEVC10.mp4` (fill, premultiplied on black, 4.5 MB) and `..._HEVC10_MATTE.mp4` (matte, 2.6 MB), 1200 frames at 60 fps. Command: `helmet_float.py SRC OUT 1080 1920 size=0.15 matte` (about 4 min). At 1080 wide: scale 0.197, helmet up to 135 px wide, rise about 105 px/s. **ProRes 4444 with alpha:** double-click `MAKE_PRORES_ALPHA.bat` (or `bash scripts/make_prores_alpha.sh`), output `prores_alpha/helmet_float/..._PRORES4444_STRAIGHT.mov`. Tested here with the .sh: 99 MB, 1200 frames, alpha 0 → 1.0, first and last frames fully clear, helmet within columns 420–640 of 0–1079 over the whole clip; about 2 min on 2 cores. Playback: a ProRes alpha layer the operator can place and scale anywhere on A or B (the 9:16 frame on B at full height is 324 × 576, so the helmet would be about 40 px wide there).
- **v03, right to left (Troy, 2026-12-09, from another chat):** the same helmet rising bottom → top while also drifting **right to left**, in a **16:9 frame** so there's room to travel sideways. New options in `helmet_float.py` (defaults unchanged, so v02 renders the same): `xin`/`xout` = path centre at start/end as a fraction of W (here 0.8 → 0.2; the margins are checked along the whole path) and `scale` = fixed object scale (here the v02 size: 0.197 at 1920 wide, 0.131 in the 1280 × 720 preview, helmet up to about 135 px wide at 1920). Sway and rock as v02. 20 s; in the preview it rises 845 px at 42 px/s and uses columns 231–1040 of 0–1279; first and last frames empty. `previews/HELMET_FLOAT_v03_RtoL_16x9_PREVIEW_1280x720.mp4`. **Masters (v03 approved, 2026-12-09):** `masters/helmet_float/HELMET_FLOAT_RtoL_16x9_1920x1080_v03_20s_60fps_HEVC10.mp4` (fill, 3.9 MB) and `..._HEVC10_MATTE.mp4` (2.2 MB), 1200 frames at 60 fps. Command: `helmet_float.py SRC OUT 1920 1080 xin=0.8 xout=0.2 scale=0.197 matte` (about 4 min); helmet up to 135 px wide, rises 1265 px at 63 px/s. Checked: first and last frames empty, helmet within columns 347–1561 over the whole clip, centre about (1452, 1008) at 2 s, (947, 511) at 10 s, (449, 37) at 18 s. ProRes 4444 via `MAKE_PRORES_ALPHA.bat` as the other overlays.

### 4k. Easter egg 7: floating astronaut (v02 masters done, 2026-12-09)
- **Idea (Troy):** an astronaut gently floating, small, across house left (B).
- **Sources:** `source/astronaut/ASTRO_float_greenscreen_clip{1,2,3}_1920x1080_24fps_7.9s.mp4` (Troy's clips, **green screen**, 190 frames each). All three start and end on the same pose, so they chain in any order (end → start jump 1.8–2.4, the same as a clip looping onto itself). Each eases in over its first ~0.75 s and slows almost to a stop over the last ~1.5 s.
- **`scripts/astro_float.py`** (new; keying as `helmet_float.py`): chains the clips in `order` (default 1,2,3,1,2), plays the last `tail` = 1.5 s of each at `tailspeed` = 2× (Troy's idea) and the first `head` = 0.75 s at `headspeed` = 2× too, speed changes eased over 0.5 s; each join is a `bridge` = 0.2 s optical-flow morph from one clip's last frame to the next one's first (at first it was one frame and measured as a hop). Size by `height` (astronaut height / H, median over the clips; 0.35 = about 202 px on B); slow bob (`bob` 0.05 H) and rock (`roll` ±4°); crosses right → left (`ltr` to flip) from fully off-screen to fully off-screen over the whole chain. `measure` prints the astronaut's in-place motion per frame (for checking joins without watching).
- **Measured (v01 settings):** each clip lasts 6.91 s → 34.5 s, about 114 px/s on B at full res (40 px/s in the preview). In-place motion: median 3.7, 95th percentile 6.4; joins peak 2.9–5.5 (no hop), but each join still has a slower second (1.1–1.9), from the clips' own easing.
- **v01 preview:** `previews/ASTRO_FLOAT_v01_B_PREVIEW_1280x202.mp4` (solid over the B star flow preview). 
- **v02 (Troy: v01 "looks great"; enter higher, exit lower):** `yin=0.30 yout=0.70 bob=0.03`: the centre drifts linearly from 30% to 70% of B's height across the pass (about 230 px at full res), bob reduced to ±3% so the figure stays inside the screen (worst case top 25 / bottom 177 of 202 in the preview). Everything else as v01. `previews/ASTRO_FLOAT_v02_highlow_B_PREVIEW_1280x202.mp4`.
- **Masters (v02 approved, 2026-12-09):** `masters/astro_float/ASTRO_FLOAT_B_HouseLeft_3648x576_v02_34.5s_60fps_HEVC10.mp4` (fill, premultiplied on black, 6.4 MB) and `..._HEVC10_MATTE.mp4` (3.1 MB), 2072 frames at 60 fps, house left only. Command: `astro_float.py OUT 3648 576 clips=C1,C2,C3 yin=0.30 yout=0.70 bob=0.03 matte` (about 7 min). **ProRes 4444 with alpha:** `MAKE_PRORES_ALPHA.bat` → `prores_alpha/astro_float/..._PRORES4444_STRAIGHT.mov`. Tested here with the .sh: 204 MB, 2072 frames, alpha 0 → 1.0, first and last frames fully clear, figure within rows 88–493 of 0–575; centre moves from about (3227, 215) at 5 s to (369, 352) at 30 s. Cue it like the other overlays (own layer on B, on a 24 s star flow boundary if it should line up with anything).

### 4l. Easter egg 8: alien peek (v02 masters done, 2026-12-09)
- **Idea (Troy):** two glamorous, almost-human aliens dressed for a 1970s space gala rise into the window, study the room with wary curiosity (not smiling), then sink away. They enter and leave through the **bottom edge only**, with clear space at the other three edges, so the operator can rotate the clip onto any edge of any screen. On the main screen the bottom centre is the DJ booth, so there the top edge (rotated 180°) or a side edge is likely.
- **Prompts (given 2026-12-09):** a Nano Banana still on flat #00FF00 (no green or teal on skin, hair or outfits; sleek hair, no feathers), then two Flow clips: A = green start frame → the still (rising in), B = the still → green end frame (studying, then sinking away). Earlier rounds (cartoon, iridescent cartoon, photoreal creatures) were steps toward this. Also given: a space lowrider prompt (floating in place on black, still as start AND end frame for a loop), no clip yet.
- **Sources:** `source/aliens/ALIENS_A_rising_1920x1080_24fps_7.9s.mp4` and `ALIENS_B_study_sink_1920x1080_24fps_7.9s.mp4` (190 frames each, 24 fps). The backdrop is a mid green with a soft vignette (green difference 0.24–0.38), not #00FF00. The join (A's last frame vs B's first) differs by about 7/255 on average. Subjects span columns 106–1673 and rows 326–1079 of 1080; A starts and B ends on empty green.
- **`scripts/alien_peek.py`:** joins A and B with an 8-frame dissolve (`xf`), green-difference key (`g - max(r, b)`, solid at 0.08 or below, clear at 0.20 or above; clean on hair, sequins and the star glasses), despill, soft shoulder to 0.90, DIS optical-flow in-betweens to the output frame rate. 15.46 s. Preview: the 16:9 frame scaled to the screen width and anchored to the bottom (the subjects fit inside the main screen's 2.5:1 crop). Master modes: `matte` (H.265 fill + `_MATTE`, for `MAKE_PRORES_ALPHA.bat`) or `prores` (one ProRes 4444 with alpha), at the frame size given (keeps 16:9).
- **v01 preview:** `previews/ALIEN_PEEK_v01_A_PREVIEW_1280x512.mp4` (solid over the star flow, bottom-anchored). Masters not rendered; waiting on Troy's notes and the delivery size (1920 × 1080 native, or 3840 × 2160 upscaled; a Topaz upscale of the sources would be sharper than mine).
- **v02 preview (Troy: v01 too cropped, the man's hair went out of frame):** the preview now scales the clip so its highest point over the whole clip (source row 276 of 1080, measured from a key of every 3rd frame) sits `toppad` = 4% below the screen's top edge: scale 0.611, frame 1174 × 660, bottom-anchored and centred. Only the preview placement changed; masters always keep the full 16:9 frame, so nothing is cut there. `previews/ALIEN_PEEK_v02_A_PREVIEW_1280x512.mp4`.
- **Masters (approved v02, 2026-12-09):** `masters/alien_peek/ALIEN_PEEK_1920x1080_v02_15s_60fps_HEVC10.mp4` (fill, premultiplied on black, 24.6 MB) and `..._HEVC10_MATTE.mp4` (matte, 6.5 MB), 1920 × 1080 (native, Troy's choice), 929 frames at 60 fps, 15.46 s. Command: `alien_peek.py CLIP_A CLIP_B OUT 1920 1080 matte` (about 4 min). Checked: first and last frames empty (fill and matte at 10-bit black 64), mid-clip solid at full matte. **ProRes 4444 with alpha:** `MAKE_PRORES_ALPHA.bat` → `prores_alpha/alien_peek/..._PRORES4444_STRAIGHT.mov`; tested here with the .sh: 929 frames, ProRes 4444 with alpha, about **830 MB** (the sequins compress poorly). Playback: the operator places, rotates and scales it in disguise (pixel-perfect or feed mapping, not the default stretch).
- **disguise placement:** content at any resolution plays, but the default Direct mapping stretches it to the screen. For flexible overlays like this, the operator uses pixel-perfect (or fit) in the Direct mapping, or a Feed mapping, then positions, rotates and scales it; the Video layer's speed property (0.5 = half speed) can retime it, probably with plain frame repeats.

### 4m. Easter egg 9: saucer fly-over (v02 masters done, 2026-12-09)
- **Idea (Troy):** a ship in the spirit of a classic sci-fi tramp freighter comes out of the distance on the main screen, flies straight at the room and over the front screen, then streaks over the ceiling panels. **Not a copy of any film ship:** an original 70s retro freighter (long chunky modular hull, rounded nose with a central bubble cockpit, two big engine nacelles on stubby rear wings, three-fin tail, white/off-white panels with mustard, burnt-orange and teal stripes, amber running lights, turquoise engine discs).
- **Design change (Troy, 2026-12-09): flatter, disc-like.** Now a wide, flat 70s cargo saucer, still its own design: low central dome cockpit with a window band, ring of round portholes around the rim, panelled upper hull with cargo hatches, mustard / burnt-orange / teal stripes around the rim, amber rim lights, a bank of turquoise engine exhausts along the rear of the rim (gives it a front and back for the flight), three folded landing legs underneath. New Nano Banana prompts given for the front three-quarter view and the underside; the hovering Flow clip prompt is unchanged apart from rim lights chasing round.
- **Route proposed (as the wreckage and astronaut: AI makes the object in place, Claude does the flight):** Nano Banana still 1 = three-quarter front view from slightly below, on #00FF00; still 2 = the same ship from directly below, nose right. Flow clip 1 (start frame = still 1) and clip 2 (start frame = still 2): ship hovering in place, locked camera, gentle bob/bank, engines pulsing, flat green. Prompts given 2026-12-09 (no green on the ship, crisp engine discs with no bloom/flare, no motion blur, no stars/smoke, generous margin).
- **Claude's side (planned):** A: speck slightly above centre (clear of the DJ booth), growing in true perspective (size ∝ 1 / time to arrival, like the nebula ring), rising so it leaves through A's top edge at full size; the front-to-underside change of view happens at that edge. Ceiling: the underside clip slides fast along the strips upstage → downstage (same direction as the ceiling star flow), timed to continue A's exit; engine glow and a short streak added procedurally if wanted. House left not involved unless Troy asks. About 12–15 s. Delivery as the other solid overlays: fill + `_MATTE` per screen for `MAKE_PRORES_ALPHA.bat`.
- **Alternative offered:** one Flow clip of the whole approach (tiny ship far away flies at a locked camera and passes overhead out of the top edge) gives natural perspective but less control of timing and a harder hand-off to the ceiling.
- **Sources (Troy, 2026-12-09):** `source/saucer/SAUCER_side_hover_greenscreen_1920x1080_24fps_7.9s.mp4` (**side-on**, nose left, engine bank glowing at the right end, registration CS-714; not the three-quarter front view asked for) and `SAUCER_underside_hover_greenscreen_..._7.9s.mp4` (from below, engines left = nose right). Bright #00FF00 (green difference about 0.85), ship well inside the frame, 190 frames each. **Neither loops** (last → first 5–7× a normal step).
- **`scripts/saucer_flyover.py`** (new): key as `helmet_float.py` but `klo=0.15 khi=0.45` for the brighter green. **A:** perspective flight at a fixed height above eye level: on-screen width w = `w1`·W·τ/(ta+τ−t) for the last `keep` = 4 s (τ = 0.35 s), a constant zoom rate before that (as the nebula ring's speck start); the centre rises as y = `yh`·H − k·w with k set so the saucer's bottom edge reaches row 0 exactly at `ta` = 12 s; drifts slightly left (`drift` −0.06, matching its nose-left heading); 1.5 s fade-in; the side clip **ping-pongs** so the approach can be any length. At 4K: 37 px wide at 0 s (centre 2148, 631), 232 px at 8 s, 747 px at 11 s, 2880 px (`w1` 0.75) as it leaves. **Ceiling:** physical strip in landscape (x = upstage → downstage, y = across), the underside clip at `dc` = 1.25 × the ceiling width (1200 px; the rims are cut by the outer strips), entering at `ta − lead` (0.25 s, while its rim is still leaving A) and crossing 4800 px in `tc` = 2.6 s (about 2300 px/s), 5-sub-frame motion blur. `CEILMAP` packs into map v2. Total 14.95 s.
- **Not physically matched on purpose:** at A's exit the saucer is 2880 px wide, but on the ceiling it's 1200 px (at true size it would be 3× the ceiling's width and read as a grey wash).
- **v01 preview:** `previews/SAUCER_FLYOVER_v01_A_and_ceiling_PREVIEW_1280x772.mp4` (A over its star flow on top, the ceiling strip over the ceiling star flow below, upstage on the left). Masters not rendered; waiting on Troy's notes. Master plan: `A` 3840 × 1536 and `CEILMAP` 2160 × 3840, fill + `_MATTE` each for `MAKE_PRORES_ALPHA.bat`.
- **v02 (Troy: 30% faster):** new `speed` setting divides every flight time (`ta`, `keep`, `tau`, `tc`, `lead`, `fade`); the hover motion inside the clips is unchanged. `speed=1.3`: leaves A at 9.23 s (width 747 px at 8.5 s at 4K), ceiling crossing 2.0 s from 9.04 s (about 3000 px/s), total 11.64 s. `previews/SAUCER_FLYOVER_v02_speed130_A_and_ceiling_PREVIEW_1280x772.mp4`. Master plan unchanged, with `speed=1.3`.
- **Masters (v02 approved, 2026-12-09):** `masters/saucer_flyover/SAUCER_FLYOVER_A_Upstage_3840x1536_v02_11.6s_60fps_HEVC10.mp4` (fill, 3.0 MB) + `_MATTE` (1.0 MB) and `SAUCER_FLYOVER_CEILING_2160x3840map_v02_11.6s_60fps_HEVC10.mp4` (fill, 4.6 MB) + `_MATTE` (0.8 MB), 698 frames each at 60 fps, map v2 for the ceiling. Commands: `saucer_flyover.py SIDE UNDER OUT A speed=1.3 blur=5 matte` (about 6 min) and the same with `CEILMAP` (about 8 min); run one after the other. **Play both together** (same start frame); the saucer is visible on A in frames 3–553 and on the ceiling in frames 542–661 (0.2 s overlap at the hand-off). **ProRes 4444 with alpha:** `MAKE_PRORES_ALPHA.bat` → `prores_alpha/saucer_flyover/`; tested here with the .sh: A 100 MB, ceiling 233 MB, alpha 0 → 1.0, first and last frames clear, ceiling unused area black (stray alpha at most 256/65535 along a block edge, codec noise); about 9 min on 2 cores for both.

## 5. Current deliverables (all 24 s, 60 fps, **H.265 10-bit** (`_HEVC10`), in `masters/`)
| Look | Screens | Folder | Details |
|---|---|---|---|
| Nebula drift (B v05, ceiling v04 on map v2) | B, ceiling | `nebula_drift/` | Slow parallax drift (4–18 px/s), churning clouds, sub-pixel twinkling stars, 6 s crossfade at the loop point. The ceiling has no edge darkening. Approved. |
| Lava neon v04 (ceiling v05 on map v2) | A, B, ceiling | `lava_neon/` | Glowing neon wax with no shine. Blob size scales with screen height. Ceiling has no pools. Approved. |
| Lava classic v05 big (ceiling v06 on map v2) | A, B, ceiling | `lava_classic/` | Red/orange on blue. Blob radius 150–250 px, the same physical size everywhere, about 60–70% coverage. B uses 8 blobs. Approved ("looks great"). |
| Star flow v01 | A | `masters/star_flow/` | Troy's Gemini star-field image (`source/starfield_nebula_bg_2576x1029.jpg`, 2.5:1) as a nearly still backdrop with gentle cloud churn (9 px at 4K, none on the image's own stars), plus a procedural 3D star field drifting slowly toward camera. Depth wraps once per 24 s, so the loop is seamless with no blend. Typical star speed is about 55 px/s at 4K. `scripts/starflow.py`. **Approved; master rendered 2026-11-30 (53 MB).** |
| Star flow B lateral v02 | B | `masters/star_flow/` | Same backdrop (a centred horizontal band of the image, upscaled about 1.4×) and the same star style. Stars glide right to left at **half** the main screen's speed (Troy: matched speed felt 2× too fast on the side screen), so `speed=0.5`: median about 28 px/s at full res, 19–95 by depth and density (about 330 visible). Each star lives exactly one 24 s loop (2 s fade in and out) so the loop is seamless with no repeating pattern. Flag: `lateral`. **Approved; master rendered 2026-11-30 (11 MB).** |
| Star flow ceiling v01 | Ceiling | `masters/star_flow/` | Stars glide along the strips **away from the DJ** (upstage → downstage) at the side wall's half speed (`lateral speed=0.5 count=1.85`; median about 28–31 px/s at full res). The backdrop is a centred band of the image, upscaled about 1.9× because the strip is 5:1. Preview shows the physical strip with the DJ end on the left (`flipx`). Master: `starflow.py BG OUT 4800 960 lateral pxscale=1 speed=0.5 count=1.85 ceilingmap` renders the strip, rotates it and packs it into the 2160 × 3840 map. **Approved; master rendered 2026-11-30 (40 MB).** Checked: stars move down the canvas (downstage) in both pieces, the unused area is black, and the seams match. |
| **Warp speed event masters (final, 2026-11-30)** | A, B, ceiling | `masters/warp/` (9 files) | Built from the star flow scene (star flow loops untouched, verified bit-identical). **V1:** `hold=2 ramp=2.5 rampout=4 peak=18.6 tail=return`, 8.5 s (510 frames), peak 17.7× (3 whole loops), 2 s at peak, gentler 4 s slowdown. **V2:** `hold=3 ramp=3 rampout=3.55 peak=18.6 tail=return`, 9.55 s (573 frames), peak 18.9× (4 loops), slowed to V1's speed per Troy. **V3:** `hold=8 ramp=5 peak=85 tail=black`, 18 s (1080 frames), full warp 85×, fades to pure black while decelerating; Troy: "fantastic". V1 and V2 start AND end on the star flow loop frame (cloud churn and twinkle held still during the clip; stars travel whole loops); V3 starts on it. Checked on the masters: transitions differ from the star flow masters by under half an 8-bit level (separate-encode noise). Encoded with a **40 Mbps ceiling** (`maxrate=40000`) because fast streaks at CRF 14 would be about 400 MB; the largest file is 85 MB. Look: blue/white/teal streaks, extra warp-only streaks, and a backdrop that blurs, dims and cools; A from the centre with a central glow, B right to left, ceiling front to back (map v2). **Playback:** cue each clip exactly at the end of a 24 s star flow cycle; after V1/V2 resume star flow from frame 1; all screens switch together. Previews: `previews/WARP_V*_allscreens_PREVIEW.mp4` (V1/V2 = `_v2_`). |
| **Fast set, 5× baseline (2026-12-02)** | A, B, ceiling | `masters/star_flow_fast/` (3), `masters/warp_fast/` (9) | Kept completely separate from the normal star flow and warp (those outputs verified bit-identical after the script change). Troy wanted a faster baseline flow; 3× was too slow, **5×** approved. Speed must be a whole multiple of normal so the 24 s loop stays seamless; the fast loop frame is identical to the normal loop frame. **Fast star flow:** `base=5` (short streaks, no warp colour). **V1-fast:** `warp hold=2 ramp=2.5 rampout=4 peak=18.6 tail=return from=1 to=5`, 8.5 s, starts on the NORMAL star flow, ends at fast speed on the fast loop frame (peak 15.6×). **V2-fast:** `warp hold=3 ramp=3 rampout=3.55 peak=18.6 tail=return from=5 to=5`, 9.55 s, fast → fast (peak 20.1×). **V3-fast:** `warp hold=8 ramp=5 peak=85 tail=black from=5`, 18 s, fast → black. Warp amount (colour, backdrop) is measured above the baseline, so it is 0 at both ends. **Playback:** normal star flow → V1-fast → fast star flow → V2-fast → fast star flow … → V3-fast; cue on a 24 s cycle boundary as before. |
| Pillars still v02 | A | `stills/` | Regraded Pillars at 3840 × 1536, sides extended with matching nebula. The 4300 × 1720 oversized plate is also there. |
| Pillars from Flow clip v01 | A | `pillars_flow_30fps/` | From Troy's 8 s Flow clip: push-in removed, slowed 3.4×, stars replaced. Still 30 fps, 720p, 8-bit H.264; redo from a 4K Flow export at 60 fps in H.265 10-bit. |

- **Sizes:** the full H.265 set is about 195 MB (12 masters), and the largest file is 53 MB (star flow A).
- **Ceiling files (2026-11-30):** repacked into the 2160 × 3840 map v2 canvas from the previous 960 × 5760 renders. Each strip uses the first 4800 px (upstage end), with one extra 10-bit encode generation (verified: placement difference 0.06–0.11 levels). The old 960 × 5760 files are in the git history.
- **Previews:** the files in `previews/` (H.264, 30 fps) still match these looks.
- **Old versions:** the earlier 30 fps and 8-bit H.264 masters were removed but remain in the git history.
- **Keyframe pulsing (measured 2026-11-14):** at each 1 s keyframe the encoder changes fine grain by about 0.6 of an 8-bit level, against about 0.16 between ordinary frames. That's normal codec behaviour and below visibility; the old H.264 masters were worse (about 0.9). Encoder settings meant to fix it, such as tune grain or flat I/P/B quality, made no difference.

## 6. What was tried and rejected (don't repeat)
- **Pillars loop v01:** slow camera float plus a small warp. Rejected as "just moved the position".
- **Pillars v02/v03:** procedural flow-map advection of the still. Rejected because it can't create new cloud detail, so it reads as smearing.
- **Conclusion:** use AI video (Flow/Veo) for evolving clouds, with Claude finishing the result: loop, grade, fit, stars.
- **Lava v01 (glossy specular):** "too artificial". Lava now uses emissive, unshaded glow.

## 7. Workflows
### Flow clip to 24 s loop (`scripts/flowloop.py`)
1. Troy generates in Flow, using Gemini Omni 1.1 Flash or Veo 3.1. Start frames, end frames and Extend all work.
2. For a native loop, chain clips: clip 1 starts on the still; clip 2 starts from clip 1's last frame (Save frame, then Frames to Video); clip 3 ends on the original still. Prompt for a locked-off camera with no zoom or pan.
3. Claude's processing:
   - measure camera zoom with dense optical flow (ORB features lock onto Flow's static star layer)
   - remove static stars and the moving flare by inpainting
   - counteract the constant zoom
   - stretch to 24 s with optical-flow in-between frames
   - smoothstep crossfade at the loop point
   - re-add procedural twinkling stars
4. Usage: `flowloop.py FRAMES_DIR ZOOM_TOTAL OUT.mp4 [test]`. The 2026-11-11 clip measured a total zoom of 1.0969. The script's `FPS`/`L` values are still 30/720, so set them to 60/1440.

### Scenic overlay for A (in progress, Troy's side)
- **Nano Banana:** Troy turns `source/BG1_wall_panels_reference.jpg` (white sci-fi wall panels, with mirrored text on the right half) into a 70s observation-deck wall.
  - The large octagonal viewport is filled with **pure #00FF00**: about 60% of the width and 70% of the height, centred, slightly above centre.
  - Above it, a "VIEWPORT 01 — DEEP SPACE" label.
  - Racing stripes in orange, mustard, teal and hot pink.
  - Readable, non-mirrored labels in a Futura/Eurostile style.
  - Off-white rather than blown-out whites.
- **Claude, once he sends it:**
  - chroma-key the window into a clean mask
  - fit to 3840 × 1536 and soften hotspots
  - deliver the plate and mask as separate layers (PNG with alpha; check with the operator how they want alpha video, since H.265 10-bit has no alpha in most players)
  - composite over a nebula or Pillars loop for a preview

### Delivery format
- **Current:** H.265 10-bit masters straight from the renderers (see section 2). Download them from `masters/` and hand them over as they are.
- **No longer needed:** the ProRes tools (`MAKE_PRORES.bat`, `scripts/make_prores.ps1`, `scripts/make_prores.sh`) stay in the repo in case the operator switches back. They now read H.265 too.

## 8. Scripts (`scripts/`, run from any folder; output goes to `$LED_OUT`, default `./out`)
| Script | What it does | Key settings |
|---|---|---|
| `render2.py` | Nebula drift for B, written in chunks | `python3 render2.py full LO HI` writes `partB_LO.mp4` (it also writes a `partC_LO.mp4` for the dropped screen C; ignore or delete it); join them with the ffmpeg concat demuxer. `test N` renders a test frame. `FPS=60`, `LOOP_S=24`, `XF_S=6`. |
| `render_ceiling.py` | Ceiling nebula, 960 × 5760 | Same chunk interface. Renders a 5760 × 960 strip and rotates it 90° counter-clockwise. |
| `lava.py` | Lava for any size | `lava.py OUT W H [seed=N] [nopools] [classic] [fixed] [big] [nb=N] [rotate] [test]`. Ceiling: `5760 960 ... nopools rotate` renders the strip and writes it rotated into the 960 × 5760 canvas (no re-encode). |
| `grade.py` / `widefill.py` | Pillars regrade and nebula-extended wide plate | `grade.py SRC OUT_SQ OUT_WIDE PALETTE_NPY TW TH` |
| `ceiling_map.py` / `repack_ceiling.py` | Ceiling map v2: pack a physical 960 × 4800 image or video into the 2160 × 3840 canvas | `repack_ceiling.py IN OUT` (IN = 960 wide, ≥4800 tall, top = upstage; uses the first 4800 rows). |
| `starflow.py` | Star flow over a background image, plus warp | `starflow.py BG OUT W H [fps=60] [preview] [test] [speed=1.0] [count=1.0] [lateral] [pxscale=N] [base=N] [warp hold= ramp= rampout= peak= tail=return/black from=N to=N shutter=] [maxrate=kbps] [lo= hi=]`. `lateral` = right to left (side screens). `base=N` = fast star flow at N× (whole number); `from=`/`to=` = warp start and end speeds (default 1 = normal). `ceilingmap` = ceiling master packed into map v2; `flipx` = mirror a preview. For a preview of a side screen, pass `pxscale=1280/3648` so stars keep their full-res proportions. Without `preview` it writes an H.265 10-bit master. For other screens, crop or extend the background to fit. |
| `pillars_flow.py` / `porthole.py` | Rejected procedural Pillars loops | Kept for reference. |
| `flowloop.py` | Flow clip to loop | See section 7. |
| `helmet_float.py` | Green-screen tumble loop floated bottom → top through a portrait frame (section 4j) | `helmet_float.py SRC OUT W H [preview=BG] [test=t,..] [dur=20] [margin=0.06] [sway=0.035] [roll=5] [size=1] [slow=1] [prores [premult]] [matte] [lo= hi=]` (v02: `size=0.15`) |
| `astro_float.py` | Green-screen clips chained and floated across a screen (section 4k) | `astro_float.py OUT W H clips=A,B,C [order=1,2,3,1,2] [height=0.35] [y= bob= roll=] [tail=1.5 tailspeed=2 head=0.75 headspeed=2 bridge=0.2] [preview=BG] [test=..] [measure] [matte] [prores] [ltr]` |
| `alien_peek.py` | Two green-screen clips joined, keyed and retimed; enters and exits through the bottom edge (section 4l) | `alien_peek.py CLIP_A CLIP_B OUT W H [preview=BG] [toppad=0.04] [matte] [prores [premult]] [still=t] [xf=8]` |
| `saucer_flyover.py` | Saucer from the distance on A, out of its top edge, then along the ceiling (section 4m) | `saucer_flyover.py SIDE UNDER OUT A\|CEIL\|CEILMAP\|preview [speed=1 ta=12 keep=4 tau=0.35 tc=2.6 lead=0.25 w1=0.75 yh=0.42 xh=0.56 drift=-0.06 dc=1.25 blur=3 slow=1] [bga= bgc=] [test=..] [matte] [prores]` |
| `nebula_ring.py` | Nebula ring fly-through overlay for A, B and the ceiling (section 4e) | `nebula_ring.py OUT A/B/CEIL/CEILMAP W H [preview] [test times=..] [alpha]`, or `OUT allscreens BG_A BG_B BG_CEIL` for the review comp. Timing and assumed room geometry are constants at the top. |
| `wreck_drift.py` / `make_prores_alpha.sh` | Wreckage drift-by overlay (section 4i); fill + matte → ProRes 4444 with alpha | `wreck_drift.py SRC OUT W H [preview=BG] [matte] [prores] [size= start= aim= spin= slow=]`; Windows: `MAKE_PRORES_ALPHA.bat` |
| `enc10.py` | Shared H.265 10-bit encoder used by `render2.py`, `render_ceiling.py` and `lava.py` | Renderers send 16-bit RGB frames. |
| `make_prores.sh` / `make_prores.ps1` | Batch ProRes conversion (no longer needed) | |

**Seeds and flags used:**
- Nebula: fixed inside the scripts.
- Neon lava: A seed=11, B 22, ceiling 44 + nopools.
- Classic lava: `classic fixed big`; A seed=11, B seed=22 nb=8, ceiling seed=44 nopools.

**Render times** (2-core cloud workspace, 60 fps):
- Ceiling nebula: about 65 CPU-minutes.
- Lava A: about 26–33 minutes.
- Lava ceiling: about 25 minutes.
- B: 5–15 minutes.
- Run two jobs in parallel with `xargs -P 2`.
- H.265 encoding adds about 30% to render time. A full re-render of the 8 masters takes about 2.5–3 hours.
- **Warp rendering:** the full-res H.265 encoder with streaks uses about 2.5 GB, so run only ONE A or ceiling warp job at a time (a house-left job can run alongside). The cloud workspace restarted twice during renders, so use `scripts/render_chunked.py` (240-frame chunks, resumable, joined losslessly; paths inside are for this workspace).
- **Memory (7 GB):** run at most 2 heavy jobs at once (an upstage or ceiling render uses about 2.5 GB with its encoder). Never load big decoded test clips alongside renders; that got renders killed on 2026-11-14. Don't let a job runner's file pattern match its own script.
- Python gotcha: multiplying float32 arrays by `np.cos(...)` scalars promotes them to float64, which makes renders about 2.5× slower. Wrap those scalars in `float()`.

## 9. Open items and ideas
1. **Scenic overlay for A:** waiting on Troy's Nano Banana result (see section 7).
2. **Pillars evolving loop:** get a better or 4K Flow clip, chained for a native loop, then run `flowloop.py` at 60 fps.
3. **Confirm with the operator:**
   - ceiling orientation, and 150 vs 140 tiles
   - pixel pitch per surface
   - whether H.265 10-bit 4:2:0 is right (vs 4:2:2), and how they want alpha for the overlay
   - **frame rate:** the operator floated 30 fps on 2026-11-14, but Troy chose to **stay at 60 fps for now**. If 30 is confirmed, the options are to re-render at 30 fps (about 1.5 h, cleanest; set `FPS` in `render2.py`, `render_ceiling.py` and `lava.py`) or to keep every other frame of the 60 fps masters (about 20 min, gives the same frames since all motion is periodic, with one extra encode generation).
4. **Warp-speed full-room idea:** one 3D star tunnel rendered per surface so the streaks continue across all screens and the ceiling. Needs screen geometry from C4D (OBJ/FBX) and the ceiling map. Alternative: one 360° equirectangular loop that disguise maps spatially.
5. **Ice cloud field overlay:** done (v04 masters 2026-12-08).
6. **Nebula ring overlay:** done (v04 masters 2026-12-02). Still to confirm with the operator: Screen or Add blend on its own layer. Real room geometry (B's physical length vs the ceiling) would fine-tune the side-screen speed.
7. **Wreckage drift-bys (section 4i):** torn module v03 approved and mastered 2026-12-09 (fill + matte; ProRes 4444 built locally with `MAKE_PRORES_ALPHA.bat`); more Flow clips coming.
7b. **Floating helmet (section 4j):** v02 mastered 2026-12-09 (1080 × 1920, 20 s, fill + matte; ProRes 4444 built locally with `MAKE_PRORES_ALPHA.bat`).
7c. **Floating astronaut (section 4k):** v02 mastered 2026-12-09 (house left 3648 × 576, 34.5 s, fill + matte; ProRes 4444 built locally with `MAKE_PRORES_ALPHA.bat`).
7d. **Alien peek (section 4l):** v02 mastered 2026-12-09 (1920 × 1080, 15.5 s, fill + matte; ProRes 4444 built locally with `MAKE_PRORES_ALPHA.bat`).
7e. **Saucer fly-over (section 4m):** v02 mastered 2026-12-09 (main screen 3840 × 1536 + ceiling map 2160 × 3840, 11.6 s, fill + matte; ProRes 4444 built locally with `MAKE_PRORES_ALPHA.bat`; play both together).
8. **More Easter eggs (ideas):** Sputnik-style satellite, tumbling 70s capsule, floating astronaut; the same one-scene-three-windows setup works for them.
   - **Distant space station (section 4f):** in planning. Waiting on Troy: build route (Claude blockout vs C4D render), path (A only, or A then house left), and station style (wheel or modular). Ask the operator whether a matte file can mask an overlay on black.
9. **Possible next steps:**
   - an After Effects `.jsx` setup (layered Turbulent Displace with Cycle Evolution, exact comps, render queue)
   - a GLSL shader for TouchDesigner or Notch for live fractal clouds
   - Notch running live on disguise as an "infinite" option
   - retro NASA label copy for the C4D panels

## 10. Claude's capabilities on this project (for expectations)
- **Can:**
  - procedural loops (noise, metaballs, particles) at any resolution, perfectly seamless
  - grading, compositing, keying, optical-flow retiming, stabilisation, encoding
  - scripts for After Effects, C4D, TouchDesigner, ffmpeg
  - prompts for Flow and Nano Banana
- **Cannot:**
  - generate images or video with AI models
  - watch video playback (Claude judges stills and measurements, so Troy's notes on motion are essential)
  - reach the open web from the workspace
  - use a GPU (the workspace has two CPU cores)
- **Workspace files don't carry over between chats.** The repo is the source of truth.
