"""The dragon's roar: loading the sound file, playing it, and the on-screen roar effects
(the dragon swelling and trembling, sound-wave rings, "ROOOAAAR!" text, shaking screen).

menu.py uses this for the roar before the boss fight and for the dragon's final roar.
The sound is boss_fight_assets/Dragon_Roar.wav (any .wav / .ogg / .mp3 with "roar" in its name also works).
"""
import math
import os
import random
from functools import lru_cache

import pygame

ROAR_FILENAME = "Dragon_Roar.wav"
DEFAULT_LENGTH = 2.6   # seconds the roar effects last if the sound can't be loaded
MIN_LENGTH = 1.5       # the effects never run shorter / longer than this, whatever the file's length
MAX_LENGTH = 4.5
TAIL_TRIM = 0.4        # sound files end in a quiet tail: the effects finish this much before the sound does
SCREEN_SHAKE = 6       # pixels the whole screen trembles during a roar


@lru_cache(maxsize=None)
def _font(size):
    return pygame.font.SysFont("georgia,timesnewroman,serif", size, bold=True)


def find_roar_file(folders):
    """Dragon_Roar.wav if it's there, otherwise any sound file with "roar" in its name.
    `folders` is one folder or a list of folders to look in, in order."""
    if isinstance(folders, str):
        folders = [folders]
    for folder in folders:
        exact = os.path.join(folder, ROAR_FILENAME)
        if os.path.exists(exact):
            return exact
        try:
            names = sorted(os.listdir(folder))
        except OSError:
            continue
        for name in names:
            if "roar" in name.lower() and name.lower().endswith((".wav", ".ogg", ".mp3")):
                return os.path.join(folder, name)
    return None


class DragonRoar:
    def __init__(self, folders):
        self.sound = None
        self.music = False            # True when the file could only be loaded as streamed music (e.g. mp3)
        self.length = DEFAULT_LENGTH  # how long the roar effects last
        self.path = find_roar_file(folders)
        if self.path is None:
            print(f"No roar sound found (expected {ROAR_FILENAME} in the boss assets folder); the roar will be silent.")
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
        except pygame.error as exc:
            print(f"Roar sound disabled (no audio device): {exc}")
            return
        try:
            self.sound = pygame.mixer.Sound(self.path)
            self.length = max(MIN_LENGTH, min(MAX_LENGTH, self.sound.get_length() - TAIL_TRIM))
        except pygame.error:
            try:                      # some formats only load as streamed music
                pygame.mixer.music.load(self.path)
                self.music = True
            except pygame.error as exc:
                print(f"Couldn't load roar sound {os.path.basename(self.path)}: {exc}")

    def play(self):
        """Play the roar. It always plays, even when the menu music is muted (M key): muting only
        affects the music."""
        if self.sound:
            self.sound.play()
        elif self.music:
            pygame.mixer.music.set_volume(1.0)   # the mute switch sets the music volume to 0, so undo that for the roar
            pygame.mixer.music.play()

    # ------------------------------------------------------------------ roar effects
    def tremble(self, roar_t):
        """How the dragon looks while roaring: (scale, x shake, y shake)."""
        return (1.05 + 0.025 * math.sin(roar_t * 16), random.uniform(-7, 7), random.uniform(-5, 5))

    def screen_shake(self):
        return SCREEN_SHAKE

    def draw_effects(self, surface, roar_t, mouth, text_pos):
        """Sound-wave rings from the dragon's mouth and the ROOOAAAR! text."""
        mx, my = mouth
        for n in range(int(roar_t / 0.4) + 1):
            age = roar_t - n * 0.4
            if 0 <= age < 1.2:
                r = int(30 + age * 380)
                ring = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
                pygame.draw.circle(ring, (255, 220, 160, int(180 * (1 - age / 1.2))), (r + 4, r + 4), r, width=5)
                surface.blit(ring, ring.get_rect(center=(mx, my)))

        fade = 1.0 if roar_t < self.length - 0.6 else max(0.0, (self.length - roar_t) / 0.6)
        font = _font(60 + 8 * round(min(1.0, roar_t / 0.25) * 8))   # the text swells in
        center = (text_pos[0] + random.randint(-4, 4), text_pos[1] + random.randint(-4, 4))
        for color, edge in (((40, 5, 5), 3), ((255, 150, 40), 0)):
            txt = font.render("ROOOAAAAR!", True, color)
            txt.set_alpha(int(255 * fade))
            rect = txt.get_rect(center=center)
            if edge:
                for dx, dy in ((-edge, 0), (edge, 0), (0, -edge), (0, edge), (edge, edge), (-edge, -edge)):
                    surface.blit(txt, rect.move(dx, dy))
            else:
                surface.blit(txt, rect)
