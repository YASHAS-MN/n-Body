import asyncio
import json
import os
import sys
import webbrowser
from aiohttp import web
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "src")
sys.path.insert(0, SRC)

from nbody_vectorized import NBodySystemVectorized
from physics import PhysicsEngine, M_sun, AU

HTML = r"""
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>N-Body 3D Simulator</title>
  <style>
    html, body { margin: 0; height: 100%; background: #000; color: #fff; overflow: hidden; font-family: sans-serif; }
    canvas { display: block; width: 100%; height: 100%; }
    #panel {
      position: absolute; left: 10px; top: 10px; z-index: 100;
      background: rgba(0, 0, 0, 0.7); padding: 15px; border-radius: 8px;
      border: 1px solid #444; width: 300px;
    }
    .control { margin: 8px 0; }
    label { display: block; font-size: 12px; margin-bottom: 4px; }
    input[type="range"] { width: 100%; }
    button { padding: 6px 12px; margin-right: 5px; background: #333; color: #fff; border: 1px solid #555; border-radius: 4px; cursor: pointer; }
    button:hover { background: #555; }
    select { background: #222; color: #fff; border: 1px solid #555; padding: 4px; }
    #status { font-size: 11px; margin-top: 12px; line-height: 1.6; }
    span { color: #0f0; }
  </style>
</head>
<body>
  <div id="panel">
    <div class="control">
      <button id="play">▶ Play</button>
      <button id="pause">⏸ Pause</button>
    </div>
    <div class="control">
      <label>Speed: <span id="speedVal">1.0×</span></label>
      <input type="range" id="speed" min="0.01" max="10" step="0.01" value="1">
    </div>
    <div class="control">
      <label>Trail Length: <span id="trailVal">200</span></label>
      <input type="range" id="trail" min="10" max="500" step="10" value="200">
    </div>
    <div class="control">
      <label>Scenario:</label>
      <select id="scenario">
        <option value="solar">Solar System</option>
        <option value="binary">Binary Stars</option>
        <option value="cluster">Random Cluster</option>
      </select>
    </div>
    <div id="status">
      FPS: <span id="fps">--</span><br>
      Time: <span id="time">--</span><br>
      Bodies: <span id="count">--</span><br>
      Energy: <span id="energy">--</span>
    </div>
  </div>

  <canvas id="canvas"></canvas>

  <script src="https://unpkg.com/three@0.152.2/build/three.min.js"></script>
  <script>
  (function() {
    const canvas = document.getElementById("canvas");
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setClearColor(0x000010);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 1, 1e20);
    camera.position.z = 2e12;

    // Starfield
    const starGeo = new THREE.BufferGeometry();
    const starPositions = new Float32Array(3000 * 3);
    for (let i = 0; i < 3000; i++) {
      starPositions[i * 3 + 0] = (Math.random() - 0.5) * 2e13;
      starPositions[i * 3 + 1] = (Math.random() - 0.5) * 2e13;
      starPositions[i * 3 + 2] = (Math.random() - 0.5) * 2e13;
    }
    starGeo.setAttribute("position", new THREE.BufferAttribute(starPositions, 3));
    const starMat = new THREE.PointsMaterial({ color: 0xffffff, size: 1e10, sizeAttenuation: true });
    scene.add(new THREE.Points(starGeo, starMat));

    // Lighting
    scene.add(new THREE.AmbientLight(0xffffff, 0.5));
    const dirLight = new THREE.DirectionalLight(0xffffff, 1);
    dirLight.position.set(1e12, 1e12, 1e12);
    scene.add(dirLight);

    // Objects
    let bodies = [];
    let trails = {};
    let trailLength = 200;

    function createBody(id, name, mass, x, y, z, color) {
      const isStarSized = mass > 0.1 * M_sun;
      const size = isStarSized ? 5e10 : 3e10;
      
      const geo = new THREE.SphereGeometry(size, 16, 16);
      const mat = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.5 });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(x, y, z);
      scene.add(mesh);

      const nameLabel = document.createElement("div");
      nameLabel.style.position = "fixed";
      nameLabel.style.color = "#fff";
      nameLabel.style.fontSize = "12px";
      nameLabel.style.pointerEvents = "none";
      nameLabel.style.whiteSpace = "nowrap";
      nameLabel.textContent = name;
      document.body.appendChild(nameLabel);

      const trailGeo = new THREE.BufferGeometry();
      const trailPos = new Float32Array(trailLength * 3);
      trailGeo.setAttribute("position", new THREE.BufferAttribute(trailPos, 3));
      const trailMat = new THREE.LineBasicMaterial({ color: new THREE.Color(color), opacity: 0.5, transparent: true });
      const trailLine = new THREE.Line(trailGeo, trailMat);
      scene.add(trailLine);

      bodies.push({ id, name, mesh, nameLabel, color: new THREE.Color(color) });
      trails[id] = { line: trailLine, points: [], pos: trailGeo.getAttribute("position") };
    }

    function updateBodies(msg) {
      msg.bodies.forEach(b => {
        const body = bodies.find(bo => bo.id === b.id);
        if (!body) return;
        body.mesh.position.set(b.x, b.y, b.z);

        const screenPos = new THREE.Vector3(b.x, b.y, b.z).project(camera);
        const x = (screenPos.x * 0.5 + 0.5) * window.innerWidth;
        const y = (-screenPos.y * 0.5 + 0.5) * window.innerHeight;
        body.nameLabel.style.left = x + "px";
        body.nameLabel.style.top = y + "px";
        if (screenPos.z > 1) body.nameLabel.style.display = "none";
        else body.nameLabel.style.display = "";

        const trail = trails[b.id];
        if (trail) {
          trail.points.push(new THREE.Vector3(b.x, b.y, b.z));
          if (trail.points.length > trailLength) trail.points.shift();
          const arr = trail.pos.array;
          for (let i = 0; i < trailLength; i++) {
            const p = trail.points[i] || new THREE.Vector3();
            arr[i * 3] = p.x;
            arr[i * 3 + 1] = p.y;
            arr[i * 3 + 2] = p.z;
          }
          trail.pos.needsUpdate = true;
        }
      });
    }

    // WebSocket
    const ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws");

    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === "init") {
        scene.children = scene.children.filter(c => c !== starGeo && c.type !== "Mesh");
        bodies = [];
        trails = {};
        msg.bodies.forEach(b => createBody(b.id, b.name, b.mass, b.x, b.y, b.z, b.color));
        document.getElementById("count").textContent = msg.bodies.length;
      } else if (msg.type === "state") {
        updateBodies(msg);
        if (msg.energy) document.getElementById("energy").textContent = msg.energy.toExponential(2);
        if (msg.time) document.getElementById("time").textContent = (msg.time / 1e7).toFixed(2) + " s";
      }
    };

    // UI
    document.getElementById("play").onclick = () => ws.send(JSON.stringify({ type: "control", action: "play" }));
    document.getElementById("pause").onclick = () => ws.send(JSON.stringify({ type: "control", action: "pause" }));
    document.getElementById("speed").oninput = (e) => {
      const v = parseFloat(e.target.value);
      document.getElementById("speedVal").textContent = v.toFixed(2) + "×";
      ws.send(JSON.stringify({ type: "control", action: "speed", value: v }));
    };
    document.getElementById("trail").oninput = (e) => {
      trailLength = parseInt(e.target.value);
      document.getElementById("trailVal").textContent = trailLength;
      ws.send(JSON.stringify({ type: "control", action: "trail", value: trailLength }));
    };
    document.getElementById("scenario").onchange = (e) => {
      ws.send(JSON.stringify({ type: "control", action: "scenario", value: e.target.value }));
    };

    let fpsCount = 0, fpsTime = 0;
    function updateFPS() {
      fpsCount++;
      const now = performance.now();
      if (now - fpsTime > 500) {
        document.getElementById("fps").textContent = Math.round(fpsCount * 1000 / (now - fpsTime));
        fpsCount = 0;
        fpsTime = now;
      }
    }

    // Camera controls
    let isDragging = false, prevX = 0, prevY = 0;
    let phi = 0.5, theta = 0.5, radius = 2e12;
    function updateCamera() {
      camera.position.x = radius * Math.sin(phi) * Math.cos(theta);
      camera.position.y = radius * Math.cos(phi);
      camera.position.z = radius * Math.sin(phi) * Math.sin(theta);
      camera.lookAt(0, 0, 0);
    }

    window.addEventListener("mousedown", (e) => { isDragging = true; prevX = e.clientX; prevY = e.clientY; });
    window.addEventListener("mouseup", () => { isDragging = false; });
    window.addEventListener("mousemove", (e) => {
      if (!isDragging) return;
      theta -= (e.clientX - prevX) / 200;
      phi = Math.max(0.1, Math.min(Math.PI - 0.1, phi + (e.clientY - prevY) / 200));
      prevX = e.clientX;
      prevY = e.clientY;
      updateCamera();
    });
    window.addEventListener("wheel", (e) => {
      radius *= (1 + e.deltaY * 0.001);
      radius = Math.max(1e11, Math.min(radius, 1e14));
      updateCamera();
    });

    function animate() {
      requestAnimationFrame(animate);
      updateCamera();
      renderer.render(scene, camera);
      updateFPS();
    }
    animate();

    window.addEventListener("resize", () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    });
  })();
  </script>
</body>
</html>
"""

class ViewerServer:
    def __init__(self):
        self.app = web.Application()
        self.app.router.add_get("/", self.handle_index)
        self.app.router.add_get("/ws", self.websocket_handler)
        self.physics = PhysicsEngine()
        self.system = None
        self.names = []
        self.playing = True
        self.speed = 1.0
        self.trail_length = 200
        self.ws = None

    async def handle_index(self, request):
        return web.Response(text=HTML, content_type="text/html")

    async def websocket_handler(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self.ws = ws
        self.load_scenario("solar")
        await self.send_init()
        asyncio.get_event_loop().create_task(self.sim_loop())
        async for msg in ws:
            if msg.type == web.WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                    action = data.get("action")
                    if action == "play":
                        self.playing = True
                    elif action == "pause":
                        self.playing = False
                    elif action == "speed":
                        self.speed = float(data.get("value", 1.0))
                    elif action == "trail":
                        self.trail_length = int(data.get("value", 200))
                    elif action == "scenario":
                        self.load_scenario(data.get("value", "solar"))
                        await self.send_init()
                except:
                    pass
        self.ws = None
        return ws

    def load_scenario(self, name):
        sys.path.insert(0, os.path.join(ROOT, ".."))
        try:
            from examples.solar_system_example import create_solar_system, create_binary_stars, create_random_cluster
            if name == "solar":
                self.names, masses, pos, vel = create_solar_system()
            elif name == "binary":
                self.names, masses, pos, vel = create_binary_stars()
            else:
                self.names, masses, pos, vel = create_random_cluster()
            self.system = NBodySystemVectorized(np.array(masses), np.array(pos), np.array(vel), self.physics)
            self.system.recenter_to_com()
        except Exception as e:
            print(f"Error loading scenario: {e}")

    async def send_init(self):
        if not self.ws or not self.system:
            return
        bodies = []
        colors = {
            "Sun": "#ffcc00",
            "Mercury": "#888888",
            "Venus": "#ffa500",
            "Earth": "#00aa44",
            "Mars": "#ff4444",
            "Jupiter": "#cc8833",
            "Saturn": "#f0e68c",
        }
        for i, name in enumerate(self.names):
            color = colors.get(name, f"#{i * 777 % 0xffffff:06x}")
            bodies.append({
                "id": i,
                "name": name,
                "mass": float(self.system.masses[i]),
                "x": float(self.system.positions[i, 0]),
                "y": float(self.system.positions[i, 1]),
                "z": float(self.system.positions[i, 2]),
                "color": color,
            })
        await self.ws.send_str(json.dumps({"type": "init", "bodies": bodies}))

    async def sim_loop(self):
        while True:
            if self.playing and self.system:
                try:
                    self.system.step(86400 * self.speed)
                except:
                    pass
            if self.ws and self.system:
                try:
                    ke, pe = self.physics.calculate_energy(self.system.positions, self.system.velocities, self.system.masses)
                    bodies = [{"id": i, "x": float(self.system.positions[i, 0]), "y": float(self.system.positions[i, 1]), "z": float(self.system.positions[i, 2])} for i in range(self.system.n)]
                    msg = {"type": "state", "bodies": bodies, "energy": ke + pe, "time": getattr(self.system, "current_time", 0)}
                    await self.ws.send_str(json.dumps(msg))
                except:
                    pass
            await asyncio.sleep(0.033)

async def main():
    server = ViewerServer()
    runner = web.AppRunner(server.app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 8765)
    await site.start()
    print("Server: http://127.0.0.1:8765")
    webbrowser.open("http://127.0.0.1:8765")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
