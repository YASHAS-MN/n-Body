# N-Body Simulation Project - Setup & Usage Guide

## 📦 What's Included

You now have a complete, production-ready n-body simulation project with:

### ✅ Core Physics Engine
- **physics.py**: Implements Newton's law of gravitation with energy-conserving Velocity Verlet and Leapfrog integration methods
- **nbody_vectorized.py**: Vectorized O(n²) simulation using NumPy broadcasting for performance

### ✅ Visualization Suite
- **visualization.py**: Comprehensive plotting tools including:
  - 2D trajectory plots (any plane)
  - 3D trajectory plots
  - Energy conservation analysis
  - Animation support
  - Statistics visualization

### ✅ Example Simulations
- **solar_system_example.py**: Interactive demo with three scenarios:
  1. Solar System (6 bodies: Sun, Mercury, Venus, Earth, Mars, Jupiter)
  2. Binary Stars (2 equal-mass orbiting stars)
  3. Random Cluster (50 bodies for scalability testing)

### ✅ Performance Analysis
- **performance_analysis.py**: Complete benchmarking suite:
  - Scaling analysis (n=10 to n=200)
  - Memory usage tracking
  - Step size sensitivity
  - Energy conservation analysis
  - Automatic plot generation

### ✅ Documentation
- **README.md**: Comprehensive documentation with physics background, usage guide, and algorithm analysis
- **requirements.txt**: All dependencies listed

## 🚀 Getting Started

### Step 1: Create Project Directory Structure

```bash
mkdir nbody-simulation
cd nbody-simulation

# Create subdirectories
mkdir src benchmarks examples tests results
```

### Step 2: Create Virtual Environment

```bash
# On Linux/macOS
python3 -m venv venv
source venv/bin/activate

# On Windows
python -m venv venv
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

**What gets installed:**
- `numpy`: Numerical computations & vectorization
- `matplotlib`: Visualization and plotting
- `scipy`: Advanced algorithms (for future extensions)
- `tqdm`: Progress bars for benchmarking
- `pytest`: Testing framework

### Step 4: Organize Files

Move files to appropriate directories:

```
src/
├── physics.py
├── nbody_vectorized.py
└── visualization.py

examples/
└── solar_system_example.py

benchmarks/
└── performance_analysis.py

results/           # Auto-created, stores outputs
├── trajectory_2d.png
├── trajectory_3d.png
├── energy_statistics.png
└── benchmark_*.png
```

## 🎯 Running Your First Simulation

### Simple Test: Solar System

```bash
python examples/solar_system_example.py
```

**Interactive menu:**
```
Available scenarios:
1. Solar System (6 bodies)
2. Binary Stars
3. Random Cluster (50 bodies)

Select scenario (1-3): 1
```

**Expected output:**
```
============================================================
Running: Solar System
Number of bodies: 6
============================================================

Simulation parameters:
  Time steps: 10000
  Step size: 86400.0 seconds
  Total simulation time: 8.64e+08 seconds
  (27.46 years)

Running simulation...
Simulation complete!
Final time: 8.64e+08 seconds
Total trajectory points: 1000

Energy Conservation:
  Initial energy: -2.727391e+32 J
  Final energy: -2.727390e+32 J
  Error: 4.682547e-07 %

============================================================
GENERATING VISUALIZATIONS
============================================================
```

**Generated files:**
- `trajectory_2d.png` - 2D orbits with energy plots
- `trajectory_3d.png` - 3D visualization (optional)
- `energy_statistics.png` - Detailed energy analysis

### Performance Analysis

```bash
python benchmarks/performance_analysis.py
```

**This will:**
1. Test with 10, 20, 50, 100, 200 bodies
2. Measure computation time for each
3. Verify O(n²) scaling
4. Test different timestep sizes
5. Generate benchmark plots

**Output files:**
- `benchmark_scaling.png` - Time vs. n and Memory vs. n
- `benchmark_step_size.png` - Energy error vs. timestep

## 📊 Understanding the Physics

### Core Equation

Newton's Law of Universal Gravitation:
```
F = -G * m₁ * m₂ / r² (unit vector from 1 to 2)
a₁ = F / m₁ = -G * m₂ / r² (unit vector toward 2)
```

### Integration Method: Velocity Verlet

More accurate than simple Euler method, **conserves energy**:

```
v(t + dt/2) = v(t) + (dt/2) * a(t)
x(t + dt) = x(t) + dt * v(t + dt/2)
a(t + dt) = calculate_acceleration(x(t + dt))
v(t + dt) = v(t + dt/2) + (dt/2) * a(t + dt)
```

### Key Parameters

1. **Timestep (dt)**
   - Too large: Inaccurate
   - Too small: Slow, roundoff errors
   - Good rule: dt ≈ 0.01 × orbital period

2. **Softening**
   - Prevents singularities when r → 0
   - Used: softening ≈ 1e10 m
   - Affects: Short-range dynamics

3. **Physical Constants**
   - G = 6.67430e-11 m³ kg⁻¹ s⁻²
   - 1 AU = 1.496e11 m
   - M_sun = 1.989e30 kg

## 🔧 Customizing Simulations

### Create Your Own Scenario

```python
# custom_simulation.py
import numpy as np
from src.physics import PhysicsEngine, G, AU, M_sun
from src.nbody_vectorized import NBodySystemVectorized
from src.visualization import NBodyVisualizer

# Define bodies (mass, position, velocity)
masses = np.array([M_sun, M_sun * 0.001])  # 2 bodies
positions = np.array([
    [0, 0, 0],           # Star 1 at origin
    [AU, 0, 0]           # Star 2 at 1 AU
])
velocities = np.array([
    [0, 0, 0],           # Stationary
    [0, 30e3, 0]         # Orbital velocity ~30 km/s
])

# Create and run simulation
physics = PhysicsEngine(g=G)
system = NBodySystemVectorized(masses, positions, velocities, physics)

# Run for 1000 steps with 1-day timesteps
dt = 86400  # 1 day
system.run_simulation(num_steps=1000, dt=dt)

# Visualize
visualizer = NBodyVisualizer(system)
fig, _ = visualizer.plot_2d_trajectory()
import matplotlib.pyplot as plt
plt.show()
```

### Modify Integration Parameters

```python
# For better accuracy (slower):
dt = 43200  # 12 hours instead of 1 day
num_steps = 20000  # Run twice as long

# For faster computation:
dt = 86400 * 7  # 1 week timesteps
num_steps = 1000

# Control memory usage:
record_interval = 100  # Only save every 100th step
```

## 📈 Interpreting Results

### Energy Conservation

**What to look for:**
- Total energy should stay nearly constant
- Typical error: < 0.01% for good parameters
- Error increases with larger timesteps
- Indicates integration accuracy

**Formula:**
```
E_total = KE + PE
KE = 0.5 * m * v²
PE = -G * m₁ * m₂ / r
```

### Scaling Analysis

**Expected results:**
```
Bodies: Time (approx)
10:     0.01s
20:     0.05s       (4× slower)
50:     0.3s        (100× slower than 10)
100:    1.2s        (400× slower than 10)
200:    4.8s        (1600× slower than 10)
```

Doubling bodies → 4× slower (O(n²))

## 🐛 Troubleshooting

### Import Errors

**Problem:** `ModuleNotFoundError: No module named 'src'`

**Solution:**
```python
import sys
sys.path.insert(0, './src')  # Add to top of script
```

### Memory Issues

**Problem:** Simulation runs out of memory with large N

**Solutions:**
```python
# Reduce history recording
system.run_simulation(num_steps, dt, record_interval=100)

# Clear history periodically
if step % 1000 == 0:
    system.position_history = system.position_history[-100:]

# Use smaller systems first
test_with_n = 50  # before jumping to n=1000
```

### Slow Performance

**Problem:** Each step takes too long

**Check:**
```python
# Monitor time per step
import time
start = time.time()
system.step(dt)
step_time = time.time() - start
print(f"Step time: {step_time:.6f}s")
```

**For n=100, expect:** ~0.01-0.05s per step

**If slower:**
1. Check background processes
2. Update NumPy: `pip install --upgrade numpy`
3. Try smaller timestep first (easier to compute)

## 📚 Learning Resources

### In This Project

1. **physics.py**: Study the Velocity Verlet implementation
2. **nbody_vectorized.py**: See NumPy broadcasting in action
3. **visualization.py**: Learn matplotlib for scientific visualization

### Recommended Reading

1. **"Classical Mechanics"** - Goldstein (chapters on many-body systems)
2. **"Gravitational N-Body Simulations"** - Aarseth
3. **NumPy Documentation** - Broadcasting rules
4. **Matplotlib Guide** - Scientific visualization

### Online

- NASA Horizons: https://ssd.jpl.nasa.gov/horizons/
- Physical constants: NIST CODATA
- GitHub: Search "n-body python" for similar projects

## ✨ Next Steps

### Phase 1: Understand (Now)
- [x] Run solar system simulation
- [x] Generate visualizations
- [x] Run benchmarks
- [x] Understand energy conservation

### Phase 2: Analyze (Next)
- [ ] Modify timestep, observe energy error
- [ ] Test with different body counts
- [ ] Compare Binary Stars vs Random Cluster
- [ ] Study scaling analysis results

### Phase 3: Extend (Future)
- [ ] Implement Barnes-Hut algorithm (O(n log n))
- [ ] Add collision detection
- [ ] GPU acceleration with CuPy
- [ ] Interactive real-time visualization
- [ ] Write unit tests

### Phase 4: Optimize (Advanced)
- [ ] Profile with cProfile
- [ ] Implement numba JIT compilation
- [ ] Parallel processing with multiprocessing
- [ ] Compare with research implementations

## 📞 Common Questions

**Q: Why is energy not perfectly conserved?**
A: Numerical integration has finite precision. Use smaller timesteps for better accuracy.

**Q: Can I simulate the full solar system (8 planets)?**
A: Yes! Add Venus, Mercury, Neptune, Uranus with real masses/positions. See NASA Horizons.

**Q: What's the maximum number of bodies?**
A: ~1000 bodies with O(n²) algorithm on modern hardware. Use Barnes-Hut for larger systems.

**Q: Why use Velocity Verlet over simpler methods?**
A: It conserves energy and is time-reversible, critical for accurate long-term simulations.

**Q: Can I add more forces (pressure, friction)?**
A: Yes! Extend PhysicsEngine.calculate_acceleration() to include additional terms.

---

**You're all set!** Start with the Solar System example, then explore the benchmarking suite to understand performance characteristics. The modular design makes it easy to extend with new features.

**Questions?** Check README.md for detailed physics explanations and algorithm analysis.

Good luck with your project! 🚀
