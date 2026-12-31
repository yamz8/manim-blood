# 007. Scenes, CLI, and the interactive loop

Date: 2026-12-31. Status: binding for the frozen signatures. PLAN.md section 2.8, amended by decision 001 item 7.

## Binding

PLAN.md section 2.8:

> A user's project is a Blood package depending on `manim`. Its `main` registers scenes: `manim.run([manim.scene("Fills", fills), ...])`, where each scene is `fn fills(mut s: manim.Scene) fails { manim.Error }`.
>
> `manim.run` parses the flags that still make sense (`-w -s -l -m --hd --uhd -t -n -r --fps -c -o --file_name --subdivide --gif --vcodec --pix_fmt`) with `cli.Command`.

Decision 001 item 7 amends the scene function. A stored function cannot `fail`. The frozen signature is `fn(mut Scene) -> Result<(), manim.Error>`. `manim.scene` holds that pointer. `manim.run` parses `cli.Command` on `manim.scene.Options`, then fails `Todo`. One parser.

Spellings are Python's, from `config.py`, not invented:

- `-w` / `--write_file` writes a file.
- `-s` / `--skip_animations` saves the last frame.
- `-l` / `--low_quality`, `-m` / `--medium_quality`, `--hd`, `--uhd`.
- `-t` / `--transparent` is an alpha channel. It is not preview.
- `-n` / `--start_at_animation_number` is stored as `Option<str>`, including a `3,6` pair. It is not split into two integers here.
- `-r` / `--resolution` defaults to `1920x1080`. `--fps` defaults to 30. `-c` / `--color` defaults to `#333333`.
- `--video_dir` is the output directory. `-o` / `--open` opens the saved file when done. PLAN's `-o` is Python's `--open`, not a path.
- `--file_name`, `--subdivide`, `-i` / `--gif`, `--vcodec` default `libx264`, `--pix_fmt` default `yuv420p`.

Preview has no Python flag. `config.py` sets `show_in_window = not args.write_file`. `Options.preview` returns that. Do not invent `--preview`.

## Rejected

A second parser. A stored scene function that `fail`s. Using `-t` as preview. IPython embed, `checkpoint_paste`, and `InteractiveScene` editing.

## Open

TOML config with the `config` package, and the same keys as `default_config.yml`, is WP-15. This package does not read that file. Parsing `-n` and `WxH` into numbers is later code, not a second CLI parser.

Watch and re-render replaces embed. SP-6 merged. Designing that loop is WP-55, not this package.
