"""Rise of the Dragon Slayer -- run this file to play:  python main.py

    menu.py          title screen (Play / Quit)
    dialogue.py      story dialogue: the dragon attacks, the knight accepts the quest
    map_journey.py   the knight travels to the dragon's lair
    boss_fight.py    the dragon fight (uses dragon_roar.py for the roars)
    ending.py        after the dragon falls: the princess thanks the knight, then the victory menu

    common.py        settings, colours, folders and the music player shared by all of them

After the boss fight the game returns to the menu, so you can play again.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:          # make sure Python looks next to this file, whatever program you run it from
    sys.path.insert(0, HERE)

# Every code file the game needs. They must all sit in the same folder as main.py, spelled exactly like this.
CODE_FILES = ["common.py", "menu.py", "dialogue.py", "map_journey.py", "boss_fight.py", "dragon_roar.py", "ending.py"]


def check_code_files():
    """Stop with a clear message if a code file is missing or named differently (e.g. Common.py)."""
    present = os.listdir(HERE)
    problems = []
    for name in CODE_FILES:
        if name in present:
            continue
        lookalike = next((p for p in present if p.lower() == name.lower()), None)
        if lookalike:
            problems.append(f"  '{lookalike}' must be renamed to '{name}' (the name has to match exactly)")
        else:
            problems.append(f"  '{name}' is missing")
    if problems:
        sys.exit("\nCan't start: the game's code files aren't all in the same folder as main.py:\n\n"
                 + "\n".join(problems) + f"\n\nFolder checked: {HERE}\n")


check_code_files()

import pygame

import boss_fight
import common
import dialogue
import ending
import map_journey
import menu
from common import WIDTH, HEIGHT, TITLE, audio
from dragon_roar import find_roar_file


def check_assets():
    """Make sure every image the game needs is there before opening the window, and say exactly
    which file is missing if not (instead of crashing in the middle of the game)."""
    required = {
        "menu":         [menu.BG_PATH],
        "dialogue":     [dialogue.DRAGON_PATH, dialogue.BLACK_PATH, dialogue.KNIGHT_PATH],
        "map journey":  [map_journey.MAP_PATH, map_journey.SPRITE_PATH],
        "boss fight":   [boss_fight.BOSS_BG_PATH, boss_fight.FIREBALL_PATH, boss_fight.FIGHT_BUTTON_PATH,
                         boss_fight.SLASH_GIF_PATH, boss_fight.DRAGON_SPRITE_PATH, boss_fight.KNIGHT_SPRITE_PATH],
        "ending":       [ending.PRINCESS_PATH, ending.ROOM_PATH],
    }
    missing = [(part, path) for part, paths in required.items() for path in paths if not os.path.exists(path)]
    if missing:
        lines = ["", "Can't start: some game files are missing.", ""]
        for part, path in missing:
            lines.append(f"  [{part}] {os.path.relpath(path, common.PROJECT_DIR)}")
            folder = os.path.dirname(path)
            if os.path.isdir(folder):
                found = [f for f in sorted(os.listdir(folder)) if not f.startswith(".")]
                lines.append(f"      that folder exists, but it contains: {', '.join(found) if found else 'nothing'}")
            else:
                lines.append(f"      the folder '{os.path.basename(folder)}' wasn't found")
        lines += ["", "Put the image / sound folders next to the 'Game Files' folder:", f"  {common.PROJECT_DIR}", ""]
        sys.exit("\n".join(lines))

    # these are optional: the game still runs without them
    if not os.path.exists(common.MUSIC_PATH):
        print("Note: menu music not found, the menu will be silent.")
    if not os.path.exists(ending.VICTORY_MUSIC_PATH):
        print("Note: victory music not found, the victory menu will be silent.")
    if find_roar_file(common.BOSS_FOLDERS) is None:
        print("Note: Dragon_Roar.wav not found, the roars will be silent.")


def play_story(screen, clock):
    """Dialogue (2 scenes) -> map journey -> boss fight -> (if you win) the ending.

    ESC skips the scene that is showing and moves on to the next one: dragon-attack dialogue -> knight
    dialogue -> map journey -> boss fight."""
    dialogue.run_dialogue(screen, clock)
    map_journey.run_map_journey(screen, clock)

    audio.stop()                                      # the menu music stops for the boss fight
    screen.fill((0, 0, 0))
    pygame.display.flip()
    if boss_fight.run_boss_fight(screen, clock) == "victory":   # the dragon was defeated (not ESC)
        ending.run_ending(screen, clock)                         # princess scene, then the victory menu


def main():
    check_assets()

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()
    audio.start()

    while True:
        menu.run_menu(screen, clock)                  # returns when Play is clicked (Quit closes the game)
        play_story(screen, clock)
        audio.start()                                 # back at the menu: bring the menu music back


if __name__ == "__main__":
    main()
