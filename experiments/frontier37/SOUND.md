# Stereo first, optional echo later

Proposal only. The F37 patch leaves FAR, the tape recorder and sound unchanged.

## Stereo with the full FAR map

Use the existing voice walk. Preserve the mono accumulation, final clamp, readback and identical left/right output for old carts. For a new opt-in mixer, start with a two-bit route per voice (both, left, right, mute) latched alongside the frame's voice controls. Accumulate a separate stereo pair before the final scale and saturate once per output. Keep the mono sensor path unchanged. Hard routing needs no delay RAM or multiplier. Verify the Pocket output transport can carry distinct channels and version the SDK, reference and save state together.

Allow roughly 55–120 ALMs (6–18 LABs), zero M10Ks or DSPs, targeting no extra frame clocks by working inside the sample schedule. This excludes bridge changes. First measure zsnd worst-case event processing against 1,080 clocks per sample. Require identical legacy audio bytes and heard values, isolated left/right impulses and exact restore across an event boundary.

## Echo requires a memory decision

F36 maps logical FAR word addresses 0xff8000–0xffffff to the lower half of SRAM. The upper SRAM half belongs to tape. Reclaiming the lower half costs 32,768 FAR words (128 KiB, eight 4096-word pages). Never silently alias old data. My recommendation is to keep the normal map and offer a smaller FAR map only to carts with an explicit capability flag and a versioned state format. In that mode reject every access crossing the boundary, including page transfers and save imports, according to a published reference rule. Preserve program migration and zero the ring on entry.

| PCM ring at 48 kHz | Frames | Maximum nominal delay |
|---|---:|---:|
| Mono 16-bit | 65,536 | 1.365 s |
| Stereo 16-bit | 32,768 | 0.683 s |

Start with one mono send, one delayed read, feedback by signed shift, one saturating write and a return to both channels. At four clocks per halfword, raw service needs eight clocks per sample (0.74% of the bus), or sixteen for stereo (1.48%). Arbitration and turnaround are extra. Budget an additional 65–145 ALMs (7–21 LABs), zero M10Ks and zero DSPs for the mono shift design, including ring control but excluding platform-wide capability checks. Arbitrary gain could use one time-shared DSP. These are design estimates only.

Test tape ownership during worst-case recording, simultaneous requests at wrap, cold starts, save/resume including the ring and cursor, clipping and decay. Establish a bounded grant time before committing. A missed audio deadline, recorder corruption, extra input latency or any changed legacy sample rejects the design. Do not ship a reduced FAR map without owner approval.
