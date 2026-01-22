# VS Code Setup for N-Body Simulation Project

## 🎯 VS Code Configuration

### Recommended Extensions

1. **Python** (Microsoft)
   - IntelliSense, debugging, linting
   - Install: ext install ms-python.python

2. **Pylance** (Microsoft)
   - Fast Python language server
   - Install: ext install ms-python.vscode-pylance

3. **Jupyter** (Microsoft)
   - For interactive notebooks
   - Install: ext install ms-toolsai.jupyter

4. **Python Docstring Generator**
   - Auto-generate docstrings
   - Install: ext install njpwerner.autodocstring

5. **Better Comments**
   - Highlight different comment types
   - Install: ext install aaron-bond.better-comments

### VS Code Settings (`.vscode/settings.json`)

```json
{
    "python.defaultInterpreterPath": "${workspaceFolder}/venv/bin/python",
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "python.formatting.provider": "autopep8",
    "python.formatting.autopep8Args": ["--max-line-length=100"],
    "editor.formatOnSave": true,
    "editor.rulers": [80, 100],
    "[python]": {
        "editor.defaultFormatter": "ms-python.python",
        "editor.formatOnSave": true,
        "editor.codeActionsOnSave": {
            "source.organizeImports": true
        }
    },
    "files.exclude": {
        "**/__pycache__": true,
        "**/*.pyc": true,
        ".pytest_cache": true,
        ".coverage": true
    }
}
```

### VS Code Launch Configuration (`.vscode/launch.json`)

```json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "Python: Solar System",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/examples/solar_system_example.py",
            "console": "integratedTerminal",
            "justMyCode": true,
            "cwd": "${workspaceFolder}"
        },
        {
            "name": "Python: Benchmarks",
            "type": "python",
            "request": "launch",
            "program": "${workspaceFolder}/benchmarks/performance_analysis.py",
            "console": "integratedTerminal",
            "justMyCode": true,
            "cwd": "${workspaceFolder}"
        },
        {
            "name": "Python: Current File",
            "type": "python",
            "request": "launch",
            "program": "${file}",
            "console": "integratedTerminal",
            "justMyCode": true,
            "cwd": "${workspaceFolder}"
        }
    ]
}
```

## 📁 Project Structure in VS Code

Open the project folder:

```
File → Open Folder → select nbody-simulation
```

You'll see:
```
📁 nbody-simulation/
  📁 src/
    📄 physics.py
    📄 nbody_vectorized.py
    📄 visualization.py
  📁 examples/
    📄 solar_system_example.py
  📁 benchmarks/
    📄 performance_analysis.py
  📁 tests/
  📁 results/
  📄 requirements.txt
  📄 README.md
  📄 SETUP_GUIDE.md
  📁 .vscode/
    📄 settings.json
    📄 launch.json
```

## 🚀 Running from VS Code

### Method 1: Using Run Button
1. Open any Python file
2. Click ▶️ button in top-right
3. Output appears in integrated terminal

### Method 2: Using Debugger
1. Set breakpoints (click line number)
2. Press F5 or Debug → Start Debugging
3. Step through code with F10/F11

### Method 3: Using Terminal
1. Press Ctrl+` (backtick) to open terminal
2. Terminal should show activated venv
3. Run: `python examples/solar_system_example.py`

### Method 4: Using Custom Tasks
Create `.vscode/tasks.json`:

```json
{
    "version": "2.0.0",
    "tasks": [
        {
            "label": "Run Solar System",
            "type": "shell",
            "command": "${workspaceFolder}/venv/bin/python",
            "args": ["examples/solar_system_example.py"],
            "group": {
                "kind": "build",
                "isDefault": true
            },
            "presentation": {
                "reveal": "always",
                "panel": "new"
            }
        },
        {
            "label": "Run Benchmarks",
            "type": "shell",
            "command": "${workspaceFolder}/venv/bin/python",
            "args": ["benchmarks/performance_analysis.py"],
            "presentation": {
                "reveal": "always",
                "panel": "new"
            }
        },
        {
            "label": "Run Tests",
            "type": "shell",
            "command": "${workspaceFolder}/venv/bin/python",
            "args": ["-m", "pytest", "tests/", "-v"],
            "presentation": {
                "reveal": "always",
                "panel": "new"
            }
        }
    ]
}
```

Then run with: Ctrl+Shift+B

## 🔍 Debugging in VS Code

### Example: Debug Solar System

1. Open `examples/solar_system_example.py`
2. Set breakpoint at line 150 (in main())
3. Press F5
4. Select "Python: Solar System"
5. Execution pauses at breakpoint
6. Use Debug Console to inspect variables:
   ```python
   > masses
   > positions[0]
   > system.current_time
   ```

### Useful Debug Features
- **Hover over variables**: See current value
- **Debug Console**: Execute Python code during pause
- **Watch**: Monitor specific variables
- **Call Stack**: See function call chain

## 📊 Interactive Development with Jupyter

Create `analysis.ipynb`:

```python
# Cell 1: Imports
import numpy as np
import matplotlib.pyplot as plt
import sys
sys.path.insert(0, './src')

from physics import PhysicsEngine, G, AU, M_sun
from nbody_vectorized import NBodySystemVectorized
from visualization import NBodyVisualizer

# Cell 2: Create Solar System
masses = np.array([M_sun, M_sun * 1e-3])  # Sun + Jupiter-like planet
positions = np.array([[0, 0, 0], [AU, 0, 0]])
velocities = np.array([[0, 0, 0], [0, 30e3, 0]])

physics = PhysicsEngine(g=G)
system = NBodySystemVectorized(masses, positions, velocities, physics)

# Cell 3: Run simulation
system.run_simulation(num_steps=1000, dt=86400)

# Cell 4: Visualize
visualizer = NBodyVisualizer(system)
fig, _ = visualizer.plot_2d_trajectory()
plt.show()

# Cell 5: Analyze
print(f"Energy conservation error: {abs((system.energy_history[-1][2] - system.energy_history[0][2]) / system.energy_history[0][2]) * 100:.6f}%")
```

Run in VS Code:
1. Install Jupyter: `pip install jupyter notebook ipykernel`
2. Create `analysis.ipynb` in project root
3. VS Code detects Jupyter automatically
4. Select kernel: "Python (in venv)"
5. Run cells with ▶️ buttons

## 🐛 Common VS Code Issues & Fixes

### Issue: Python interpreter not found
**Solution:**
1. Ctrl+Shift+P → "Python: Select Interpreter"
2. Choose "./venv/bin/python" or similar

### Issue: Import errors in src/
**Solution:**
Add to top of file:
```python
import sys
sys.path.insert(0, './src')
```

Or create `.venv` symlink:
```bash
ln -s venv .venv
```

### Issue: Matplotlib plots don't display
**Solution:**
Add to interactive terminal:
```python
import matplotlib
matplotlib.use('TkAgg')  # or 'Qt5Agg'
```

Or use notebook backend in Jupyter.

## 📊 Python Environment Management

### Using VS Code Terminal

```bash
# Create venv
python -m venv venv

# Activate (Auto-detected on Windows/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Verify
which python  # Shows path in venv
python --version
```

### Using requirements.txt with Pip
```bash
# Update requirements after adding packages
pip freeze > requirements.txt

# Share and reinstall
pip install -r requirements.txt
```

### PostgreSQL Integration (Future)

When you're ready to use PostgreSQL for data persistence:

```bash
pip install psycopg2-binary sqlalchemy
```

Create `src/database.py`:
```python
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Connect to PostgreSQL
engine = create_engine('postgresql://user:password@localhost/nbody_db')
Session = sessionmaker(bind=engine)

# Store simulation results
def save_trajectory(system_id, step, positions, energy):
    session = Session()
    # ... save to database
    session.commit()
```

## 🎓 Best Practices for University Projects

### Code Organization
```
src/
├── __init__.py           # Makes src a package
├── physics.py            # Core physics
├── nbody_vectorized.py   # Implementation
└── visualization.py      # UI/Output
```

### Documentation
- Add docstrings to all functions (Alt+Shift+D)
- Include type hints: `def foo(x: np.ndarray) -> float:`
- Comment non-obvious logic

### Version Control (Git)
```bash
git init
git add .
git commit -m "Initial n-body simulation implementation"
```

Create `.gitignore`:
```
venv/
__pycache__/
*.pyc
.pytest_cache/
.coverage
*.png
results/
.vscode/
```

### Testing Structure
```
tests/
├── __init__.py
├── test_physics.py
└── test_nbody.py
```

Run: Ctrl+Shift+B → "Run Tests"

## 📝 Useful VS Code Shortcuts

| Shortcut | Action |
|----------|--------|
| Ctrl+` | Toggle terminal |
| Ctrl+Shift+P | Command palette |
| F5 | Start debugging |
| F9 | Toggle breakpoint |
| F10 | Step over |
| F11 | Step into |
| Ctrl+K Ctrl+C | Comment selection |
| Ctrl+Shift+L | Select all occurrences |
| Alt+Up/Down | Move line up/down |
| Ctrl+D | Select next occurrence |

## 🚀 Next Steps

1. **Set up VS Code** with recommended extensions
2. **Run the solar system example** from VS Code
3. **Set breakpoints** and step through code
4. **Experiment** with different parameters
5. **Add your own scenarios** to `examples/`
6. **Create Jupyter notebook** for interactive analysis
7. **(Optional) Set up PostgreSQL** for data persistence

---

Happy coding in VS Code! 🎉
