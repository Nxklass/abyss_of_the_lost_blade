# Abyss of the Lost Blade

A small turn-based dungeon crawler built with **Python**, **Pygame**, **NumPy**, and **tcod**.

The project was created as a practice game to explore procedural dungeon generation, field-of-view systems, turn-based combat, inventory handling, and simple roguelike progression.

## Features

- turn-based grid-based movement
- procedurally generated dungeon floors
- fog of war / field-of-view system
- multiple difficulty levels
- melee combat against enemies
- inventory with usable and equipable items
- hidden traps and poison effects
- multi-floor progression with healing between levels
- final boss encounter and win condition
- local highscore saving

## Tech Stack

- Python
- Pygame
- NumPy
- tcod

## Gameplay Overview

You descend through a dungeon in search of the **Lost Blade**.

On each floor you explore rooms and corridors, fight enemies, collect items, avoid traps, and move deeper into the abyss. On the final level, you must defeat the dungeon's last challenge and claim the blade.

## Controls

- `W`, `A`, `S`, `D` or arrow keys — move
- hold movement keys — continuous movement
- `E` — pick up item
- `I` — open inventory
- `G` — use stairs
- `ESC` — quit game / leave selection screen

## Difficulty Modes

The game includes three difficulty settings:

- **Easy** — more forgiving, more loot
- **Normal** — balanced default mode
- **Hard** — more enemies and tougher combat

Difficulty affects player stats, enemy strength, trap damage, healing between levels, and score multiplier.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/abyss-of-the-lost-blade.git
cd abyss-of-the-lost-blade
