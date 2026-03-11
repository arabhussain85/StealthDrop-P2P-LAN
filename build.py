# StealthDrop PyInstaller Build Script
# Usage: pip install pyinstaller && python build.py

import os
import subprocess
import sys


def build():
    """Build StealthDrop as a single executable."""
    print("=" * 50)
    print("  StealthDrop — Building Desktop App")
    print("=" * 50)

    # Step 1: Build frontend
    print("\n[1/3] Building frontend...")
    frontend_dir = os.path.join(os.path.dirname(__file__), "frontend")
    subprocess.run(["npm", "install"], cwd=frontend_dir, check=True)
    subprocess.run(["npm", "run", "build"], cwd=frontend_dir, check=True)

    # Step 2: Copy frontend dist to backend static
    print("\n[2/3] Copying frontend build to backend...")
    import shutil

    backend_dir = os.path.join(os.path.dirname(__file__), "backend")
    static_dir = os.path.join(backend_dir, "static")
    dist_dir = os.path.join(frontend_dir, "dist")

    if os.path.exists(static_dir):
        shutil.rmtree(static_dir)
    shutil.copytree(dist_dir, static_dir)

    # Step 3: PyInstaller
    print("\n[3/3] Building with PyInstaller...")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--onefile",
            "--name",
            "StealthDrop",
            "--add-data",
            f"static{os.pathsep}static",
            "--add-data",
            f".env{os.pathsep}.",
            "--hidden-import",
            "uvicorn.logging",
            "--hidden-import",
            "uvicorn.protocols",
            "--hidden-import",
            "uvicorn.protocols.http",
            "--hidden-import",
            "uvicorn.protocols.http.auto",
            "--hidden-import",
            "uvicorn.protocols.websockets",
            "--hidden-import",
            "uvicorn.protocols.websockets.auto",
            "--hidden-import",
            "uvicorn.lifespan",
            "--hidden-import",
            "uvicorn.lifespan.on",
            "--hidden-import",
            "aiosqlite",
            "--hidden-import",
            "sqlalchemy.dialects.sqlite",
            "desktop.py",
        ],
        cwd=backend_dir,
        check=True,
    )

    print("\n" + "=" * 50)
    print("  Build complete! Binary in backend/dist/")
    print("=" * 50)


if __name__ == "__main__":
    build()
