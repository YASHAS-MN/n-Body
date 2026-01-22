"""
Quick runner for the animation - automatically selects Solar System scenario.
"""
import sys
sys.path.insert(0, '../src')

from advanced_animator import AdvancedNBodyAnimator, create_solar_system

if __name__ == "__main__":
    print("\n" + "="*70)
    print("Running Solar System Animation (Default)")
    print("="*70 + "\n")
    
    masses, positions, velocities, name = create_solar_system()
    animator = AdvancedNBodyAnimator(masses, positions, velocities, name)
    animator.run(num_frames=10000, interval=50)
