import numpy as np
import tcod


def _transparent_map(game_map):
    # Erstellt die Sichtblock-Maske für tcod-FOV.
    return np.array(
        [[not game_map.tiles[x][y].block_sight for y in range(game_map.height)] for x in range(game_map.width)],
        dtype=bool,
    )


def initialize_fov(game_map):
    # Initialisiert ein leeres Sichtfeld mit Kartenmaß.
    fov = np.zeros((game_map.width, game_map.height), dtype=bool)
    game_map.fov = fov
    return fov


def recompute_fov(_fov_data, x, y, radius, game_map):
    # Berechnet das Sichtfeld vom Spielerzentrum aus neu.
    if not (0 <= x < game_map.width and 0 <= y < game_map.height):
        game_map.fov = np.zeros((game_map.width, game_map.height), dtype=bool)
        return game_map.fov

    game_map.fov = tcod.map.compute_fov(
        _transparent_map(game_map),
        (x, y),
        radius=radius,
        light_walls=True,
    )
    return game_map.fov