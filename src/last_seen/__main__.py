"""Entry point: `uv run last-seen` or `uv run python -m last_seen`."""


def main() -> None:
    """Open the game window."""
    from last_seen.ui.app import App

    App().run()


if __name__ == "__main__":
    main()
