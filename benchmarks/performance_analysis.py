import numpy as np
import time
import sys
sys.path.insert(0, './src')

from physics import PhysicsEngine, G
from nbody_vectorized import NBodySystemVectorized
import matplotlib.pyplot as plt
from tqdm import tqdm

class PerformanceBenchmark:
    """Benchmark n-body simulation performance."""
    
    def __init__(self):
        self.results = {}
    
    def benchmark_scaling(self, n_bodies_list, n_steps=10, dt=1e11):
        """
        Benchmark computational complexity with varying body count.
        
        Args:
            n_bodies_list: List of body counts to test
            n_steps: Number of simulation steps
            dt: Time step
        """
        print("\n" + "="*70)
        print("PERFORMANCE SCALING ANALYSIS")
        print("="*70)
        
        times = []
        memory_usage = []
        
        for n_bodies in tqdm(n_bodies_list, desc="Testing different body counts"):
            # Create random system
            np.random.seed(42)
            masses = np.random.uniform(1e24, 1e25, n_bodies)
            positions = np.random.uniform(-1e12, 1e12, (n_bodies, 3))
            velocities = np.random.uniform(-1e4, 1e4, (n_bodies, 3))
            
            physics = PhysicsEngine(g=G)
            system = NBodySystemVectorized(masses, positions, velocities, physics)
            
            # Measure memory
            mem_positions = sys.getsizeof(system.positions)
            mem_velocities = sys.getsizeof(system.velocities)
            mem_masses = sys.getsizeof(system.masses)
            total_mem = (mem_positions + mem_velocities + mem_masses) / 1e6  # MB
            memory_usage.append(total_mem)
            
            # Measure computation time
            start_time = time.time()
            system.run_simulation(n_steps, dt, record_interval=1)
            elapsed = time.time() - start_time
            times.append(elapsed)
            
            # Theoretical O(n²) baseline
            time_per_step = elapsed / n_steps
            flops_estimate = n_bodies ** 2 * 20  # ~20 operations per pair
            
            print(f"  Bodies: {n_bodies:3d} | Time: {elapsed:8.4f}s | "
                  f"Step: {time_per_step:8.6f}s | Memory: {total_mem:8.2f} MB")
        
        self.results['scaling'] = {
            'n_bodies': n_bodies_list,
            'times': times,
            'memory': memory_usage
        }
        
        return n_bodies_list, times, memory_usage
    
    def benchmark_step_size(self, n_bodies=100, dt_values=None, n_steps=100):
        """
        Analyze impact of step size on accuracy and stability.
        
        Args:
            n_bodies: Number of bodies
            dt_values: List of time step values to test
            n_steps: Number of steps per simulation
        """
        if dt_values is None:
            dt_values = [1e9, 1e10, 1e11, 1e12, 1e13]
        
        print("\n" + "="*70)
        print("STEP SIZE SENSITIVITY ANALYSIS")
        print("="*70)
        
        energy_errors = []
        integration_times = []
        
        for dt in tqdm(dt_values, desc="Testing step sizes"):
            np.random.seed(42)
            masses = np.random.uniform(1e24, 1e25, n_bodies)
            positions = np.random.uniform(-1e12, 1e12, (n_bodies, 3))
            velocities = np.random.uniform(-1e4, 1e4, (n_bodies, 3))
            
            physics = PhysicsEngine(g=G)
            system = NBodySystemVectorized(masses, positions, velocities, physics)
            
            start_time = time.time()
            system.run_simulation(n_steps, dt)
            elapsed = time.time() - start_time
            integration_times.append(elapsed)
            
            # Calculate energy error
            if len(system.energy_history) > 1:
                initial_e = system.energy_history[0][2]
                final_e = system.energy_history[-1][2]
                error = abs((final_e - initial_e) / initial_e) * 100
                energy_errors.append(error)
            
            print(f"  dt: {dt:.2e} | Time: {elapsed:.4f}s | "
                  f"Energy Error: {energy_errors[-1]:.6e}%")
        
        self.results['step_size'] = {
            'dt_values': dt_values,
            'energy_errors': energy_errors,
            'times': integration_times
        }
        
        return dt_values, energy_errors, integration_times
    
    def plot_scaling_results(self):
        """Plot scaling analysis results."""
        if 'scaling' not in self.results:
            print("No scaling results available")
            return
        
        results = self.results['scaling']
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        
        n_bodies = results['n_bodies']
        times = results['times']
        memory = results['memory']
        
        # Computation time
        ax1.loglog(n_bodies, times, 'o-', linewidth=2, markersize=8, label='Measured')
        
        # Theoretical O(n²) line
        n_ref = n_bodies[0]
        t_ref = times[0]
        n_theory = np.array(n_bodies)
        t_theory = t_ref * (n_theory / n_ref) ** 2
        ax1.loglog(n_theory, t_theory, 'r--', linewidth=2, label='O(n²) theoretical')
        
        ax1.set_xlabel('Number of Bodies')
        ax1.set_ylabel('Computation Time (seconds)')
        ax1.set_title('Scaling Analysis: Computation Time')
        ax1.grid(True, alpha=0.3, which='both')
        ax1.legend()
        
        # Memory usage
        ax2.loglog(n_bodies, memory, 'go-', linewidth=2, markersize=8)
        
        # Theoretical O(n) line
        m_ref = memory[0]
        m_theory = m_ref * (n_theory / n_ref)
        ax2.loglog(n_theory, m_theory, 'r--', linewidth=2, label='O(n) theoretical')
        
        ax2.set_xlabel('Number of Bodies')
        ax2.set_ylabel('Memory Usage (MB)')
        ax2.set_title('Scaling Analysis: Memory Usage')
        ax2.grid(True, alpha=0.3, which='both')
        ax2.legend()
        
        plt.tight_layout()
        return fig
    
    def plot_step_size_results(self):
        """Plot step size sensitivity results."""
        if 'step_size' not in self.results:
            print("No step size results available")
            return
        
        results = self.results['step_size']
        fig, ax = plt.subplots(figsize=(10, 6))
        
        dt_values = results['dt_values']
        energy_errors = results['energy_errors']
        
        ax.loglog(dt_values, energy_errors, 'o-', linewidth=2, markersize=8)
        ax.set_xlabel('Time Step Size (seconds)')
        ax.set_ylabel('Energy Error (%)')
        ax.set_title('Step Size Sensitivity: Energy Conservation Error')
        ax.grid(True, alpha=0.3, which='both')
        
        return fig
    
    def generate_report(self):
        """Generate and display benchmark report."""
        print("\n" + "="*70)
        print("BENCHMARK REPORT")
        print("="*70)
        
        if 'scaling' in self.results:
            print("\nScaling Analysis:")
            results = self.results['scaling']
            for n, t in zip(results['n_bodies'], results['times']):
                print(f"  {n:3d} bodies: {t:8.4f} seconds")
        
        if 'step_size' in self.results:
            print("\nStep Size Analysis:")
            results = self.results['step_size']
            for dt, err in zip(results['dt_values'], results['energy_errors']):
                print(f"  dt={dt:.2e}: Energy error = {err:.6e}%")

def main():
    """Run benchmarks."""
    benchmark = PerformanceBenchmark()
    
    # Scaling test
    n_bodies_list = [10, 20, 50, 100, 200]
    benchmark.benchmark_scaling(n_bodies_list, n_steps=10, dt=1e11)
    
    # Step size test
    benchmark.benchmark_step_size(n_bodies=100)
    
    # Generate report
    benchmark.generate_report()
    
    # Plot results
    fig1 = benchmark.plot_scaling_results()
    fig2 = benchmark.plot_step_size_results()
    
    if fig1:
        plt.figure(fig1)
        plt.savefig('benchmark_scaling.png', dpi=150, bbox_inches='tight')
        print("\nSaved: benchmark_scaling.png")
    
    if fig2:
        plt.figure(fig2)
        plt.savefig('benchmark_step_size.png', dpi=150, bbox_inches='tight')
        print("Saved: benchmark_step_size.png")
    
    plt.show()

if __name__ == "__main__":
    main()
