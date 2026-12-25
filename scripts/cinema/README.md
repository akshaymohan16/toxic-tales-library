# Adding a cinema episode

Use the approved research, story contest, editorial review, publication and
rights process. This directory holds source code only. The optics fixture has
no corresponding episode, paper, publication rights or release.

The build requires cinema for every production ID from TT-022 onwards.
TT-020 and TT-021 have study-locked Living Proof editions. The archive retains the previous exports. TT-019 and earlier stay on their original frozen dispatchers. For TT-022,
for example, write the original scenes in
`scripts/cinema/tt_022_v1.cpp`. Its first line identifies the exact episode
and paper. Replace the illustrative identifiers and scene names below.

```cpp
// TT_CINEMA {"id":"TT-022","doi":"10.0000/example","scenes":["reveal","measure","test","return","outcome"]}
```

Author the geometry and action for that study from scratch. Use the fixture
only to see how to write pixels. One self-contained, trusted translation unit
with standard headers compiles via g++ -std=c++17 -O3 -fopenmp on Linux.
Review the C++ before committing. A scene must work from an empty temporary
directory without extra files or network access. The six command arguments are
scene name, width, height, first frame, count and total frames. The last three
refer to the current shot, all indices start at zero and the frame rate is 24.
Write exactly count consecutive top-down RGB24 frames to standard output.
A cover requests one frame at its position in that same shot. Derive camera
motion from the frame index and total. Treat time as illustrative unless
working with a documented recording.

The following fields go inside the existing production object. Preserve
renderer, evidence, assets, credits, segments, story, motion and review
requirements. Use the SHA-256 of the completed source file. Each new topic
has its own file, with an ID matching the episode. Never edit a released file.

```json
{
  "renderer": "nature-motion-10",
  "scene_family": "cinema-tt-022-v1",
  "cinema": {"version": 1, "cpp_sha256": "<64 lowercase hex characters>", "cover_scene": "reveal", "cover_progress": 0.35},
  "cover_title": "An original question"
}
```

Shots use contiguous fractions within a spoken segment, including its pause.
Count each camera cut as its own shot. Use at least five distinct kinds.
Retain the production plan's 7–12 narration segments. The inherited encoder
accepts 35–80 seconds and at most eight seconds per shot. A 45–80 second
story also fits the prior journalism guideline. The renderer delivers a
native 1080 × 1920 cover and film. It checks every final picture packet
against the aligned clock, including the last fraction of a frame, and
verifies the AAC track duration separately. It never pads a missing shot.
The listed examples show alternative individual shot objects.

```json
[
  {"kind":"cg:reveal","caption_position":"bottom","emphasis":"drop","fx":[{"kind":"splash","at":0.55,"gain":0.55}]},
  {"kind":"study","asset":"movie","source_start":2.4,"crop":[60,40,184,156],"speed":0.5,"replay":true,"ring":[198,95,14,0.12,0.72]},
  {"kind":"reference","asset":"field","source_start":3.1,"speed":1},
  {"kind":"nature","asset":"photo","focus":[0.42,0.5]},
  {"kind":"cg:outcome","caption_position":"top","replay":true}
]
```

Use emphasis for one spoken word. The optional ring gives native pixel x, y,
radius and two fractional shot times. Crop is native x, y, width and height.
Video times are seconds from the first source frame. Verify the source
already has enough footage for the aligned duration and identify any native
slow motion. The renderer identifies footage type, speed changes and replay.
Keep credits and timing changes in the public research record. Sound cues
are original procedural effects from rain, splash, tap, drop, rush and rustle.
The cue start and gain are fractions. Use silence by leaving fx out.
Speech captions use the existing aligned phrases. Keep short phrases and
allow room for the logo and disclosures. The existing evidence_count shot
retains its strict metric and source rules.

Every credited asset needs id, media_type, sha256, creator, source_page,
license, license_url and changes. External video/* and image/* need the
exact HTTPS download url. Use text/x-c++ with the source digest for an
original code credit. Confirm applicable permissions independently. The
compositor needs no stock asset when all imagery is original and credited.

Run the existing script and automation tests plus the Reels-only check.
Restore approved releases using preserve_current_releases.py before
build_recast.py and package_review_recast.py --current. These are production
commands. The site includes all production episodes even before approval,
so keep private proofs outside episodes and site. A passing render grants
no approval. Complete independent review, review index and exact release
checks and verify public bytes under the existing process.

Preserve build_recast.py, build_cinema.py, production_cinema.py,
automation/field_footage.py and each released C++ file. Add topics by adding
one reviewed source and its episode. Changes to shared code require a new
versioned dispatcher delegating to this one for prior releases.
