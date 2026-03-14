import random
from entity import Entity

class Tile:
    # Einzelnes Kartenfeld mit Kollision, Sichtblock und Erkundungsstatus.
    def __init__(self, blocked, block_sight=None):
        self.blocked = blocked
        self.block_sight = block_sight if block_sight is not None else blocked
        self.explored = False

class GameMap:
    # Enthält die komplette Dungeon-Geometrie der aktuellen Ebene.
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.tiles = [[Tile(True) for _ in range(height)] for _ in range(width)]
        self.fov = None

    def is_blocked(self, x, y):
        if not self.in_bounds(x, y):
            return True
        return self.tiles[x][y].blocked

    def in_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def reset(self):
        self.tiles = [[Tile(True) for _ in range(self.height)] for _ in range(self.width)]

def make_map(game_map, entities, player, level, difficulty_profile=None):
    # Erzeugt Räume/Gänge und platziert Gegner, Items, Fallen und Zielobjekte.
    if difficulty_profile is None:
        difficulty_profile = {
            "enemy_count_bonus": 0,
            "enemy_hp_mult": 1.0,
            "enemy_atk_bonus": 0,
            "item_count_bonus": 0,
            "trap_damage_mult": 1.0,
            "boss_hp_mult": 1.0,
            "boss_atk_bonus": 0,
        }

    game_map.reset()
    entities[:] = [player]

    rooms = []
    num_rooms = random.randint(3, 8)
    room_min_size = 5
    room_max_size = 10

    tries = 0
    while len(rooms) < num_rooms and tries < 60:
        tries += 1
        w = random.randint(room_min_size, room_max_size)
        h = random.randint(room_min_size, room_max_size)
        x = random.randint(0, game_map.width - w - 1)
        y = random.randint(0, game_map.height - h - 1)

        new_room = Rect(x, y, w, h)
        for other_room in rooms:
            if new_room.intersect(other_room):
                break
        else:
            create_room(game_map, new_room)
            if not rooms:
                player.x, player.y = new_room.center()
            else:
                prev_x, prev_y = rooms[-1].center()
                new_x, new_y = new_room.center()
                if random.randint(0, 1) == 1:
                    create_h_tunnel(game_map, prev_x, new_x, prev_y)
                    create_v_tunnel(game_map, prev_y, new_y, new_x)
                else:
                    create_v_tunnel(game_map, prev_y, new_y, prev_x)
                    create_h_tunnel(game_map, prev_x, new_x, new_y)
            rooms.append(new_room)

    if not rooms:
        room = Rect(2, 2, 8, 8)
        create_room(game_map, room)
        rooms.append(room)
        player.x, player.y = room.center()

    max_level = 5
    if level < max_level:
        stairs_room = rooms[-1]
        sx, sy = stairs_room.center()
        entities.append(Entity(sx, sy, ">", (200, 200, 200), "Stairs", type="stairs", revealed=True))
    else:
        artifact_room = rooms[-1]
        ax, ay = artifact_room.center()
        entities.append(Entity(ax, ay, "!", (255, 255, 0), "Lost Blade", type="item", effect="win", revealed=True))
        bx, by = _random_floor_position(rooms, entities)
        entities.append(
            Entity(
                bx,
                by,
                "B",
                (255, 80, 80),
                "Boss",
                type="enemy",
                hp=int(50 * difficulty_profile["boss_hp_mult"]),
                atk=8 + difficulty_profile["boss_atk_bonus"],
                def_=3,
                block_movement=True,
            )
        )

    enemy_count = random.randint(4 + min(level, 2), 6 + min(level, 3)) + difficulty_profile["enemy_count_bonus"]
    item_count = random.randint(3, 6) + difficulty_profile["item_count_bonus"]
    item_count = max(1, item_count)
    trap_count = random.randint(1, 2)

    for _ in range(enemy_count):
        x, y = _random_floor_position(rooms, entities)
        if random.random() < 0.65:
            goblin_hp = int((12 + max(0, (level - 1) * 2)) * difficulty_profile["enemy_hp_mult"])
            goblin_atk = 3 + max(0, (level - 1) // 2) + difficulty_profile["enemy_atk_bonus"]
            entities.append(
                Entity(
                    x,
                    y,
                    "g",
                    (80, 220, 80),
                    "Goblin",
                    type="enemy",
                    hp=max(8, goblin_hp),
                    atk=max(2, goblin_atk),
                    def_=0,
                    block_movement=True,
                )
            )
        else:
            skeleton_hp = int((18 + max(0, (level - 1) * 2)) * difficulty_profile["enemy_hp_mult"])
            skeleton_atk = 4 + max(0, (level - 1) // 2) + difficulty_profile["enemy_atk_bonus"]
            entities.append(
                Entity(
                    x,
                    y,
                    "s",
                    (210, 210, 210),
                    "Skeleton",
                    type="enemy",
                    hp=max(12, skeleton_hp),
                    atk=max(3, skeleton_atk),
                    def_=1,
                    block_movement=True,
                )
            )

    for _ in range(item_count):
        x, y = _random_floor_position(rooms, entities)
        roll = random.random()
        if roll < 0.5:
            entities.append(Entity(x, y, "%", (255, 255, 0), "Health Potion", type="item", effect="heal", value=20, revealed=True))
        elif roll < 0.8:
            entities.append(Entity(x, y, "/", (255, 100, 255), "Sword", type="item", effect="equip_weapon", value=3, revealed=True))
        else:
            entities.append(Entity(x, y, "[", (120, 180, 255), "Shield", type="item", effect="equip_shield", value=2, revealed=True))

    for _ in range(trap_count):
        x, y = _random_floor_position(rooms, entities)
        if random.random() < 0.5:
            trap_damage = max(3, int(10 * difficulty_profile["trap_damage_mult"]))
            entities.append(
                Entity(
                    x,
                    y,
                    "^",
                    (255, 40, 40),
                    "Spike Trap",
                    type="trap",
                    effect="spike",
                    damage=trap_damage,
                    hidden=True,
                    revealed=False,
                )
            )
        else:
            poison_damage = max(2, int(5 * difficulty_profile["trap_damage_mult"]))
            entities.append(
                Entity(
                    x,
                    y,
                    "^",
                    (80, 255, 80),
                    "Poison Trap",
                    type="trap",
                    effect="poison",
                    damage=poison_damage,
                    duration=3,
                    hidden=True,
                    revealed=False,
                )
            )

class Rect:
    # Hilfsklasse für rechteckige Räume.
    def __init__(self, x, y, w, h):
        self.x1 = x
        self.y1 = y
        self.x2 = x + w
        self.y2 = y + h
    
    def center(self):
        return (self.x1 + self.x2) // 2, (self.y1 + self.y2) // 2
    
    def intersect(self, other):
        return (self.x1 <= other.x2 and self.x2 >= other.x1 and
                self.y1 <= other.y2 and self.y2 >= other.y1)

def create_room(game_map, room):
    # Carvt den Innenbereich eines Raums begehbar.
    for x in range(room.x1 + 1, room.x2):
        for y in range(room.y1 + 1, room.y2):
            game_map.tiles[x][y].blocked = False
            game_map.tiles[x][y].block_sight = False

def create_h_tunnel(game_map, x1, x2, y):
    # Erzeugt einen horizontalen Korridor zwischen zwei x-Positionen.
    for x in range(min(x1, x2), max(x1, x2) + 1):
        game_map.tiles[x][y].blocked = False
        game_map.tiles[x][y].block_sight = False

def create_v_tunnel(game_map, y1, y2, x):
    # Erzeugt einen vertikalen Korridor zwischen zwei y-Positionen.
    for y in range(min(y1, y2), max(y1, y2) + 1):
        game_map.tiles[x][y].blocked = False
        game_map.tiles[x][y].block_sight = False


def _random_floor_position(rooms, entities):
    # Wählt eine freie Bodenposition innerhalb vorhandener Räume.
    while True:
        room = random.choice(rooms)
        x = random.randint(room.x1 + 1, room.x2 - 1)
        y = random.randint(room.y1 + 1, room.y2 - 1)
        if not any(entity.x == x and entity.y == y for entity in entities):
            return x, y