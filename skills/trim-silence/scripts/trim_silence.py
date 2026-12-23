#!/usr/bin/env python3
"""Shorten quiet pauses in speech and export a new WAV or synced MP4."""

import argparse
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

CLOCK = "asetpts=N/SR/TB"
VIDEO_FPS = 30
VIDEO_AUDIO = "aresample=48000:async=1:first_pts=0"
SILENCE_EVENT = re.compile(r"silence_(start|end): (-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)")


def run_ffmpeg(*arguments, level="error"):
    process = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-v", level, *arguments],
        capture_output=True,
        text=True,
        check=False,
    )
    if process.returncode:
        raise ValueError(process.stderr.strip())
    return process


def analyze(source, threshold, minimum, video=False):
    clock = VIDEO_AUDIO if video else CLOCK
    measurement = run_ffmpeg(
        "-i", str(source), "-map", "0:a:0", "-vn",
        "-af", f"{clock},silencedetect=n={threshold}dB:d={minimum}",
        "-nostats", "-progress", "pipe:1", "-f", "null", "-",
        level="info",
    )
    timestamps = re.findall(r"^out_time_us=(\d+)$", measurement.stdout, re.MULTILINE)
    duration = int(timestamps[-1]) / 1_000_000 if timestamps else 0
    if duration <= 0:
        raise ValueError("音源没有可用的音频。")
    quiet = []
    start = None
    for event, value in SILENCE_EVENT.findall(measurement.stderr):
        if event == "start":
            start = max(0, float(value))
        elif start is not None:
            quiet.append((start, min(duration, float(value))))
            start = None
    if start is not None:
        quiet.append((start, duration))
    return duration, quiet


def cuts_for(quiet, duration, keep):
    # A fully quiet recording provides no usable speech boundaries.
    if quiet and quiet[0][0] < 0.01 and quiet[0][1] > duration - 0.01:
        return []
    cuts = []
    for start, end in quiet:
        left = 0 if start < 0.01 else start + keep / 2
        right = duration if end > duration - 0.01 else end - keep / 2
        if right > left:
            cuts.append((left, right))
    return cuts


def kept_ranges(cuts, duration):
    ends = [left for left, _ in cuts] + [duration]
    starts = [0] + [right for _, right in cuts]
    return [(start, end) for start, end in zip(starts, ends) if end > start]


def audio_trim(start, end, duration):
    chain = f"atrim=start={start:.6f}:end={end:.6f},{CLOCK}"
    fade = min(0.006, (end - start) / 4)
    if start > 0:
        chain += f",afade=t=in:d={fade:.6f}"
    if end < duration:
        chain += f",afade=t=out:st={end - start - fade:.6f}:d={fade:.6f}"
    return chain


def split_input(graph, source, stream, size):
    if size == 1:
        return [source + ","]
    feeds = [f"[{stream}{i}]" for i in range(size)]
    splitter = "asplit" if stream == "a" else "split"
    graph.append(f"{source},{splitter}={size}{''.join(feeds)}")
    return feeds


def audio_graph(cuts, duration):
    spans = kept_ranges(cuts, duration)
    graph = []
    feeds = split_input(graph, f"[0:a:0]{CLOCK}", "a", len(spans))
    clips = ["[out]"] if len(spans) == 1 else [f"[clip{i}]" for i in range(len(spans))]
    for feed, (start, end), clip in zip(feeds, spans, clips):
        graph.append(f"{feed}{audio_trim(start, end, duration)}{clip}")
    if len(spans) > 1:
        graph.append(f"{''.join(clips)}concat=n={len(spans)}:v=0:a=1[out]")
    return ";\n".join(graph)


def video_duration(source):
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=start_time,duration:format=start_time,duration",
         "-of", "json", str(source)], capture_output=True, text=True, check=False,
    )
    if probe.returncode:
        raise ValueError(probe.stderr.strip())
    media = json.loads(probe.stdout)
    streams = media.get("streams", [])
    if not streams:
        raise ValueError("同步剪辑需要有画面的输入视频。")
    stream = streams[0]
    container = media["format"]
    if stream.get("duration") not in (None, "N/A"):
        offset = float(stream.get("start_time", 0)) - float(container.get("start_time", 0))
        return float(stream["duration"]) + offset
    if container.get("duration") not in (None, "N/A"):
        return float(container["duration"])
    raise ValueError("无法读取视频时长。")


def video_cuts(quiet, duration, keep):
    # Keep both ends of each cut inside the detected pause and on video frames.
    duration = math.floor(duration * VIDEO_FPS) / VIDEO_FPS
    if duration <= 0:
        raise ValueError("音画共同覆盖的片段不足一帧。")
    quiet = [(start, min(end, duration)) for start, end in quiet if start < duration]
    cuts = []
    for left, right in cuts_for(quiet, duration, keep):
        start = math.ceil(left * VIDEO_FPS) / VIDEO_FPS
        end = math.floor(right * VIDEO_FPS + 1e-8) / VIDEO_FPS
        if end > start:
            cuts.append((start, end))
    return duration, cuts


def video_graph(spans, duration):
    graph = []
    video = split_input(graph, f"[0:v:0]fps={VIDEO_FPS}:start_time=0", "v", len(spans))
    audio = split_input(graph, f"[0:a:0]{VIDEO_AUDIO}", "a", len(spans))
    outputs = []
    for i, (start, end) in enumerate(spans):
        first_frame = round(start * VIDEO_FPS)
        last_frame = round(end * VIDEO_FPS)
        picture, sound = ("[outv]", "[outa]") if len(spans) == 1 else (f"[vclip{i}]", f"[aclip{i}]")
        graph.append(
            f"{video[i]}trim=start_frame={first_frame}:end_frame={last_frame},"
            f"setpts=PTS-STARTPTS,scale=ceil(iw/2)*2:ceil(ih/2)*2{picture}"
        )
        graph.append(f"{audio[i]}{audio_trim(start, end, duration)}{sound}")
        outputs.append(picture + sound)
    if len(spans) > 1:
        graph.append(f"{''.join(outputs)}concat=n={len(spans)}:v=1:a=1[outv][outa]")
    return ";\n".join(graph)


def render_video(source, target, spans, duration, segment_dir=None):
    boundaries = []
    elapsed = 0
    for start, end in spans[:-1]:
        elapsed += end - start
        boundaries.append(f"{elapsed:.6f}")
    keyframes = ("-bf", "0", "-force_key_frames", ",".join(boundaries)) if segment_dir and boundaries else ()
    run_ffmpeg(
        "-i", str(source), "-filter_complex", video_graph(spans, duration),
        "-map", "[outv]", "-map", "[outa]", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        *keyframes, "-movflags", "+faststart", str(target),
    )
    if segment_dir:
        segment_dir.mkdir()
        if boundaries:
            run_ffmpeg(
                "-i", str(target), "-map", "0", "-c", "copy", "-f", "segment",
                "-segment_times", ",".join(boundaries), "-segment_time_delta", str(0.5 / VIDEO_FPS),
                "-reset_timestamps", "1", str(segment_dir / "%03d.mp4"),
            )
        else:
            os.link(target, segment_dir / "000.mp4")
        if len(list(segment_dir.glob("*.mp4"))) != len(spans):
            raise ValueError("生成的分段数和剪辑清单不一致。")


def publish_outputs(files, segments=None):
    created = []
    segment_destination = None
    try:
        if segments:
            source, destination = segments
            destination.mkdir()
            segment_destination = destination
            files.extend((part, destination / part.name) for part in sorted(source.glob("*.mp4")))
        for source, destination in files:
            os.link(source, destination)
            created.append(destination)
    except OSError:
        for path in reversed(created):
            path.unlink()
        if segment_destination:
            segment_destination.rmdir()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--threshold-db", type=float, default=-40)
    parser.add_argument("--min-pause", type=float, default=0.65)
    parser.add_argument("--keep-pause", type=float, default=0.30)
    parser.add_argument("--segments", action="store_true", help="另存每个保留的 MP4 片段")
    args = parser.parse_args()

    suffix = args.output.suffix.lower()
    video = suffix == ".mp4"
    if suffix not in (".wav", ".mp4"):
        parser.error("输出文件请使用 .wav 或 .mp4 扩展名。")
    if args.segments and not video:
        parser.error("--segments 只支持 MP4 输出。")
    report_path = args.output.with_name(f"{args.output.stem}-剪辑清单.json")
    segments_path = args.output.with_name(f"{args.output.stem}-分段")
    destinations = [args.output]
    if video:
        destinations.append(report_path)
    if args.segments:
        destinations.append(segments_path)
    for destination in destinations:
        if destination.exists():
            parser.error(f"输出已存在，请换一个文件名：{destination}")
    if not math.isfinite(args.threshold_db) or args.threshold_db >= 0:
        parser.error("--threshold-db 应为负数。")
    if not 0 < args.keep_pause < args.min_pause < math.inf:
        parser.error("停顿保留时长应大于 0，并小于最短剪辑停顿。")

    try:
        duration, quiet = analyze(args.source, args.threshold_db, args.min_pause, video)
        if video:
            duration, cuts = video_cuts(quiet, min(duration, video_duration(args.source)), args.keep_pause)
        else:
            cuts = cuts_for(quiet, duration, args.keep_pause)
        spans = kept_ranges(cuts, duration)
        removed = sum(end - start for start, end in cuts)
        report = {
            "source_seconds": round(duration, 3),
            "estimated_output_seconds": round(duration - removed, 3),
            "removed_seconds": round(removed, 3),
            "removed_ranges_seconds": [[round(start, 3), round(end, 3)] for start, end in cuts],
        }
        with tempfile.TemporaryDirectory(prefix=".trim-silence-", dir=args.output.parent) as root:
            folder = Path(root)
            rendered = folder / f"edited{suffix}"
            files = [(rendered, args.output)]
            segments = None
            if video:
                segment_dir = folder / "segments" if args.segments else None
                render_video(args.source, rendered, spans, duration, segment_dir)
                report["input_file"] = str(args.source)
                report["output_fps"] = VIDEO_FPS
                report["kept_ranges_seconds"] = [[round(start, 3), round(end, 3)] for start, end in spans]
                report["notes"] = "草剪。时间码基于原视频。复听句尾、留白和重讲的段落。"
                if segment_dir:
                    report["segments"] = [part.name for part in sorted(segment_dir.glob("*.mp4"))]
                    segments = (segment_dir, segments_path)
                local_report = folder / "cuts.json"
                local_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                files.append((local_report, report_path))
            else:
                run_ffmpeg(
                    "-i", str(args.source), "-filter_complex", audio_graph(cuts, duration), "-map", "[out]",
                    "-c:a", "pcm_s16le", str(rendered),
                )
            publish_outputs(files, segments)
    except (ValueError, OSError) as error:
        parser.exit(1, f"剪气口失败：{error}\n")

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
