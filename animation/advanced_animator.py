import numpy as np
import matplotlib
matplotlib.use('TkAgg')  # Force interactive backend
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from mpl_toolkits.mplot3d import Axes3D
from matplotlib.patches import Circle
import sys
sys.path.insert(0, './src')

from physics import PhysicsEngine, G, AU, M_sun, YEAR
from nbody_vectorized import NBodySystemVectorized
import time

class AdvancedNBodyAnimator:
    """
    Professional-grade n-body simulator with dual 2D/3D views and advanced visualizations.
    """
    
    def __init__(self, masses, positions, velocities, scenario_name="N-Body Simulation"):
        """Initialize the advanced animator."""
        self.physics = PhysicsEngine(g=G, softening=1e10)
        self.system = NBodySystemVectorized(masses, positions, velocities, self.physics)
        self.scenario_name = scenario_name
        
        # State tracking
        self.is_paused = False
        self.current_step = 0
        self.dt = 86400  # 1 day default
        self.speed_multiplier = 1.0
        self.trail_length = 200
        self.show_trails = True
        self.show_2d_views = True # New flag to control 2D subplot visibility
        
        # Initialize trails storage
        self.trails = [[] for _ in range(self.system.n)]
        
        # Camera control (must be set before setup_3d_plot)
        self.azim = 45
        self.elev = 30
        self.zoom_level = 1.0  # Zoom control
        self.base_lim = None  # Store base axis limits (will be set in first frame)
        self.manual_zoom = False  # Track if user has manually zoomed
        
        # Create sophisticated figure layout with dark cosmos theme
        self.fig = plt.figure(figsize=(18, 12), facecolor='black')
        self.fig.suptitle(
            f"{scenario_name} - Real-Time 3D N-Body Simulator | Press 'h' for help",
            fontsize=15, fontweight='bold', y=0.98, color='white'
        )
        
        # Create grid spec for dynamic subplot layout
        self.gs = self.fig.add_gridspec(2, 2, hspace=0.25, wspace=0.3)
        
        # Main 3D view (initially top-left, larger)
        self.ax_3d = self.fig.add_subplot(self.gs[0:2, 0], projection='3d')
        self.setup_3d_plot()
        
        # 2D top-down view (initially top-right)
        self.ax_2d_top = self.fig.add_subplot(self.gs[0, 1])
        self.setup_2d_plot(self.ax_2d_top, "XY Plane (Top View)")
        
        # 2D side view (initially bottom-right)
        self.ax_2d_side = self.fig.add_subplot(self.gs[1, 1])
        self.setup_2d_plot(self.ax_2d_side, "XZ Plane (Side View)")
        
        # Plot elements (initialized to None/empty, will be created in _recreate_plot_artists)
        self.scatter_3d = None
        self.scatter_2d_top = None
        self.scatter_2d_side = None
        self.trail_lines_3d = []
        self.trail_lines_2d_top = []
        self.trail_lines_2d_side = []
        
        # Text overlays
        self.text_info = None
        self.text_fps = None
        self.setup_text_overlays()
        
        # Performance tracking
        self.frame_times = []
        
        # Event connection - ensure focus is on figure
        self.fig.canvas.mpl_connect('key_press_event', self.on_key)
        # Set window title to remind users to click window for keyboard focus
        try:
            self.fig.canvas.manager.set_window_title('N-Body Simulator - CLICK WINDOW for keyboard controls')
        except:
            pass  # Some backends don't support this
        
        # Ensure canvas can receive focus
        try:
            self.fig.canvas.mpl_connect('button_press_event', lambda e: self.fig.canvas.set_focus())
        except:
            pass
        
        # Initial creation of plot artists
        self._recreate_plot_artists(self.system.positions) # Call this once at init


    def setup_3d_plot(self):
        """Configure 3D plot with dark cosmos theme."""
        self.ax_3d.set_xlabel('X (m)', fontsize=9, fontweight='bold', color='white')
        self.ax_3d.set_ylabel('Y (m)', fontsize=9, fontweight='bold', color='white')
        self.ax_3d.set_zlabel('Z (m)', fontsize=9, fontweight='bold', color='white')
        self.ax_3d.set_title('3D View', fontsize=11, fontweight='bold', color='yellow')
        self.ax_3d.view_init(elev=self.elev, azim=self.azim)
        
        # Dark cosmos background
        self.ax_3d.set_facecolor('black')
        self.ax_3d.xaxis.pane.fill = False
        self.ax_3d.yaxis.pane.fill = False
        self.ax_3d.zaxis.pane.fill = False
        self.ax_3d.xaxis.pane.set_edgecolor('gray')
        self.ax_3d.yaxis.pane.set_edgecolor('gray')
        self.ax_3d.zaxis.pane.set_edgecolor('gray')
        self.ax_3d.xaxis.pane.set_alpha(0.1)
        self.ax_3d.yaxis.pane.set_alpha(0.1)
        self.ax_3d.zaxis.pane.set_alpha(0.1)
        
        # Grid with subtle white lines
        self.ax_3d.grid(True, alpha=0.2, color='white', linestyle='--')
        
        # Axis colors
        self.ax_3d.tick_params(colors='white', labelsize=8)
        for line in self.ax_3d.xaxis.get_ticklines():
            line.set_color('white')
        for line in self.ax_3d.yaxis.get_ticklines():
            line.set_color('white')
        for line in self.ax_3d.zaxis.get_ticklines():
            line.set_color('white')
    
    def setup_2d_plot(self, ax, title):
        """Configure 2D plot with dark cosmos theme."""
        ax.set_xlabel('X (m)', fontsize=9, fontweight='bold', color='white')
        ax.set_ylabel('Y (m)' if 'XY' in title else 'Z (m)', fontsize=9, fontweight='bold', color='white')
        ax.set_title(title, fontsize=11, fontweight='bold', color='yellow')
        ax.set_facecolor('black')
        ax.grid(True, alpha=0.2, color='white', linestyle='--')
        ax.set_aspect('equal')
        ax.tick_params(colors='white', labelsize=8)
        for spine in ax.spines.values():
            spine.set_color('gray')
    
    def setup_trail_lines(self):
        """Create trail line objects with bright colors and thinner lines."""
        # Clear previous trail lines first
        for line in self.trail_lines_3d + self.trail_lines_2d_top + self.trail_lines_2d_side:
            line.remove()
        self.trail_lines_3d = []
        self.trail_lines_2d_top = []
        self.trail_lines_2d_side = []

        for i in range(self.system.n):
            # 3D trails - ultra-fine and very subtle
            line3d, = self.ax_3d.plot([], [], [], 
                                      color=self.colors[i], 
                                      alpha=0.05, linewidth=0.05) # Even finer and more transparent
            self.trail_lines_3d.append(line3d)
            
            # 2D top trails - ultra-fine and very subtle
            line2d_top, = self.ax_2d_top.plot([], [], 
                                              color=self.colors[i],\
                                              alpha=0.04, linewidth=0.03) # Even finer and more transparent
            self.trail_lines_2d_top.append(line2d_top)
            
            # 2D side trails - ultra-fine and very subtle
            line2d_side, = self.ax_2d_side.plot([], [], 
                                                color=self.colors[i],\
                                                alpha=0.04, linewidth=0.03) # Even finer and more transparent
            self.trail_lines_2d_side.append(line2d_side)
    
    def setup_text_overlays(self):
        """Setup text overlay boxes."""
        # Info panel (left side)
        info_str = (
            "SIMULATION INFO:\n"
            "Time: --:-- (-- years)\n"
            "Step: 0\n"
            "Speed: 1.0x\n"
            "Zoom: 1.0x\n"
            "Bodies: {}\n"
            "\nENERGY:\n"
            "KE: -- J\n"
            "PE: -- J\n"
            "Total: -- J\n"
            "Error: --%\n"
            "\nSTATUS: RUNNING"
        ).format(self.system.n)
        
        self.text_info = self.fig.text(
            0.01, 0.99, info_str,
            transform=self.fig.transFigure,
            fontsize=8, verticalalignment='top', color='white',
            bbox=dict(boxstyle='round', facecolor='#1a1a2e', alpha=0.9, pad=0.8, edgecolor='yellow', linewidth=1),
            family='monospace'
        )
        
        # FPS counter (top-right)
        self.text_fps = self.fig.text(
            0.99, 0.99, "FPS: --",
            transform=self.fig.transFigure,
            fontsize=9, verticalalignment='top', horizontalalignment='right', color='yellow',
            bbox=dict(boxstyle='round', facecolor='#1a1a2e', alpha=0.9, edgecolor='yellow', linewidth=1),
            family='monospace', fontweight='bold'
        )
        
        # Help text (bottom)
        help_str = "CONTROLS: SPACE=Pause | T=Trails | V=Toggle 2D Views | +/- Speed | ↑↓←→ Rotate | W/S/Z Zoom | N/M Bodies | H=Help"
        self.fig.text(
            0.5, 0.01, help_str,
            transform=self.fig.transFigure,
            fontsize=8, horizontalalignment='center', color='white',
            bbox=dict(boxstyle='round', facecolor='#1a1a2e', alpha=0.9, edgecolor='yellow', linewidth=1),
            style='italic'
        )
    
    def update_trails(self):
        """Update trail positions for visualization."""
        for i in range(self.system.n):
            self.trails[i].append(self.system.positions[i].copy())
            
            if len(self.trails[i]) > self.trail_length:
                self.trails[i].pop(0)
            
            if len(self.trails[i]) > 1:
                trail_array = np.array(self.trails[i])
                
                # 3D trail
                if self.show_trails:
                    self.trail_lines_3d[i].set_data(trail_array[:, 0], trail_array[:, 1])
                    self.trail_lines_3d[i].set_3d_properties(trail_array[:, 2])
                    self.trail_lines_3d[i].set_visible(True)
                else:
                    self.trail_lines_3d[i].set_visible(False)
                
                # 2D top view trail (only update if visible)
                if self.show_2d_views:
                    self.trail_lines_2d_top[i].set_data(trail_array[:, 0], trail_array[:, 1])
                    self.trail_lines_2d_top[i].set_visible(self.show_trails)
                else:
                    self.trail_lines_2d_top[i].set_visible(False)
                
                # 2D side view trail (only update if visible)
                if self.show_2d_views:
                    self.trail_lines_2d_side[i].set_data(trail_array[:, 0], trail_array[:, 2])
                    self.trail_lines_2d_side[i].set_visible(self.show_trails)
                else:
                    self.trail_lines_2d_side[i].set_visible(False)
    
    def update_info_panel(self, frame_time):
        """Update simulation information display."""
        elapsed_seconds = self.current_step * self.dt
        elapsed_years = elapsed_seconds / YEAR
        
        # Energy calculations
        if len(self.system.energy_history) > 0:
            ke = self.system.energy_history[-1][0]
            pe = self.system.energy_history[-1][1]
            total_e = self.system.energy_history[-1][2]
            
            if len(self.system.energy_history) > 1:
                initial_e = self.system.energy_history[0][2]
                error = abs((total_e - initial_e) / initial_e) * 100 if initial_e != 0 else 0
            else:
                error = 0
        else:
            ke = pe = total_e = error = 0
        
        # Format time
        hours = int(elapsed_seconds // 3600)
        minutes = int((elapsed_seconds % 3600) // 60)
        
        # Build info string
        info_str = (
            f"SIMULATION INFO:\n"
            f"Time: {hours:02d}:{minutes:02d} ({elapsed_years:>8.2f} yrs)\n"
            f"Step: {self.current_step}\n"
            f"Speed: {self.speed_multiplier:.1f}x\n"
            f"Zoom: {self.zoom_level:.1f}x\n"
            f"Bodies: {self.system.n}\n"
            f"\nENERGY:\n"
            f"KE: {ke:>12.3e} J\n"
            f"PE: {pe:>12.3e} J\n"
            f"Total: {total_e:>10.3e} J\n"
            f"Error: {error:>10.6e}%\n"
            f"\nSTATUS: {'PAUSED' if self.is_paused else 'RUNNING'}"
        )
        
        self.text_info.set_text(info_str)
        
        # Update FPS
        if len(self.frame_times) > 10:
            avg_time = np.mean(self.frame_times[-10:])
            fps = 1.0 / avg_time if avg_time > 0 else 0
            self.text_fps.set_text(f"FPS: {fps:.1f}")
    
    def animate(self, frame):
        """Animation update function."""
        frame_start = time.time()
        
        # Advance simulation
        if not self.is_paused:
            steps = max(1, int(self.speed_multiplier))
            for _ in range(steps):
                self.system.step(self.dt)
            self.current_step += steps
        
        pos = self.system.positions
        
        # Update 3D scatter data
        self.scatter_3d._offsets3d = (pos[:, 0], pos[:, 1], pos[:, 2])

        # Update 2D scatter data if visible
        if self.show_2d_views and self.scatter_2d_top and self.scatter_2d_side:
            self.scatter_2d_top.set_offsets(pos[:, :2])
            self.scatter_2d_side.set_offsets(pos[:, [0, 2]])

        # Update trails
        self.update_trails()
        
        # Update axis limits with zoom control
        margin = np.max(np.abs(pos)) * 0.2 if np.max(np.abs(pos)) > 0 else 1e11
        current_max = np.max(np.abs(pos)) + margin
        
        # Set base limit on first frame or if system expands significantly
        if self.base_lim is None:
            self.base_lim = current_max
        elif current_max > self.base_lim * 1.5 and not self.manual_zoom:
            # Auto-expand if system grows, but only if user hasn't manually zoomed
            self.base_lim = current_max
        
        # Apply zoom to base limit
        lim = self.base_lim / self.zoom_level
        
        self.ax_3d.set_xlim(-lim, lim)
        self.ax_3d.set_ylim(-lim, lim)
        self.ax_3d.set_zlim(-lim, lim)
        
        if self.show_2d_views:
            self.ax_2d_top.set_xlim(-lim, lim)
            self.ax_2d_top.set_ylim(-lim, lim)
            self.ax_2d_side.set_xlim(-lim, lim)
            self.ax_2d_side.set_ylim(-lim, lim)
        
        # Update info and FPS
        frame_time = time.time() - frame_start
        self.frame_times.append(frame_time)
        if len(self.frame_times) > 100:
            self.frame_times.pop(0)
        
        self.update_info_panel(frame_time)
        
        # Return all active artists for blitting (if blit=True) or full redraw
        artists = [self.scatter_3d]
        if self.show_2d_views and self.scatter_2d_top: artists.append(self.scatter_2d_top)
        if self.show_2d_views and self.scatter_2d_side: artists.append(self.scatter_2d_side)
        artists.extend([line for line in self.trail_lines_3d if line.get_visible()])
        if self.show_2d_views:
            artists.extend([line for line in self.trail_lines_2d_top if line.get_visible()])
            artists.extend([line for line in self.trail_lines_2d_side if line.get_visible()])

        return artists
    
    def on_key(self, event):
        """Handle keyboard input."""
        if event.key == ' ':
            self.is_paused = not self.is_paused
            print(f"Simulation {'PAUSED' if self.is_paused else 'RESUMED'}")
        
        elif event.key == 'r':
            print("Reset not implemented in advanced animator. Close and restart.")
        
        elif event.key == 't':
            self.show_trails = not self.show_trails
            print(f"Trails: {'ON' if self.show_trails else 'OFF'}")
        
        elif event.key == '+' or event.key == '=':
            self.speed_multiplier = min(10.0, self.speed_multiplier * 1.5)
            print(f"Speed: {self.speed_multiplier:.1f}x")
        
        elif event.key == '-' or event.key == '_':
            self.speed_multiplier = max(0.1, self.speed_multiplier / 1.5)
            print(f"Speed: {self.speed_multiplier:.1f}x")
        
        elif event.key == 'up':
            self.elev = min(90, self.elev + 5)
            self.ax_3d.view_init(elev=self.elev, azim=self.azim)
            self.fig.canvas.draw_idle()
            print(f"View: elev={self.elev:.0f}°, azim={self.azim:.0f}°")
        
        elif event.key == 'down':
            self.elev = max(-90, self.elev - 5)
            self.ax_3d.view_init(elev=self.elev, azim=self.azim)
            self.fig.canvas.draw_idle()
            print(f"View: elev={self.elev:.0f}°, azim={self.azim:.0f}°")
        
        elif event.key == 'left':
            self.azim = (self.azim - 5) % 360
            self.ax_3d.view_init(elev=self.elev, azim=self.azim)
            self.fig.canvas.draw_idle()
            print(f"View: elev={self.elev:.0f}°, azim={self.azim:.0f}°")
        
        elif event.key == 'right':
            self.azim = (self.azim + 5) % 360
            self.ax_3d.view_init(elev=self.elev, azim=self.azim)
            self.fig.canvas.draw_idle()
            print(f"View: elev={self.elev:.0f}°, azim={self.azim:.0f}°")
        
        elif event.key == 'w':
            # Zoom in - decrease limits
            self.zoom_level = min(10.0, self.zoom_level * 1.2)
            self.manual_zoom = True
            self._apply_zoom_immediately()
            print(f"Zoom: {self.zoom_level:.1f}x (IN)")
        
        elif event.key == 's':
            # Zoom out - increase limits
            self.zoom_level = max(0.1, self.zoom_level / 1.2)
            self.manual_zoom = True
            self._apply_zoom_immediately()
            print(f"Zoom: {self.zoom_level:.1f}x (OUT)")
        
        elif event.key == 'z':
            # Reset zoom
            self.zoom_level = 1.0
            self.manual_zoom = False
            self.base_lim = None  # Will recalculate on next frame
            self._apply_zoom_immediately()
            print("Zoom: RESET")
        
        elif event.key == 'n' or event.key == 'N':
            # Increase number of bodies (add random body)
            self.add_random_body()
            self.fig.canvas.draw_idle()  # Force immediate redraw
        
        elif event.key == 'm' or event.key == 'M':
            # Decrease number of bodies (remove last body)
            self.remove_last_body()
            self.fig.canvas.draw_idle()  # Force immediate redraw
        
        elif event.key == 'v' or event.key == 'V':
            self._toggle_2d_views()
            self.fig.canvas.draw_idle()
            print(f"2D Views: {'ON' if self.show_2d_views else 'OFF'}")
        
        elif event.key == 'h':
            self.print_help()
    
    def add_random_body(self):
        """Add a random body to the simulation."""
        if self.system.n >= 200:
            print("Maximum 200 bodies reached!")
            return
        
        # Get current system extent
        pos = self.system.positions
        max_dist = np.max(np.abs(pos)) if len(pos) > 0 else 1e12
        
        # Add random body at edge of system
        np.random.seed()  # Use current time as seed
        new_mass = np.random.uniform(1e23, 1e24)
        new_pos = np.random.uniform(-max_dist*1.5, max_dist*1.5, 3)
        new_vel = np.random.uniform(-1e4, 1e4, 3)
        
        # Add to system
        new_masses = np.append(self.system.masses, new_mass)
        new_positions = np.vstack([self.system.positions, new_pos])
        new_velocities = np.vstack([self.system.velocities, new_vel])
        
        # Clear existing artists before re-creating the system
        self._clear_plot_artists()

        # Recreate system - this resets energy history
        self.system = NBodySystemVectorized(new_masses, new_positions, new_velocities, self.physics)
        self.system.recenter_to_com()  # Remove center of mass motion
        
        # Reset zoom base if system expands - ensure new body is visible
        new_max_dist = np.max(np.abs(self.system.positions)) if len(self.system.positions) > 0 else 1e12
        if new_max_dist * 1.2 > (self.base_lim or 0):
            self.base_lim = None  # Will recalculate to include new body
            if not self.manual_zoom:
                self.zoom_level = 1.0  # Reset zoom if auto mode
        
        # Update trails - reset to empty for new body
        self.trails = [[] for _ in range(self.system.n)]
        
        # Recreate plot artists for the new body count
        self._recreate_plot_artists(self.system.positions)

        print(f"✓ Added body. Total bodies: {self.system.n}")
    
    def remove_last_body(self):
        """Remove the last body from the simulation."""
        if self.system.n <= 1:
            print("Cannot remove body - minimum 1 body required!")
            return
        
        # Remove last body
        new_masses = self.system.masses[:-1]
        new_positions = self.system.positions[:-1]
        new_velocities = self.system.velocities[:-1]
        
        # Clear existing artists before re-creating the system
        self._clear_plot_artists()

        # Recreate system - this resets energy history
        self.system = NBodySystemVectorized(new_masses, new_positions, new_velocities, self.physics)
        self.system.recenter_to_com()  # Remove center of mass motion
        
        # Update trails - adjust for removed body
        if self.trails: # Ensure trails list is not empty
            self.trails.pop()
        
        # Recreate plot artists for the new body count
        self._recreate_plot_artists(self.system.positions)
        
        print(f"✓ Removed body. Total bodies: {self.system.n}")
    
    def _toggle_2d_views(self):
        """Toggle visibility of 2D subplots and adjust 3D subplot layout."""
        self.show_2d_views = not self.show_2d_views

        if self.show_2d_views:
            # Recreate 2D subplots if they were removed
            if not self.ax_2d_top.lines: # Check if ax_2d_top is empty
                self.ax_2d_top = self.fig.add_subplot(self.gs[0, 1])
                self.setup_2d_plot(self.ax_2d_top, "XY Plane (Top View)")
                self.ax_2d_side = self.fig.add_subplot(self.gs[1, 1])
                self.setup_2d_plot(self.ax_2d_side, "XZ Plane (Side View)")
                self.setup_trail_lines() # Recreate trail lines for 2D plots

            self.ax_3d.set_position(self.gs[0:2, 0].get_position(self.fig))
            self.ax_3d.set_subplotspec(self.gs[0:2, 0])
            self.ax_2d_top.set_visible(True)
            self.ax_2d_side.set_visible(True)
            self.ax_2d_top.set_position(self.gs[0, 1].get_position(self.fig))
            self.ax_2d_top.set_subplotspec(self.gs[0, 1])
            self.ax_2d_side.set_position(self.gs[1, 1].get_position(self.fig))
            self.ax_2d_side.set_subplotspec(self.gs[1, 1])
            plt.tight_layout() # Recalculate layout
            self._recreate_plot_artists(self.system.positions) # Recreate artists when 2D views are re-enabled
        else:
            # Hide 2D subplots and expand 3D
            self.ax_2d_top.set_visible(False)
            self.ax_2d_side.set_visible(False)
            self.ax_3d.set_position(self.gs[0:2, :].get_position(self.fig))
            self.ax_3d.set_subplotspec(self.gs[0:2, :])
            plt.tight_layout() # Recalculate layout
            self._recreate_plot_artists(self.system.positions) # Recreate artists when 2D views are disabled

        # Force redraw after layout change
        self.fig.canvas.draw_idle()


    def _clear_plot_artists(self):
        """Clear all existing scatter plots and trail lines."""
        if self.scatter_3d:
            self.scatter_3d.remove()
            self.scatter_3d = None
        if self.scatter_2d_top:
            self.scatter_2d_top.remove()
            self.scatter_2d_top = None
        if self.scatter_2d_side:
            self.scatter_2d_side.remove()
            self.scatter_2d_side = None
        
        for line in self.trail_lines_3d + self.trail_lines_2d_top + self.trail_lines_2d_side:
            line.remove()
        self.trail_lines_3d = []
        self.trail_lines_2d_top = []
        self.trail_lines_2d_side = []

    def _create_plot_artists(self, pos):
        """Re-create scatter plots and trail lines based on current system state."""
        n = self.system.n
        if n <= 10:
            scatter_colors = [self.colors[i] for i in range(n)]
            cmap = None # Not used for <=10 bodies with explicit colors
        else:
            scatter_colors = np.arange(n)
            cmap = plt.cm.get_cmap('plasma', n)

        # 3D scatter
        self.scatter_3d = self.ax_3d.scatter(
            pos[:, 0], pos[:, 1], pos[:, 2],
            c=scatter_colors if cmap is None else scatter_colors,
            cmap=cmap,
            s=self.body_sizes * 2.5,
            alpha=1.0,
            edgecolors='none',
            linewidth=0,
            depthshade=True
        )

        # 2D top view scatter
        if self.show_2d_views:
            self.scatter_2d_top = self.ax_2d_top.scatter(
                pos[:, 0], pos[:, 1],
                c=scatter_colors if cmap is None else scatter_colors,
                cmap=cmap,
                s=self.body_sizes * 1.2,
                alpha=1.0,
                edgecolors='none',
                linewidth=0
            )
        else:
            self.scatter_2d_top = None # Ensure it's cleared if views are off

        # 2D side view scatter
        if self.show_2d_views:
            self.scatter_2d_side = self.ax_2d_side.scatter(
                pos[:, 0], pos[:, 2],
                c=scatter_colors if cmap is None else scatter_colors,
                cmap=cmap,
                s=self.body_sizes * 1.2,
                alpha=1.0,
                edgecolors='none',
                linewidth=0
            )
        else:
            self.scatter_2d_side = None # Ensure it's cleared if views are off

        self.setup_trail_lines() # This will re-create trail lines

        # Return all new artists that FuncAnimation should update
        artists = [self.scatter_3d]
        if self.scatter_2d_top: artists.append(self.scatter_2d_top)
        if self.scatter_2d_side: artists.append(self.scatter_2d_side)
        artists.extend(self.trail_lines_3d)
        artists.extend(self.trail_lines_2d_top)
        artists.extend(self.trail_lines_2d_side)
        return artists

    def _recreate_plot_artists(self, pos):
        """Clear all existing plot artists and re-create them based on current system state."""
        # Clear existing plot artists
        if self.scatter_3d:
            self.scatter_3d.remove()
        self.scatter_3d = None
        if self.scatter_2d_top:
            self.scatter_2d_top.remove()
        self.scatter_2d_top = None
        if self.scatter_2d_side:
            self.scatter_2d_side.remove()
        self.scatter_2d_side = None

        for line in self.trail_lines_3d + self.trail_lines_2d_top + self.trail_lines_2d_side:
            line.remove()
        self.trail_lines_3d = []
        self.trail_lines_2d_top = []
        self.trail_lines_2d_side = []

        # Update colors and body sizes for the new system configuration
        n = self.system.n
        if n <= 10:
            bright_colors = ['#FFD700', '#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A',
                           '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E2', '#F8B739']
            self.colors = [bright_colors[i % len(bright_colors)] for i in range(n)]
        else:
            self.colors = plt.cm.plasma(np.linspace(0, 1, n)) # Using plasma colormap

        self.body_sizes = np.sqrt(self.system.masses) / np.sqrt(np.max(self.system.masses)) * 400 + 80

        # Re-create scatter plots
        scatter_colors = [self.colors[i] for i in range(n)] if n <= 10 else np.arange(n)
        cmap_val = None if n <= 10 else plt.cm.get_cmap('plasma', n)

        self.scatter_3d = self.ax_3d.scatter(
            pos[:, 0], pos[:, 1], pos[:, 2],
            c=scatter_colors,
            cmap=cmap_val,
            s=self.body_sizes * 2.5,
            alpha=1.0,
            edgecolors='none',
            linewidth=0,
            depthshade=True
        )

        if self.show_2d_views:
            self.scatter_2d_top = self.ax_2d_top.scatter(
                pos[:, 0], pos[:, 1],
                c=scatter_colors,
                cmap=cmap_val,
                s=self.body_sizes * 1.2,
                alpha=1.0,
                edgecolors='none',
                linewidth=0
            )
            self.scatter_2d_side = self.ax_2d_side.scatter(
                pos[:, 0], pos[:, 2],
                c=scatter_colors,
                cmap=cmap_val,
                s=self.body_sizes * 1.2,
                alpha=1.0,
                edgecolors='none',
                linewidth=0
            )
        else:
            self.scatter_2d_top = None
            self.ax_2d_top.clear() # Clear the axis if not visible
            self.ax_2d_top.set_visible(False)
            self.scatter_2d_side = None
            self.ax_2d_side.clear() # Clear the axis if not visible
            self.ax_2d_side.set_visible(False)

        # Re-create trail lines with new properties
        for i in range(self.system.n):
            line3d, = self.ax_3d.plot([], [], [], color=self.colors[i], alpha=0.05, linewidth=0.05) # Ultra-fine
            self.trail_lines_3d.append(line3d)
            if self.show_2d_views:
                line2d_top, = self.ax_2d_top.plot([], [], color=self.colors[i], alpha=0.04, linewidth=0.03) # Ultra-fine
                self.trail_lines_2d_top.append(line2d_top)
                line2d_side, = self.ax_2d_side.plot([], [], color=self.colors[i], alpha=0.04, linewidth=0.03) # Ultra-fine
                self.trail_lines_2d_side.append(line2d_side)

        # Update default 2D plot settings if they were cleared
        if self.show_2d_views:
            self.setup_2d_plot(self.ax_2d_top, "XY Plane (Top View)")
            self.setup_2d_plot(self.ax_2d_side, "XZ Plane (Side View)")

        self.fig.canvas.draw_idle() # Force immediate redraw

    def _clear_plot_artists(self):
        """Clear all existing scatter plots and trail lines."""
        if self.scatter_3d:
            self.scatter_3d.remove()
            self.scatter_3d = None
        if self.scatter_2d_top:
            self.scatter_2d_top.remove()
            self.scatter_2d_top = None
        if self.scatter_2d_side:
            self.scatter_2d_side.remove()
            self.scatter_2d_side = None
        
        for line in self.trail_lines_3d + self.trail_lines_2d_top + self.trail_lines_2d_side:
            line.remove()
        self.trail_lines_3d = []
        self.trail_lines_2d_top = []
        self.trail_lines_2d_side = []

    def _recreate_plot_artists(self, pos):
        """Clear all existing plot artists and re-create them based on current system state."""
        # Update colors and body sizes for the new system configuration
        n = self.system.n
        if n <= 10:
            bright_colors = ['#FFD700', '#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A',
                           '#98D8C8', '#F7DC6F', '#BB8FCE', '#85C1E2', '#F8B739']
            self.colors = [bright_colors[i % len(bright_colors)] for i in range(n)]
        else:
            self.colors = plt.cm.plasma(np.linspace(0, 1, n)) # Using plasma colormap
        
        self.body_sizes = np.sqrt(self.system.masses) / np.sqrt(np.max(self.system.masses)) * 500 + 100 # Slightly larger base size

        # Re-create scatter plots
        scatter_colors = [self.colors[i] for i in range(n)] if n <= 10 else np.arange(n)
        cmap_val = None if n <= 10 else plt.cm.get_cmap('plasma', n)

        self.scatter_3d = self.ax_3d.scatter(
            pos[:, 0], pos[:, 1], pos[:, 2],
            c=scatter_colors,
            cmap=cmap_val,
            s=self.body_sizes * 3.0, # Increased multiplier for 3D
            alpha=1.0,
            edgecolors='none',
            linewidth=0,
            depthshade=True
        )

        if self.show_2d_views:
            self.scatter_2d_top = self.ax_2d_top.scatter(
                pos[:, 0], pos[:, 1],
                c=scatter_colors,
                cmap=cmap_val,
                s=self.body_sizes * 1.5, # Increased multiplier for 2D
                alpha=1.0,
                edgecolors='none',
                linewidth=0
            )
            self.scatter_2d_side = self.ax_2d_side.scatter(
                pos[:, 0], pos[:, 2],
                c=scatter_colors,
                cmap=cmap_val,
                s=self.body_sizes * 1.5, # Increased multiplier for 2D
                alpha=1.0,
                edgecolors='none',
                linewidth=0
            )
            self.ax_2d_top.set_visible(True)
            self.ax_2d_side.set_visible(True)
        else:
            self.scatter_2d_top = None
            self.ax_2d_top.clear() # Clear the axis if not visible
            self.ax_2d_top.set_visible(False)
            self.scatter_2d_side = None
            self.ax_2d_side.clear() # Clear the axis if not visible
            self.ax_2d_side.set_visible(False)

        # Re-create trail lines with new properties
        self.trail_lines_3d = []
        self.trail_lines_2d_top = []
        self.trail_lines_2d_side = []
        for i in range(self.system.n):
            line3d, = self.ax_3d.plot([], [], [], color=self.colors[i], alpha=0.1, linewidth=0.1) # Ultra-fine
            self.trail_lines_3d.append(line3d)
            if self.show_2d_views:
                line2d_top, = self.ax_2d_top.plot([], [], color=self.colors[i], alpha=0.08, linewidth=0.05) # Ultra-fine
                self.trail_lines_2d_top.append(line2d_top)
                line2d_side, = self.ax_2d_side.plot([], [], color=self.colors[i], alpha=0.08, linewidth=0.05) # Ultra-fine
                self.trail_lines_2d_side.append(line2d_side)
        
        self.fig.canvas.draw_idle() # Force immediate redraw

    def print_help(self):
        """Prints help information to the console."""
        print("\n" + "="*70)
        print("N-Body Simulator Help")
        print("="*70)
        print("Keyboard Controls:")
        print("  SPACE   : Pause/Resume simulation")
        print("  +/-     : Increase/Decrease simulation speed")
        print("  T       : Toggle orbital trails")
        print("  V       : Toggle 2D orthographic views (XY/XZ)")
        print("  Left/Right Arrow : Rotate 3D view around Z-axis")
        print("  Up/Down Arrow  : Rotate 3D view around X-axis")
        print("  W       : Zoom In (decrease visible area)")
        print("  S       : Zoom Out (increase visible area)")
        print("  Z       : Reset zoom level")
        print("  N       : Add a random new body")
        print("  M       : Remove the last added body")
        print("  H       : Display this help message")
        print("\nClick on the simulation window to ensure keyboard controls are active.")
        print("\n" + "="*70 + "\n")

    def run(self, num_frames=10000, interval=50):
        """Run the animation."""
        print(f"\n{'='*70}")
        print(f"ADVANCED N-BODY SIMULATOR: {self.scenario_name}")
        print(f"{'='*70}")
        print(f"Bodies: {self.system.n}")
        print(f"Initial timestep: {self.dt:.2e} seconds")
        print(f"\n  IMPORTANT: Click on the animation window to enable keyboard controls!")
        print(f"   Press 'h' during animation for help")
        print(f"\n  Quick Controls:")
        print(f"   W/S = Zoom in/out | Z = Reset Zoom")
        print(f"   N/M = Add/Remove body")
        print(f"   V = Toggle 2D Views")
        print(f"   SPACE = Pause/Resume")
        print(f"   Arrow keys = Rotate view")
        print(f"{'='*70}\n")
        
        self.print_help()
        
        anim = FuncAnimation(
            self.fig, self.animate,
            frames=num_frames,
            interval=interval,
            blit=False,  # Changed to False to allow immediate updates for zoom/rotation
            repeat=True,
            repeat_delay=1000
        )
        
        plt.tight_layout()
        
        # Ensure window gets focus for keyboard events
        try:
            mngr = self.fig.canvas.manager
            if hasattr(mngr, 'window'):
                mngr.window.raise_()
                if hasattr(mngr.window, 'activateWindow'):
                    mngr.window.activateWindow()
        except:
            pass
        
        plt.show()
        
        return anim


# Scenario creation functions (same as before)
def create_solar_system():
    """Solar System scenario."""
    bodies_data = {
        'Sun': {'mass': M_sun, 'position': [0, 0, 0], 'velocity': [0, 0, 0]},
        'Mercury': {'mass': 3.301e23, 'position': [0.387 * AU, 0, 0], 'velocity': [0, 47.87e3, 0]},
        'Venus': {'mass': 4.867e24, 'position': [0.723 * AU, 0, 0], 'velocity': [0, 35.02e3, 0]},
        'Earth': {'mass': 5.972e24, 'position': [1.0 * AU, 0, 0], 'velocity': [0, 29.78e3, 0]},
        'Mars': {'mass': 6.417e23, 'position': [1.524 * AU, 0, 0], 'velocity': [0, 24.07e3, 0]},
        'Jupiter': {'mass': 1.898e27, 'position': [5.203 * AU, 0, 0], 'velocity': [0, 13.07e3, 0]},
    }
    
    names = list(bodies_data.keys())
    masses = np.array([bodies_data[n]['mass'] for n in names])
    positions = np.array([bodies_data[n]['position'] for n in names])
    velocities = np.array([bodies_data[n]['velocity'] for n in names])
    return masses, positions, velocities, "Solar System"


def create_binary_stars():
    """Binary Stars scenario."""
    star_mass = M_sun
    sep = 2 * AU
    v_orb = np.sqrt(G * star_mass / sep)
    
    masses = np.array([star_mass, star_mass])
    positions = np.array([[-sep/2, 0, 0], [sep/2, 0, 0]])
    velocities = np.array([[0, v_orb, 0], [0, -v_orb, 0]])
    return masses, positions, velocities, "Binary Stars"


def create_galaxy_collision():
    """Colliding galaxies scenario."""
    np.random.seed(42)
    
    # Galaxy 1
    n1 = 50
    m1 = np.random.uniform(5e23, 2e24, n1)
    p1 = np.random.normal(0, 3e11, (n1, 3))
    v1 = np.random.normal(0, 5e3, (n1, 3)) + np.array([25e3, 0, 0])
    
    # Galaxy 2
    n2 = 50
    m2 = np.random.uniform(5e23, 2e24, n2)
    p2 = np.random.normal(1e12, 3e11, (n2, 3))
    v2 = np.random.normal(0, 5e3, (n2, 3)) + np.array([-25e3, 0, 0])
    
    masses = np.concatenate([m1, m2])
    positions = np.concatenate([p1, p2])
    velocities = np.concatenate([v1, v2])
    return masses, positions, velocities, "Colliding Galaxies (100 bodies)"


def create_random_cluster(n=50):
    """Random cluster scenario."""
    np.random.seed(42)
    masses = np.random.uniform(1e24, 1e25, n)
    positions = np.random.uniform(-5e11, 5e11, (n, 3))
    velocities = np.random.uniform(-2e4, 2e4, (n, 3))
    return masses, positions, velocities, f"Random Cluster ({n} bodies)"


def main():
    """Main entry point."""
    import sys
    
    print("\n" + "="*70)
    print("ADVANCED N-BODY GRAVITATIONAL SIMULATOR")
    print("="*70 + "\n")
    
    print("Scenarios:")
    print("  1. Solar System (6 bodies)")
    print("  2. Binary Stars (2 bodies)")
    print("  3. Colliding Galaxies (100 bodies)")
    print("  4. Random Cluster (50 bodies)")
    print("  5. Random Cluster (100 bodies)")
    
    # Accept command-line argument or prompt for input
    if len(sys.argv) > 1:
        choice = sys.argv[1].strip()
        print(f"\nUsing scenario: {choice}")
    else:
        try:
            choice = input("\nSelect (1-5): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nNo input provided. Using default: Solar System (1)")
            choice = '1'
    
    scenarios = {
        '1': create_solar_system,
        '2': create_binary_stars,
        '3': create_galaxy_collision,
        '4': lambda: create_random_cluster(50),
        '5': lambda: create_random_cluster(100),
    }
    
    if choice in scenarios:
        masses, positions, velocities, name = scenarios[choice]()
    else:
        print(f"Invalid choice '{choice}'. Using default: Solar System")
        masses, positions, velocities, name = create_solar_system()
    
    animator = AdvancedNBodyAnimator(masses, positions, velocities, name)
    animator.run(num_frames=10000, interval=50)


if __name__ == "__main__":
    main()
