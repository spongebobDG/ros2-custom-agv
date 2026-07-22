#!/usr/bin/env python3
"""Static, ROS-independent checks for the portfolio repository."""

from __future__ import annotations

import ast
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
STATE_NAMES = (
    "x", "y", "z", "roll", "pitch", "yaw",
    "vx", "vy", "vz", "v_roll", "v_pitch", "v_yaw",
    "ax", "ay", "az",
)


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def enabled_states(mask: list[bool]) -> set[str]:
    check(len(mask) == len(STATE_NAMES), f"EKF mask must contain 15 values: {mask}")
    return {name for name, enabled in zip(STATE_NAMES, mask) if enabled}


def validate_python() -> int:
    files = sorted((ROOT / "launch").glob("*.py")) + sorted((ROOT / "scripts").glob("*.py"))
    check(files, "No Python launch/script files found")
    for path in files:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    return len(files)


def validate_xml() -> int:
    files = [
        ROOT / "package.xml",
        ROOT / "config" / "cyclone_dds.xml",
        ROOT / "worlds" / "agv_test.world",
    ]
    for path in files:
        ET.parse(path)
    return len(files)


def validate_yaml() -> tuple[int, dict[Path, object]]:
    files = sorted((ROOT / "config").glob("*.yaml")) + sorted((ROOT / "worlds").glob("*.yaml"))
    parsed: dict[Path, object] = {}
    for path in files:
        parsed[path] = yaml.safe_load(path.read_text(encoding="utf-8"))
        check(parsed[path] is not None, f"Empty YAML: {path}")
    return len(files), parsed


def validate_ekf(parsed: dict[Path, object]) -> None:
    path = ROOT / "config" / "ekf.yaml"
    data = parsed[path]
    check(isinstance(data, dict), "EKF YAML root must be a mapping")
    params = data["ekf_filter_node"]["ros__parameters"]

    expected = {
        "odom0_config": {"vx"},
        "imu0_config": {"v_yaw"},
        "odom1_config": {"x", "y", "yaw"},
    }
    for key, states in expected.items():
        actual = enabled_states(params[key])
        check(actual == states, f"{key}: expected {sorted(states)}, got {sorted(actual)}")

    covariance = params["process_noise_covariance"]
    check(len(covariance) == 225, "process_noise_covariance must be 15x15 (225 values)")
    check(params["sensor_timeout"] > 0.1, "sensor_timeout must tolerate jitter at 10 Hz")


def manifest_dependencies() -> set[str]:
    package = ET.parse(ROOT / "package.xml").getroot()
    dependency_tags = {
        "depend", "build_depend", "buildtool_depend", "exec_depend", "test_depend",
    }
    return {
        element.text.strip()
        for element in package
        if element.tag in dependency_tags and element.text
    }


def launch_dependencies() -> set[str]:
    references: set[str] = set()
    patterns = (
        re.compile(r"package\s*=\s*['\"]([^'\"]+)"),
        re.compile(r"FindPackageShare\(\s*['\"]([^'\"]+)"),
    )
    for path in sorted((ROOT / "launch").glob("*.py")):
        text = path.read_text(encoding="utf-8")
        for pattern in patterns:
            references.update(pattern.findall(text))
    references.discard("my_agv_bringup")
    return references


def validate_dependencies() -> None:
    declared = manifest_dependencies()
    referenced = launch_dependencies()
    missing = referenced - declared
    check(not missing, f"Launch dependencies missing from package.xml: {sorted(missing)}")

    script_runtime = {"builtin_interfaces", "geometry_msgs", "python3-numpy", "rclpy", "sensor_msgs"}
    check(not (script_runtime - declared), f"Script dependencies missing: {sorted(script_runtime - declared)}")


def read_pgm(path: Path) -> tuple[int, int, int]:
    with path.open("rb") as stream:
        tokens: list[bytes] = []
        while len(tokens) < 4:
            line = stream.readline()
            check(line, f"Incomplete PGM header: {path}")
            line = line.split(b"#", 1)[0]
            tokens.extend(line.split())
        check(tokens[0] == b"P5", f"Only binary P5 PGM is supported: {path}")
        width, height, maximum = map(int, tokens[1:4])
        pixels = stream.read()
    check(maximum == 255, f"Unexpected PGM maximum value in {path}: {maximum}")
    check(len(pixels) == width * height, f"PGM size mismatch in {path}")
    return width, height, len(pixels)


def validate_maps(parsed: dict[Path, object]) -> int:
    map_yamls = sorted((ROOT / "worlds").glob("*.yaml"))
    check(map_yamls, "No map metadata files found")
    for yaml_path in map_yamls:
        metadata = parsed[yaml_path]
        check(isinstance(metadata, dict), f"Map metadata must be a mapping: {yaml_path}")
        image_path = yaml_path.parent / metadata["image"]
        check(image_path.is_file(), f"Missing map image referenced by {yaml_path}: {image_path}")
        width, height, _ = read_pgm(image_path)
        check(width > 0 and height > 0, f"Invalid map dimensions: {image_path}")
        check(float(metadata["resolution"]) > 0.0, f"Invalid resolution: {yaml_path}")
    return len(map_yamls)


def validate_media() -> int:
    media = ROOT / "docs" / "media"
    mp4_files = (
        media / "agv-demo-highlight.mp4",
        media / "agv-real-hardware-demo.mp4",
    )
    webp_files = (
        media / "agv-obstacle-test.webp",
        media / "agv-real-hardware-demo.webp",
    )

    for path in mp4_files:
        check(path.is_file(), f"Missing MP4 evidence: {path}")
        check(1_000_000 < path.stat().st_size < 100_000_000, f"Unexpected MP4 size: {path}")
        with path.open("rb") as stream:
            header = stream.read(12)
        check(len(header) == 12 and header[4:8] == b"ftyp", f"Invalid MP4 signature: {path}")

    for path in webp_files:
        check(path.is_file(), f"Missing WebP evidence: {path}")
        with path.open("rb") as stream:
            header = stream.read(12)
        check(header[:4] == b"RIFF" and header[8:12] == b"WEBP", f"Invalid WebP signature: {path}")

    return len(mp4_files) + len(webp_files)


def validate_repository_contract() -> None:
    required = (
        "README.md",
        "LICENSE",
        "docs/ARCHITECTURE.md",
        "docs/INTERVIEW_GUIDE.md",
        "docs/VALIDATION.md",
        "docs/TROUBLESHOOTING.md",
        "docs/media/README.md",
    )
    for relative in required:
        check((ROOT / relative).is_file(), f"Missing portfolio file: {relative}")

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    check("미측정" in readme, "README must distinguish unmeasured performance")
    check("companion package" in readme, "README must disclose repository scope")
    check("agv-demo-highlight.mp4" in readme, "README must link the interview demo")


def main() -> int:
    try:
        python_count = validate_python()
        xml_count = validate_xml()
        yaml_count, parsed = validate_yaml()
        validate_ekf(parsed)
        validate_dependencies()
        map_count = validate_maps(parsed)
        media_count = validate_media()
        validate_repository_contract()
    except (AssertionError, KeyError, TypeError, ValueError, ET.ParseError, yaml.YAMLError, SyntaxError) as error:
        print(f"VALIDATION FAILED: {error}", file=sys.stderr)
        return 1

    print(
        "VALIDATION PASSED: "
        f"python={python_count}, xml={xml_count}, yaml={yaml_count}, "
        f"maps={map_count}, media={media_count}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
