Realtime 3D Viewer

This viewer serves a browser-based 3D visualization for the n-body simulator using an aiohttp server and three.js.

Quick start (from repo root):

```powershell
python -m pip install -r viewer/requirements.txt
python viewer/realtime_3d_viewer.py
```

Controls in the browser:
- Drag: rotate
- Right-drag: pan
- Wheel: zoom
- Play / Pause buttons
- Speed slider: float multiplier (fractional speeds allowed)
- Trail length slider
- Scenario selector

Notes:
- three.js is loaded from CDN in the served page.
- The backend uses the existing `NBodySystemVectorized` and `PhysicsEngine` from `src/`.
