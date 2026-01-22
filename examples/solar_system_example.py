import numpy as np
import sys

sys.path.insert(0, "./src")

from physics import PhysicsEngine, G, AU, YEAR, M_sun
from nbody_vectorized import NBodySystemVectorized
from visualization import NBodyVisualizer
import matplotlib.pyplot as plt


# ---------- SCENARIO BUILDERS ----------

def create_solar_system():
    """
    Create a simplified Solar System:
    Sun + Mercury, Venus, Earth, Mars, Jupiter
    Distances in AU, velocities tangential, all in xy-plane.
    """
    bodies_data = {
        "Sun": {
            "mass": M_sun,
            "position": [0.0, 0.0, 0.0],
            "velocity": [0.0, 0.0, 0.0],
        },
        "Mercury": {
            "mass": 3.301e23,
            "position": [0.387 * AU, 0.0, 0.0],
            "velocity": [0.0, 47.87e3, 0.0],
        },
        "Venus": {
            "mass": 4.867e24,
            "position": [0.723 * AU, 0.0, 0.0],
            "velocity": [0.0, 35.02e3, 0.0],
        },
        "Earth": {
            "mass": 5.972e24,
            "position": [1.0 * AU, 0.0, 0.0],
            "velocity": [0.0, 29.78e3, 0.0],
        },
        "Mars": {
            "mass": 6.417e23,
            "position": [1.524 * AU, 0.0, 0.0],
            "velocity": [0.0, 24.07e3, 0.0],
        },
        "Jupiter": {
            "mass": 1.898e27,
            "position": [5.203 * AU, 0.0, 0.0],
            "velocity": [0.0, 13.07e3, 0.0],
        },
    }

    names = list(bodies_data.keys())
    masses = np.array([bodies_data[n]["mass"] for n in names])
    positions = np.array([bodies_data[n]["position"] for n in names])
    velocities = np.array([bodies_data[n]["velocity"] for n in names])

    return names, masses, positions, velocities


def create_binary_stars():
    """Simple symmetric binary-star system."""
    star_mass = M_sun
    sep_distance = 2 * AU
    orbital_velocity = np.sqrt(G * star_mass / sep_distance)

    masses = np.array([star_mass, star_mass])
    positions = np.array(
        [
            [-sep_distance / 2, 0.0, 0.0],
            [sep_distance / 2, 0.0, 0.0],
        ]
    )
    velocities = np.array(
        [
            [0.0, orbital_velocity, 0.0],
            [0.0, -orbital_velocity, 0.0],
        ]
    )

    return ["Star 1", "Star 2"], masses, positions, velocities


def create_random_cluster(n_bodies: int = 50, scale: float = 1e12):
    """Random cluster of n_bodies around the origin."""
    np.random.seed(42)

    masses = np.random.uniform(1e24, 1e25, n_bodies)
    positions = np.random.uniform(-scale, scale, (n_bodies, 3))
    velocities = np.random.uniform(-1e4, 1e4, (n_bodies, 3))

    names = [f"Body_{i}" for i in range(n_bodies)]
    return names, masses, positions, velocities


# ---------- CLI SIMULATION (unchanged logic) ----------

def main():
    print("=" * 60)
    print("N-BODY GRAVITATIONAL SIMULATION")
    print("=" * 60)

    physics = PhysicsEngine(g=G, softening=1e10)

    print("\nAvailable scenarios:")
    print("1. Solar System (6 bodies)")
    print("2. Binary Stars")
    print("3. Random Cluster (50 bodies)")

    choice = input("\nSelect scenario (1-3): ").strip()

    if choice == "1":
        names, masses, positions, velocities = create_solar_system()
        scenario = "Solar System"
    elif choice == "2":
        names, masses, positions, velocities = create_binary_stars()
        scenario = "Binary Stars"
    else:
        names, masses, positions, velocities = create_random_cluster()
        scenario = "Random Cluster (50 bodies)"

    print(f"\n{'='*60}")
    print(f"Running: {scenario}")
    print(f"Number of bodies: {len(masses)}")
    print(f"{'='*60}\n")

    system = NBodySystemVectorized(masses, positions, velocities, physics)
    system.recenter_to_com()

    if choice == "1":
        num_steps = 10000
        dt = 86400.0  # 1 day
    elif choice == "2":
        num_steps = 5000
        dt = 86400.0 * 100  # 100 days
    else:
        num_steps = 2000
        dt = 1e11

    print("Simulation parameters:")
    print(f"  Time steps: {num_steps}")
    print(f"  Step size: {dt:.2e} s")
    print(
        f"  Total simulation time: {num_steps * dt:.2e} s "
        f"({num_steps * dt / YEAR:.2f} years)"
        if choice in ["1", "2"]
        else f"  Total simulation time: {num_steps * dt:.2e} s"
    )

    print("\nRunning simulation...")
    system.run_simulation(num_steps, dt, record_interval=10)
    print("Simulation complete!")
    print(f"Final time: {system.current_time:.2e} s")
    print(f"Total trajectory points: {len(system.position_history)}")

    if system.energy_history:
        initial_energy = system.energy_history[0][2]
        final_energy = system.energy_history[-1][2]
        error = abs((final_energy - initial_energy) / initial_energy) * 100
        print("\nEnergy Conservation:")
        print(f"  Initial energy: {initial_energy:.6e} J")
        print(f"  Final energy:   {final_energy:.6e} J")
        print(f"  Error:          {error:.6e} %")

    print("\n" + "=" * 60)
    print("GENERATING VISUALIZATIONS")
    print("=" * 60)

    visualizer = NBodyVisualizer(system)

    print("\nGenerating 2D trajectory plot...")
    fig_2d, _ = visualizer.plot_2d_trajectory(
        title=f"{scenario} - 2D Trajectory", plane="xy", max_trails=100
    )
    plt.savefig("trajectory_2d.png", dpi=150, bbox_inches="tight")
    print("  Saved: trajectory_2d.png")

    if len(masses) <= 10:
        print("Generating 3D trajectory plot...")
        fig_3d = visualizer.plot_3d_trajectory(
            title=f"{scenario} - 3D Trajectory", max_trails=50
        )
        plt.savefig("trajectory_3d.png", dpi=150, bbox_inches="tight")
        print("  Saved: trajectory_3d.png")

    print("Generating energy statistics...")
    fig_stats = visualizer.plot_statistics()
    plt.savefig("energy_statistics.png", dpi=150, bbox_inches="tight")
    print("  Saved: energy_statistics.png")

    print("\n" + "=" * 60)
    print("All visualizations saved!")
    print("=" * 60)
    plt.show()


if __name__ == "__main__":
    main()
