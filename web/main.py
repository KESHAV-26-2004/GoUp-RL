# /// script
# dependencies = [
#     "numpy",
# ]
# ///
import asyncio
import json
import sys
import traceback
from os.path import join
import pygame


WIDTH, HEIGHT = 1650, 950
FPS = 60

CHARACTERS = ("NinjaFrog", "MaskDude", "PinkMan", "VirtualGuy")
BACKGROUNDS = ("Blue", "Brown", "Gray", "Green", "Pink", "Purple", "Yellow")
MODEL_IDS = ("model_1", "model_2", "model_3", "model_4")


class _NoopClock:
    def tick(self, *_args, **_kwargs):
        return 0


def _draw_status_screen(screen, title, lines, bg=(15, 23, 42), fg=(226, 232, 240)):
    screen.fill(bg)
    font_big = pygame.font.SysFont("arial", 44, bold=True)
    font_sm = pygame.font.SysFont("monospace", 22)
    t_surf = font_big.render(title, True, (56, 189, 248))
    screen.blit(t_surf, (60, 60))
    y = 140
    for line in lines[:24]:
        s = font_sm.render(str(line)[:110], True, fg)
        screen.blit(s, (60, y))
        y += 30
    pygame.display.update()


def _get_js_bridge():
    if sys.platform != "emscripten":
        return None
    try:
        import platform as _plat
        win = _plat.window
        if hasattr(win, "parent") and hasattr(win.parent, "GOUP_STATE"):
            return win.parent
        if hasattr(win, "GOUP_STATE"):
            return win
    except Exception:
        pass
    return None


def _read_state(bridge, default_state):
    if bridge is None:
        return default_state
    try:
        raw = getattr(bridge, "GOUP_STATE_JSON", None)
        if raw:
            return json.loads(str(raw))
    except Exception:
        pass
    return default_state


def _write_hud(bridge, hud):
    if bridge is None:
        return
    try:
        bridge.GOUP_HUD_JSON = json.dumps(hud)
    except Exception:
        pass


def _apply_visuals(env, char_name, bg_name, sprite_cache, bg_cache):
    if char_name in sprite_cache:
        sprites = sprite_cache[char_name]
        env.player_sprites = sprites
        if getattr(env, "player", None) is not None:
            env.player.SPRITES = sprites
    if bg_name in bg_cache:
        bg_image, bg_tiles = bg_cache[bg_name]
        env.bg_image = bg_image
        env.bg_tiles = bg_tiles


async def run_arena():
    pygame.init()
    pygame.display.set_caption("GO UP — RL Arena")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    _draw_status_screen(screen, "GoUp-RL Arena", ["Loading models, stages, and sprites..."])
    await asyncio.sleep(0)

    from dqn_inference import NumpyDQNPolicy
    import rl_env_stage_1
    import rl_env_stage_2
    import rl_env_stage_22
    import rl_env_stage_3
    import rl_env_stage_33
    import rl_env_stage_4

    stage_classes = {
        "stage_1": rl_env_stage_1.GoUpEnv,
        "stage_2": rl_env_stage_2.GoUpEnv,
        "stage_22": rl_env_stage_22.GoUpEnv,
        "stage_3": rl_env_stage_3.GoUpEnv,
        "stage_33": rl_env_stage_33.GoUpEnv,
        "stage_4": rl_env_stage_4.GoUpEnv,
    }

    policies = {
        mid: NumpyDQNPolicy(f"models_json/{mid}.json")
        for mid in MODEL_IDS
    }
    sprite_cache = {
        name: rl_env_stage_22.load_sprite_sheets("MainCharacters", f"{name}.chr", 32, 32, True)
        for name in CHARACTERS
    }
    bg_cache = {}
    for bg_name in BACKGROUNDS:
        img = pygame.image.load(join("assets", "Background", f"{bg_name}.png")).convert_alpha()
        _, _, bw, bh = img.get_rect()
        tiles = [[i * bw, j * bh] for i in range(WIDTH // bw + 1) for j in range(HEIGHT // bh + 1)]
        bg_cache[bg_name] = (img, tiles)

    state = {
        "model": "model_4",
        "stage": "stage_22",
        "character": "NinjaFrog",
        "background": "Brown",
        "paused": False,
        "speed": 1,
        "reset_seq": 0,
    }

    current_stage = state["stage"]
    current_char = state["character"]
    current_bg = state["background"]
    last_reset_seq = state["reset_seq"]

    env = stage_classes[current_stage](render_mode="human")
    env.clock = _NoopClock()
    obs = env.reset()
    _apply_visuals(env, current_char, current_bg, sprite_cache, bg_cache)
    env._render()

    episode = 1
    done = False
    done_cooldown = 0
    last_info = {}

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return

        bridge = _get_js_bridge()
        desired = _read_state(bridge, state)

        model_id = desired.get("model", "model_4")
        if model_id not in policies:
            model_id = "model_4"

        stage_id = desired.get("stage", "stage_22")
        if stage_id not in stage_classes:
            stage_id = "stage_22"

        char_name = desired.get("character", "NinjaFrog")
        bg_name = desired.get("background", "Brown")
        paused = bool(desired.get("paused", False))
        speed = 2 if int(desired.get("speed", 1)) >= 2 else 1
        reset_seq = int(desired.get("reset_seq", 0))

        if stage_id != current_stage:
            env.close()
            current_stage = stage_id
            env = stage_classes[current_stage](render_mode="human")
            env.clock = _NoopClock()
            obs = env.reset()
            _apply_visuals(env, char_name, bg_name, sprite_cache, bg_cache)
            current_char = char_name
            current_bg = bg_name
            done = False
            done_cooldown = 0
            last_info = {}
            episode += 1

        if char_name != current_char or bg_name != current_bg:
            _apply_visuals(env, char_name, bg_name, sprite_cache, bg_cache)
            current_char = char_name
            current_bg = bg_name

        if reset_seq != last_reset_seq:
            last_reset_seq = reset_seq
            obs = env.reset()
            _apply_visuals(env, current_char, current_bg, sprite_cache, bg_cache)
            done = False
            done_cooldown = 0
            last_info = {}
            episode += 1

        if not paused:
            if done:
                done_cooldown += 1
                if done_cooldown >= 45:
                    obs = env.reset()
                    _apply_visuals(env, current_char, current_bg, sprite_cache, bg_cache)
                    done = False
                    done_cooldown = 0
                    last_info = {}
                    episode += 1
            else:
                policy = policies[model_id]
                for _ in range(speed):
                    action = policy.select_action(obs)
                    obs, _reward, done, last_info = env.step(action)
                    if done:
                        break
        else:
            env._render()

        _write_hud(
            bridge,
            {
                "episode": episode,
                "steps": int(last_info.get("steps", getattr(env, "steps", 0))),
                "platforms": int(last_info.get("highest_platform", 0)),
                "reward": round(float(getattr(env, "episode_reward", 0.0)), 1),
                "status": last_info.get("terminal_reason") if done else ("paused" if paused else "running"),
            },
        )

        clock.tick(FPS)
        await asyncio.sleep(0)


async def main():
    try:
        await run_arena()
    except Exception as exc:
        traceback.print_exc()
        screen = pygame.display.get_surface()
        if screen is None:
            pygame.init()
            screen = pygame.display.set_mode((WIDTH, HEIGHT))
        lines = traceback.format_exc().splitlines()
        while True:
            _draw_status_screen(screen, f"Startup Error: {exc}", lines, bg=(40, 10, 15), fg=(254, 202, 202))
            await asyncio.sleep(0.5)


asyncio.run(main())
