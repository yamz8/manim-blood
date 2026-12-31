# SP-4: ffmpeg pipe

Yes. `std.sys.spawn_io` can stream 1080p30 raw RGBA to ffmpeg and read the frames back. The pipe did not deadlock, and the write finished in a small multiple of encode time.

ffmpeg n9.1, libx264. Writer options: `stdin: Pipe`, `stdout: Null`, `stderr: Capture`, `own_group: true`, `reset_sigpipe: true`. Reader options: `stdin: Null`, `stdout: Capture`, `stderr: Capture`, same group and SIGPIPE flags. The output path is a temp file and is not recorded here.

Write argv, matching `scene_file_writer.py` `open_movie_pipe` with the libx264 / yuv420p defaults:

```text
ffmpeg -y -f rawvideo -s 1920x1080 -pix_fmt rgba -r 30 -i - -an -loglevel error -vcodec libx264 -pix_fmt yuv420p <mp4>
```

Readback argv:

```text
ffmpeg -v error -i <mp4> -f rawvideo -pix_fmt rgba -
```

ffprobe argv:

```text
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,nb_frames,r_frame_rate,avg_frame_rate,duration,codec_name,pix_fmt -of default=noprint_wrappers=1 <mp4>
```

One frame is 1920×1080×4 = 8,294,400 bytes. Ninety frames, generated one at a time (dark 32,32,32,255; an 80px white bar stepping 20px) and passed to `write_all`. Nothing held the 746,496,000-byte stream.

Gate run: write loop until `close_stdin` 1890 ms, ffmpeg reaped at 2706 ms, slowest single `write_all` 302 ms. Decoded byte count 746,496,000, leftover 0. Middle-row bright center (RGB all ≥ 200): frame 0 at x=39, frame 89 at x=1819. yuv420p left those solid regions exact on this encode; WP-24 still must not require exact bytes. ffprobe: h264, yuv420p, 1920×1080, 30/1, duration 3.000000, nb_frames 90.

`write_all` hid partial writes. It returned every frame; the caller never saw `WouldBlock`. A `write_some` probe of the same 8,294,400-byte frame accepted 65,536 bytes on the first call and needed 252 short writes for two frames. `write_some` is non-blocking and fails `WouldBlock` when the pipe is full. Do not sleep on that without also draining the other captured pipe.

That hazard is real, and it is not theoretical. ffmpeg writing 64×64 RGBA to a captured stdout that nobody read stalled `write_some` after 22 frames (200 consecutive `WouldBlock`, 424 ms). The stall point moved between 22 and 27 frames across runs; the stall did not. A two-frame libx264 encode at `-loglevel debug` with stderr captured and unread did not stall, so a quiet or threaded child is not proof that an unread pipe is safe. `write_all` drains captured stdout and stderr when stdin fills, which is why the 90-frame writer could capture stderr and still finish. `wait` discards unread captured pipes, but only if you are not already stuck in `write_some`. `IoChild.close` collects stdout as a UTF-8 `str`; do not use it on raw frames. Read with `read_stdout_some`, then `wait_within` or `close_exit`. `wait` and `abort` both consume the child; `errdefer abort(move)` plus `wait(move)` is `use_after_move`. `wait_within` does not consume, so a deferred `abort` can still reap.

WP-24 should copy the argv, `spawn_io`, one reused frame buffer, `write_all`, `close_stdin`, then reap. Inherit or null stderr, or capture it and keep using `write_all` (or an explicit drain). Do not buffer every frame, do not `close()` the decoder, and do not loop on `write_some` while a captured pipe goes unread.

Commands, from `blood/spikes/sp-4-ffmpeg`:

```text
$ blood check
ok: check

$ blood lint
ok: 0 lint findings

$ blood test --show-output --timeout 180
query-v2 test scope=workspace
sp4.streams 1080p30 rgba through ffmpeg (depth 0, Direct) native
  pass cases=1
sp4 write_ms=1890 finish_ms=2706 max_frame_ms=302 frames=90 decoded_bytes=746496000 leftover=0 mid0=39 mid89=1819
codec_name=h264
width=1920
height=1080
pix_fmt=yuv420p
r_frame_rate=30/1
avg_frame_rate=30/1
duration=3.000000
nb_frames=90

sp4.unread captured stdout stalls write_some (depth 0, Direct) native
  pass cases=1
sp4 unread_stdout stalled=true frames=22 blocked=200 short_writes=0 first_n=16384 elapsed_ms=424

sp4.write_some of a full frame is partial (depth 0, Direct) native
  pass cases=1
sp4 partial stalled=false frames=2 blocked=0 short_writes=252 first_n=65536 elapsed_ms=187

ok listed=0 picked=4 executed=4 passed=4 failed=0 skipped=0 refused=0
```
