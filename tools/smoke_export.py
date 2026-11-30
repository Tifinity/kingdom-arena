#!/usr/bin/env python3
"""Exercise the macOS PCK and replay a match saved by the packaged setup screen."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


PROJECT = Path(__file__).resolve().parents[1]
REPLAY_SCENE = "res://tools/replay_battle.tscn"
PACK_PROBE = """extends SceneTree

func _initialize() -> void:
	_check_release.call_deferred()

func _check_release() -> void:
	var units := root.get_node("UnitCatalog")
	var statuses := root.get_node("StatusCatalog")
	if units.count() == 0 or not statuses.has_definition(&"stun"):
		push_error("发行包未加载英雄或状态目录。")
		quit(1)
		return
	if change_scene_to_file("res://scenes/setup/setup_screen.tscn") != OK:
		quit(1)
		return
	await scene_changed
	var path := OS.get_cmdline_user_args()[0]
	seed(42011)
	current_scene.call("_save_match", path)
	if not FileAccess.file_exists(path):
		push_error("发行包布阵界面无法保存对阵。")
		quit(1)
		return
	print("发行包已载入 %d 名英雄、%d 种状态，并保存对阵。" % [units.count(), statuses.count()])
	quit()
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--godot", default=os.environ.get("GODOT_BIN") or shutil.which("godot")
                        or "/Applications/Godot.app/Contents/MacOS/Godot")
    args = parser.parse_args()
    godot = shutil.which(args.godot)
    if godot is None:
        parser.error("找不到 Godot，请使用 --godot 指定可执行文件。")

    def run(*arguments: str, cwd: Path = PROJECT, show_output: bool = True) -> None:
        process = subprocess.run([godot, "--headless", *arguments], cwd=cwd,
                                 capture_output=True, text=True, timeout=120)
        if show_output or process.returncode:
            print(process.stdout + process.stderr, end="", flush=True)
        process.check_returncode()

    with tempfile.TemporaryDirectory(prefix="arena-export-") as temporary:
        directory = Path(temporary)
        pack = directory / "kingdom_arena.pck"
        probe = directory / "check_pack.gd"
        match = directory / "match.json"
        packed_result = directory / "pack_result.json"
        source_result = directory / "source_result.json"
        probe.write_text(PACK_PROBE, encoding="utf-8")
        run("--path", str(PROJECT), "--import", show_output=False)
        run("--path", str(PROJECT), "--export-pack", "macOS", str(pack), show_output=False)
        run("--main-pack", str(pack), "--script", str(probe), "--", str(match), cwd=directory)
        run("--main-pack", str(pack), "--fixed-fps", "60", REPLAY_SCENE, "--",
            "--run", str(match), str(packed_result), cwd=directory)
        run("--path", str(PROJECT), "--fixed-fps", "60", REPLAY_SCENE, "--",
            "--run", str(match), str(source_result))
        if packed_result.read_bytes() != source_result.read_bytes():
            raise SystemExit("发行包和源码的复跑结果不同。")
        print("发行包和源码的复跑结果一致。")


if __name__ == "__main__":
    main()
