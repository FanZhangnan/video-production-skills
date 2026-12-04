# Google Flow / Image-to-Video Prompting & Visual QA Guide

Battle-tested rules learned from producing multi-shot product promo films with Google Flow (Veo 3.1 / Omni Flash).

## 1. Model & Credit Strategy

- Always verify the user's remaining credits and per-generation cost **before** running expensive Quality models (e.g., Veo 3.1 Fast / Omni Flash = 20 credits vs Veo 3.1 Quality = 100 credits).
- Validate composition and motion with Fast/Flash first; only spend Quality credits when the user explicitly approves.

## 2. Cinematographic Prompting Rules (Frames-to-Video)

1. **Positive-only, rich cinematographic description**:
   - **Never** write negative-constraint filler like `No people, no hands, no text, no watermarks`. Modern video models work far better when you describe what *is* in the scene with sensory, photographic detail (lighting direction, focal depth, texture, subtle motion).
   - Keep prompts richly structured: subject & anchor lock -> subtle natural motion -> lighting & atmosphere -> camera glide -> single-take continuity.
2. **Never mention physical camera rig hardware**:
   - **Avoid** words like `motorized slider`, `dolly track`, `gimbal rig`, `tripod`. Video models can literally render a black mechanical slider rail in the corner of the frame!
   - Instead, describe the **perceived optical motion**: `slow, imperceptible forward glide`, `gentle floating push-in`, `smooth, weightless drift`.
3. **Locking fragile product geometry (gift boxes, counts, blank tags)**:
   - For multi-item arrangements (e.g., 8 apples in a 2x4 gift box), explicitly anchor `continuous single shot, stationary gift box and undisturbed items` and animate *secondary environmental motion* (a single falling leaf landing on the cloth beside the box, warm sunlight gliding across the surface) rather than moving the product itself.
   - For blank tags/labels, specify the bare natural wood/paper grain catching sunlight so the model does not hallucinate random text.

## 3. Mandatory Visual & Audio QA Checklist

Inspect **every** generated clip frame-by-frame with `read_file` before editing:

- [ ] **Count & geometry integrity**: Products do not morph, melt, or change count (e.g., 8 items -> 6 or 9).
- [ ] **No jump cuts or sudden camera teleports**: Verify continuous motion from `00:00` to the final second.
- [ ] **No accidental rig/artifact intrusion**: Check corners and edges for hallucinated rails, hands, text, or watermarks.
- [ ] **Blank surfaces stay blank**: Tags/packaging without text remain clean.
- [ ] **Duration & resolution match**: Confirm with `ffprobe` (`width`, `height`, `r_frame_rate`, `duration`).
- [ ] **Audio polyphone check**: Always listen to synthesized Chinese voiceover with `read_file` to verify polyphones (e.g., 太行 `tài háng`, 河北岗底, brand names) before final muxing.
