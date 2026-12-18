import pygame

from last_seen.config import DEFAULT, MAIN_MAP
from last_seen.core.game import GameState
from last_seen.core.mapfile import load_level
from last_seen.ui.app import App
from last_seen.ui.assets import SpriteBank
from last_seen.ui.board import draw_board
from last_seen.ui.scenes.game_scene import GameScene
from last_seen.ui.scenes.menu import MenuScene

DT = 1 / 60


def key(k: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode="")


def game_app() -> App:
    app = App()
    app.push(GameScene(app))
    return app


def test_app_runs_frames():
    app = game_app()
    keys = [pygame.K_RIGHT] * 4 + [pygame.K_d, pygame.K_SPACE, pygame.K_TAB, pygame.K_g]
    keys += [pygame.K_s, pygame.K_TAB]
    for k in keys:
        app.frame([key(k)], DT)
    for _ in range(30):
        app.frame([], DT)
    assert app.running
    assert app.screen.get_size() == (40 * 28 + 320, 25 * 28)


def test_illegal_key_does_not_advance_turn():
    app = game_app()
    scene = app.scene
    app.frame([key(pygame.K_LEFT)], DT)  # the start (1,12) has a wall to its west
    app.frame([key(pygame.K_UP)], DT)  # and to its north
    assert scene.state.turn == 0
    app.frame([key(pygame.K_RIGHT)], DT)
    assert scene.state.turn == 1


def test_restart_key_resets_state():
    app = game_app()
    scene = app.scene
    app.frame([key(pygame.K_RIGHT)], DT)
    app.frame([key(pygame.K_RIGHT)], DT)
    old = scene.state
    app.frame([key(pygame.K_r)], DT)
    assert scene.state is not old
    assert scene.state.turn == 0 and scene.state.player.pos == scene.state.level.start


def test_g_key_switches_chase_algorithm():
    app = game_app()
    app.frame([key(pygame.K_g)], DT)
    assert app.scene.state.chase_algorithm == "greedy"
    assert app.chase_algorithm == "greedy"


def test_menu_starts_game_and_escape_returns():
    app = App()
    assert isinstance(app.scene, MenuScene)
    app.frame([key(pygame.K_RETURN)], DT)
    assert isinstance(app.scene, GameScene)
    app.frame([key(pygame.K_ESCAPE)], DT)
    assert isinstance(app.scene, MenuScene)


def test_menu_toggles_chase_algorithm():
    app = App()
    app.frame([key(pygame.K_DOWN)], DT)
    app.frame([key(pygame.K_RETURN)], DT)
    assert app.chase_algorithm == "greedy"
    app.frame([key(pygame.K_RETURN)], DT)
    assert app.chase_algorithm == "astar"


def test_board_renders_non_blank():
    pygame.init()
    level = load_level(MAIN_MAP)
    ts = DEFAULT.TILE_SIZE
    surf = pygame.Surface((level.grid.width * ts, level.grid.height * ts))
    for debug in (False, True):
        draw_board(surf, GameState(level), SpriteBank({}), debug=debug)
        colors = {
            surf.get_at((x, y))[:3]
            for x in range(0, surf.get_width(), 7)
            for y in range(0, surf.get_height(), 7)
        }
        assert len(colors) >= 5


def click(pos, button=1):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button)


def test_lab_scene_smoke():
    from last_seen.ui.scenes.lab_scene import LabScene

    app = App()
    app.frame([key(pygame.K_l)], DT)
    assert isinstance(app.scene, LabScene)
    ts = DEFAULT.TILE_SIZE
    events = [click((1 * ts + 5, 12 * ts + 5)), click((26 * ts + 5, 6 * ts + 5), button=3)]
    events += [
        key(k)
        for k in (
            pygame.K_SPACE,
            pygame.K_SPACE,
            pygame.K_n,
            pygame.K_2,
            pygame.K_SPACE,
            pygame.K_RETURN,
            pygame.K_3,
            pygame.K_RETURN,
        )
    ]
    for event in events:
        app.frame([event], DT)
    assert app.scene.lab.algorithm == "bfs" and app.scene.lab.result is not None
    for event in [
        key(pygame.K_b),
        click((5 * ts + 5, 12 * ts + 5)),
        click((8 * ts + 5, 12 * ts + 5), button=3),
        key(pygame.K_f),
        key(pygame.K_p),
        key(pygame.K_u),
        key(pygame.K_r),
    ]:
        app.frame([event], DT)
    assert app.scene.lab.belief is not None
    app.frame([key(pygame.K_ESCAPE)], DT)
    assert isinstance(app.scene, MenuScene)


def test_f11_toggles_fullscreen_and_back():
    app = App()
    assert not app.fullscreen
    app.frame([key(pygame.K_F11)], DT)
    assert app.fullscreen
    app.frame([key(pygame.K_F11)], DT)
    assert not app.fullscreen
    assert app.screen.get_size() == (40 * 28 + 320, 25 * 28)  # drawing size never changes


def test_cmd_f_toggles_fullscreen_but_plain_f_reaches_the_scene():
    app = App()
    cmd_f = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f, mod=pygame.KMOD_META, unicode="")
    app.frame([cmd_f], DT)
    assert app.fullscreen
    app.frame([key(pygame.K_f)], DT)  # plain F belongs to the scenes (lab: rotate observer)
    assert app.fullscreen
