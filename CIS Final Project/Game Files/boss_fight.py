"""The boss fight: knight vs. dragon (movement, fireballs, FIGHT button, slashes, roars, death screen)."""
import math
import os
import random
import sys
from functools import lru_cache

import pygame

from common import (WIDTH, HEIGHT, BOSS_FOLDERS, SPRITES_DIR, find_in, GOLD, BTN_IDLE, BTN_HOVER, BTN_BORDER, TEXT,
                    pick_font)
from dragon_roar import DragonRoar   # the dragon roar sound + effects live in dragon_roar.py

BOSS_BG_PATH = find_in(BOSS_FOLDERS, "Boss_Fight_Room_Background.jpg")   # boss_fight_assets/
DRAGON_SPRITE_PATH = os.path.join(SPRITES_DIR, "Dragon_Sprite.png")
KNIGHT_SPRITE_PATH = os.path.join(SPRITES_DIR, "Knight_Sprite.png")
DRAGON_WIDTH = 400       # on-screen width of the dragon
DRAGON_LEFT = 820        # left edge of the dragon
FEET_Y = 712             # the dragon's feet rest here
KNIGHT_HEIGHT = 105      # on-screen height of the knight (boots to helmet)
KNIGHT_POS = (260, 708)  # (x, y) of the knight's feet; y is the ground he walks and lands on
KNIGHT_SPEED = 380       # walking speed in pixels / second
JUMP_SPEED = 650         # launch speed of a jump (pixels / second)
GRAVITY = 1900           # how fast a jump falls back down
WALK_LEFT, WALK_RIGHT = 50, WIDTH - 50   # x range the knight can walk in


def find_asset(*names):
    """Path of the first of `names` found in the boss assets folder (so Fire_Ball_Attack.png and
    Fire_Ball_Attack_1.png both work)."""
    for name in names:
        path = find_in(BOSS_FOLDERS, name)
        if os.path.exists(path):
            return path
    return find_in(BOSS_FOLDERS, names[0])   # not found: pygame will report this path in its error


FIREBALL_PATH = find_asset("Fire_Ball_Attack.png", "Fire_Ball_Attack_1.png")
FIGHT_BUTTON_PATH = find_asset("Fight_Button.jpg", "Fight_Button_1.jpg")
SLASH_GIF_PATH = find_asset("Slash_Animation.gif", "Slash_Animation_1.gif")


PLAYER_MAX_HP = 100
DRAGON_MAX_HP = 500
FIREBALL_DAMAGE = 20
SLASH_DAMAGE = 100
FIRST_ATTACK_DELAY = 1.5     # seconds after the opening roar before the dragon's first turn
ATTACK_INTERVAL = 2.0        # seconds between fireballs during the dragon's turn
FIREBALLS_PER_TURN = (5, 7)  # the dragon spits between this many times (at least 5) on each of its turns
TURN_PAUSE = 1.0             # breather after your slash before the dragon's next turn
FIREBALL_GRAVITY = 900       # how strongly fireballs arc back down (pixels / second squared)
FIREBALL_ARC = (110, 230)    # each fireball lobs up a random height in this range (pixels above the dragon's mouth)
FIREBALL_AIM_ERROR = 60      # random aiming error in pixels (bigger = wilder shots)
FIREBALLS_PER_SPIT = 3       # every time the dragon spits, it fires this many fireballs at once (until it is below half health)
FIREBALL_FAN = (90, 150)     # how far apart (in pixels) the 3 fireballs land from each other, picked at random
FIREBALLS_PER_SPIT_LOW_HP = 5       # once the dragon is below half health, every spit fires this many instead
FIREBALL_FAN_LOW_HP = (70, 110)     # ...packed a bit closer together so there's still a way through
FIREBALL_SIZE = 48           # on-screen size of a fireball
FIREBALL_RADIUS = 16         # how big its hit area is
DRAGON_MOUTH = (0.009, 0.433)   # where the fireballs come from, as a fraction of the dragon sprite (x, y)
SLASH_FRAME_TIME = 0.055     # seconds per slash frame
SHAKE_TIME = 0.55            # how long the dragon shakes when slashed
ROAR_DELAY = 0.3            # pause after the fight fades in before the opening roar
VANISH_TIME = 1.3           # how long the defeated dragon takes to fade away after its final roar
WIN_PAUSE = 1.0             # after the dragon has vanished, how long before the screen fades out to the ending
WIN_FADE = 0.8              # how long that fade to black takes
KNIGHT_SPRITE_FACES = "left"             # which way Knight_Sprite.png looks (change to "right" if he moons the wrong way)


def load_dragon_sprite():
    """Dragon_Sprite.png has a beige backdrop, a ground shadow and a watermark, so clean it up here:
    crop off the watermark, make the backdrop/shadow transparent and flip it to face the knight."""
    img = pygame.image.load(DRAGON_SPRITE_PATH).convert_alpha()
    img = img.subsurface((0, 0, img.get_width(), 940)).copy()      # watermark sits below row 940
    backdrop = pygame.mask.from_threshold(img, (207, 193, 165), (45, 45, 45, 255))
    shadow = pygame.mask.from_threshold(img, (143, 130, 110), (30, 30, 30, 255))
    backdrop.draw(shadow, (0, 0))                                  # backdrop OR shadow
    backdrop.invert()                                              # keep everything else (the dragon)
    img = backdrop.to_surface(setsurface=img, unsetcolor=(0, 0, 0, 0))
    img = img.subsurface(img.get_bounding_rect()).copy()
    return pygame.transform.flip(img, True, False)                 # dragon faces left


def tinted(surface, color):
    """Solid-colour silhouette of a sprite (used for hit flashes)."""
    return pygame.mask.from_surface(surface).to_surface(setcolor=color, unsetcolor=(0, 0, 0, 0))


def with_outline(surface, color, size):
    """The sprite with a solid-colour outline around its visible pixels."""
    sil = tinted(surface, color + (255,))
    out = pygame.Surface((surface.get_width() + 2 * size, surface.get_height() + 2 * size), pygame.SRCALPHA)
    for dx in range(-size, size + 1):
        for dy in range(-size, size + 1):
            if dx * dx + dy * dy <= size * size:
                out.blit(sil, (size + dx, size + dy))
    out.blit(surface, (size, size))
    return out


def draw_text_outlined(surface, font, text, color, center, outline=(20, 5, 10), width=3):
    base = font.render(text, True, color)
    edge = font.render(text, True, outline)
    rect = base.get_rect(center=center)
    for dx in range(-width, width + 1):
        for dy in range(-width, width + 1):
            if dx * dx + dy * dy <= width * width + 1:
                surface.blit(edge, rect.move(dx, dy))
    surface.blit(base, rect)


def circle_hits_rect(cx, cy, r, rect):
    nx = max(rect.left, min(cx, rect.right))
    ny = max(rect.top, min(cy, rect.bottom))
    return (cx - nx) ** 2 + (cy - ny) ** 2 <= r * r


def load_fireball():
    """Fire_Ball_Attack.png has a white backdrop: make the white that touches the border transparent
    (the white highlights inside the flame stay)."""
    img = pygame.image.load(FIREBALL_PATH).convert_alpha()
    w, h = img.get_size()
    white = pygame.mask.from_threshold(img, (255, 255, 255, 255), (30, 30, 30, 255))
    backdrop = pygame.mask.Mask((w, h))
    for comp in white.connected_components():
        r = comp.get_bounding_rects()[0]
        if r.left == 0 or r.top == 0 or r.right == w or r.bottom == h:
            backdrop.draw(comp, (0, 0))
    backdrop.invert()
    img = backdrop.to_surface(setsurface=img, unsetcolor=(0, 0, 0, 0))
    img = img.subsurface(img.get_bounding_rect()).copy()
    return pygame.transform.scale(img, (FIREBALL_SIZE, FIREBALL_SIZE))


def load_slash_frames(height):
    """Slash_Animation.gif -> list of transparent frames (needs Pillow to read the GIF; falls back to a
    simple drawn slash if Pillow isn't installed)."""
    frames = []
    try:
        from PIL import Image
        gif = Image.open(SLASH_GIF_PATH)
        for i in range(gif.n_frames):
            gif.seek(i)
            rgba = gif.convert("RGBA")
            surf = pygame.image.frombuffer(rgba.tobytes(), rgba.size, "RGBA").convert_alpha()
            backdrop = pygame.mask.from_threshold(surf, (255, 255, 255, 255), (30, 30, 30, 255))
            backdrop.invert()
            frames.append(backdrop.to_surface(setsurface=surf, unsetcolor=(0, 0, 0, 0)))
        union = frames[0].get_bounding_rect()
        for f in frames[1:]:
            union = union.union(f.get_bounding_rect())
        frames = [f.subsurface(union).copy() for f in frames]
    except ImportError:
        print("Pillow is not installed, so a simple slash is drawn instead (pip install pillow for the real animation).")
        for i in range(9):
            f = pygame.Surface((150, 456), pygame.SRCALPHA)
            end = (130 - 110 * (i + 1) / 9, 10 + 436 * (i + 1) / 9)
            pygame.draw.line(f, (244, 67, 54), (130, 10), end, 14)
            frames.append(f)
    out = []
    for f in frames:
        f = pygame.transform.scale(f, (round(f.get_width() * height / f.get_height()), height))
        out.append(with_outline(f, (255, 255, 255), 5))   # white edge so it stands out on the red dragon
    return out


class BossKnight:
    """The player: walks left/right with A/D, jumps with SPACE (hold to keep jumping), faces the way he
    moves, and is blocked by the dragon's body."""

    def __init__(self, sprite, pos):
        flipped = pygame.transform.flip(sprite, True, False)
        if KNIGHT_SPRITE_FACES == "left":
            self.images = {-1: sprite, 1: flipped}
        else:
            self.images = {1: sprite, -1: flipped}
        self.masks = {d: pygame.mask.from_surface(img) for d, img in self.images.items()}
        self.hurt_images = {d: tinted(img, (255, 60, 40, 170)) for d, img in self.images.items()}
        self.start = pos
        self.reset()

    def reset(self):
        self.facing = 1           # starts facing right, toward the dragon
        self.x, self.y = self.start   # where the feet touch the ground
        self.z = 0.0              # height above the ground while jumping
        self.vz = 0.0
        self.hurt_t = 0.0

    @property
    def sprite(self):
        return self.images[self.facing]

    def rect(self, x=None, y=None, z=None):
        x = self.x if x is None else x
        y = self.y if y is None else y
        z = self.z if z is None else z
        return self.sprite.get_rect(midbottom=(x, y - z))

    def hitbox(self):
        """The part of the knight that fireballs can hurt (a bit smaller than the sprite)."""
        return self.rect().inflate(-36, -10)

    def hits_dragon(self, x, y, z, dragon_mask, dragon_rect, facing=None):
        """Is the knight, standing at (x, y) and z high, overlapping the dragon's body?"""
        mask = self.masks[self.facing if facing is None else facing]
        r = self.rect(x, y, z)
        return dragon_mask.overlap(mask, (r.x - dragon_rect.x, r.y - dragon_rect.y)) is not None

    def blocked(self, x, y, z, dragon_mask, dragon_rect, facing=None):
        """The knight may not stand where its body (in the air or on the floor) touches the dragon."""
        return (self.hits_dragon(x, y, z, dragon_mask, dragon_rect, facing)
                or self.hits_dragon(x, y, 0, dragon_mask, dragon_rect, facing))

    def jump(self):
        if self.z == 0 and self.vz == 0:   # only from the ground
            self.vz = JUMP_SPEED

    def update(self, dt, keys, dragon_mask, dragon_rect):
        self.hurt_t = max(0.0, self.hurt_t - dt)
        if keys[pygame.K_SPACE]:   # holding SPACE jumps again the moment the knight lands
            self.jump()
        dx = (1 if keys[pygame.K_d] else 0) - (1 if keys[pygame.K_a] else 0)
        if dx and dx != self.facing:   # turn to face the direction of movement
            if not self.blocked(self.x, self.y, self.z, dragon_mask, dragon_rect, facing=dx):
                self.facing = dx
        nx = max(WALK_LEFT, min(WALK_RIGHT, self.x + dx * KNIGHT_SPEED * dt))
        if not self.blocked(nx, self.y, self.z, dragon_mask, dragon_rect):
            self.x = nx
        # jumping (a jump that would carry the knight into the dragon bonks off it and starts falling)
        if self.z > 0 or self.vz > 0:
            self.vz -= GRAVITY * dt
            nz = max(0.0, self.z + self.vz * dt)
            if nz > self.z and self.hits_dragon(self.x, self.y, nz, dragon_mask, dragon_rect):
                self.vz = 0.0
            else:
                self.z = nz
                if self.z == 0:
                    self.vz = 0.0

    def draw(self, screen):
        rect = self.rect()
        screen.blit(self.sprite, rect)
        if self.hurt_t > 0 and int(self.hurt_t * 30) % 2 == 0:   # flicker red when burned
            screen.blit(self.hurt_images[self.facing], rect)


@lru_cache(maxsize=None)
def cached_font(size, bold=True):
    return pick_font(size, bold)


class NoKeys:
    """Stands in for the keyboard while the player can't control the knight (the roars)."""

    def __getitem__(self, key):
        return False


NO_KEYS = NoKeys()
EMPTY_MASK = pygame.mask.Mask((1, 1))   # "no dragon in the way" once the dragon has vanished


class BossFight:
    """Knight vs. dragon.

    intro  -> the dragon roars before the fight
    fight  -> the dragon lobs arcing fireballs at the knight; once its turn is over, click FIGHT to slash
    enrage -> the dragon roars when it drops below half health
    dying  -> the dragon's final roar, then it fades away
    won    -> the dragon is gone
    dead   -> the knight died (TRY AGAIN / QUIT)
    """

    def __init__(self):
        self.background = pygame.transform.scale(pygame.image.load(BOSS_BG_PATH).convert(), (WIDTH, HEIGHT))

        dragon = load_dragon_sprite()
        self.dragon = pygame.transform.scale(
            dragon, (DRAGON_WIDTH, round(dragon.get_height() * DRAGON_WIDTH / dragon.get_width())))
        self.dragon_rect = self.dragon.get_rect(midbottom=(DRAGON_LEFT + DRAGON_WIDTH // 2, FEET_Y))
        self.dragon_mask = pygame.mask.from_surface(self.dragon)
        self.dragon_flash = tinted(self.dragon, (255, 255, 255, 190))

        knight_img = pygame.image.load(KNIGHT_SPRITE_PATH).convert_alpha()
        knight_img = knight_img.subsurface(knight_img.get_bounding_rect()).copy()   # trim empty rows so the boots touch the ground
        knight_img = pygame.transform.smoothscale(
            knight_img, (round(knight_img.get_width() * KNIGHT_HEIGHT / knight_img.get_height()), KNIGHT_HEIGHT))
        self.knight = BossKnight(knight_img, KNIGHT_POS)

        self.fireball_img = load_fireball()
        self.fireball_cache = {}
        self.slash_frames = load_slash_frames(440)

        button = pygame.image.load(FIGHT_BUTTON_PATH).convert()
        self.button_img = pygame.transform.scale(button, (290, round(290 * button.get_height() / button.get_width())))
        self.button_hover_img = self.button_img.copy()
        self.button_hover_img.fill((70, 45, 0), special_flags=pygame.BLEND_RGB_ADD)
        self.button_rect = self.button_img.get_rect(center=(WIDTH // 2, HEIGHT // 2))

        self.roar = DragonRoar(BOSS_FOLDERS)   # boss_fight_assets/Dragon_Roar.wav (not affected by the music mute)

        self.hint = pick_font(22, bold=False).render(
            "A/D: move    SPACE: jump (hold to keep jumping)    Dodge the fireballs, then click FIGHT on your turn!", True, TEXT)
        self.esc_hint = pick_font(20, bold=False).render("ESC: menu", True, TEXT)
        self.reset(fade_time=1.0)

    # ------------------------------------------------------------------ state
    def reset(self, fade_time=1.0):
        """Start (or restart) the fight from the very beginning, opening roar included."""
        self.t = 0.0
        self.fade_time = fade_time
        self.state = "intro"
        self.state_t = 0.0
        self.roar_played = False
        self.enrage_roared = False       # has the dragon already roared at half health?
        self.dragon_gone = False
        self.knight.reset()
        self.player_hp = PLAYER_MAX_HP
        self.dragon_hp = DRAGON_MAX_HP
        self.player_trail = float(PLAYER_MAX_HP)    # white "damage trail" on the bars
        self.dragon_trail = float(DRAGON_MAX_HP)
        self.fireballs = []
        self.puffs = []                  # little burst where a fireball lands on the floor
        self.turn = "dragon"             # whose turn it is: "dragon", "player" or "pause" (after a slash)
        self.shots_left = 0              # fireballs the dragon still has to fire this turn
        self.shot_cd = 0.0               # countdown to the next fireball
        self.hint_t = 0.0
        self.button_visible = False
        self.slash_t = None
        self.shake_t = 0.0
        self.flash_t = 0.0
        self.hurt_flash = 0.0

    def mouth_pos(self):
        return (self.dragon_rect.left + DRAGON_MOUTH[0] * self.dragon_rect.width,
                self.dragon_rect.top + DRAGON_MOUTH[1] * self.dragon_rect.height)

    def roar_clock(self):
        """Seconds into the current roar, or None when the dragon isn't roaring."""
        if self.state == "intro":
            rt = self.state_t - (self.fade_time + ROAR_DELAY)
        elif self.state in ("dying", "enrage"):
            rt = self.state_t
        else:
            return None
        return rt if 0 <= rt < self.roar.length else None

    def play_roar(self):
        self.roar_played = True
        self.roar.play()

    # ------------------------------------------------------------------ events
    def handle_event(self, event):
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            return
        if self.state == "fight":
            if self.button_visible and self.button_rect.collidepoint(event.pos):
                self.slash()
        elif self.state == "dead" and self.state_t > 1.0:
            if self.retry_btn.rect.collidepoint(event.pos):
                self.reset(fade_time=0.6)
            elif self.quit_btn.rect.collidepoint(event.pos):
                pygame.quit()
                sys.exit()

    def slash(self):
        self.button_visible = False
        self.turn = "pause"
        self.slash_t = 0.0
        self.shake_t = SHAKE_TIME
        self.flash_t = 0.12
        self.dragon_hp = max(0, self.dragon_hp - SLASH_DAMAGE)
        if self.dragon_hp <= 0:
            self.fireballs.clear()

    # ------------------------------------------------------------------ update
    def update(self, dt, keys):
        self.t += dt
        self.state_t += dt
        self.flash_t = max(0.0, self.flash_t - dt)
        self.shake_t = max(0.0, self.shake_t - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        self.player_trail = max(self.player_hp, self.player_trail - 45 * dt)
        self.dragon_trail = max(self.dragon_hp, self.dragon_trail - 160 * dt)
        if self.slash_t is not None:
            self.slash_t += dt
            if self.slash_t > len(self.slash_frames) * SLASH_FRAME_TIME:
                self.slash_t = None

        for puff in self.puffs[:]:
            puff["t"] += dt
            if puff["t"] > 0.3:
                self.puffs.remove(puff)

        if self.state == "intro":            # the dragon roars before the fight begins
            self.knight.update(dt, NO_KEYS, self.dragon_mask, self.dragon_rect)
            roar_start = self.fade_time + ROAR_DELAY
            if not self.roar_played and self.state_t >= roar_start:
                self.play_roar()
            if self.state_t >= roar_start + self.roar.length + 0.4:
                self.state, self.state_t = "fight", 0.0
                self.begin_dragon_turn(FIRST_ATTACK_DELAY)
        elif self.state == "fight":
            self.update_fight(dt, keys)
        elif self.state == "enrage":         # the dragon roars when it drops below half health
            self.knight.update(dt, NO_KEYS, self.dragon_mask, self.dragon_rect)
            if self.state_t >= self.roar.length + 0.4:
                self.state, self.state_t = "fight", 0.0
                self.begin_dragon_turn(TURN_PAUSE)
        elif self.state == "dying":          # final roar, then the dragon fades away
            self.knight.update(dt, NO_KEYS, self.dragon_mask, self.dragon_rect)
            if self.state_t >= self.roar.length + VANISH_TIME:
                self.state, self.state_t = "won", 0.0
                self.dragon_gone = True
        elif self.state == "won":            # the dragon is gone: the knight walks freely
            self.knight.update(dt, keys, EMPTY_MASK, self.dragon_rect)

    def update_fight(self, dt, keys):
        self.hint_t += dt
        self.knight.update(dt, keys, self.dragon_mask, self.dragon_rect)

        # --- the dragon's turn: several fireballs, one every ATTACK_INTERVAL seconds
        if self.turn == "dragon":
            if self.shots_left > 0:
                self.shot_cd -= dt
                if self.shot_cd <= 0:
                    self.fire()
                    self.shots_left -= 1
                    self.shot_cd = ATTACK_INTERVAL
        elif self.turn == "pause" and self.dragon_hp > 0 and self.slash_t is None and self.shake_t <= 0:
            if self.dragon_hp < DRAGON_MAX_HP / 2 and not self.enrage_roared:
                self.enrage_roared = True          # below half health for the first time: the dragon roars
                self.turn = "roar"
                self.fireballs.clear()
                self.state, self.state_t = "enrage", 0.0
                self.play_roar()
            else:
                self.begin_dragon_turn(TURN_PAUSE)     # your slash is over: the dragon attacks again

        hitbox = self.knight.hitbox()
        for fb in self.fireballs[:]:
            fb["vy"] += FIREBALL_GRAVITY * dt                 # gravity bends the flight into an arc
            fb["x"] += fb["vx"] * dt
            fb["y"] += fb["vy"] * dt
            if circle_hits_rect(fb["x"], fb["y"], FIREBALL_RADIUS, hitbox):
                self.fireballs.remove(fb)
                self.player_hp = max(0, self.player_hp - FIREBALL_DAMAGE)
                self.knight.hurt_t = 0.35
                self.hurt_flash = 0.3
            elif fb["y"] >= KNIGHT_POS[1] - 4 and fb["vy"] > 0:   # came down on the floor: dodged!
                self.fireballs.remove(fb)
                self.puffs.append({"x": fb["x"], "y": KNIGHT_POS[1] - 4, "t": 0.0})
            elif fb["x"] < -80 or fb["x"] > WIDTH + 80:
                self.fireballs.remove(fb)

        # the dragon has fired its last fireball and every one has landed or flown past: now it's your turn
        if self.turn == "dragon" and self.shots_left == 0 and not self.fireballs and self.player_hp > 0:
            self.turn = "player"
            self.button_visible = True

        if self.player_hp <= 0:
            self.state, self.state_t = "dead", 0.0
            self.button_visible = False
            self.retry_btn = MenuButton("TRY AGAIN", (WIDTH // 2, 440))
            self.quit_btn = MenuButton("QUIT", (WIDTH // 2, 530))
        elif self.dragon_hp <= 0 and self.slash_t is None and self.shake_t <= 0:
            self.state, self.state_t = "dying", 0.0   # the last slash has landed: final roar
            self.fireballs.clear()
            self.button_visible = False
            self.play_roar()

    def begin_dragon_turn(self, delay):
        """The dragon's turn: 5-7 spits (3 fireballs each, 5 when it's below half health), one every ATTACK_INTERVAL seconds, starting after `delay`."""
        self.turn = "dragon"
        self.shots_left = random.randint(*FIREBALLS_PER_TURN)
        self.shot_cd = delay
        self.button_visible = False

    def fire(self):
        """One spit: 3 fireballs lobbed in arcs toward the knight (5 once the dragon is below half health).

        One is aimed at where the knight stands right now and the others land to either side of him,
        so you have to pick the right way to move. Each has its own random arc height and aiming error."""
        mx, my = self.mouth_pos()
        kx, ky = self.knight.hitbox().center
        if self.dragon_hp < DRAGON_MAX_HP / 2:        # less than half its health: angrier
            count, fan_range = FIREBALLS_PER_SPIT_LOW_HP, FIREBALL_FAN_LOW_HP
        else:
            count, fan_range = FIREBALLS_PER_SPIT, FIREBALL_FAN
        fan = random.uniform(*fan_range)
        centre = (count - 1) / 2
        offsets = [(i - centre) * fan for i in range(count)]
        random.shuffle(offsets)                                         # which fireball takes which spot is random
        for offset in offsets:
            tx = kx + offset + random.gauss(0, FIREBALL_AIM_ERROR * 0.5)
            arc = max(random.uniform(*FIREBALL_ARC), (my - ky) + 40)    # always rises above the target
            vy = -math.sqrt(2 * FIREBALL_GRAVITY * arc)                 # launch speed upward
            flight = (-vy + math.sqrt(vy * vy + 2 * FIREBALL_GRAVITY * (ky - my))) / FIREBALL_GRAVITY   # time to fall to the knight's height
            self.fireballs.append({"x": mx, "y": my, "vx": (tx - mx) / flight, "vy": vy})

    def fireball_sprite(self, vx, vy):
        """The fireball turned to point along its flight path (cached in 5 degree steps)."""
        step = int(round(math.degrees(math.atan2(vy, vx)) / 5))
        if step not in self.fireball_cache:
            self.fireball_cache[step] = pygame.transform.rotozoom(self.fireball_img, 45 - step * 5, 1.0)
        return self.fireball_cache[step]

    # ------------------------------------------------------------------ drawing
    def draw(self, screen):
        scene = pygame.Surface((WIDTH, HEIGHT))
        scene.blit(self.background, (0, 0))
        self.draw_dragon(scene)
        self.knight.draw(scene)
        for fb in self.fireballs:
            img = self.fireball_sprite(fb["vx"], fb["vy"])
            scene.blit(img, img.get_rect(center=(fb["x"], fb["y"])))
        for puff in self.puffs:                               # burst where a fireball hit the floor
            k = puff["t"] / 0.3
            r = int(10 + 26 * k)
            burst = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(burst, (255, 140, 40, int(200 * (1 - k))), (r + 2, r + 2), r)
            pygame.draw.circle(burst, (255, 220, 120, int(220 * (1 - k))), (r + 2, r + 2), max(2, r // 2))
            scene.blit(burst, burst.get_rect(center=(puff["x"], puff["y"])))
        if self.slash_t is not None:
            frame = self.slash_frames[min(len(self.slash_frames) - 1, int(self.slash_t / SLASH_FRAME_TIME))]
            scene.blit(frame, frame.get_rect(center=(self.dragon_rect.centerx - 10, self.dragon_rect.centery)))
        self.draw_roar_effects(scene)
        self.draw_hud(scene)

        if self.hurt_flash > 0:   # red flash when the knight is burned
            veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            veil.fill((255, 0, 0, int(100 * self.hurt_flash / 0.3)))
            scene.blit(veil, (0, 0))
        if self.state == "dead":
            self.draw_death(scene)

        shake = self.roar.screen_shake() if self.roar_clock() is not None else 0   # the whole screen trembles during a roar
        offset = (random.randint(-shake, shake), random.randint(-shake, shake)) if shake else (0, 0)
        screen.fill((0, 0, 0))
        screen.blit(scene, offset)

        if self.t < self.fade_time:   # fade in from black
            veil = pygame.Surface((WIDTH, HEIGHT))
            veil.set_alpha(int(255 * (1 - self.t / self.fade_time)))
            screen.blit(veil, (0, 0))

    def draw_dragon(self, scene):
        if self.dragon_gone:
            return
        sprite, flash = self.dragon, self.dragon_flash
        ox = oy = 0.0
        if self.shake_t > 0:   # the dragon shakes when it's slashed
            amp = 12 * self.shake_t / SHAKE_TIME
            ox, oy = random.uniform(-amp, amp), random.uniform(-amp, amp)
        rt = self.roar_clock()
        if rt is not None:     # roaring: swell, tremble
            scale, dx, dy = self.roar.tremble(rt)
            size = (round(sprite.get_width() * scale), round(sprite.get_height() * scale))
            sprite, flash = pygame.transform.scale(sprite, size), pygame.transform.scale(flash, size)
            ox += dx
            oy += dy
        rect = sprite.get_rect(midbottom=(self.dragon_rect.centerx + ox, self.dragon_rect.bottom + oy))
        if self.state == "dying" and self.state_t > self.roar.length:   # fading away after the final roar
            sprite = sprite.copy()
            sprite.set_alpha(max(0, int(255 * (1 - (self.state_t - self.roar.length) / VANISH_TIME))))
        scene.blit(sprite, rect)
        if self.flash_t > 0:
            scene.blit(flash, rect)

    def draw_roar_effects(self, scene):
        rt = self.roar_clock()
        if rt is not None:
            self.roar.draw_effects(scene, rt, self.mouth_pos(), (WIDTH // 2, 250))

    def draw_bar(self, scene, rect, value, trail, maxv, color, label):
        pygame.draw.rect(scene, (20, 10, 25), rect.inflate(8, 8), border_radius=8)
        pygame.draw.rect(scene, (70, 40, 50), rect, border_radius=5)
        w_trail, w_val = int(rect.w * trail / maxv), int(rect.w * value / maxv)
        if w_trail > w_val:
            pygame.draw.rect(scene, (240, 235, 225), (rect.x, rect.y, w_trail, rect.h), border_radius=5)
        if w_val > 0:
            pygame.draw.rect(scene, color, (rect.x, rect.y, w_val, rect.h), border_radius=5)
        pygame.draw.rect(scene, BTN_BORDER, rect.inflate(8, 8), width=3, border_radius=8)
        font = cached_font(24)
        name = font.render(label, True, TEXT)
        count = font.render(f"{int(value)} / {maxv}", True, TEXT)
        scene.blit(name, (rect.x + 2, rect.y - 34))
        scene.blit(count, (rect.right - count.get_width() - 2, rect.y - 34))

    def draw_hud(self, scene):
        self.draw_bar(scene, pygame.Rect(50, 56, 360, 26), self.player_hp, self.player_trail, PLAYER_MAX_HP,
                      (70, 200, 90) if self.player_hp > 30 else (220, 60, 50), "KNIGHT")
        self.draw_bar(scene, pygame.Rect(WIDTH - 50 - 560, 56, 560, 26), self.dragon_hp, self.dragon_trail,
                      DRAGON_MAX_HP, (230, 90, 30), "DRAGON")
        scene.blit(self.esc_hint, self.esc_hint.get_rect(center=((410 + WIDTH - 610) // 2, 70)))

        if self.state != "fight":
            return
        if self.hint_t < 9:   # controls reminder, fades out
            alpha = 255 if self.hint_t < 7.5 else int(255 * (9 - self.hint_t) / 1.5)
            hint = self.hint.copy()
            hint.set_alpha(alpha)
            back = pygame.Surface((hint.get_width() + 30, 40), pygame.SRCALPHA)
            back.fill((10, 5, 20, int(150 * alpha / 255)))
            scene.blit(back, back.get_rect(center=(WIDTH // 2, 124)))
            scene.blit(hint, hint.get_rect(center=(WIDTH // 2, 124)))
        if self.turn == "dragon" and self.dragon_hp > 0:
            draw_text_outlined(scene, cached_font(32), "DRAGON'S TURN - dodge the fireballs!", (255, 120, 60), (WIDTH // 2, 176))
        elif self.turn == "player":
            draw_text_outlined(scene, cached_font(32), "YOUR TURN - strike now!", GOLD, (WIDTH // 2, 176))
        if self.button_visible:
            hover = self.button_rect.collidepoint(pygame.mouse.get_pos())
            scene.blit(self.button_hover_img if hover else self.button_img, self.button_rect)

    def draw_death(self, scene):
        veil = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        veil.fill((0, 0, 0, int(190 * min(1.0, self.state_t / 0.8))))
        scene.blit(veil, (0, 0))
        if self.state_t > 0.4:
            draw_text_outlined(scene, cached_font(120), "YOU DIED", (200, 30, 30), (WIDTH // 2, 260), width=4)
        if self.state_t > 1.0:
            mouse = pygame.mouse.get_pos()
            self.retry_btn.draw(scene, mouse)
            self.quit_btn.draw(scene, mouse)


class MenuButton:
    """Rounded purple button used on the death screen."""

    def __init__(self, label, center, size=(300, 70)):
        self.label = label
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center
        self.font = pick_font(38)

    def draw(self, surface, mouse):
        hover = self.rect.collidepoint(mouse)
        pygame.draw.rect(surface, BTN_HOVER if hover else BTN_IDLE, self.rect, border_radius=10)
        pygame.draw.rect(surface, BTN_BORDER, self.rect, width=3, border_radius=10)
        text = self.font.render(self.label, True, TEXT)
        surface.blit(text, text.get_rect(center=self.rect.center))


def run_boss_fight(screen, clock):
    """The boss fight. Returns "victory" once the dragon is defeated (the screen fades to black first),
    or None if the player pressed ESC to go back to the menu."""
    fight = BossFight()
    while True:
        dt = min(clock.tick(60) / 1000, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return None
            fight.handle_event(event)
        fight.update(dt, pygame.key.get_pressed())
        fight.draw(screen)

        if fight.state == "won" and fight.state_t > WIN_PAUSE:    # the dragon is gone: fade out, then the ending
            k = min(1.0, (fight.state_t - WIN_PAUSE) / WIN_FADE)
            veil = pygame.Surface((WIDTH, HEIGHT))
            veil.set_alpha(int(255 * k))
            screen.blit(veil, (0, 0))
            if k >= 1.0:
                pygame.display.flip()
                return "victory"
        pygame.display.flip()
