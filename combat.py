def calculate_damage(attacker_atk: int, defender_def: int) -> int:
    # Basisschaden mit Mindestwert 1.
    return max(1, attacker_atk - defender_def)


def handle_combat(attacker, target) -> int:
    # Führt einen Angriff aus und reduziert die HP des Ziels.
    damage = calculate_damage(attacker.atk, target.def_)
    target.hp -= damage
    return damage