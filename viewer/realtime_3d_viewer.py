import asyncio
import json
import os
import sys
import time
import math
import webbrowser
from typing import List

from aiohttp import web
import numpy as np

# Ensure src is importable
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SRC = os.path.join(ROOT, 'src')
sys.path.insert(0, SRC)

from nbody_vectorized import NBodySystemVectorized
from physics import PhysicsEngine, M_sun, AU

HTML = r"""
<!doctype html>
<html>
  <head>
    <meta charset="utf-8">
    <title>N-Body Realtime Viewer</title>
    <style>
      html,body { margin:0; height:100%; background:black; color:#ddd; overflow:hidden; }
      #ui { position: absolute; left: 10px; top: 10px; z-index: 10; }
      #canvas { width:100%; height:100%; display:block; }
      .panel { background: rgba(0,0,0,0.5); padding:8px; border-radius:6px; }
      label { display:block; font-size:12px; }
    </style>
  </head>
  <body>
    <div id="ui" class="panel" style="width:320px;">
      <button id="play">Play</button>
      <button id="pause">Pause</button>
      <label>Speed:
        <input id="speed" type="range" min="0.01" max="100" step="0.01" value="1">
        <span id="speed_val">1.00×</span>
      </label>
      <label>Trail length:
        <input id="trail" type="range" min="0" max="500" value="200">
        <span id="trail_val">200</span>
      </label>
      <div id="status" style="margin-top:6px; font-size:12px;">
        FPS: <span id="fps">--</span> · Energy: <span id="energy">--</span> · Time: <span id="simtime">--</span>
      </div>
      <label>Scenario:
        <select id="scenario">
          <option value="solar">Solar System</option>
          <option value="binary">Binary Stars</option>
          <option value="cluster">Random Cluster</option>
        </select>
      </label>
      <label id="cluster_n_label" style="display:none;">
        Cluster N:
        <input id="cluster_n" type="number" min="2" max="500" value="50" style="width:80px;">
      </label>
      <div style="margin-top:6px;"><button id="autozoom">Auto Zoom</button></div>
      <label style="margin-top:6px;">
        Size multiplier:
        <input id="size_mul" type="range" min="0.1" max="10" step="0.1" value="1">
        <span id="size_mul_val">1.0×</span>
      </label>
    </div>

    <!-- container for DOM labels -->
    <div id="labels"></div>

    <canvas id="canvas"></canvas>

    <script src="https://unpkg.com/three@0.152.2/build/three.min.js"></script>
    <script>
    (function(){
      const canvas = document.getElementById('canvas');
      const renderer = new THREE.WebGLRenderer({canvas, antialias:true});
      renderer.setSize(window.innerWidth, window.innerHeight);
      renderer.setPixelRatio(window.devicePixelRatio || 1);
      renderer.setClearColor(0x000006);

      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(
        60,
        window.innerWidth / window.innerHeight,
        1,
        1e20
      );
      camera.position.set(0, 5e11, 5e12);

      // Simple orbit/pan camera
      let isDragging=false, isRight=false, prevX=0, prevY=0;
      const target = new THREE.Vector3(0,0,0);
      let phi = 0.7, theta = 0.7, radius = 2e12;

      function updateCamera(){
        const x = radius * Math.sin(phi) * Math.cos(theta);
        const z = radius * Math.sin(phi) * Math.sin(theta);
        const y = radius * Math.cos(phi);
        camera.position.set(x, y, z);
        camera.lookAt(target);
      }
      updateCamera();

      window.addEventListener('mousedown', (e)=>{
        isDragging=true; isRight = (e.button===2); prevX=e.clientX; prevY=e.clientY;
      });
      window.addEventListener('mouseup', ()=>{ isDragging=false; });
      window.addEventListener('contextmenu', e=>e.preventDefault());
      window.addEventListener('mousemove', (e)=>{
        if(!isDragging) return;
        const dx = (e.clientX - prevX)/200;
        const dy = (e.clientY - prevY)/200;
        prevX = e.clientX; prevY = e.clientY;
        if(isRight){ // pan
          const pan = new THREE.Vector3(-dx*radius, dy*radius, 0);
          target.add(pan);
        } else { // rotate
          theta -= dx;
          phi = Math.min(Math.max(0.1, phi+dy), Math.PI-0.1);
        }
        updateCamera();
      });
      window.addEventListener('wheel', (e)=>{
        radius *= (1 + e.deltaY*0.001);
        radius = Math.max(1e9, Math.min(radius, 1e16));
        updateCamera();
      });

      // Data structures
      const bodyMeshes = {};
      const trails = {};
      let trailLength = 200;
      let visualScale = 5e-5;
      let visualMultiplier = 1.0;

      // Starfield
      function addStarfield(count=2000, radiusStar=1e13){
        const geo = new THREE.BufferGeometry();
        const positions = new Float32Array(count*3);
        for(let i=0;i<count;i++){
          const r = Math.random()*radiusStar;
          const thetaS = Math.random()*Math.PI*2;
          const phiS = Math.acos((Math.random()*2)-1);
          const x = r*Math.sin(phiS)*Math.cos(thetaS);
          const y = r*Math.sin(phiS)*Math.sin(thetaS);
          const z = r*Math.cos(phiS);
          positions[i*3+0]=x; positions[i*3+1]=y; positions[i*3+2]=z;
        }
        geo.setAttribute('position', new THREE.BufferAttribute(positions,3));
        const mat = new THREE.PointsMaterial({
          color:0xffffff, size:2, sizeAttenuation:true,
          transparent:true, opacity:0.9
        });
        const pts = new THREE.Points(geo, mat);
        pts.frustumCulled = false;
        scene.add(pts);
      }
      addStarfield(3000, 6e12);

      const labelsContainer = document.getElementById('labels');

      function addBody(id, position, radiusPhys, color, is_sun, name, mass){
        // Make planets clearly visible: simple fixed display radius
        // Ignore physical radius for now, just scale by id so outer ones are a bit bigger
        const baseRadius = 8e10;           // THIS is what you see on screen
        const visRadius = baseRadius;      // keep simple for now
        const geom = new THREE.SphereGeometry(visRadius, 32, 24);

        const mat = new THREE.MeshStandardMaterial({
          color: color,
          metalness:0.2,
          roughness:0.6
        });
        mat.emissive = new THREE.Color(color);
        mat.emissiveIntensity = is_sun ? 1.2 : 0.08;

        const mesh = new THREE.Mesh(geom, mat);
        mesh.renderOrder = 2;
        mesh.position.set(position[0], position[1], position[2]);
        scene.add(mesh);
        bodyMeshes[id] = mesh;
        mesh.userData.baseRadius = visRadius;

        // trail
        const trailGeom = new THREE.BufferGeometry();
        const positions = new Float32Array(trailLength*3);
        const colors = new Float32Array(trailLength*3);
        trailGeom.setAttribute('position', new THREE.BufferAttribute(positions, 3));
        trailGeom.setAttribute('color', new THREE.BufferAttribute(colors, 3));
        const trailMat = new THREE.LineBasicMaterial({
          vertexColors:true,
          transparent:true,
          opacity:1.0
        });
        const line = new THREE.Line(trailGeom, trailMat);
        line.frustumCulled = false;
        line.renderOrder = 1;
        scene.add(line);

        const baseColor = new THREE.Color(color);
        trails[id] = { line, points: [], baseColor };

        // DOM label
        const div = document.createElement('div');
        div.style.position = 'absolute';
        div.style.transform = 'translate(-50%, -120%)';
        div.style.color = 'rgba(230,230,230,0.95)';
        div.style.fontFamily = 'sans-serif';
        div.style.fontSize = '12px';
        div.style.whiteSpace = 'nowrap';
        div.style.pointerEvents = 'none';
        const labelText = name ? name : ('id:'+id);
        let massStr = '';
        if(mass !== undefined){
          massStr = ' ' + mass.toExponential(2);
        }
        div.innerText = labelText + massStr;
        labelsContainer.appendChild(div);
        mesh.userData.label = div;
      }

      function rebuildTrails(newLen){
        trailLength = newLen;
        for(const id in trails){
          const t = trails[id];
          scene.remove(t.line);
          const trailGeom = new THREE.BufferGeometry();
          const positions = new Float32Array(trailLength*3);
          const colors = new Float32Array(trailLength*3);
          trailGeom.setAttribute('position', new THREE.BufferAttribute(positions, 3));
          trailGeom.setAttribute('color', new THREE.BufferAttribute(colors, 3));
          const trailMat = new THREE.LineBasicMaterial({
            vertexColors:true,
            transparent:true,
            opacity:1.0
          });
          const line = new THREE.Line(trailGeom, trailMat);
          line.frustumCulled = false;
          line.renderOrder = 1;
          scene.add(line);
          trails[id] = { line, points: [], baseColor: t.baseColor || new THREE.Color(0xffffff) };
        }
      }

      function updateState(positionsMsg){
        positionsMsg.forEach(item=>{
          const id = item.id;
          const p = item.pos;
          const mesh = bodyMeshes[id];
          if(!mesh) return;

          mesh.position.set(p[0], p[1], p[2]);

          // label position (project to screen)
          if(mesh.userData.label){
            const lbl = mesh.userData.label;
            const vec = new THREE.Vector3(
              p[0],
              p[1] + (mesh.userData.baseRadius || 0)*1.6,
              p[2]
            );
            vec.project(camera);
            const x = (vec.x*0.5 + 0.5) * window.innerWidth;
            const y = (-vec.y*0.5 + 0.5) * window.innerHeight;
            lbl.style.transform =
              `translate(-50%, -120%) translate(${x}px, ${y}px)`;
            if(vec.z > 1 || vec.z < -1) lbl.style.display = 'none';
            else lbl.style.display = '';
          }

          // trail
          const t = trails[id];
          if(t){
            t.points.push(new THREE.Vector3(p[0], p[1], p[2]));
            if(t.points.length > trailLength) t.points.shift();
            const posArr = t.line.geometry.attributes.position.array;
            const colArr = t.line.geometry.attributes.color.array;
            for(let i=0;i<trailLength;i++){
              const v = t.points[i] || t.points[0] || new THREE.Vector3();
              posArr[i*3+0] = v.x;
              posArr[i*3+1] = v.y;
              posArr[i*3+2] = v.z;
              const f = (i+1)/trailLength;
              colArr[i*3+0] = t.baseColor.r * f;
              colArr[i*3+1] = t.baseColor.g * f;
              colArr[i*3+2] = t.baseColor.b * f;
            }
            t.line.geometry.attributes.position.needsUpdate = true;
            t.line.geometry.attributes.color.needsUpdate = true;
          }
        });
      }

      // Lighting
      const hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 1.0);
      scene.add(hemi);
      const dir = new THREE.DirectionalLight(0xffffff, 0.8);
      dir.position.set(5,10,7.5);
      scene.add(dir);

      // WebSocket
      const ws = new WebSocket(
        (location.protocol === 'https:' ? 'wss://' : 'ws://') +
        location.host + '/ws'
      );
      ws.onopen = ()=>console.log('ws open');

      // FPS counter
      let fpsLast = performance.now();
      let fpsCount = 0;
      function tickFPS(){
        fpsCount++;
        const now = performance.now();
        if(now - fpsLast >= 500){
          const fps = Math.round((fpsCount*1000)/(now-fpsLast));
          document.getElementById('fps').innerText = fps;
          fpsLast = now;
          fpsCount = 0;
        }
      }

      ws.onmessage = (ev)=>{
        const msg = JSON.parse(ev.data);
        if(msg.type === 'init'){
          // clear old meshes/trails/labels
          for(const k in bodyMeshes){
            scene.remove(bodyMeshes[k]);
            if(bodyMeshes[k].userData.label){
              bodyMeshes[k].userData.label.remove();
            }
            delete bodyMeshes[k];
          }
          for(const k in trails){
            scene.remove(trails[k].line);
            delete trails[k];
          }

          trailLength = msg.trail_length || trailLength;
          if(msg.visual_scale !== undefined) visualScale = msg.visual_scale;
          if(msg.camera_radius !== undefined){
            radius = msg.camera_radius;
            updateCamera();
          }

          msg.bodies.forEach(b=>{
            addBody(
              b.id, b.pos, b.radius, b.color,
              b.is_sun, b.name, b.mass
            );
          });
        } else if(msg.type === 'state'){
          updateState(msg.positions);
          if(msg.energy !== undefined){
            document.getElementById('energy').innerText =
              msg.energy.toExponential(3);
          }
          if(msg.time !== undefined){
            document.getElementById('simtime').innerText =
              (msg.time || 0).toExponential(3);
          }
          tickFPS();
        }
      };

      // UI
      document.getElementById('play').onclick =
        ()=>ws.send(JSON.stringify({type:'control', action:'play'}));
      document.getElementById('pause').onclick =
        ()=>ws.send(JSON.stringify({type:'control', action:'pause'}));

      const speedInput = document.getElementById('speed');
      const speedVal = document.getElementById('speed_val');
      speedInput.oninput = (e)=>{
        const v = parseFloat(e.target.value);
        speedVal.innerText = v.toFixed(2) + '×';
        ws.send(JSON.stringify({
          type:'control', action:'speed', value: v
        }));
      };

      const trailInput = document.getElementById('trail');
      const trailVal = document.getElementById('trail_val');
      trailInput.oninput = (e)=>{
        const v = parseInt(e.target.value);
        trailVal.innerText = v;
        rebuildTrails(v);
        ws.send(JSON.stringify({
          type:'control', action:'trail', value: v
        }));
      };

      const scenarioSelect = document.getElementById('scenario');
      const clusterLabel = document.getElementById('cluster_n_label');
      const clusterInput = document.getElementById('cluster_n');

      scenarioSelect.onchange = (e)=>{
        const val = e.target.value;
        if(val === 'cluster') clusterLabel.style.display = 'block';
        else clusterLabel.style.display = 'none';
        ws.send(JSON.stringify({
          type:'control', action:'scenario',
          value: val, n: parseInt(clusterInput.value)
        }));
      };

      clusterInput.onchange = (e)=>{
        const n = parseInt(e.target.value);
        ws.send(JSON.stringify({
          type:'control', action:'cluster_n', value: n
        }));
      };

      document.getElementById('autozoom').onclick = ()=>{
        ws.send(JSON.stringify({
          type:'control', action:'request_init'
        }));
      };

      const sizeMul = document.getElementById('size_mul');
      const sizeMulVal = document.getElementById('size_mul_val');
      sizeMul.oninput = (e)=>{
        visualMultiplier = parseFloat(e.target.value);
        sizeMulVal.innerText = visualMultiplier.toFixed(1) + '×';
        for(const k in bodyMeshes){
          const m = bodyMeshes[k];
          const base = m.userData.baseRadius || 1.0;
          const s = visualMultiplier;
          m.scale.setScalar(s);
        }
      };

      // Render loop
      function animate(){
        requestAnimationFrame(animate);
        renderer.render(scene, camera);
      }
      animate();

      // Resize
      window.addEventListener('resize', ()=>{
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
    def __init__(self, host='127.0.0.1', port=8765):
        self.host = host
        self.port = port
        self.app = web.Application()
        self.app.router.add_get('/', self.handle_index)
        self.app.router.add_get('/ws', self.websocket_handler)
        self.runner = None

        # Simulation state
        self.physics = PhysicsEngine()
        self.system = None
        self.names: List[str] = []
        self.playing = True
        self.speed = 1.0
        self.trail_length = 200
        self.cluster_n = 50
        self.ws: web.WebSocketResponse | None = None

    async def handle_index(self, request):
        return web.Response(text=HTML, content_type='text/html')

    async def websocket_handler(self, request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self.ws = ws

        # default scenario
        self.load_scenario('solar')
        await self.send_init()

        loop = asyncio.get_event_loop()
        loop.create_task(self.simulation_broadcaster())

        async for msg in ws:
            if msg.type == web.WSMsgType.TEXT:
                try:
                    data = json.loads(msg.data)
                except Exception:
                    continue
                if data.get('type') == 'control':
                    action = data.get('action')
                    if action == 'play':
                        self.playing = True
                    elif action == 'pause':
                        self.playing = False
                    elif action == 'speed':
                        self.speed = float(data.get('value', 1.0))
                    elif action == 'cluster_n':
                        try:
                            self.cluster_n = int(data.get('value', self.cluster_n))
                        except Exception:
                            pass
                    elif action == 'scenario':
                        n = data.get('n', None)
                        if n is not None:
                            try:
                                self.cluster_n = int(n)
                            except Exception:
                                pass
                        self.load_scenario(data.get('value', 'solar'))
                        await self.send_init()
                    elif action == 'request_init':
                        await self.send_init()
                    elif action == 'trail':
                        self.trail_length = int(data.get('value', 200))
            elif msg.type == web.WSMsgType.ERROR:
                print('ws closed with exception', ws.exception())

        self.ws = None
        return ws

    def load_scenario(self, name: str):
        sys.path.insert(0, os.path.abspath(os.path.join(ROOT, '..')))
        try:
            from examples.solar_system_example import (
                create_solar_system,
                create_binary_stars,
                create_random_cluster,
            )
        except Exception:
            def create_solar_system():
                names = ['Sun','Earth']
                masses = np.array([1.989e30, 5.972e24])
                positions = np.array([[0,0,0],[1.0*AU,0,0]])
                velocities = np.array([[0,0,0],[0,29.78e3,0]])
                return names, masses, positions, velocities

            create_binary_stars = lambda : (
                ['A','B'],
                np.array([1.989e30,1.989e30]),
                np.array([[-1e11,0,0],[1e11,0,0]]),
                np.array([[0,2e4,0],[0,-2e4,0]])
            )
            create_random_cluster = lambda : (
                [f'Body_{i}' for i in range(50)],
                np.random.uniform(1e24,1e25,50),
                np.random.uniform(-1e12,1e12,(50,3)),
                np.random.uniform(-1e4,1e4,(50,3))
            )

        if name == 'solar':
            names, masses, positions, velocities = create_solar_system()
        elif name == 'binary':
            names, masses, positions, velocities = create_binary_stars()
        else:
            try:
                names, masses, positions, velocities = create_random_cluster(self.cluster_n)
            except TypeError:
                names, masses, positions, velocities = create_random_cluster()

        self.names = names
        self.system = NBodySystemVectorized(
            np.array(masses), np.array(positions), np.array(velocities), self.physics
        )
        try:
            self.system.recenter_to_com()
        except Exception:
            pass

    async def send_init(self):
        if self.ws is None or self.system is None:
            return

        bodies = []
        for i, name in enumerate(self.names):
            pos = self.system.positions[i].tolist()
            mass = float(self.system.masses[i])
            # radius roughly proportional to physical radius (mass^(1/3)),
            # but keep Sun >> Earth and avoid extremes
            earth_mass = 5.972e24
            earth_vis = 5e10          # how big Earth looks on screen
            scale = earth_vis / (earth_mass ** (1/3))

            radius = (mass ** (1/3)) * scale
            radius = float(max(2e10, min(radius, 2e11)))
  # clamp but allow big Sun

            is_sun = (self.names[i].lower() == 'sun')

            if is_sun:
                color = '#ffcc66'          # Sun: yellow
            elif self.names[i].lower() == 'earth':
                color = '#00aa55'          # Earth: greenish
            elif self.names[i].lower() == 'mercury':
                 color = '#aaaaaa'
            elif self.names[i].lower() == 'venus':
                color = '#ffddaa'
            elif self.names[i].lower() == 'mars':
                color = '#dd5533'
            elif self.names[i].lower() == 'jupiter':
                 color = '#ffcc88'
            elif self.names[i].lower() == 'saturn':
             color = '#f5e6b3'
            else:
                 import colorsys
                 h = (i * 0.13) % 1.0
                 r,g,b = colorsys.hsv_to_rgb(h, 0.7, 0.9)
                 color = '#%02x%02x%02x' % (int(r*255), int(g*255), int(b*255))

            bodies.append({
                'id': i,
                'name': name,
                'pos': pos,
                'mass': mass,
                'radius': radius,
                'color': color,
                'is_sun': is_sun,
            })

        try:
            dists = np.linalg.norm(
                self.system.positions - np.mean(self.system.positions, axis=0),
                axis=1
            )
            system_scale = float(max(np.max(dists), 1.0))
        except Exception:
            system_scale = 1.0

        visual_scale = 5e-5
        camera_radius = max(1e10, system_scale * 3.0)

        msg = {
            'type': 'init',
            'bodies': bodies,
            'trail_length': self.trail_length,
            'system_scale': system_scale,
            'visual_scale': visual_scale,
            'camera_radius': camera_radius,
        }
        await self.ws.send_str(json.dumps(msg))

    async def simulation_broadcaster(self):
        fps = 30.0
        interval = 1.0 / fps
        while True:
            start = time.time()
            if self.playing and self.system is not None:
                base_dt = 86400.0
                dt = base_dt * float(self.speed)
                try:
                    self.system.step(dt)
                except Exception:
                    small_dt = base_dt
                    steps = max(1, int(abs(dt) // small_dt))
                    for _ in range(steps):
                        self.system.step(small_dt)

            if self.ws is not None and self.system is not None:
                positions = [
                    {'id': i, 'pos': self.system.positions[i].tolist()}
                    for i in range(self.system.n)
                ]
                energy = None
                try:
                    ke, pe = self.physics.calculate_energy(
                        self.system.positions,
                        self.system.velocities,
                        self.system.masses,
                    )
                    energy = ke + pe
                except Exception:
                    energy = None
                msg = {'type': 'state', 'positions': positions}
                if energy is not None:
                    msg['energy'] = energy
                msg['time'] = getattr(self.system, 'current_time', None)
                try:
                    await self.ws.send_str(json.dumps(msg))
                except Exception:
                    pass

            elapsed = time.time() - start
            await asyncio.sleep(max(0, interval - elapsed))

    async def start(self):
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, self.host, self.port)
        await site.start()
        url = f'http://{self.host}:{self.port}/'
        print(f'Viewer listening at {url}')
        webbrowser.open(url)

    async def stop(self):
        if self.runner:
            await self.runner.cleanup()

def main():
    server = ViewerServer(host='127.0.0.1', port=8765)
    loop = asyncio.get_event_loop()
    try:
        loop.run_until_complete(server.start())
        loop.run_forever()
    except KeyboardInterrupt:
        print('Shutting down...')
        loop.run_until_complete(server.stop())

if __name__ == '__main__':
    main()
