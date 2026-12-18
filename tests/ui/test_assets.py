import pygame

from last_seen.ui.assets import SPRITE_NAMES, SpriteBank


def make_folder(tmp_path, names):
    pygame.init()
    for name in names:
        surf = pygame.Surface((64, 64), pygame.SRCALPHA)
        surf.fill((200, 0, 0, 255), pygame.Rect(32, 16, 32, 32))  # marks the right side
        pygame.image.save(surf, str(tmp_path / f"{name}.png"))
    return tmp_path


def test_loads_known_sprites(tmp_path):
    bank = SpriteBank.load(make_folder(tmp_path, ["player", "wall"]), 28)
    player = bank.get("player")
    assert player is not None and player.get_size() == (28, 28)
    assert bank.get("wall") is not None
    assert bank.get("guard") is None  # missing file: shape fallback
    assert set(SPRITE_NAMES) >= {"floor", "wall", "player", "guard", "hide", "exit", "treasure"}


def test_missing_folder_returns_none_not_crash(tmp_path):
    bank = SpriteBank.load(tmp_path / "does-not-exist", 28)
    assert bank.get("player") is None
    assert bank.get("player", "N") is None


def test_rotation_cached(tmp_path):
    bank = SpriteBank.load(make_folder(tmp_path, ["guard"]), 28)
    north = bank.get("guard", "N")
    assert north is bank.get("guard", "N")
    assert north is not bank.get("guard", "E")
    # Sprites face east; facing south rotates the red right half to the bottom.
    south = bank.get("guard", "S")
    assert south.get_at((14, 24))[0] > 150 and south.get_at((14, 3))[0] < 50
