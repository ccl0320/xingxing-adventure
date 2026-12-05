# 杏杏的大自然冒險 · Xingxing's Nature Adventure

A 3D side-scrolling platformer in an ink-wash (水墨) style. The hero is 杏杏, a grey-and-white bunny with a rigged skeleton (run / idle / jump / fall animations). The bunny runs through five scrolls of nature and collects light orbs on the way to 「光之原」.

You play it with **camera hand gestures**: you move, jump, draw ink bridges, swing a sword and carry rocks with your hand. Keyboard, mouse and touch work too.

## Play

Open `index.html` over **https** or **localhost**: browsers only allow camera access on secure origins. With GitHub Pages turned on, the game is served at:

`https://ccl0320.github.io/xingxing-adventure/`

To run it locally:

```bash
python3 -m http.server 8000
# then open http://localhost:8000
```

## Gestures

| Gesture | Action |
|---|---|
| Open palm, hand on left/right of the camera frame | Run left / right (centre = stop) |
| Fist | Jump (hand position still steers) |
| Index finger | Brush: line = ink-vine bridge or ramp · quick upward flick = super jump · circle = ink shield · zig-zag = ink lightning (clears enemies on screen). Point to aim (hollow ring), **hold still 0.4 s to put the brush down**, then draw; a label by the tip previews the result. **Curl the index finger to commit; open the palm to cancel** (mouse/touch: press to start, release to commit, Esc to cancel). While the brush is out the bunny stops and waits; after a stroke, re-centre your palm to run again |
| Index + middle finger (scissors) | Sword: slice ropes (drawbridges, hanging cages) and enemies |
| OK sign (thumb + index pinch) | Grab and carry rocks, stack them as steps |
| Fast palm swipe | Dash: smash cracked walls, knock enemies away |

**Without a camera:** ← → move, Space jump, Shift dash, X toggles brush/sword, mouse-drag to draw or drag rocks. On a phone: bottom-left buttons move, bottom-right buttons jump and dash, top-left toggles brush/sword, and you draw or drag rocks with a finger.

## Scrolls

1. 春之草原 Spring meadow (tutorial, drawbridges, hanging cages)
2. 森林溪谷 Forest creek (lotus pads, frogs, mushrooms, rock puzzles)
3. 竹林月夜 Bamboo grove at night (crows, crumbling slabs, lifts, cracked walls)
4. 楓紅山徑 Maple mountain path (wind, crow swarms)
5. 雪白山峰 Snowy peak (slippery ice, everything combined)

Each scroll has 3 golden light spheres, 2 story scrolls and up to 3 red seals (finish · all golden spheres · 80% of light orbs).

## Files

| Path | What |
|---|---|
| `index.html` | The whole game (Three.js r160 and MediaPipe Hands loaded from jsDelivr) |
| `bunny-model.js` | Rigged bunny GLB, base64-embedded |
| `bgm1–3.mp3` | Background music (loudness-normalised) |
| `assets/xingxing-rigged.glb` | The same rigged model as a plain GLB, for Blender |
| `tools/blender/` | bpy scripts used to decimate, align, rig, animate, export the Meshy model and remove its whiskers |
