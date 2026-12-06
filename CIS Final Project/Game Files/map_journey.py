"""The map journey: the knight travels across the map to the dragon's lair (10 seconds)."""
import math
import os
import sys

import pygame

from common import WIDTH, HEIGHT, MAP_FOLDERS, SPRITES_DIR, find_in, GOLD, TEXT, pick_font, audio

MAP_PATH = find_in(MAP_FOLDERS, "Adventure_Map_clean.png")   # map_journey_background/
SPRITE_PATH = os.path.join(SPRITES_DIR, "Knight_Sprite.png")
MAP_SIZE = (1022, 595)  # size of the original map artwork (waypoints below use these coordinates)
# Route from the castle (right) to the dragon's lair in the volcano (left)
MAP_ROUTE = [(915, 250), (850, 262), (780, 262), (700, 256), (640, 262),
             (580, 262), (500, 262), (440, 252), (370, 234)]
MAP_FADE_IN = 1.0
MAP_TRAVEL = 8.0
MAP_FADE_OUT = 1.0  # fade + travel + fade = 10 seconds total


def chaikin(points, rounds=3):
    """Round off the corners of a polyline so the knight walks a smooth curve."""
    for _ in range(rounds):
        out = [points[0]]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            out.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            out.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        out.append(points[-1])
        points = out
    return points


class Route:
    def __init__(self, points):
        self.points = points
        self.cum = [0.0]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            self.cum.append(self.cum[-1] + math.hypot(x1 - x0, y1 - y0))
        self.length = self.cum[-1]

    def at(self, dist):
        dist = max(0.0, min(self.length, dist))
        for i in range(1, len(self.cum)):
            if dist <= self.cum[i]:
                seg = self.cum[i] - self.cum[i - 1] or 1
                f = (dist - self.cum[i - 1]) / seg
                (x0, y0), (x1, y1) = self.points[i - 1], self.points[i]
                return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
        return self.points[-1]


def run_map_journey(screen, clock):
    """10-second map scene: fade in, the knight travels steadily to the lair, fade out.
    Returns True if the player pressed ESC to skip it."""
    map_img = pygame.image.load(MAP_PATH).convert()
    scale = max(WIDTH / MAP_SIZE[0], HEIGHT / MAP_SIZE[1])
    size = (round(MAP_SIZE[0] * scale), round(MAP_SIZE[1] * scale))
    map_img = pygame.transform.scale(map_img, size)  # nearest-neighbour keeps the pixel art crisp
    off_x, off_y = (WIDTH - size[0]) // 2, (HEIGHT - size[1]) // 2

    sprite = pygame.image.load(SPRITE_PATH).convert_alpha()
    sh = 62
    sprite = pygame.transform.smoothscale(sprite, (round(sprite.get_width() * sh / sprite.get_height()), sh))

    pts = [(x * scale + off_x, y * scale + off_y) for x, y in chaikin(MAP_ROUTE)]
    route = Route(pts)
    lair = pts[-1]

    title_font = pick_font(44)
    sub_font = pick_font(24, bold=False)
    fade = pygame.Surface((WIDTH, HEIGHT))
    fade.fill((0, 0, 0))

    total = MAP_FADE_IN + MAP_TRAVEL + MAP_FADE_OUT
    t = 0.0
    while t < total:
        dt = min(clock.tick(60) / 1000, 0.1)
        t += dt
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return True
                if event.key == pygame.K_m:
                    audio.toggle()

        progress = max(0.0, min(1.0, (t - MAP_FADE_IN) / MAP_TRAVEL))  # constant speed = steady march
        dist = progress * route.length
        kx, ky = route.at(dist)

        screen.blit(map_img, (off_x, off_y))

        # pulsing marker over the dragon's lair
        pulse = (math.sin(t * 4) + 1) / 2
        pygame.draw.circle(screen, (255, 60, 40), (int(lair[0]), int(lair[1])), int(14 + 6 * pulse), width=3)
        pygame.draw.circle(screen, (255, 200, 80), (int(lair[0]), int(lair[1])), 5)

        # dotted trail behind the knight
        d = 0.0
        while d < dist:
            x, y = route.at(d)
            pygame.draw.circle(screen, (40, 20, 10), (int(x), int(y)), 5)
            pygame.draw.circle(screen, (255, 230, 140), (int(x), int(y)), 3)
            d += 18

        # knight: feet on the path, little hop while walking
        bob = abs(math.sin(t * 9)) * 6 if 0 < progress < 1 else 0
        shadow = pygame.Surface((34, 12), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 110), shadow.get_rect())
        screen.blit(shadow, (kx - 17, ky - 6))
        screen.blit(sprite, sprite.get_rect(midbottom=(kx, ky - bob)))

        # title banner
        banner = pygame.Surface((WIDTH, 96), pygame.SRCALPHA)
        banner.fill((10, 5, 20, 170))
        screen.blit(banner, (0, 0))
        head = title_font.render("The Road to the Dragon's Lair", True, GOLD)
        screen.blit(head, head.get_rect(center=(WIDTH // 2, 36)))
        sub = sub_font.render("Sir Aldric rides for the Ashen Peaks...", True, TEXT)
        screen.blit(sub, sub.get_rect(center=(WIDTH // 2, 74)))
        audio.draw_hint(screen)

        # fade from / to black
        if t < MAP_FADE_IN:
            alpha = 255 * (1 - t / MAP_FADE_IN)
        elif t > MAP_FADE_IN + MAP_TRAVEL:
            alpha = 255 * (t - MAP_FADE_IN - MAP_TRAVEL) / MAP_FADE_OUT
        else:
            alpha = 0
        if alpha > 0:
            fade.set_alpha(min(255, int(alpha)))
            screen.blit(fade, (0, 0))
        pygame.display.flip()
    return False
