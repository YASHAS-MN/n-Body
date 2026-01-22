import numpy as np
from typing import Tuple
from dataclasses import dataclass

# Physical constants
G = 6.67430e-11  # Gravitational constant (m³ kg⁻¹ s⁻²)
AU = 1.496e11    # Astronomical Unit (meters)
YEAR = 365.25 * 24 * 3600  # Year in seconds
M_sun = 1.989e30  # Solar mass (kg)

@dataclass
class Body:
    """Represents a celestial body in the simulation."""
    mass: float
    position: np.ndarray  # (3,) array [x, y, z]
    velocity: np.ndarray  # (3,) array [vx, vy, vz]
    name: str = "Body"
    
    def __post_init__(self):
        """Ensure position and velocity are numpy arrays."""
        self.position = np.array(self.position, dtype=np.float64)
        self.velocity = np.array(self.velocity, dtype=np.float64)

class PhysicsEngine:
    """Handles gravitational physics calculations."""
    
    def __init__(self, g: float = G, softening: float = 1e10):
        """
        Initialize physics engine.
        
        Args:
            g: Gravitational constant
            softening: Softening parameter to prevent singularities (meters)
        """
        self.g = g
        self.softening = softening
    
    def calculate_force(self, pos1: np.ndarray, pos2: np.ndarray, 
                       mass1: float, mass2: float) -> np.ndarray:
        """
        Calculate gravitational force on body1 due to body2.
        F = G * m1 * m2 / r² (with softening)
        
        Args:
            pos1: Position of body 1 (3,)
            pos2: Position of body 2 (3,)
            mass1: Mass of body 1
            mass2: Mass of body 2
            
        Returns:
            Force vector (3,)
        """
        delta = pos2 - pos1
        r_squared = np.sum(delta ** 2) + self.softening ** 2
        r = np.sqrt(r_squared)
        
        force_magnitude = self.g * mass1 * mass2 / r_squared
        force = force_magnitude * delta / r
        
        return force
    
    def calculate_acceleration(self, positions: np.ndarray, 
                              masses: np.ndarray) -> np.ndarray:
        """
        Calculate accelerations for all bodies (vectorized, O(n²)).
        
        Args:
            positions: (N, 3) array of positions
            masses: (N,) array of masses
            
        Returns:
            accelerations: (N, 3) array of accelerations
        """
        n = len(positions)
        accelerations = np.zeros_like(positions)
        
        for i in range(n):
            for j in range(n):
                if i != j:
                    delta = positions[j] - positions[i]
                    r_squared = np.sum(delta ** 2) + self.softening ** 2
                    r = np.sqrt(r_squared)
                    
                    # a = G * m / r²
                    acceleration = self.g * masses[j] * delta / (r_squared * r)
                    accelerations[i] += acceleration
        
        return accelerations
    
    def velocity_verlet_step(self, positions: np.ndarray, 
                            velocities: np.ndarray,
                            masses: np.ndarray, 
                            dt: float) -> Tuple[np.ndarray, np.ndarray]:
        """
        Velocity Verlet integration step (second-order accurate, energy conserving).
        
        Args:
            positions: (N, 3) array
            velocities: (N, 3) array
            masses: (N,) array
            dt: Time step
            
        Returns:
            new_positions: (N, 3) array
            new_velocities: (N, 3) array
        """
        # Half-step velocity
        accelerations = self.calculate_acceleration(positions, masses)
        velocities_half = velocities + 0.5 * accelerations * dt
        
        # Full-step position
        new_positions = positions + velocities_half * dt
        
        # Full-step acceleration
        new_accelerations = self.calculate_acceleration(new_positions, masses)
        
        # Full-step velocity
        new_velocities = velocities_half + 0.5 * new_accelerations * dt
        
        return new_positions, new_velocities
    
    def leapfrog_step(self, positions: np.ndarray,
                     velocities: np.ndarray,
                     masses: np.ndarray,
                     dt: float) -> Tuple[np.ndarray, np.ndarray]:
        """
        Leapfrog integration step (alternative, also energy conserving).
        
        Args:
            positions: (N, 3) array
            velocities: (N, 3) array
            masses: (N,) array
            dt: Time step
            
        Returns:
            new_positions: (N, 3) array
            new_velocities: (N, 3) array
        """
        accelerations = self.calculate_acceleration(positions, masses)
        
        # Half-step velocity
        velocities_half = velocities + 0.5 * accelerations * dt
        
        # Full-step position
        new_positions = positions + velocities_half * dt
        
        # Full-step acceleration
        new_accelerations = self.calculate_acceleration(new_positions, masses)
        
        # Half-step velocity update
        new_velocities = velocities_half + 0.5 * new_accelerations * dt
        
        return new_positions, new_velocities
    
    def calculate_energy(self, positions: np.ndarray, 
                        velocities: np.ndarray,
                        masses: np.ndarray) -> Tuple[float, float]:
        """
        Calculate kinetic and potential energy.
        
        Args:
            positions: (N, 3) array
            velocities: (N, 3) array
            masses: (N,) array
            
        Returns:
            kinetic_energy: float
            potential_energy: float
        """
        # Kinetic energy: KE = 0.5 * m * v²
        kinetic_energy = 0.5 * np.sum(masses[:, np.newaxis] * velocities ** 2)
        
        # Potential energy: PE = -G * m1 * m2 / r
        potential_energy = 0.0
        n = len(positions)
        for i in range(n):
            for j in range(i + 1, n):
                delta = positions[j] - positions[i]
                r = np.sqrt(np.sum(delta ** 2) + self.softening ** 2)
                potential_energy -= self.g * masses[i] * masses[j] / r
        
        return kinetic_energy, potential_energy
