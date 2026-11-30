# Render benchmark (2026-11-30 10:48Z)

```
OS                     Ubuntu 24.04.5 LTS / x86_64 / 4 CPU / 15 GB RAM
Node                   v22.23.5
npm                    10.9.9
Python (.venv)         3.13.18
Blender                4.5.17 LTS
FFmpeg                 6.1.1-3ubuntu5
remotion               4.0.547
@remotion/three        4.0.547
@react-three/fiber     9.8.2
three                  0.187.0
react                  19.3.1
typescript             5.9.3
numpy                  2.5.3
opencv-python-headless 5.1.0.95
scenedetect            0.7.3
yt-dlp                 2026.11.23
faster-whisper         1.2.1
elevenlabs             2.80.0
GPU                    none (no nvidia-smi, no /dev/dri)
```

## GPU detection
```
nvidia-smi: not found
/dev/dri:   
Blender Cycles CUDA none
Blender Cycles OPTIX none
Blender Cycles HIP none
Blender Cycles ONEAPI none
```

## Blender headless (build + rig + GLB export)
- 0.97 s (includes ~0.5 s Blender startup)

## Remotion + Three.js render: 240 frames (10 s of video)

| WebGL backend | concurrency | wall time (s) | render fps | realtime factor |
|---|---|---|---|---|
| swangle | 1 | 24.8 | 9.67 | .40x |
| swangle | 2 | 18.2 | 13.20 | .55x |
| swangle | 4 | 16.9 | 14.18 | .59x |
| swiftshader | 1 | FAILED (see output/bench/log_swiftshader_c1.txt) | - | - |
| swiftshader | 2 | FAILED (see output/bench/log_swiftshader_c2.txt) | - | - |
| swiftshader | 4 | FAILED (see output/bench/log_swiftshader_c4.txt) | - | - |
| angle | 1 | FAILED (see output/bench/log_angle_c1.txt) | - | - |
| angle | 2 | FAILED (see output/bench/log_angle_c2.txt) | - | - |
| angle | 4 | FAILED (see output/bench/log_angle_c4.txt) | - | - |
