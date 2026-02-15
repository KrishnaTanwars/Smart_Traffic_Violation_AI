import argparse

from ml_platform.config import load_config
from ml_platform.pipeline import run_live_feed


def main():
    parser = argparse.ArgumentParser(description="Live traffic violation ML pipeline")
    parser.add_argument("--source", required=True, help="RTSP URL, video file path, or webcam index (e.g., 0)")
    parser.add_argument("--config", default="", help="Optional YAML config file")
    parser.add_argument("--no-display", action="store_true", help="Disable preview window")
    parser.add_argument("--max-frames", type=int, default=0, help="Stop after N frames (0 means unlimited)")
    args = parser.parse_args()

    config = load_config(args.config or None)
    run_live_feed(args.source, config, display=not args.no_display, max_frames=args.max_frames)


if __name__ == "__main__":
    main()
