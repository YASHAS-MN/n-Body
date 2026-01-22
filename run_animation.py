"""
Quick launcher for the live N-Body animation.
This will open an interactive window with real-time simulation.
"""
import sys
import os

# Add paths
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'animation'))

# Force interactive backend
import matplotlib
matplotlib.use('TkAgg')

from advanced_animator import AdvancedNBodyAnimator, create_solar_system

if __name__ == "__main__":
    print("\n" + "="*70)
    print("LAUNCHING LIVE N-BODY ANIMATION")
    print("="*70)
    print("\nA window will open with the live simulation.")
    print("You can interact with it using keyboard controls:")
    print("  SPACE = Pause/Resume")
    print("  +/- = Speed up/down")
    print("  Arrow keys = Rotate view")
    print("  T = Toggle trails")
    print("  H = Help")
    print("\n" + "="*70 + "\n")
    
    # Create Solar System scenario
    masses, positions, velocities, name = create_solar_system()
    
    # Create and run animator
    animator = AdvancedNBodyAnimator(masses, positions, velocities, name)
    animator.run(num_frames=10000, interval=50)
