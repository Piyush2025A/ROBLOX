# Stories

One folder per episode. `story.json` is the source of truth: metadata, characters, locations and an ordered list of shots, each tied to a chunk of narration.
`python -m pipeline.story.build_storyboard stories/<id>` writes:
- `script.md`: narration, twist, clues, characters and locations
- `storyboard.md`: the timed shot list (frames at 24 fps, 360×640)
- `timeline.json`: machine-readable word and shot timing for Remotion

Timing is estimated until a voice track exists; then pass `--alignment words.json` (word timestamps) to re-time every shot and caption.
All stories, characters and names must be original (see CLAUDE.md).
