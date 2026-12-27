#!/usr/bin/env python3
"""Check local assets for Creative Studio."""

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
PATHS_FILE = PROJECT_ROOT / "core" / "paths.json"

def load_paths():
    with open(PATHS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def check_ffmpeg(paths):
    """Check if FFmpeg is installed."""
    ffmpeg_dir = Path(paths["core_dir"]) / "ffmpeg"
    ffmpeg_exes = list(ffmpeg_dir.rglob("ffmpeg.exe"))
    ffprobe_exes = list(ffmpeg_dir.rglob("ffprobe.exe"))
    
    return {
        "ffmpeg": len(ffmpeg_exes) > 0,
        "ffprobe": len(ffprobe_exes) > 0,
        "ffmpeg_path": str(ffmpeg_exes[0]) if ffmpeg_exes else None,
        "ffprobe_path": str(ffprobe_exes[0]) if ffprobe_exes else None
    }

def check_hyperframes(paths):
    """Check if HyperFrames is installed."""
    hf_dir = Path(paths["core_dir"]) / "hyperframes"
    hf_package = hf_dir / "node_modules" / "hyperframes" / "package.json"
    hf_cli = hf_dir / "node_modules" / ".bin" / "hyperframes.cmd"
    
    if hf_package.exists():
        with open(hf_package, "r", encoding="utf-8") as f:
            package_data = json.load(f)
            version = package_data.get("version", "unknown")
    else:
        version = None
    
    return {
        "hyperframes": hf_package.exists(),
        "cli": hf_cli.exists(),
        "version": version,
        "path": str(hf_dir) if hf_dir.exists() else None
    }

def check_python(paths):
    """Check Python installation."""
    python_dir = Path(paths["python_dir"])
    python_exes = list(python_dir.rglob("python.exe"))
    
    return {
        "python": len(python_exes) > 0,
        "path": str(python_exes[0]) if python_exes else None
    }

def check_uv(paths):
    """Check uv installation."""
    uv_dir = Path(paths["uv_dir"])
    uv_exe = uv_dir / "uv.exe"
    
    return {
        "uv": uv_exe.exists(),
        "path": str(uv_exe) if uv_exe.exists() else None
    }

def main():
    parser = argparse.ArgumentParser(description="Check local assets for Creative Studio")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    
    args = parser.parse_args()
    paths = load_paths()
    
    results = {
        "ffmpeg": check_ffmpeg(paths),
        "hyperframes": check_hyperframes(paths),
        "python": check_python(paths),
        "uv": check_uv(paths)
    }
    
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        print("Local Assets Check:")
        print("=" * 50)
        
        for component, data in results.items():
            print(f"\n{component.upper()}:")
            for key, value in data.items():
                if isinstance(value, bool):
                    if value:
                        print(f"  {key}: YES")
                    else:
                        print(f"  {key}: NO")
                elif value:
                    print(f"  {key}: {value}")
                else:
                    print(f"  {key}: (not set)")
        
        print("\n" + "=" * 50)
        print("All critical components checked.")
    
    # Exit with error if any critical component is missing
    critical = ["ffmpeg", "hyperframes", "python"]
    all_ok = all(results[comp][comp] for comp in critical)
    sys.exit(0 if all_ok else 1)

if __name__ == "__main__":
    main()
