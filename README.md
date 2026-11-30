# ROBLOX: Roblox-style animated Shorts pipeline

Automated pipeline: **Blender (GLB) → Three.js / React Three Fiber → Remotion → FFmpeg**, with output fixed at **360×640, 24 fps, 9:16**.

```bash
bash setup.sh                # install everything (Ubuntu 22.04/24.04, Node ≥ 20)
bash scripts/smoke_test.sh   # end-to-end verification
bash scripts/benchmark.sh    # render performance
```

See [CLAUDE.md](CLAUDE.md) for the objective, stack, mandatory settings and conventions.
