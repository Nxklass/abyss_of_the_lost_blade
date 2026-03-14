from dataclasses import dataclass


@dataclass
class Entity:
    # Einheitliches Datenmodell für Spieler, Gegner, Items und Trigger-Objekte.
    x: int
    y: int
    char: str
    color: tuple[int, int, int]
    name: str
    type: str = "enemy"
    hp: int = 0
    atk: int = 0
    def_: int = 0
    effect: str | None = None
    value: int = 0
    damage: int = 0
    duration: int = 0
    block_movement: bool = False
    hidden: bool = False
    revealed: bool = True
    image: object | None = None

    def move(self, dx: int, dy: int) -> None:
        self.x += dx
        self.y += dy

    def distance_to(self, other: "Entity") -> int:
        return abs(self.x - other.x) + abs(self.y - other.y)


def get_entity_at_location(entities: list[Entity], x: int, y: int, allowed_types: tuple[str, ...] | None = None) -> Entity | None:
    # Liefert die erste passende Entity auf einer Position.
    for entity in entities:
        if entity.x == x and entity.y == y:
            if allowed_types is None or entity.type in allowed_types:
                return entity
    return None


def get_blocking_entity(entities: list[Entity], x: int, y: int) -> Entity | None:
    # Liefert eine Entity, die Bewegung auf dem Ziel-Feld blockiert.
    for entity in entities:
        if entity.x == x and entity.y == y and entity.block_movement:
            return entity
    return None