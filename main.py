import pygame
import tcod
import numpy as np
from dataclasses import dataclass
from game_map import GameMap, make_map
from entity import Entity, get_entity_at_location, get_blocking_entity
from combat import handle_combat
from inventory import Inventory, use_item
from fov import initialize_fov, recompute_fov
from highscore import save_highscore, load_highscore

# Pygame-Fenster und Basiswerte für Karte/UI.
pygame.init()
MAP_WIDTH, MAP_HEIGHT = 48, 30
TILE_SIZE = 24
UI_HEIGHT = 180
MOVE_INITIAL_DELAY_MS = 180
MOVE_REPEAT_DELAY_MS = 95
SCREEN_WIDTH = MAP_WIDTH * TILE_SIZE
SCREEN_HEIGHT = MAP_HEIGHT * TILE_SIZE + UI_HEIGHT

DIFFICULTIES = {
    "easy": {
        "label": "Einfach",
        "player_max_hp": 60,
        "player_start_atk": 6,
        "player_start_def": 3,
        "enemy_count_bonus": -1,
        "enemy_hp_mult": 0.85,
        "enemy_atk_bonus": -1,
        "item_count_bonus": 1,
        "trap_damage_mult": 0.8,
        "boss_hp_mult": 0.9,
        "boss_atk_bonus": -1,
        "between_level_heal": 14,
        "poison_tick": 4,
        "score_mult": 0.9,
    },
    "normal": {
        "label": "Normal",
        "player_max_hp": 50,
        "player_start_atk": 5,
        "player_start_def": 2,
        "enemy_count_bonus": 0,
        "enemy_hp_mult": 1.0,
        "enemy_atk_bonus": 0,
        "item_count_bonus": 0,
        "trap_damage_mult": 1.0,
        "boss_hp_mult": 1.0,
        "boss_atk_bonus": 0,
        "between_level_heal": 10,
        "poison_tick": 5,
        "score_mult": 1.0,
    },
    "hard": {
        "label": "Schwer",
        "player_max_hp": 45,
        "player_start_atk": 5,
        "player_start_def": 1,
        "enemy_count_bonus": 2,
        "enemy_hp_mult": 1.2,
        "enemy_atk_bonus": 1,
        "item_count_bonus": -1,
        "trap_damage_mult": 1.25,
        "boss_hp_mult": 1.2,
        "boss_atk_bonus": 1,
        "between_level_heal": 7,
        "poison_tick": 6,
        "score_mult": 1.25,
    },
}

selected_difficulty = "normal"
difficulty = DIFFICULTIES[selected_difficulty]

def load_scaled_image(path):
    # Lädt und skaliert ein Sprite; gibt bei Fehlern None zurück.
    try:
        image = pygame.image.load(path).convert_alpha()
        return pygame.transform.scale(image, (TILE_SIZE, TILE_SIZE))
    except (pygame.error, FileNotFoundError):
        return None


def load_sound(path):
    # Lädt einen Soundeffekt; gibt bei Fehlern None zurück.
    try:
        return pygame.mixer.Sound(path)
    except (pygame.error, FileNotFoundError):
        return None


@dataclass
class Resources:
    # Kapselt Rendering- und Audio-Ressourcen des Spiels.
    screen: pygame.Surface
    font: pygame.font.Font
    font_small: pygame.font.Font
    font_big: pygame.font.Font
    images: dict
    sounds: dict


def create_resources() -> Resources:
    # Initialisiert Fenster, Fonts, Sprites und Sounds zentral.
    screen = pygame.display.set_mode((MAP_WIDTH * TILE_SIZE, MAP_HEIGHT * TILE_SIZE + UI_HEIGHT))
    pygame.display.set_caption("Abyss of the Lost Blade")
    return Resources(
        screen=screen,
        font=pygame.font.SysFont("consolas", 20),
        font_small=pygame.font.SysFont("consolas", 16),
        font_big=pygame.font.SysFont("consolas", 32),
        images={
            "player": load_scaled_image("assets/player.png"),
            "goblin": load_scaled_image("assets/goblin.png"),
            "skeleton": load_scaled_image("assets/skeleton.png"),
            "potion": load_scaled_image("assets/potion.png"),
            "sword": load_scaled_image("assets/sword.png"),
            "shield": load_scaled_image("assets/shield.png"),
            "trap": load_scaled_image("assets/trap.png"),
            "wall": load_scaled_image("assets/wall.png"),
            "floor": load_scaled_image("assets/floor.png"),
            "stairs": load_scaled_image("assets/stairs.png"),
        },
        sounds={
            "hit": load_sound("assets/hit.wav"),
            "pickup": load_sound("assets/pickup.wav"),
            "trap": load_sound("assets/trap.wav"),
        },
    )


resources = create_resources()

# Zentrales Farbschema für Karte, HUD und Statusmeldungen.
COLOR_BLACK = (9, 12, 18)
COLOR_GRAY = (45, 52, 65)
COLOR_RED = (235, 90, 90)
COLOR_WHITE = (240, 242, 245)
COLOR_UI_BG = (18, 24, 34)
COLOR_UI_BORDER = (70, 85, 108)
COLOR_TEXT_MUTED = (175, 185, 205)
COLOR_HP_BAR = (95, 210, 120)
COLOR_HP_BG = (60, 32, 32)

@dataclass
class GameState:
    # Zentraler Laufzustand für UI, Karte, Spieler und Progression.
    selected_difficulty: str
    difficulty: dict
    player: Entity
    entities: list
    game_map: GameMap
    inventory: Inventory
    fov_map: np.ndarray
    fov_recompute: bool
    game_status: str
    score: int
    message_log: list
    current_level: int
    max_level: int
    poison_turns: int
    highscore: int
    held_direction: tuple[int, int, int] | None
    next_repeat_move_at: int


def create_initial_state() -> GameState:
    # Erstellt einen frischen Zustand mit Default-Schwierigkeit.
    initial_difficulty = DIFFICULTIES[selected_difficulty]
    player = Entity(
        0,
        0,
        "@",
        COLOR_WHITE,
        "Player",
        type="player",
        hp=initial_difficulty["player_max_hp"],
        atk=initial_difficulty["player_start_atk"],
        def_=initial_difficulty["player_start_def"],
        block_movement=True,
        image=resources.images["player"],
    )
    entities = [player]
    game_map = GameMap(MAP_WIDTH, MAP_HEIGHT)
    make_map(game_map, entities, player, level=1, difficulty_profile=initial_difficulty)
    inventory = Inventory(capacity=5)
    fov_map = initialize_fov(game_map)

    return GameState(
        selected_difficulty=selected_difficulty,
        difficulty=initial_difficulty,
        player=player,
        entities=entities,
        game_map=game_map,
        inventory=inventory,
        fov_map=fov_map,
        fov_recompute=True,
        game_status="playing",
        score=0,
        message_log=[],
        current_level=1,
        max_level=5,
        poison_turns=0,
        highscore=load_highscore(),
        held_direction=None,
        next_repeat_move_at=0,
    )


def assign_images(state: GameState):
    # Ordnet Entity-Typen die passenden Sprites zu.
    if state.entities is None:
        return
    for entity in state.entities:
        if entity.type == "player":
            entity.image = resources.images["player"]
        elif entity.type == "enemy":
            if entity.name == "Goblin":
                entity.image = resources.images["goblin"]
            elif entity.name == "Skeleton":
                entity.image = resources.images["skeleton"]
        elif entity.type == "item":
            if entity.name == "Health Potion":
                entity.image = resources.images["potion"]
            elif entity.name == "Sword":
                entity.image = resources.images["sword"]
            elif entity.name == "Shield":
                entity.image = resources.images["shield"]
            elif entity.name == "Lost Blade":
                entity.image = resources.images["sword"]
        elif entity.type == "trap":
            entity.image = resources.images["trap"]
        elif entity.type == "stairs":
            entity.image = resources.images["stairs"]

def add_message(state: GameState, text):
    # Hält das Log kompakt und blendet nur die letzten Meldungen ein.
    state.message_log.append(text)
    if len(state.message_log) > 8:
        del state.message_log[0]


def key_to_direction(key):
    # Übersetzt Tasteneingaben in Grid-Bewegungsvektoren.
    if key in (pygame.K_w, pygame.K_UP):
        return 0, -1
    if key in (pygame.K_s, pygame.K_DOWN):
        return 0, 1
    if key in (pygame.K_a, pygame.K_LEFT):
        return -1, 0
    if key in (pygame.K_d, pygame.K_RIGHT):
        return 1, 0
    return None


def play_sound(sound):
    # Spielt Soundeffekt nur, wenn eine gültige Soundressource existiert.
    if sound:
        sound.play()


def process_events(state: GameState):
    # Verarbeitet Eingaben für den aktuellen Frame.
    player_took_turn = False
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            state.game_status = "exit"
        elif event.type == pygame.KEYDOWN and state.game_status == "playing":
            direction = key_to_direction(event.key)
            if direction:
                state.held_direction = (event.key, direction[0], direction[1])
                state.next_repeat_move_at = pygame.time.get_ticks() + MOVE_INITIAL_DELAY_MS
                player_took_turn = handle_player_move(state, direction[0], direction[1])
            elif event.key == pygame.K_e:
                player_took_turn = handle_pickup(state)
            elif event.key == pygame.K_i:
                player_took_turn = handle_inventory(state)
            elif event.key == pygame.K_g:
                player_took_turn = handle_stairs(state)
            elif event.key == pygame.K_ESCAPE:
                state.game_status = "exit"
        elif event.type == pygame.KEYUP and state.held_direction is not None:
            if event.key == state.held_direction[0]:
                state.held_direction = None

    return player_took_turn


def process_held_movement(state: GameState, player_took_turn):
    # Führt Repeat-Bewegung aus, solange eine Richtungstaste gehalten wird.
    if state.game_status != "playing" or player_took_turn or state.held_direction is None:
        return player_took_turn

    now = pygame.time.get_ticks()
    pressed = pygame.key.get_pressed()
    key, dx, dy = state.held_direction
    if pressed[key] and now >= state.next_repeat_move_at:
        player_took_turn = handle_player_move(state, dx, dy)
        state.next_repeat_move_at = now + MOVE_REPEAT_DELAY_MS
    elif not pressed[key]:
        state.held_direction = None

    return player_took_turn


def resolve_turn(state: GameState, player_took_turn):
    # Führt End-of-Turn-Effekte und Gegnerzug aus.
    if state.game_status == "playing" and player_took_turn:
        if state.poison_turns > 0:
            state.player.hp -= state.difficulty["poison_tick"]
            state.poison_turns -= 1
            add_message(state, f"Gift wirkt: -{state.difficulty['poison_tick']} HP.")
        handle_enemy_movement(state)
        state.fov_recompute = True


def setup_new_run(state: GameState, chosen_difficulty):
    # Setzt alle Laufwerte zurück und startet eine frische Ebene 1.
    state.selected_difficulty = chosen_difficulty
    state.difficulty = DIFFICULTIES[state.selected_difficulty]

    state.score = 0
    state.message_log = []
    state.current_level = 1
    state.poison_turns = 0
    state.game_status = "playing"
    state.held_direction = None

    state.inventory.items.clear()
    state.inventory.equipped_weapon = None
    state.inventory.equipped_shield = None

    state.player.atk = state.difficulty["player_start_atk"]
    state.player.def_ = state.difficulty["player_start_def"]
    state.player.hp = state.difficulty["player_max_hp"]

    make_map(state.game_map, state.entities, state.player, level=1, difficulty_profile=state.difficulty)
    assign_images(state)
    state.fov_recompute = True
    add_message(state, f"Schwierigkeit: {state.difficulty['label']}")


def select_difficulty_screen():
    # Einfache Startauswahl vor dem eigentlichen Spielstart.
    options = [
        ("easy", "1 - Einfach  (verzeihend, mehr Loot)"),
        ("normal", "2 - Normal   (ausgewogen)"),
        ("hard", "3 - Schwer   (mehr Gegner, härtere Kämpfe)"),
    ]

    while True:
        resources.screen.fill(COLOR_BLACK)
        title = resources.font_big.render("Abyss of the Lost Blade", True, COLOR_WHITE)
        subtitle = resources.font.render("Waehle Schwierigkeit", True, COLOR_TEXT_MUTED)
        hint = resources.font_small.render("Taste 1/2/3 oder ESC fuer Normal", True, COLOR_TEXT_MUTED)

        resources.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, 150))
        resources.screen.blit(subtitle, (SCREEN_WIDTH // 2 - subtitle.get_width() // 2, 215))

        for idx, (_, label) in enumerate(options):
            option_text = resources.font.render(label, True, COLOR_WHITE)
            resources.screen.blit(option_text, (SCREEN_WIDTH // 2 - option_text.get_width() // 2, 280 + idx * 48))

        resources.screen.blit(hint, (SCREEN_WIDTH // 2 - hint.get_width() // 2, 450))
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    return "easy"
                if event.key == pygame.K_2:
                    return "normal"
                if event.key == pygame.K_3:
                    return "hard"
                if event.key == pygame.K_ESCAPE:
                    return "normal"


def draw_map_tiles(state: GameState):
    # Zeichnet Boden/Wände für sichtbare und erkundete Felder.
    for y in range(MAP_HEIGHT):
        for x in range(MAP_WIDTH):
            visible = state.game_map.fov[x, y]
            wall = state.game_map.tiles[x][y].block_sight
            if visible:
                state.game_map.tiles[x][y].explored = True
                img = resources.images["wall"] if wall else resources.images["floor"]
                if img:
                    resources.screen.blit(img, (x * TILE_SIZE, y * TILE_SIZE))
                else:
                    char = "#" if wall else "."
                    color = COLOR_WHITE
                    text = resources.font.render(char, True, color)
                    resources.screen.blit(text, (x * TILE_SIZE, y * TILE_SIZE))
            elif state.game_map.tiles[x][y].explored:
                img = resources.images["wall"] if wall else resources.images["floor"]
                if img:
                    img_copy = img.copy()
                    img_copy.set_alpha(100)
                    resources.screen.blit(img_copy, (x * TILE_SIZE, y * TILE_SIZE))
                else:
                    char = "#" if wall else "."
                    color = COLOR_GRAY
                    text = resources.font.render(char, True, color)
                    resources.screen.blit(text, (x * TILE_SIZE, y * TILE_SIZE))


def draw_entities(state: GameState):
    # Zeichnet nur aktuell sichtbare Entitäten.
    for entity in state.entities:
        if entity.type == "trap" and not entity.revealed:
            continue
        if state.game_map.fov[entity.x, entity.y]:
            if entity.image:
                resources.screen.blit(entity.image, (entity.x * TILE_SIZE, entity.y * TILE_SIZE))
            else:
                text = resources.font.render(entity.char, True, entity.color)
                resources.screen.blit(text, (entity.x * TILE_SIZE, entity.y * TILE_SIZE))


def draw_hud(state: GameState):
    # Zeichnet Statusinformationen und Meldungs-Log.
    ui_y = MAP_HEIGHT * TILE_SIZE
    pygame.draw.rect(resources.screen, COLOR_UI_BG, (0, ui_y, SCREEN_WIDTH, UI_HEIGHT))
    pygame.draw.line(resources.screen, COLOR_UI_BORDER, (0, ui_y), (SCREEN_WIDTH, ui_y), 2)

    player_max_hp = state.difficulty["player_max_hp"]
    hp_ratio = max(0.0, min(1.0, state.player.hp / player_max_hp))
    bar_x, bar_y, bar_w, bar_h = 14, ui_y + 14, 260, 22
    pygame.draw.rect(resources.screen, COLOR_HP_BG, (bar_x, bar_y, bar_w, bar_h), border_radius=5)
    pygame.draw.rect(resources.screen, COLOR_HP_BAR, (bar_x, bar_y, int(bar_w * hp_ratio), bar_h), border_radius=5)
    pygame.draw.rect(resources.screen, COLOR_UI_BORDER, (bar_x, bar_y, bar_w, bar_h), 2, border_radius=5)
    hp_text = resources.font_small.render(f"HP {state.player.hp}/{player_max_hp}", True, COLOR_WHITE)
    resources.screen.blit(hp_text, (bar_x + 8, bar_y + 2))

    stats_text = resources.font_small.render(
        f"Modus {state.difficulty['label']}   Lvl {state.current_level}/{state.max_level}   Score {state.score}   Highscore {state.highscore}   ATK {state.player.atk}   DEF {state.player.def_}",
        True,
        COLOR_WHITE,
    )
    resources.screen.blit(stats_text, (290, ui_y + 15))

    inv_text = resources.font_small.render("Inventar: " + (", ".join(item.name for item in state.inventory.items) or "Leer"), True, COLOR_TEXT_MUTED)
    resources.screen.blit(inv_text, (14, ui_y + 50))
    controls_text = resources.font_small.render("Steuerung: WASD/Pfeile halten = laufen | E Aufheben | I Inventar | G Treppe | ESC Beenden", True, COLOR_TEXT_MUTED)
    resources.screen.blit(controls_text, (14, ui_y + 74))

    for i, msg in enumerate(state.message_log[-4:]):
        msg_text = resources.font_small.render(msg, True, COLOR_RED)
        resources.screen.blit(msg_text, (14, ui_y + 104 + i * 18))


def render_all(state: GameState):
    # Zeichnet Karte, Entitäten und HUD.
    resources.screen.fill(COLOR_BLACK)
    draw_map_tiles(state)
    draw_entities(state)
    draw_hud(state)


def main(state: GameState):
    # Hauptschleife: Input, Spielerzug, Gegnerzug, Rendern.
    clock = pygame.time.Clock()

    while state.game_status != "exit":
        if state.fov_recompute:
            recompute_fov(state.fov_map, state.player.x, state.player.y, 8, state.game_map)
        render_all(state)
        pygame.display.flip()

        player_took_turn = process_events(state)
        player_took_turn = process_held_movement(state, player_took_turn)
        resolve_turn(state, player_took_turn)

        if state.player.hp <= 0:
            state.game_status = "dead"
            save_highscore(state.score)
            state.highscore = max(state.highscore, state.score)
            death_text = resources.font.render("Game Over! ESC zum Beenden.", True, COLOR_RED)
            resources.screen.blit(death_text, (MAP_WIDTH * TILE_SIZE // 2 - 100, MAP_HEIGHT * TILE_SIZE // 2))
            pygame.display.flip()
        elif state.game_status == "win":
            save_highscore(state.score)
            state.highscore = max(state.highscore, state.score)
            win_text = resources.font.render("Sieg! Du hast die Lost Blade gefunden. ESC zum Beenden.", True, (0, 255, 0))
            resources.screen.blit(win_text, (MAP_WIDTH * TILE_SIZE // 2 - 220, MAP_HEIGHT * TILE_SIZE // 2))
            pygame.display.flip()

        clock.tick(30)

    pygame.quit()


def handle_player_move(state: GameState, dx, dy):
    # Bewegt Spieler oder löst Bump-Angriff/Fallen aus.
    dest_x, dest_y = state.player.x + dx, state.player.y + dy
    if state.game_map.is_blocked(dest_x, dest_y):
        return False

    target = get_entity_at_location(state.entities, dest_x, dest_y, ("enemy",))
    if target:
        damage = handle_combat(state.player, target)
        add_message(state, f"Du triffst {target.name} für {damage} Schaden.")
        play_sound(resources.sounds["hit"])
        if target.hp <= 0:
            add_message(state, f"{target.name} wurde besiegt.")
            state.entities.remove(target)
            base_score = 50 if target.name == "Boss" else 10
            state.score += int(base_score * state.difficulty["score_mult"])
        return True

    state.player.move(dx, dy)
    state.fov_recompute = True

    trap = get_entity_at_location(state.entities, state.player.x, state.player.y, ("trap",))
    if trap:
        trap.revealed = True
        trap.hidden = False
        if trap.effect == "spike":
            state.player.hp -= trap.damage
            add_message(state, f"Stachelfalle! -{trap.damage} HP.")
        elif trap.effect == "poison":
            state.player.hp -= trap.damage
            state.poison_turns = max(state.poison_turns, trap.duration)
            add_message(state, f"Giftfalle! -{trap.damage} HP und {trap.duration} Züge Gift.")
        play_sound(resources.sounds["trap"])
        state.entities.remove(trap)

    return True


def handle_pickup(state: GameState):
    # Hebt Item auf dem aktuellen Feld auf.
    for entity in state.entities[:]:
        if entity.x == state.player.x and entity.y == state.player.y and entity.type == "item":
            if entity.effect == "win":
                state.entities.remove(entity)
                state.game_status = "win"
                add_message(state, "Du hebst die Lost Blade auf.")
                state.score += int(100 * state.difficulty["score_mult"])
                return True
            if state.inventory.add_item(entity):
                state.entities.remove(entity)
                add_message(state, f"Aufgehoben: {entity.name}.")
                play_sound(resources.sounds["pickup"])
                state.score += int(5 * state.difficulty["score_mult"])
                return True
            else:
                add_message(state, "Inventar voll.")
                return False
    add_message(state, "Kein Item hier.")
    return False


def handle_inventory(state: GameState):
    # Öffnet ein minimales Inventarmenü zum Benutzen von Items.
    while True:
        resources.screen.fill(COLOR_BLACK)
        title = resources.font.render("Inventar (1-5 benutzen, ESC zurück)", True, COLOR_WHITE)
        resources.screen.blit(title, (10, 10))
        for i, item in enumerate(state.inventory.items):
            text = resources.font.render(f"{i+1}: {item.name}", True, COLOR_WHITE)
            resources.screen.blit(text, (10, 30 + i * 20))
        equipped = resources.font.render(
            f"Waffe: {state.inventory.equipped_weapon.name if state.inventory.equipped_weapon else '-'} | "
            f"Schild: {state.inventory.equipped_shield.name if state.inventory.equipped_shield else '-'}",
            True,
            COLOR_WHITE,
        )
        resources.screen.blit(equipped, (10, 170))
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                state.game_status = "exit"
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
                    index = int(event.unicode) - 1 if event.unicode else -1
                    if 0 <= index < len(state.inventory.items):
                        selected_item = state.inventory.items[index]
                        message, score_delta, win = use_item(state.player, selected_item, state.inventory, state.current_level)
                        if message:
                            add_message(state, message)
                        state.score += score_delta
                        if win:
                            state.game_status = "win"
                        play_sound(resources.sounds["pickup"])
                        return True

    return False


def handle_stairs(state: GameState):
    # Wechselt zur nächsten Ebene, wenn der Spieler auf der Treppe steht.
    for entity in state.entities[:]:
        if entity.x == state.player.x and entity.y == state.player.y and entity.type == "stairs":
            state.current_level += 1
            make_map(state.game_map, state.entities, state.player, level=state.current_level, difficulty_profile=state.difficulty)
            assign_images(state)
            state.player.hp = min(state.difficulty["player_max_hp"], state.player.hp + state.difficulty["between_level_heal"])
            state.fov_recompute = True
            add_message(state, f"Ebene {state.current_level} betreten. +{state.difficulty['between_level_heal']} HP Erholung.")
            return True
    add_message(state, "Hier ist keine Treppe.")
    return False


def handle_enemy_movement(state: GameState):
    # Gegner greifen in Nahdistanz an, sonst bewegen sie sich per A* Richtung Spieler.
    walkable = np.array(
        [[0 if state.game_map.tiles[x][y].blocked else 1 for y in range(state.game_map.height)] for x in range(state.game_map.width)],
        dtype=np.int8,
    )

    for enemy in state.entities[:]:
        if enemy.type != "enemy":
            continue

        if not state.game_map.fov[enemy.x, enemy.y] and enemy.distance_to(state.player) > 5:
            continue

        if enemy.distance_to(state.player) == 1:
            damage = handle_combat(enemy, state.player)
            add_message(state, f"{enemy.name} trifft dich für {damage} Schaden.")
            continue

        if enemy.distance_to(state.player) > 8:
            continue

        walkable[enemy.x, enemy.y] = 1
        walkable[state.player.x, state.player.y] = 1
        path = []
        try:
            astar = tcod.path.AStar(walkable, diagonal=0)
            path = astar.get_path(enemy.x, enemy.y, state.player.x, state.player.y)
        except Exception:
            path = []

        if path:
            next_x, next_y = path[0]
            blocker = get_blocking_entity([e for e in state.entities if e is not enemy], next_x, next_y)
            if not blocker and (next_x, next_y) != (state.player.x, state.player.y):
                enemy.x, enemy.y = next_x, next_y

if __name__ == "__main__":
    state = create_initial_state()
    assign_images(state)
    choice = select_difficulty_screen()
    if choice is None:
        pygame.quit()
    else:
        setup_new_run(state, choice)
        main(state)