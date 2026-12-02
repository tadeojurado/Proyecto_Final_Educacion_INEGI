import os
import subprocess
import sys


def main():
    ruta_app = os.path.join(os.path.dirname(os.path.abspath(__file__)), "👍_Welcome.py")
    subprocess.run([sys.executable, "-m", "streamlit", "run", ruta_app])


if __name__ == "__main__":
    main()