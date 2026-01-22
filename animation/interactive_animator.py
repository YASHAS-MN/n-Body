import numpy as np
import matplotlib
matplotlib.use('TkAgg')  # Force interactive backend
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from mpl_toolkits.mplot3d import Axes3D
import matplotlib.patches as mpatches
from matplotlib.widgets import Slider, Button
import sys
sys.path.insert(0, './src')

from physics import PhysicsEngine, G, AU, M_sun, YEAR
from nbody_vectorized import NBodySystemVectorized

class InteractiveNBodySimulator:
    """
    Real-time interactive n-body simulator with 3D animation and controls.
    """
    
    def __init__(self, masses, positions, velocities, scenario_name="N-Body Simulation"):
        """
        Initialize the interactive simulator.
        
        Args:
            masses: (N,) array of body masses
            positions: (N, 3) array of positions
            velocities: (N, 3) array of velocities
            scenario_name: Name of the simulation scenario
        """
        self.physics = PhysicsEngine(g=G, softening=1e10)
        self.system = NBodySystemVectorized(masses, positions, velocities, self.physics)
        self.scenario_name = scenario_name
        
        # Simulation state
        self.is_running = True
        self.is_paused = False
        self.current_step = 0
        self.dt = 86400  # Default 1 day
        self.speed_multiplier = 1.0
        self.trail_length = 150
        self.show_trails = True
        self.show_orbits = True
        self.show_info = True
        self.camera_mode = '3d'  # '3d' or '2d'
        
        # Setup figure with 3D plot
        self.fig = plt.figure(figsize=(16, 10))
        self.fig.suptitle(f"{scenario_name} - Real-Time Animation (Press 'h' for help)", 
                         fontsize=14, fontweight='bold')
        
        # Main 3D plot
        self.ax_main = self.fig.add_subplot(111, projection='3d')
        self.setup_main_plot()
        
        # Color scheme for bodies (viridis colormap)
        n_bodies = len(masses)
        colors = plt.cm.viridis(np.linspace(0, 1, n_bodies))
        self.colors = colors
        self.body_sizes = np.sqrt(masses) / np.sqrt(np.max(masses)) * 200 + 20
        
        # Plot elements
        self.scatter = None
        self.trails = [[] for _ in range(n_bodies)]
        self.trail_lines = []
        self.orbit_lines = []
        self.text_info = None
        
        # Setup trails
        self.setup_trails()
        
        # Connect keyboard and mouse events
        self.fig.canvas.mpl_connect('key_press_event', self.on_key_press)
        self.fig.canvas.mpl_connect('key_release_event', self.on_key_release)
        
        # Setup control panel text
        self.setup_control_panel()
        
        # Camera parameters
        self.view_azimuth = 45
        self.view_elevation = 30
        self.view_distance = 1.5
    
    def setup_main_plot(self):
        """Configure the main 3D plot."""
        self.ax_main.set_xlabel('X (m)', fontsize=10, fontweight='bold')
        self.ax_main.set_ylabel('Y (m)', fontsize=10, fontweight='bold')
        self.ax_main.set_zlabel('Z (m)', fontsize=10, fontweight='bold')
        self.ax_main.set_title('3D N-Body Simulation', fontsize=12, fontweight='bold')
        
        # Set initial view
        self.ax_main.view_init(elev=self.view_elevation, azim=self.view_azimuth)
        self.ax_main.grid(True, alpha=0.2)
    
    def setup_trails(self):
        """Create trail line objects for each body."""
        for i in range(self.system.n):
            line, = self.ax_main.plot([], [], [], 
                                      color=self.colors[i], 
                                      alpha=0.4, linewidth=1.5,
                                      label=f'Body {i}')
            self.trail_lines.append(line)
    
    def setup_control_panel(self):
        """Create control panel text."""
        info_text = (
            "CONTROLS:\n"
            "  SPACE: Pause/Resume\n"
            "  R: Reset\n"
            "  T: Toggle trails\n"
            "  O: Toggle orbits\n"
            "  I: Toggle info panel\n"
            "  +/-: Speed up/down\n"
            "  Arrow keys: Rotate view\n"
            "  W/S: Zoom in/out\n"
            "  H: Help"
        )
        self.control_text = self.fig.text(0.02, 0.98, info_text,
                                         transform=self.fig.transFigure,
                                         fontsize=8, verticalalignment='top',
                                         bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
                                         family='monospace')
    
    def update_info_panel(self, step):
        """Update simulation info panel."""
        if not self.show_info:
            return
        
        elapsed_seconds = step * self.dt
        elapsed_years = elapsed_seconds / YEAR
        
        # Energy info
        if len(self.system.energy_history) > 0:
            ke = self.system.energy_history[-1][0]
            pe = self.system.energy_history[-1][1]
            total_e = self.system.energy_history[-1][2]
            if len(self.system.energy_history) > 1:
                initial_e = self.system.energy_history[0][2]
                error = abs((total_e - initial_e) / initial_e) * 100
            else:
                error = 0
        else:
            ke = pe = total_e = error = 0
        
        # Build info string
        info_str = (
            f"TIME: {elapsed_seconds:.2e}s ({elapsed_years:.2f} years)\n"
            f"STEP: {step} / Speed: {self.speed_multiplier:.1f}x\n"
            f"dt: {self.dt:.2e}s\n"
            f"KE: {ke:.3e} J\n"
            f"PE: {pe:.3e} J\n"
            f"E_total: {total_e:.3e} J\n"
            f"Error: {error:.6e}%\n"
            f"Bodies: {self.system.n}\n"
            f"Status: {'PAUSED' if self.is_paused else 'RUNNING'}"
        )
        
        if self.text_info is not None:
            self.text_info.remove()
        
        self.text_info = self.fig.text(0.02, 0.02, info_str,
                                      transform=self.fig.transFigure,
                                      fontsize=8, verticalalignment='bottom',
                                      bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.7),
                                      family='monospace')
    
    def update_trails(self):
        """Update trail positions for all bodies."""
        for i in range(self.system.n):
            # Add current position to trail
            self.trails[i].append(self.system.positions[i].copy())
            
            # Keep only last N positions
            if len(self.trails[i]) > self.trail_length:
                self.trails[i].pop(0)
            
            # Update trail line
            if len(self.trails[i]) > 1:
                trail_array = np.array(self.trails[i])
                self.trail_lines[i].set_data(trail_array[:, 0], trail_array[:, 1])
                self.trail_lines[i].set_3d_properties(trail_array[:, 2])
                self.trail_lines[i].set_visible(self.show_trails)
            else:
                self.trail_lines[i].set_visible(False)
    
    def on_key_press(self, event):
        """Handle keyboard input."""
        if event.key == ' ':  # SPACE - Pause/Resume
            self.is_paused = not self.is_paused
            status = "PAUSED" if self.is_paused else "RESUMED"
            print(f"Simulation {status}")
        
        elif event.key == 'r':  # R - Reset
            print("Resetting simulation...")
            self.__init__(self.system.masses, 
                         self.system.position_history[0],
                         self.system.position_history[0].copy() * 0,
                         self.scenario_name)
        
        elif event.key == 't':  # T - Toggle trails
            self.show_trails = not self.show_trails
            print(f"Trails: {'ON' if self.show_trails else 'OFF'}")
        
        elif event.key == 'o':  # O - Toggle orbits
            self.show_orbits = not self.show_orbits
            print(f"Orbits: {'ON' if self.show_orbits else 'OFF'}")
        
        elif event.key == 'i':  # I - Toggle info
            self.show_info = not self.show_info
            if not self.show_info and self.text_info:
                self.text_info.remove()
        
        elif event.key == '+' or event.key == '=':  # + Speed up
            self.speed_multiplier = min(10.0, self.speed_multiplier * 1.5)
            print(f"Speed: {self.speed_multiplier:.1f}x")
        
        elif event.key == '-' or event.key == '_':  # - Slow down
            self.speed_multiplier = max(0.1, self.speed_multiplier / 1.5)
            print(f"Speed: {self.speed_multiplier:.1f}x")
        
        elif event.key == 'up':  # Up arrow - Rotate up
            self.view_elevation = min(90, self.view_elevation + 5)
            self.ax_main.view_init(elev=self.view_elevation, azim=self.view_azimuth)
        
        elif event.key == 'down':  # Down arrow - Rotate down
            self.view_elevation = max(-90, self.view_elevation - 5)
            self.ax_main.view_init(elev=self.view_elevation, azim=self.view_azimuth)
        
        elif event.key == 'left':  # Left arrow - Rotate left
            self.view_azimuth = (self.view_azimuth - 5) % 360
            self.ax_main.view_init(elev=self.view_elevation, azim=self.view_azimuth)
        
        elif event.key == 'right':  # Right arrow - Rotate right
            self.view_azimuth = (self.view_azimuth + 5) % 360
            self.ax_main.view_init(elev=self.view_elevation, azim=self.view_azimuth)
        
        elif event.key == 'w':  # W - Zoom in
            self.view_distance = max(0.5, self.view_distance - 0.1)
            self.ax_main.dist = self.view_distance
        
        elif event.key == 's':  # S - Zoom out
            self.view_distance = min(5.0, self.view_distance + 0.1)
            self.ax_main.dist = self.view_distance
        
        elif event.key == 'h':  # H - Help
            self.print_help()
    
    def on_key_release(self, event):
        """Handle key release (for potential future use)."""
        pass
    
    def print_help(self):
        """Print help information."""
        help_text = """
╔════════════════════════════════════════════════════════════╗
║           N-BODY SIMULATOR - KEYBOARD CONTROLS             ║
╠════════════════════════════════════════════════════════════╣
║ SIMULATION CONTROL:                                        ║
║   SPACE      → Pause/Resume simulation                     ║
║   R          → Reset to initial conditions                 ║
║   +/-        → Speed up/Slow down (1.5x factor)            ║
║                                                             ║
║ VISUALIZATION:                                              ║
║   T          → Toggle body trails (ON/OFF)                 ║
║   O          → Toggle orbit visualization (ON/OFF)         ║
║   I          → Toggle info panel (ON/OFF)                  ║
║                                                             ║
║ CAMERA CONTROL (3D View):                                  ║
║   ↑↓         → Rotate view up/down (elevation)             ║
║   ←→         → Rotate view left/right (azimuth)            ║
║   W          → Zoom in (decrease distance)                 ║
║   S          → Zoom out (increase distance)                ║
║                                                             ║
║ DISPLAY:                                                    ║
║   H          → Show this help message                      ║
║                                                             ║
╚════════════════════════════════════════════════════════════╝

INFORMATION PANEL (bottom-left):
  • Current simulation time (seconds & years)
  • Current step and speed multiplier
  • Timestep size (dt)
  • Kinetic, Potential, Total Energy
  • Energy conservation error percentage
  • Number of bodies
  • Simulation status (RUNNING/PAUSED)

TIPS:
  • Use SPACE to pause and observe specific moments
  • Adjust speed with +/- for detailed observation
  • Rotate view with arrow keys to see 3D structure
  • Disable trails (T) for cleaner visualization with many bodies
        """
        print(help_text)
    
    def animate(self, frame):
        """Animation frame update function."""
        if not self.is_paused:
            # Perform multiple steps per frame for smoother animation
            steps_per_frame = int(max(1, self.speed_multiplier))
            dt_adjusted = self.dt / max(1, self.speed_multiplier)
            
            for _ in range(steps_per_frame):
                self.system.step(dt_adjusted)
            
            self.current_step += steps_per_frame
        
        # Update scatter plot
        self.scatter = self.ax_main.scatter(
            self.system.positions[:, 0],
            self.system.positions[:, 1],
            self.system.positions[:, 2],
            c=range(self.system.n),
            cmap='viridis',
            s=self.body_sizes,
            alpha=0.8,
            edgecolors='black',
            linewidth=1.5,
            depthshade=True
        )
        
        # Update trails
        self.update_trails()
        
        # Update info panel
        self.update_info_panel(self.current_step)
        
        # Update axis limits dynamically
        pos = self.system.positions
        margin = np.max(np.abs(pos)) * 0.15
        lim = np.max(np.abs(pos)) + margin
        
        self.ax_main.set_xlim(-lim, lim)
        self.ax_main.set_ylim(-lim, lim)
        self.ax_main.set_zlim(-lim, lim)
        
        return [self.scatter] + self.trail_lines
    
    def run(self, frames=5000, interval=50):
        """
        Run the animation.
        
        Args:
            frames: Number of animation frames
            interval: Delay between frames in milliseconds
        """
        anim = FuncAnimation(self.fig, self.animate, frames=frames,
                            interval=interval, blit=False, repeat=True)
        
        print(f"\n{'='*70}")
        print(f"Starting {self.scenario_name} Animation")
        print(f"{'='*70}")
        print(f"Initial number of bodies: {self.system.n}")
        print(f"Press 'h' during animation for help")
        print(f"Close the window to exit")
        print(f"{'='*70}\n")
        
        self.print_help()
        
        plt.tight_layout()
        plt.show()
        
        return anim


def create_solar_system():
    """Create Solar System scenario."""
    bodies_data = {
        'Sun': {
            'mass': M_sun,
            'position': [0, 0, 0],
            'velocity': [0, 0, 0]
        },
        'Mercury': {
            'mass': 3.301e23,
            'position': [0.387 * AU, 0, 0],
            'velocity': [0, 47.87e3, 0]
        },
        'Venus': {
            'mass': 4.867e24,
            'position': [0.723 * AU, 0, 0],
            'velocity': [0, 35.02e3, 0]
        },
        'Earth': {
            'mass': 5.972e24,
            'position': [1.0 * AU, 0, 0],
            'velocity': [0, 29.78e3, 0]
        },
        'Mars': {
            'mass': 6.417e23,
            'position': [1.524 * AU, 0, 0],
            'velocity': [0, 24.07e3, 0]
        },
        'Jupiter': {
            'mass': 1.898e27,
            'position': [5.203 * AU, 0, 0],
            'velocity': [0, 13.07e3, 0]
        }
    }
    
    names = list(bodies_data.keys())
    masses = np.array([bodies_data[name]['mass'] for name in names])
    positions = np.array([bodies_data[name]['position'] for name in names])
    velocities = np.array([bodies_data[name]['velocity'] for name in names])
    
    return masses, positions, velocities, "Solar System"


def create_binary_stars():
    """Create Binary Stars scenario."""
    star_mass = M_sun
    sep_distance = 2 * AU
    orbital_velocity = np.sqrt(G * star_mass / sep_distance)
    
    masses = np.array([star_mass, star_mass])
    positions = np.array([
        [-sep_distance/2, 0, 0],
        [sep_distance/2, 0, 0]
    ])
    velocities = np.array([
        [0, orbital_velocity, 0],
        [0, -orbital_velocity, 0]
    ])
    
    return masses, positions, velocities, "Binary Stars"


def create_galaxy_collision():
    """Create colliding galaxies scenario."""
    np.random.seed(42)
    
    # Galaxy 1: cluster of 40 bodies
    n1 = 40
    masses1 = np.random.uniform(1e24, 2e24, n1)
    positions1 = np.random.normal(0, 3e11, (n1, 3))
    velocities1 = np.random.normal(0, 5e3, (n1, 3)) + np.array([20e3, 0, 0])
    
    # Galaxy 2: cluster of 40 bodies
    n2 = 40
    masses2 = np.random.uniform(1e24, 2e24, n2)
    positions2 = np.random.normal(8e11, 3e11, (n2, 3))
    velocities2 = np.random.normal(0, 5e3, (n2, 3)) + np.array([-20e3, 0, 0])
    
    masses = np.concatenate([masses1, masses2])
    positions = np.concatenate([positions1, positions2])
    velocities = np.concatenate([velocities1, velocities2])
    
    return masses, positions, velocities, "Colliding Galaxies (80 bodies)"


def create_random_cluster(n_bodies=50):
    """Create random cluster scenario."""
    np.random.seed(42)
    
    masses = np.random.uniform(1e24, 1e25, n_bodies)
    positions = np.random.uniform(-5e11, 5e11, (n_bodies, 3))
    velocities = np.random.uniform(-2e4, 2e4, (n_bodies, 3))
    
    return masses, positions, velocities, f"Random Cluster ({n_bodies} bodies)"


def main():
    """Main entry point."""
    import sys
    
    print("\n" + "="*70)
    print("N-BODY GRAVITATIONAL SIMULATION - INTERACTIVE ANIMATOR")
    print("="*70 + "\n")
    
    print("Available scenarios:")
    print("  1. Solar System (6 bodies)")
    print("  2. Binary Stars (2 bodies)")
    print("  3. Colliding Galaxies (80 bodies)")
    print("  4. Random Cluster (50 bodies)")
    print("  5. Random Cluster (100 bodies)")
    
    # Accept command-line argument or prompt for input
    if len(sys.argv) > 1:
        choice = sys.argv[1].strip()
        print(f"\nUsing scenario: {choice}")
    else:
        try:
            choice = input("\nSelect scenario (1-5): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nNo input provided. Using default: Solar System (1)")
            choice = '1'
    
    if choice == '1':
        masses, positions, velocities, name = create_solar_system()
    elif choice == '2':
        masses, positions, velocities, name = create_binary_stars()
    elif choice == '3':
        masses, positions, velocities, name = create_galaxy_collision()
    elif choice == '4':
        masses, positions, velocities, name = create_random_cluster(50)
    elif choice == '5':
        masses, positions, velocities, name = create_random_cluster(100)
    else:
        print(f"Invalid choice '{choice}'. Using Solar System.")
        masses, positions, velocities, name = create_solar_system()
    
    # Create and run simulator
    simulator = InteractiveNBodySimulator(masses, positions, velocities, name)
    simulator.run(frames=10000, interval=50)


if __name__ == "__main__":
    main()
