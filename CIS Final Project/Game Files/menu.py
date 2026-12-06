"""The main menu: title, Play and Quit buttons."""
import sys

import pygame

from common import (WIDTH, HEIGHT, TITLE, MENU_FOLDERS, find_in, GOLD, SHADOW, BTN_IDLE, BTN_HOVER, BTN_BORDER, TEXT,
                    pick_font, audio)

BG_PATH = find_in(MENU_FOLDERS, "Menu_Background.webp", fallback_any=True)   # menu_background/Menu_Background.webp


def load_background():
    """Load the background, falling back to Pillow if SDL can't read WebP."""
    try:
        img = pygame.image.load(BG_PATH).convert()
    except pygame.error:
        from PIL import Image
        pil = Image.open(BG_PATH).convert("RGB")
        img = pygame.image.fromstring(pil.tobytes(), pil.size, "RGB").convert()
    return pygame.transform.smoothscale(img, (WIDTH, HEIGHT))


class Button:
    def __init__(self, label, center, size=(280, 70)):
        self.label = label
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center
        self.font = pick_font(40)

    def draw(self, surface, mouse_pos):
        hovered = self.rect.collidepoint(mouse_pos)
        pygame.draw.rect(surface, BTN_HOVER if hovered else BTN_IDLE, self.rect, border_radius=10)
        pygame.draw.rect(surface, BTN_BORDER, self.rect, width=3, border_radius=10)
        text = self.font.render(self.label, True, TEXT)
        surface.blit(text, text.get_rect(center=self.rect.center))

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))


def draw_title(surface):
    font = pick_font(84)
    shadow = font.render(TITLE, True, SHADOW)
    text = font.render(TITLE, True, GOLD)
    rect = text.get_rect(center=(WIDTH // 2, 190))
    surface.blit(shadow, rect.move(4, 4))
    surface.blit(text, rect)


def run_menu(screen, clock):
    """Shows the menu until Play is clicked (Quit closes the game)."""
    background = load_background()
    play_btn = Button("Play", (WIDTH // 2, 380))
    quit_btn = Button("Quit", (WIDTH // 2, 480))

    while True:
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                audio.toggle()
            if play_btn.clicked(event):
                return
            if quit_btn.clicked(event):
                pygame.quit()
                sys.exit()

        screen.blit(background, (0, 0))
        draw_title(screen)
        play_btn.draw(screen, mouse_pos)
        quit_btn.draw(screen, mouse_pos)
        audio.draw_hint(screen)
        pygame.display.flip()
        clock.tick(60)
