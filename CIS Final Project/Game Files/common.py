"""Shared settings and helpers used by every part of the game:
window size, colours, the folder for each part's images/music, fonts and the music player."""
import os
import re

import pygame

WIDTH, HEIGHT = 1280, 720
TITLE = "Rise Of The Dragon Slayer"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))   # the folder holding the code ("Game Files")
PROJECT_DIR = os.path.dirname(BASE_DIR)                  # the folder that holds "Game Files" and the asset folders
ASSET_ROOTS = [PROJECT_DIR, BASE_DIR]                    # asset folders are looked for here, then inside the code folder


GOLD = (255, 200, 80)
SHADOW = (20, 0, 30)
BTN_IDLE = (60, 30, 90)
BTN_HOVER = (120, 60, 160)
BTN_BORDER = (255, 170, 60)
TEXT = (255, 235, 200)



IMAGE_EXTS = (".webp", ".png", ".jpg", ".jpeg", ".bmp")
AUDIO_EXTS = (".wav", ".ogg", ".mp3")


def _norm(text):
    """'Menu Background', 'menu_background' and 'MENU-BACKGROUND' all become 'menubackground'."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _same_kind(ext):
    """The file types that can stand in for a file with extension `ext` (e.g. a .png for a .webp)."""
    ext = ext.lower()
    for family in (IMAGE_EXTS, AUDIO_EXTS):
        if ext in family:
            return family
    return (ext,)


def find_in(folders, name, fallback_any=False):
    """Path of `name` in the first of `folders` that has it.

    Forgiving about small naming differences: capital letters, spaces instead of underscores, a different
    image extension (Menu Background.png for Menu_Background.webp) or a " (1)" / "_1" added to the name.
    With fallback_any=True, any file of the same kind in the folder is used as a last resort.
    If nothing is found, the exact path is returned (so error messages show what was expected)."""
    stem, ext = os.path.splitext(name)
    kinds, want = _same_kind(ext), _norm(stem)
    for folder in folders:                       # 1) the exact name
        path = os.path.join(folder, name)
        if os.path.exists(path):
            return path
    for folder in folders:                       # 2) the same name written a little differently
        try:
            entries = sorted(os.listdir(folder))
        except OSError:
            continue
        for entry in entries:
            e_stem, e_ext = os.path.splitext(entry)
            if e_ext.lower() in kinds and _norm(e_stem).startswith(want):
                return os.path.join(folder, entry)
    if fallback_any:                             # 3) anything of the same kind
        for folder in folders:
            try:
                entries = sorted(os.listdir(folder))
            except OSError:
                continue
            for entry in entries:
                if os.path.splitext(entry)[1].lower() in kinds:
                    return os.path.join(folder, entry)
    return os.path.join(folders[0], name)


def asset_folders(*names):
    """Every place an asset folder could be: each name (newest name first) next to the "Game Files" folder,
    then inside it. Older names are still understood, and so are folders that only differ by capital
    letters, spaces or dashes (e.g. "Menu Background")."""
    folders = [os.path.join(root, name) for name in names for root in ASSET_ROOTS]
    for root in ASSET_ROOTS:
        try:
            entries = sorted(os.listdir(root))
        except OSError:
            continue
        for entry in entries:
            full = os.path.join(root, entry)
            if os.path.isdir(full) and full not in folders and any(_norm(entry) == _norm(n) for n in names):
                folders.append(full)
    return folders


def first_existing(folders):
    return next((f for f in folders if os.path.isdir(f)), folders[0])


# Each part of the game keeps its images / music in its own folder
MENU_FOLDERS = asset_folders("menu_background", "menu")                 # menu background image + menu music
DIALOGUE_FOLDERS = asset_folders("dialogue_background", "dialogue")     # dialogue background images
SPRITES_FOLDERS = asset_folders("sprites")                              # knight and dragon sprites
MAP_FOLDERS = asset_folders("map_journey_background", "map_journey")    # the map background image
BOSS_FOLDERS = asset_folders("boss_fight_assets", "boss_fight")         # boss fight images and roar
ENDING_FOLDERS = asset_folders("ending_assets")                        # princess, treasure room and victory music
SPRITES_DIR = first_existing(SPRITES_FOLDERS)

MUSIC_PATH = find_in(MENU_FOLDERS, "menu_music.wav", fallback_any=True)   # swap in your own .ogg/.mp3/.wav if you like
MUSIC_VOLUME = 0.5


def pick_font(size, bold=True):
    return pygame.font.SysFont("georgia,timesnewroman,serif", size, bold=bold)


class Audio:
    """The menu music and its mute switch (press M). One shared copy: `audio`."""

    def __init__(self):
        self.ok = False      # is music available / playing?
        self.muted = False

    def start(self):
        """Start looping menu music (also used to bring it back after the boss fight)."""
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.music.load(MUSIC_PATH)
            pygame.mixer.music.set_volume(0 if self.muted else MUSIC_VOLUME)
            pygame.mixer.music.play(loops=-1, fade_ms=2000)
            self.ok = True
        except (pygame.error, FileNotFoundError) as exc:
            print(f"Music disabled: {exc}")
            self.ok = False
        return self.ok

    def stop(self):
        if self.ok:
            pygame.mixer.music.stop()

    def toggle(self):
        """Mute / unmute (the M key)."""
        if self.ok:
            self.muted = not self.muted
            pygame.mixer.music.set_volume(0 if self.muted else MUSIC_VOLUME)

    def draw_hint(self, surface):
        if not self.ok:
            return
        label = "Music: OFF" if self.muted else "Music: ON"
        text = pick_font(22, bold=False).render(f"{label}  (press M)", True, TEXT)
        surface.blit(text, (20, HEIGHT - 36))


audio = Audio()
