import numpy as np
from typing import Tuple
from physics import PhysicsEngine

class NBodySystemVectorized:
    """Vectorized n-body simulation using NumPy broadcasting."""
    
    def __init__(self, masses: np.ndarray, positions: np.ndarray, 
                 velocities: np.ndarray, physics_engine: PhysicsEngine):
        """
        Initialize n-body system.
        
        Args:
            masses: (N,) array of masses
            positions: (N, 3) array of positions
            velocities: (N, 3) array of velocities
            physics_engine: PhysicsEngine instance
        """
        self.n = len(masses)
        self.masses = masses.astype(np.float64)
        self.positions = positions.astype(np.float64)
        self.velocities = velocities.astype(np.float64)
        self.physics = physics_engine
        
        # History for visualization
        self.position_history = [self.positions.copy()]
        self.energy_history = []
        self.time_history = []
        self.current_time = 0.0
    
    def calculate_accelerations_vectorized(self) -> np.ndarray:
        """
        Calculate accelerations for all bodies using NumPy broadcasting.
        Vectorized version: much faster than loops, O(n²) but with low constant.
        
        Returns:
            accelerations: (N, 3) array
        """
        # Reshape for broadcasting: (N, 1, 3) - (1, N, 3) = (N, N, 3)
        delta = self.positions[np.newaxis, :, :] - self.positions[:, np.newaxis, :]
        
        # Distance squared with softening
        r_squared = np.sum(delta ** 2, axis=2) + self.physics.softening ** 2
        r = np.sqrt(r_squared)
        
        # Avoid division by zero on diagonal (distance to self)
        r = np.where(r < 1e-10, 1e-10, r)
        
        # Acceleration magnitude: a = G * m_j / r²
        # Shape: (N, N)
        acceleration_mag = self.physics.g * self.masses[np.newaxis, :] / r_squared
        
        # Multiply by direction vector (normalized delta)
        # delta shape: (N, N, 3)
        # acceleration_mag shape: (N, N)
        accelerations = acceleration_mag[:, :, np.newaxis] * (delta / r[:, :, np.newaxis])
        
        # Sum accelerations from all bodies (axis=1 sums over j)
        # Result: (N, 3)
        return np.sum(accelerations, axis=1)
    
    def step(self, dt: float) -> None:
        """
        Advance simulation by one time step using Velocity Verlet.
        
        Args:
            dt: Time step (seconds)
        """
        accelerations = self.calculate_accelerations_vectorized()
        
        # Half-step velocity
        velocities_half = self.velocities + 0.5 * accelerations * dt
        
        # Full-step position
        self.positions += velocities_half * dt
        
        # Recalculate accelerations at new position
        accelerations_new = self.calculate_accelerations_vectorized()
        
        # Full-step velocity
        self.velocities = velocities_half + 0.5 * accelerations_new * dt
        
        self.current_time += dt
        
        # Record history
        self.position_history.append(self.positions.copy())
        self.time_history.append(self.current_time)
        
        # Calculate energy
        ke, pe = self.physics.calculate_energy(self.positions, 
                                               self.velocities, 
                                               self.masses)
        self.energy_history.append((ke, pe, ke + pe))
    
    def run_simulation(self, num_steps: int, dt: float, 
                     record_interval: int = 1) -> None:
        """
        Run simulation for multiple steps.
        
        Args:
            num_steps: Number of time steps
            dt: Time step size
            record_interval: Record data every N steps (reduce memory usage)
        """
        for step in range(num_steps):
            self.step(dt)
            
            if step % record_interval != 0:
                self.position_history.pop()
                self.time_history.pop()
                self.energy_history.pop()
    
    def get_center_of_mass(self) -> np.ndarray:
        """Calculate center of mass of the system."""
        total_mass = np.sum(self.masses)
        com = np.sum(self.masses[:, np.newaxis] * self.positions, axis=0) / total_mass
        return com
    
    def get_center_of_mass_velocity(self) -> np.ndarray:
        """Calculate center of mass velocity."""
        total_mass = np.sum(self.masses)
        com_vel = np.sum(self.masses[:, np.newaxis] * self.velocities, 
                        axis=0) / total_mass
        return com_vel
    
    def recenter_to_com(self) -> None:
        """Recenter coordinate system to center of mass."""
        com = self.get_center_of_mass()
        self.positions -= com
        
        com_vel = self.get_center_of_mass_velocity()
        self.velocities -= com_vel
