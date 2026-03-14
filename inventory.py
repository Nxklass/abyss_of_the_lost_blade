class Inventory:
    # Verwaltet Inventarslots sowie aktuell ausgerüstete Items.
    def __init__(self, capacity):
        self.capacity = capacity
        self.items = []
        self.equipped_weapon = None
        self.equipped_shield = None
    
    def add_item(self, item):
        if len(self.items) < self.capacity:
            self.items.append(item)
            return True
        return False

def use_item(player, item, inventory, current_level):
    # Wendet Itemeffekte an und liefert UI-Rückmeldungen.
    max_hp = 50
    message = ""
    score_delta = 0
    win = False

    if item.effect == "heal":
        player.hp = min(max_hp, player.hp + item.value)
        message = f"{item.name} benutzt (+{item.value} HP)."
        inventory.items.remove(item)
    elif item.effect == "equip_weapon":
        if item.name == "Sword":
            if inventory.equipped_weapon:
                player.atk -= inventory.equipped_weapon.value
                if len(inventory.items) < inventory.capacity:
                    inventory.items.append(inventory.equipped_weapon)
            inventory.equipped_weapon = item
            player.atk += item.value
            inventory.items.remove(item)
            message = f"Schwert ausgerüstet (+{item.value} ATK)."
    elif item.effect == "equip_shield":
        if item.name == "Shield":
            if inventory.equipped_shield:
                player.def_ -= inventory.equipped_shield.value
                if len(inventory.items) < inventory.capacity:
                    inventory.items.append(inventory.equipped_shield)
            inventory.equipped_shield = item
            player.def_ += item.value
            inventory.items.remove(item)
            message = f"Schild ausgerüstet (+{item.value} DEF)."
    elif item.effect == "win":
        inventory.items.remove(item)
        win = True
        message = "Du hast die Lost Blade an dich genommen!"

    return message, score_delta, win