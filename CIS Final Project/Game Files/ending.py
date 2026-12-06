"""The ending: after the dragon is defeated the knight finds the princess in the treasure room, she thanks
him, and a victory menu (RETURN / QUIT) appears while the victory music plays once."""
import os
import sys

import pygame

from common import (WIDTH, HEIGHT, ENDING_FOLDERS, IMAGE_EXTS, AUDIO_EXTS, GOLD, TEXT, audio)
from dialogue import crossfade, load_framed, play_dialogue
from boss_fight import MenuButton, KNIGHT_SPRITE_PATH, KNIGHT_SPRITE_FACES, draw_text_outlined, cached_font


def find_by_keyword(keywords, extensions, default):
    """The file in ending_assets whose name contains one of `keywords` (so Princess.jpeg is the princess, and
    a download name like "1795..._Princess.jpeg" still works). `default` is the path reported if nothing matches."""
    for folder in ENDING_FOLDERS:
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            continue
        for name in names:
            low = name.lower()
            if low.endswith(extensions) and any(k in low for k in keywords):
                return os.path.join(folder, name)
    return os.path.join(ENDING_FOLDERS[0], default)


PRINCESS_PATH = find_by_keyword(("princess",), IMAGE_EXTS, "Princess.jpeg")
ROOM_PATH = find_by_keyword(("tressure", "treasure"), IMAGE_EXTS, "tressure_room_background.jpg")
VICTORY_MUSIC_PATH = find_by_keyword(("victory",), AUDIO_EXTS, "victory_music.mp3")

VICTORY_VOLUME = 0.7
KNIGHT_HEIGHT = 135           # on-screen size of the knight and princess in this scene
PRINCESS_HEIGHT = 120
KNIGHT_FEET = (585, 452)      # where each stands (feet), on the stone floor above the dialogue box
PRINCESS_FEET = (705, 452)

ENDING_DIALOGUE = [
    ("Narrator", "With the dragon defeated, the knight made his way through its hoard of gold to the princess."),
    ("Princess Elara", "Sir Aldric! You came for me. I heard the dragon's roars all night, but I never stopped believing someone would come."),
    ("Sir Aldric", "Are you hurt, Your Highness?"),
    ("Princess Elara", "Not at all, thanks to you. Thank you for rescuing me, and for saving my kingdom. I will never forget your courage."),
    ("Sir Aldric", "It was my duty, and my honor. Come, your father is waiting for you."),
    ("Princess Elara", "Then let's go home. The whole kingdom will sing of the Dragon Slayer!"),
]


def load_princess():
    """Princess.jpeg has a white backdrop: make the white that touches the border transparent
    (white inside her eyes and dress outline stays), then scale her up."""
    img = pygame.image.load(PRINCESS_PATH).convert_alpha()
    w, h = img.get_size()
    white = pygame.mask.from_threshold(img, (255, 255, 255, 255), (45, 45, 45, 255))
    backdrop = pygame.mask.Mask((w, h))
    for comp in white.connected_components():
        r = comp.get_bounding_rects()[0]
        if r.left == 0 or r.top == 0 or r.right == w or r.bottom == h:
            backdrop.draw(comp, (0, 0))
    backdrop.invert()
    img = backdrop.to_surface(setsurface=img, unsetcolor=(0, 0, 0, 0))
    img = img.subsurface(img.get_bounding_rect()).copy()
    return pygame.transform.scale(img, (round(img.get_width() * PRINCESS_HEIGHT / img.get_height()), PRINCESS_HEIGHT))


def load_knight():
    """The knight, trimmed so his boots touch the ground, turned to face the princess (on his right)."""
    img = pygame.image.load(KNIGHT_SPRITE_PATH).convert_alpha()
    img = img.subsurface(img.get_bounding_rect()).copy()
    img = pygame.transform.smoothscale(img, (round(img.get_width() * KNIGHT_HEIGHT / img.get_height()), KNIGHT_HEIGHT))
    return pygame.transform.flip(img, True, False) if KNIGHT_SPRITE_FACES == "left" else img


def build_scene():
    """The treasure room with the knight and the princess standing in it."""
    corner = pygame.image.load(ROOM_PATH).get_at((2, 2))[:3]             # the room's dark border colour
    scene = load_framed(ROOM_PATH, HEIGHT, feather=40, fill=corner)      # whole room on screen, edges blended
    knight, princess = load_knight(), load_princess()
    scene.blit(knight, knight.get_rect(midbottom=KNIGHT_FEET))
    scene.blit(princess, princess.get_rect(midbottom=PRINCESS_FEET))
    return scene


def play_victory_music():
    """The victory music plays once (no looping)."""
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        pygame.mixer.music.load(VICTORY_MUSIC_PATH)
        pygame.mixer.music.set_volume(0 if audio.muted else VICTORY_VOLUME)
        pygame.mixer.music.play(0)
    except (pygame.error, FileNotFoundError) as exc:
        print(f"Victory music disabled: {exc}")


def victory_menu(screen, clock, scene):
    """VICTORY! with RETURN and QUIT buttons. Returns when RETURN is clicked; QUIT closes the game."""
    return_btn = MenuButton("RETURN", (WIDTH // 2, 410))
    quit_btn = MenuButton("QUIT", (WIDTH // 2, 500))
    dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dim.fill((0, 0, 0, 170))
    play_victory_music()

    t = 0.0
    while True:
        t += clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if return_btn.rect.collidepoint(event.pos):
                    pygame.mixer.music.stop()
                    return
                if quit_btn.rect.collidepoint(event.pos):
                    pygame.quit()
                    sys.exit()

        screen.blit(scene, (0, 0))
        screen.blit(dim, (0, 0))
        draw_text_outlined(screen, cached_font(110), "VICTORY!", GOLD, (WIDTH // 2, 190), width=4)
        draw_text_outlined(screen, cached_font(30), "The dragon is slain and the princess is safe.", TEXT,
                           (WIDTH // 2, 295), width=2)
        mouse = pygame.mouse.get_pos()
        return_btn.draw(screen, mouse)
        quit_btn.draw(screen, mouse)
        pygame.display.flip()


def run_ending(screen, clock):
    """Treasure room scene -> the princess thanks the knight -> victory menu. Returns when RETURN is clicked.
    (ESC skips the princess's speech.)"""
    scene = build_scene()
    screen.fill((0, 0, 0))
    crossfade(screen, clock, scene, duration=1.2)
    play_dialogue(screen, clock, scene, ENDING_DIALOGUE)
    victory_menu(screen, clock, scene)
