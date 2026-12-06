"""The story dialogue: the dragon attacks the kingdom, then the knight accepts the quest."""
import sys

import pygame

from common import (WIDTH, HEIGHT, DIALOGUE_FOLDERS, find_in, GOLD, BTN_BORDER, TEXT, pick_font, audio)

DRAGON_PATH = find_in(DIALOGUE_FOLDERS, "Dragon_Attack.jpg")
BLACK_PATH = find_in(DIALOGUE_FOLDERS, "Black_Background.jpg")

# (speaker, line) -- edit these to change the story
DIALOGUE = [
    ("Narrator", "For a thousand years, the kingdom of Valdoria knew peace beneath the golden light of the setting sun."),
    ("Narrator", "But on this evening, the bells of the watchtower rang out in warning."),
    ("Villager", "Dragon! A dragon is coming! Run for your lives!"),
    ("Narrator", "The beast tore across the sky, its blue fire turning rooftops to ash and the streets to chaos."),
    ("Narrator", "The royal guard stood no chance. Arrows broke against its scales like rain against stone."),
    ("Narrator", "Then the dragon descended upon the castle, seized Princess Elara, and vanished into the mountains."),
    ("Dragon", "Let your kingdom weep. She is mine now."),
    ("Narrator", "Her lair lies deep within the Ashen Peaks, where no knight has ever returned."),
    ("The King", "Is there no one left who can save my daughter?"),
    ("Narrator", "Somewhere in the smoking ruins, a lone figure took up a sword. The Dragon Slayer would rise."),
]

KNIGHT_PATH = find_in(DIALOGUE_FOLDERS, "Knight.jpg")

KNIGHT_DIALOGUE = [
    ("Narrator", "In the ruined hall of the castle, one knight remained standing amid the ashes."),
    ("Narrator", "Sir Aldric had sworn an oath to protect the royal family. Tonight, that oath had been broken."),
    ("The King", "Sir Aldric... the dragon's lair lies in the Ashen Peaks. No one has ever returned from there. I cannot ask this of you."),
    ("Sir Aldric", "You need not ask, Your Majesty. I will bring the princess home."),
    ("The King", "Its fire melts steel like wax. You will be walking to your death."),
    ("Sir Aldric", "Then I will meet it with sword and shield, and with every breath I have left."),
    ("Narrator", "He sheathed his blade, turned his back on the burning city, and set out toward the mountains."),
    ("Narrator", "Thus began the rise of the Dragon Slayer."),
]

SPEAKER_COLORS = {
    "Princess Elara": (255, 160, 200),
    "Sir Aldric": (190, 205, 225),
    "Narrator": (255, 200, 80),
    "Villager": (140, 220, 140),
    "Dragon": (120, 200, 255),
    "The King": (230, 160, 255),
}
TYPE_SPEED = 45  # characters per second


def load_cover(path):
    """Load an image and scale it to fill the window (cropping the overflow)."""
    img = pygame.image.load(path).convert()
    scale = max(WIDTH / img.get_width(), HEIGHT / img.get_height())
    size = (round(img.get_width() * scale), round(img.get_height() * scale))
    img = pygame.transform.smoothscale(img, size)
    return img.subsurface(((size[0] - WIDTH) // 2, (size[1] - HEIGHT) // 2, WIDTH, HEIGHT)).copy()


def wrap_text(text, font, max_width):
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if font.size(trial)[0] <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def crossfade(screen, clock, target, duration=1.2):
    """Fade from whatever is on screen to `target`. Returns False if the player quit."""
    snapshot = screen.copy()
    elapsed = 0.0
    while elapsed < duration:
        dt = clock.tick(60) / 1000
        elapsed += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
        screen.blit(snapshot, (0, 0))
        target.set_alpha(min(255, int(255 * elapsed / duration)))
        screen.blit(target, (0, 0))
        pygame.display.flip()
    target.set_alpha(255)
    screen.blit(target, (0, 0))
    pygame.display.flip()


def hold(clock, seconds):
    elapsed = 0.0
    while elapsed < seconds:
        elapsed += clock.tick(60) / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()


def draw_dialogue_box(screen, speaker, lines, finished, ticks):
    box = pygame.Rect(60, HEIGHT - 255, WIDTH - 120, 200)
    panel = pygame.Surface(box.size, pygame.SRCALPHA)
    pygame.draw.rect(panel, (15, 8, 25, 215), panel.get_rect(), border_radius=14)
    screen.blit(panel, box.topleft)
    pygame.draw.rect(screen, BTN_BORDER, box, width=3, border_radius=14)

    # speaker name tag
    name_font = pick_font(30)
    color = SPEAKER_COLORS.get(speaker, GOLD)
    name = name_font.render(speaker, True, color)
    tag = pygame.Rect(box.x + 24, box.y - 20, name.get_width() + 36, 40)
    pygame.draw.rect(screen, (40, 20, 65), tag, border_radius=8)
    pygame.draw.rect(screen, color, tag, width=2, border_radius=8)
    screen.blit(name, name.get_rect(center=tag.center))

    body_font = pick_font(32, bold=False)
    for i, line in enumerate(lines):
        screen.blit(body_font.render(line, True, TEXT), (box.x + 32, box.y + 36 + i * 42))

    if finished and (ticks // 450) % 2 == 0:  # blinking "next" arrow
        x, y = box.right - 44, box.bottom - 34
        pygame.draw.polygon(screen, GOLD, [(x, y), (x + 22, y), (x + 11, y + 14)])

    hint_font = pick_font(20, bold=False)
    msg = "Click / Space: continue    ESC: skip scene"
    hint = hint_font.render(msg, True, (255, 245, 225))
    shadow = hint_font.render(msg, True, (40, 15, 10))
    pos = (WIDTH - hint.get_width() - 20, 14)
    screen.blit(shadow, (pos[0] + 2, pos[1] + 2))
    screen.blit(hint, pos)


def load_framed(path, height=560, feather=70, fill=(3, 3, 15)):
    """Square/portrait art: scale to `height`, center it on a dark backdrop and feather its edges
    so it blends in instead of showing a hard box."""
    img = pygame.image.load(path).convert_alpha()
    w = round(img.get_width() * height / img.get_height())
    img = pygame.transform.smoothscale(img, (w, height))
    mask = pygame.Surface((w, height), pygame.SRCALPHA)
    mask.fill((255, 255, 255, 255))
    for i in range(feather):
        alpha = int(255 * (i / feather) ** 1.5)
        pygame.draw.rect(mask, (255, 255, 255, alpha), (i, i, w - 2 * i, height - 2 * i), width=1)
    img.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    scene = pygame.Surface((WIDTH, HEIGHT))
    scene.fill(fill)
    scene.blit(img, ((WIDTH - w) // 2, 0))
    return scene


def play_dialogue(screen, clock, scene, lines):
    """Show `lines` over `scene`. Returns True if the player pressed ESC to skip this scene."""
    body_font = pick_font(32, bold=False)
    text_width = WIDTH - 120 - 64

    for speaker, line in lines:
        wrapped = wrap_text(line, body_font, text_width)
        full_text = " ".join(wrapped)
        typed = 0.0
        while True:
            dt = clock.tick(60) / 1000
            finished = int(typed) >= len(full_text)
            advance = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return True
                    if event.key == pygame.K_m:
                        audio.toggle()
                    elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                        advance = True
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    advance = True
            if advance:
                if finished:
                    break
                typed = len(full_text)  # first click finishes the line instantly
            typed = min(len(full_text), typed + TYPE_SPEED * dt)

            remaining = int(typed)
            visible = []
            for w in wrapped:
                visible.append(w[:remaining])
                remaining = max(0, remaining - len(w) - 1)

            screen.blit(scene, (0, 0))
            draw_dialogue_box(screen, speaker, visible, int(typed) >= len(full_text), pygame.time.get_ticks())
            audio.draw_hint(screen)
            pygame.display.flip()
    return False


def run_dialogue(screen, clock):
    """Menu -> black -> dragon attack scene -> black -> knight scene -> black.
    Each press of ESC skips just the scene that is showing and moves on to the next one."""
    black = load_cover(BLACK_PATH)
    dragon = load_cover(DRAGON_PATH)
    knight = load_framed(KNIGHT_PATH)

    crossfade(screen, clock, black, duration=1.0)  # menu -> black
    hold(clock, 1.0)

    for scene, lines in ((dragon, DIALOGUE), (knight, KNIGHT_DIALOGUE)):
        crossfade(screen, clock, scene, duration=1.5)
        if play_dialogue(screen, clock, scene, lines):
            crossfade(screen, clock, black, duration=0.6)   # ESC: skip this scene, on to the next
            continue
        crossfade(screen, clock, black, duration=1.5)
        hold(clock, 0.8)
