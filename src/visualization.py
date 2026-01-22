import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from mpl_toolkits.mplot3d import Axes3D
import matplotlib.colors as mcolors

class NBodyVisualizer:
    """Visualize n-body simulations."""
    
    def __init__(self, nbody_system, figure_size=(14, 5)):
        """
        Initialize visualizer.
        
        Args:
            nbody_system: NBodySystemVectorized instance
            figure_size: (width, height) of figure
        """
        self.system = nbody_system
        self.figure_size = figure_size
        self.fig = None
        self.axes = None
        self.scatter = None
        self.lines = None
        self.energy_ax = None
        self.energy_line = None
    
    def plot_2d_trajectory(self, title="N-Body Simulation (2D)", 
                          plane='xy', max_trails=100):
        """
        Plot 2D trajectory of all bodies.
        
        Args:
            title: Plot title
            plane: 'xy', 'xz', or 'yz'
            max_trails: Maximum number of trajectory points to show
        """
        fig, (ax_pos, ax_energy) = plt.subplots(1, 2, figsize=self.figure_size)
        
        # Determine axes
        axes_map = {'xy': (0, 1), 'xz': (0, 2), 'yz': (1, 2)}
        ax_i, ax_j = axes_map[plane]
        
        # Plot trajectories
        colors = plt.cm.tab10(np.linspace(0, 1, self.system.n))
        
        for i in range(self.system.n):
            trajectory = np.array(self.system.position_history)[-max_trails:, i, :]
            ax_pos.plot(trajectory[:, ax_i], trajectory[:, ax_j], 
                       'o-', label=f'Body {i}', color=colors[i], 
                       markersize=4, linewidth=1, alpha=0.6)
        
        # Plot current positions
        ax_pos.scatter(self.system.positions[:, ax_i], 
                      self.system.positions[:, ax_j],
                      s=50, c=colors, edgecolors='black', linewidth=1.5)
        
        ax_pos.set_xlabel(['X', 'Y', 'Z'][ax_i])
        ax_pos.set_ylabel(['X', 'Y', 'Z'][ax_j])
        ax_pos.set_title(title)
        ax_pos.grid(True, alpha=0.3)
        ax_pos.legend(fontsize=8)
        ax_pos.set_aspect('equal')
        
        # Plot energy
        if len(self.system.energy_history) > 0:
            times = self.system.time_history
            ke_list = [e[0] for e in self.system.energy_history]
            pe_list = [e[1] for e in self.system.energy_history]
            total_e = [e[2] for e in self.system.energy_history]
            
            # Normalize to show variation
            if total_e[0] != 0:
                ke_list = np.array(ke_list) / abs(total_e[0])
                pe_list = np.array(pe_list) / abs(total_e[0])
                total_e = np.array(total_e) / abs(total_e[0])
            
            ax_energy.plot(times, ke_list, 'b-', label='KE', linewidth=1.5)
            ax_energy.plot(times, pe_list, 'r-', label='PE', linewidth=1.5)
            ax_energy.plot(times, total_e, 'g--', label='Total E', linewidth=1.5)
            
            ax_energy.set_xlabel('Time (s)')
            ax_energy.set_ylabel('Energy (normalized)')
            ax_energy.set_title('Energy Conservation')
            ax_energy.grid(True, alpha=0.3)
            ax_energy.legend()
        
        plt.tight_layout()
        return fig, (ax_pos, ax_energy)
    
    def plot_3d_trajectory(self, title="N-Body Simulation (3D)", max_trails=50):
        """
        Plot 3D trajectory of all bodies.
        
        Args:
            title: Plot title
            max_trails: Maximum trajectory points
        """
        fig = plt.figure(figsize=(12, 9))
        ax = fig.add_subplot(111, projection='3d')
        
        colors = plt.cm.tab10(np.linspace(0, 1, self.system.n))
        
        for i in range(self.system.n):
            trajectory = np.array(self.system.position_history)[-max_trails:, i, :]
            ax.plot(trajectory[:, 0], trajectory[:, 1], trajectory[:, 2],
                   'o-', label=f'Body {i}', color=colors[i], 
                   markersize=4, linewidth=1, alpha=0.6)
        
        # Current positions
        ax.scatter(self.system.positions[:, 0], 
                  self.system.positions[:, 1],
                  self.system.positions[:, 2],
                  s=50, c=colors, edgecolors='black', linewidth=1.5)
        
        ax.set_xlabel('X (m)')
        ax.set_ylabel('Y (m)')
        ax.set_zlabel('Z (m)')
        ax.set_title(title)
        ax.legend(fontsize=8)
        
        plt.tight_layout()
        return fig
    
    def animate_2d(self, plane='xy', interval=100, max_trails=100):
        """
        Create 2D animation of simulation.
        
        Args:
            plane: 'xy', 'xz', or 'yz'
            interval: Delay between frames (ms)
            max_trails: Trail length
        """
        axes_map = {'xy': (0, 1), 'xz': (0, 2), 'yz': (1, 2)}
        ax_i, ax_j = axes_map[plane]
        
        fig, ax = plt.subplots(figsize=(10, 10))
        
        colors = plt.cm.tab10(np.linspace(0, 1, self.system.n))
        
        # Precompute trajectory array
        trajectory_array = np.array(self.system.position_history)
        
        scatter = ax.scatter([], [], s=50, c=colors, edgecolors='black')
        lines = [ax.plot([], [], 'o-', color=colors[i], linewidth=1, 
                        markersize=3, alpha=0.6)[0] for i in range(self.system.n)]
        
        time_text = ax.text(0.02, 0.95, '', transform=ax.transAxes)
        
        # Set limits
        pos_min = trajectory_array.min(axis=(0, 1))
        pos_max = trajectory_array.max(axis=(0, 1))
        margin = 0.1 * (pos_max - pos_min)
        
        ax.set_xlim(pos_min[ax_i] - margin[ax_i], pos_max[ax_i] + margin[ax_i])
        ax.set_ylim(pos_min[ax_j] - margin[ax_j], pos_max[ax_j] + margin[ax_j])
        
        ax.set_xlabel(['X', 'Y', 'Z'][ax_i])
        ax.set_ylabel(['X', 'Y', 'Z'][ax_j])
        ax.set_title('N-Body Simulation Animation')
        ax.grid(True, alpha=0.3)
        
        def update(frame):
            start = max(0, frame - max_trails)
            
            # Update scatter plot
            scatter.set_offsets(trajectory_array[frame, :, [ax_i, ax_j]])
            
            # Update trails
            for i in range(self.system.n):
                trail = trajectory_array[start:frame+1, i, :]
                lines[i].set_data(trail[:, ax_i], trail[:, ax_j])
            
            # Update time text
            time_val = self.system.time_history[frame] if frame < len(self.system.time_history) else 0
            time_text.set_text(f'Time: {time_val:.2e} s\nFrame: {frame}/{len(trajectory_array)-1}')
            
            return scatter, *lines, time_text
        
        anim = FuncAnimation(fig, update, frames=len(trajectory_array),
                           interval=interval, blit=True, repeat=True)
        
        return fig, anim
    
    def plot_statistics(self):
        """Plot simulation statistics."""
        if len(self.system.energy_history) == 0:
            print("No energy history available")
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        times = np.array(self.system.time_history)
        ke_list = np.array([e[0] for e in self.system.energy_history])
        pe_list = np.array([e[1] for e in self.system.energy_history])
        total_e = np.array([e[2] for e in self.system.energy_history])
        
        # Energy plots
        axes[0, 0].plot(times, ke_list)
        axes[0, 0].set_title('Kinetic Energy')
        axes[0, 0].set_ylabel('Energy (J)')
        axes[0, 0].grid(True, alpha=0.3)
        
        axes[0, 1].plot(times, pe_list)
        axes[0, 1].set_title('Potential Energy')
        axes[0, 1].set_ylabel('Energy (J)')
        axes[0, 1].grid(True, alpha=0.3)
        
        axes[1, 0].plot(times, total_e, linewidth=2)
        axes[1, 0].set_title('Total Energy')
        axes[1, 0].set_ylabel('Energy (J)')
        axes[1, 0].set_xlabel('Time (s)')
        axes[1, 0].grid(True, alpha=0.3)
        
        # Energy error
        energy_error = np.abs((total_e - total_e[0]) / total_e[0]) * 100
        axes[1, 1].semilogy(times, energy_error)
        axes[1, 1].set_title('Energy Error')
        axes[1, 1].set_ylabel('Error (%)')
        axes[1, 1].set_xlabel('Time (s)')
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        return fig
