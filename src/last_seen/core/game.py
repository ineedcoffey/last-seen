"""The game state and the exact turn order (build guide, sections 3.3-3.12).

`GameState.step(action)` runs one turn. Each phase of the turn is one private method,
so the order in `step` reads like the list in the design document.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from last_seen.config import DEFAULT, Config
from last_seen.core.actors import Camera, Guard, GuardState, Player
from last_seen.core.alarm import nearest_guards
from last_seen.core.belief import BeliefState
from last_seen.core.cameras import aim_at, camera_view, sweep
from last_seen.core.geometry import FACING_DEG
from last_seen.core.grid import NeighborFn, Pos, Tile, direction_name, euclid, guard_neighbors
from last_seen.core.guard_ai import choose_search_target, next_patrol_tile, plan_path
from last_seen.core.mapfile import Level
from last_seen.core.vision import visible_tiles

CHASE_ALGORITHMS = ("astar", "greedy")
_HUNTING = (GuardState.CHASE, GuardState.SEARCH)


class Status(Enum):
    """Whether the game is still running."""

    PLAYING = "PLAYING"
    WON = "WON"
    LOST = "LOST"


class Action(Enum):
    """One player action per turn."""

    UP = (0, -1)
    RIGHT = (1, 0)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    WAIT = (0, 0)

    @property
    def delta(self) -> Pos:
        """The (dx, dy) of this action."""
        return self.value


@dataclass
class Knowledge:
    """What the guard team shares: where the player was last seen and the belief state."""

    last_seen: Pos | None = None
    seen_now: bool = False
    belief: BeliefState | None = None


class GameState:
    """Everything that changes during a game. The UI only reads it and calls step()."""

    def __init__(self, level: Level, cfg: Config = DEFAULT, *, ghost: bool = False) -> None:
        self.level = level
        self.grid = level.grid
        self.cfg = cfg
        self.ghost = ghost  # solver only: the player is never detected and never captured
        self.turn = 0
        self.status = Status.PLAYING
        self.player = Player(level.start)
        self.guards: list[Guard] = sorted(
            (Guard.from_spec(spec, level.grid) for spec in level.guards), key=lambda g: g.id
        )
        self.cameras: list[Camera] = [Camera.from_spec(spec, cfg) for spec in level.cameras]
        self.knowledge = Knowledge()
        self.alarm_active = False
        self.alarm_responders: list[str] = []
        self.events: list[str] = []  # this turn's events
        self.log: list[str] = []  # every event so far, prefixed with its turn ("t12: ...")
        self.chase_algorithm = cfg.CHASE_ALGORITHM
        self.guard_steps_this_turn: set[Pos] = set()
        self._views: dict[str, frozenset[Pos]] = {}
        self._detected = False
        self._camera_sees = False
        self._moved_since_seen = False
        self._player_view_cache: tuple[Pos, frozenset[Pos]] | None = None
        self._perceive()  # turn 0, so the first frame is correct
        self._log_events()

    # ----------------------------------------------------------------- public API

    def legal(self, action: Action) -> bool:
        """Waiting is always legal; a move must go to a walkable tile without a guard."""
        if self.status is not Status.PLAYING:
            return False
        if action is Action.WAIT:
            return True
        target = self._target_of(action)
        return self.grid.walkable(target) and all(g.pos != target for g in self.guards)

    def step(self, action: Action) -> bool:
        """Run one full turn. Returns False (and changes nothing) for an illegal action."""
        if not self.legal(action):
            return False
        self._run_turn(action)
        self._log_events()
        return True

    def _run_turn(self, action: Action) -> None:
        """The turn phases in the exact order of section 3.3."""
        self.turn += 1
        self.events.clear()
        self.guard_steps_this_turn.clear()
        if self.knowledge.belief is not None:
            self.knowledge.belief.begin_turn()
        self._move_player(action)
        if self._check_win():
            return
        if self.knowledge.belief is not None:
            self.knowledge.belief.predict(self.grid)  # the player may have moved one tile
        self._perceive()
        self._resolve_hiding()
        if self._guard_phase():
            return
        self._camera_phase()
        self._perceive()
        if self._check_capture():
            return
        self._end_turn()

    def set_chase_algorithm(self, name: str) -> None:
        """Choose the CHASE path algorithm: "astar" or "greedy"."""
        if name not in CHASE_ALGORITHMS:
            raise ValueError(f"unknown chase algorithm {name!r}")
        self.chase_algorithm = name

    def player_view(self) -> frozenset[Pos]:
        """Tiles the player sees now (360 degrees)."""
        pos = self.player.pos
        if self._player_view_cache is None or self._player_view_cache[0] != pos:
            view = visible_tiles(self.grid, pos, None, 360, self.cfg.PLAYER_RANGE)
            self._player_view_cache = (pos, view)
        return self._player_view_cache[1]

    def observer_views(self) -> dict[str, frozenset[Pos]]:
        """Each guard's and camera's visible tiles, from the last perceive."""
        return dict(self._views)

    def visible_to_observers(self) -> frozenset[Pos]:
        """Union of all observer views from the last perceive."""
        return frozenset().union(*self._views.values())

    def sensed(self) -> list[tuple[str, str, Pos]]:
        """Observers the player cannot see but is close to: (kind, id, tile to glow).

        Distance <= vision range + SENSE_MARGIN, walls ignored (section 3.11), so the player
        is warned before being seen.
        """
        view = self.player_view()
        p = self.player.pos
        margin = self.cfg.SENSE_MARGIN
        found: list[tuple[str, str, Pos]] = []
        for g in self.guards:
            if g.pos not in view and euclid(p, g.pos) <= self.cfg.GUARD_RANGE + margin:
                found.append(("guard", g.id, g.pos))
        for c in self.cameras:
            if c.wall not in view and euclid(p, c.eye) <= self.cfg.CAMERA_RANGE + margin:
                found.append(("camera", c.id, c.wall))
        return found

    @property
    def exposed(self) -> bool:
        """True if the player stands on a hiding tile but was seen entering it."""
        return self.grid.tile(self.player.pos) is Tile.HIDE and not self.player.hidden

    # ----------------------------------------------------------------- turn phases

    def _move_player(self, action: Action) -> None:
        """Phase 3: move, pick up the treasure, enter or leave a hiding spot."""
        p = self.player
        p.entered_hide_this_turn = False
        if action is Action.WAIT:
            return  # waiting on H keeps the current hiding status
        old, new = p.pos, self._target_of(action)
        p.pos = new
        self._moved_since_seen = True
        if self.grid.tile(new) is Tile.TREASURE and not p.has_treasure:
            p.has_treasure = True
            self.events.append("you picked up the treasure")
        if self.grid.tile(old) is Tile.HIDE:
            p.hidden = False
        if self.grid.tile(new) is Tile.HIDE:
            p.entered_hide_this_turn = True
            p.hidden = False  # decided in _resolve_hiding

    def _check_win(self) -> bool:
        """Phase 4: on the exit with the treasure."""
        if self.player.pos == self.level.exit and self.player.has_treasure:
            self.status = Status.WON
            self.events.append("you escaped with the treasure!")
            return True
        return False

    def _perceive(self) -> None:
        """Section 3.12: aim tracking cameras, compute views, detect, update knowledge."""
        p = self.player.pos
        for cam in self.cameras:
            if cam.tracking:
                aim_at(cam, p)
        views: dict[str, frozenset[Pos]] = {}
        for g in self.guards:
            views[g.id] = visible_tiles(
                self.grid, g.pos, FACING_DEG[g.facing], self.cfg.GUARD_FOV_DEG, self.cfg.GUARD_RANGE
            )
        for cam in self.cameras:
            views[cam.id] = camera_view(cam, self.grid, self.cfg)
        self._views = views

        detectable = not self.player.hidden and not self.ghost
        for g in self.guards:
            g.sees_player = detectable and p in views[g.id]
        cam_seen = [c for c in self.cameras if detectable and p in views[c.id]]
        self._camera_sees = bool(cam_seen)
        self._detected = self._camera_sees or any(g.sees_player for g in self.guards)

        if self._detected:
            self.knowledge.last_seen = p
            self.knowledge.seen_now = True
            self.knowledge.belief = None
            self._moved_since_seen = False
        else:
            self.knowledge.seen_now = False
            self._ensure_belief()
        self._update_cameras(cam_seen)
        if cam_seen and not self.alarm_active:
            self._raise_alarm(cam_seen[0])
        if self.knowledge.belief is not None:
            # UPDATE: every tile in view without a detected player is empty. A hidden player's
            # tile is removed too: this is how hiding fools the guards.
            self.knowledge.belief.update(self.visible_to_observers())

    def _resolve_hiding(self) -> None:
        """Phase 7: entering H unseen hides the player; seen entering means exposed."""
        p = self.player
        if not p.entered_hide_this_turn:
            return
        if self._detected:
            self.events.append("you were seen entering the hiding spot")
        else:
            p.hidden = True
            self.events.append("you slipped into the hiding spot unseen")

    def _guard_phase(self) -> bool:
        """Phase 8: guards act in id order. Returns True if the player was caught."""
        for g in self.guards:
            g.last_search = None
            self._decide(g)
            if self._move_guard(g):
                return True
        return False

    def _camera_phase(self) -> None:
        """Phase 9: every camera that is not tracking sweeps one step."""
        for cam in self.cameras:
            if not cam.tracking:
                sweep(cam)

    def _check_capture(self) -> bool:
        """Phase 11: a guard on the player's tile."""
        if self.ghost:
            return False
        for g in self.guards:
            if g.pos == self.player.pos:
                self._caught_by(g)
                return True
        return False

    def _end_turn(self) -> None:
        """Phase 12: end the alarm; forget the player when nobody is hunting any more."""
        if self.alarm_active and not any(g.responding for g in self.guards):
            self.alarm_active = False
            self.alarm_responders = []
            self.events.append("the alarm is over")
        hunting = any(g.state in _HUNTING or g.responding for g in self.guards)
        if not hunting and not self.knowledge.seen_now:
            self.knowledge.belief = None
            self.knowledge.last_seen = None

    # ----------------------------------------------------------------- guards

    def _decide(self, g: Guard) -> None:
        """Section 3.6: pick the guard's state and target from what was perceived."""
        responder_called = g.responding and self._camera_sees
        if g.sees_player or responder_called:
            self._start_chase(g)
            return
        lost_player = g.state is GuardState.CHASE
        alarm_unanswered = g.responding and g.state is GuardState.PATROL
        if lost_player or alarm_unanswered:
            self._start_search(g)
        if g.state is GuardState.SEARCH:
            self._decide_search(g)
        if g.state is GuardState.RETURN:
            g.target = g.loop[g.resume_index]
            self._finish_return(g)

    def _start_chase(self, g: Guard) -> None:
        """See the player (or a camera reports them) -> run to the player's position."""
        if g.state is GuardState.PATROL:
            g.resume_index = g.loop_index
        if g.state is not GuardState.CHASE:
            how = "spotted the player" if g.sees_player else "runs to the camera's sighting"
            self.events.append(f"{g.id} {how}")
        g.state = GuardState.CHASE
        g.target = self.player.pos
        g.search_turns = 0
        g.last_target_search = None

    def _start_search(self, g: Guard) -> None:
        """Lost the player (or answering an alarm the camera no longer sees) -> SEARCH."""
        if g.state is GuardState.PATROL:
            g.resume_index = g.loop_index
        g.state = GuardState.SEARCH
        g.search_turns = 0
        g.target = None
        g.last_target_search = None
        verb = "lost the player" if not g.responding else "responds to the alarm"
        self.events.append(f"{g.id} {verb}, searching")
        self._ensure_belief()

    def _decide_search(self, g: Guard) -> None:
        """Keep or choose a belief tile to walk to; give up after SEARCH_TURNS or no belief."""
        k = self.knowledge
        if g.search_turns >= self.cfg.SEARCH_TURNS:
            self._give_up(g)
            return
        if k.seen_now and k.last_seen is not None:
            g.target = k.last_seen  # a team-mate sees the player: head there
        elif k.belief is None or k.belief.is_empty():
            self._give_up(g)
            return
        elif g.target is None or g.pos == g.target or g.target not in k.belief:
            reserved = {
                o.target
                for o in self.guards
                if o is not g and o.state is GuardState.SEARCH and o.target is not None
            }
            target, result = choose_search_target(g, k.belief, reserved, self._guard_nb())
            g.last_target_search = result
            if target is None:  # belief only behind hiding tiles: unreachable for guards
                self._give_up(g)
                return
            g.target = target
        g.search_turns += 1

    def _give_up(self, g: Guard) -> None:
        """Stop searching, stop answering the alarm, walk back to the route."""
        g.state = GuardState.RETURN
        g.responding = False
        g.target = g.loop[g.resume_index]
        self.events.append(f"{g.id} gave up, returning")

    def _finish_return(self, g: Guard) -> None:
        """Back on the resume tile -> PATROL from that point of the loop."""
        if g.state is GuardState.RETURN and g.pos == g.loop[g.resume_index]:
            g.state = GuardState.PATROL
            g.loop_index = g.resume_index
            g.target = None
            g.path = []
            self.events.append(f"{g.id} is back on patrol")

    def _move_guard(self, g: Guard) -> bool:
        """Move up to the guard's speed; capture is checked after every single step."""
        if g.state is GuardState.PATROL:
            for _ in range(self.cfg.WALK_SPEED):
                g.loop_index = (g.loop_index + 1) % len(g.loop)
                if self._step_guard(g, g.loop[g.loop_index]):
                    return True
            g.path = [next_patrol_tile(g)]
            return False
        if g.target is None:
            return False
        speed = self.cfg.RUN_SPEED if g.state in _HUNTING else self.cfg.WALK_SPEED
        algorithm = self.chase_algorithm if g.state is GuardState.CHASE else "astar"
        if g.pos != g.target:
            result = plan_path(algorithm, self._guard_nb(), g.pos, g.target)
            g.last_search = result
            g.path = list(result.path[1:]) if result.path else []
        else:
            g.path = []
        for _ in range(min(speed, len(g.path))):
            if self._step_guard(g, g.path.pop(0)):
                return True
        self._finish_return(g)
        return False

    def _step_guard(self, g: Guard, nxt: Pos) -> bool:
        """One guard step. Returns True if it lands on the player (capture)."""
        if nxt != g.pos:
            g.facing = direction_name(g.pos, nxt)
            g.pos = nxt
        self.guard_steps_this_turn.add(nxt)
        if not self.ghost and g.pos == self.player.pos:
            self._caught_by(g)
            return True
        return False

    def _caught_by(self, g: Guard) -> None:
        self.status = Status.LOST
        self.events.append(f"caught by {g.id}")

    # ----------------------------------------------------------------- helpers

    def _log_events(self) -> None:
        self.log.extend(f"t{self.turn}: {event}" for event in self.events)

    def _target_of(self, action: Action) -> Pos:
        dx, dy = action.delta
        return (self.player.pos[0] + dx, self.player.pos[1] + dy)

    def _guard_nb(self) -> NeighborFn:
        """Guards avoid hiding tiles, except the tile of an exposed player."""
        allowed = frozenset({self.player.pos}) if self.exposed and not self.ghost else frozenset()
        return guard_neighbors(self.grid, allowed)

    def _ensure_belief(self) -> None:
        """Start the belief at the last-seen tile when the player is lost (section 3.9).

        If the player has moved since that sighting, PREDICT once right away: that move
        happened before the belief existed, and without it the player's real tile might be
        missing (the invariant would break).
        """
        k = self.knowledge
        if k.belief is not None or k.last_seen is None or k.seen_now:
            return
        if not any(g.state in _HUNTING for g in self.guards):
            return
        belief = BeliefState(k.last_seen)
        if self._moved_since_seen:
            belief.predict(self.grid)
        k.belief = belief

    def _update_cameras(self, cam_seen: list[Camera]) -> None:
        """Cameras that see the player track it; cameras that lost it go back to sweeping."""
        for cam in self.cameras:
            if cam in cam_seen:
                cam.tracking = True
            elif cam.tracking:
                cam.tracking = False
                self.events.append(f"{cam.id} lost the player")

    def _raise_alarm(self, cam: Camera) -> None:
        """Section 3.8: call the guards nearest to the player by walking distance (one BFS)."""
        positions = {g.id: g.pos for g in self.guards}
        responders = nearest_guards(
            self._guard_nb(), self.player.pos, positions, self.cfg.ALARM_RESPONDERS
        )
        self.alarm_active = True
        self.alarm_responders = responders
        for g in self.guards:
            if g.id in responders:
                g.responding = True
        who = ", ".join(responders) + " respond" if responders else "no guard can respond"
        self.events.append(f"{cam.id} raised the alarm: {who}")
