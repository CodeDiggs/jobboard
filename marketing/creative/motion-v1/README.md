# iJobBoard motion prototype v1

Original 30-second programmatic 2.5D proof of motion; not final commercial art. John directed the visual treatment toward CYOA-vite/game-art production: soft painterly semi-realistic anime-style scenery, muted warm palette, natural lighting and clean shapes. The earlier photorealistic keyframe is reference only. No actual game art was copied.

## Reproduce

Install Python packages numpy, opencv-python, Pillow, scipy and system FFmpeg and eSpeak (British English). The renderer uses Lato fonts at /usr/share/fonts/truetype/lato/; change paths as needed. Supply earth_texture.png from the full source bundle saved in John's private iJobBoard Creative Production library. Alternatively the script can generate the texture using Natural Earth low-resolution public-domain data from the pyogrio test fixtures. Run python render.py output.mp4. The renderer uses a 960×540 raster at 24 fps, 720 frames and a 30-second timeline. python render.py --preview makes timecoded previews. All wave, shell, globe, road, car, sign and brand layers are independently computed. The signs are configured in destinations.json; retain five signs for this timing or edit SIGN_TIMES. The road and sign sequence are illustrative, not a geographic itinerary.

No 3D mesh, fluid simulation or professional voice recording is provided. The original procedural ambient soundtrack and eSpeak British-English narration are timing placeholders. The next iteration should refine layered game-art styling, water motion, globe-road integration and voice performance.

## Inventory

The same-day production census checked 04:04:41–04:04:46 UTC on December 14, 2026, from the Reliability branch. Five positive-count indexed markets selected, no zero-count referrals. Direct fresh HTTP retrieval was unavailable in the creative runtime; recheck before release. See destinations.json.

## Rights and verification

Procedural visuals and original synthesized soundscape. Earth land outlines: Natural Earth (public-domain). eSpeak synthetic narration is not a celebrity imitation; no third-party music clips. Lato is locally installed; no font binaries distributed.

The exact source file in the delivered archive and this Git blob match. Renderer SHA-256: 2117ae8de1d1bc44c43258364e012681e70b4d87d42a5ce9fc8e3186082828d2.
MP4 SHA-256: 92804bc54c644413a36ac7972921dcee42bd66ab42b619466976213b1871714b.
Source ZIP SHA-256: b2e1a6394e2d3e04636f85299ba9e1131621146dc214db9c20593cce09d131b9.

Rendered MP4 and full source ZIP (renderer, destination manifest, texture, soundtrack and instructions) saved in the private ChatGPT library and originating Creative Production & Animation conversation. Keep binary media off the repository to avoid unnecessary growth. No expenses, public distribution, advertising, or production deployment. Owner review is required before external use.
