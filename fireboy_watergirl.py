import pygame
import math
import random
import sys
from array import array

# ==========================================================
#  FIREBOY & WATERGIRL - MAGICAL TEMPLE ADVENTURE
#
#  Fireboy   : Arrow keys  (UP to jump)
#  Watergirl : A / D keys  (W to jump)
#  P = pause   R = restart level   ESC = menu
#
#  Rules (like the real game):
#   - Fireboy is safe in LAVA, dies in WATER
#   - Watergirl is safe in WATER, dies in LAVA
#   - Green GOO kills both
#   - Red gems are for Fireboy, blue gems are for Watergirl
#   - Buttons open the gates (stand on them!)
#   - Both must reach their own door to finish the level
# ==========================================================

pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

WIDTH, HEIGHT = 1000, 650
FPS = 60

try:
    # SCALED makes the window fit on small screens automatically
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED | pygame.RESIZABLE)
except Exception:
    screen = pygame.display.set_mode((WIDTH, HEIGHT))

pygame.display.set_caption("Fireboy & Watergirl - Magical Temple Adventure")
clock = pygame.time.Clock()

# ----------------------------------------------------------
# COLORS
# ----------------------------------------------------------
WHITE = (255, 255, 255)
DARK = (28, 30, 65)
GOLD = (255, 215, 90)
PINK = (255, 120, 175)
ORANGE = (255, 145, 55)
RED = (235, 70, 55)
BLUE = (65, 150, 255)
CYAN = (120, 235, 255)
GREEN = (80, 200, 120)
PURPLE = (145, 105, 220)

# ----------------------------------------------------------
# FONTS
# ----------------------------------------------------------
def make_font(size, bold=False):
    return pygame.font.SysFont("arial,verdana,tahoma,dejavusans", size, bold=bold)

title_font = make_font(56, True)
big_font = make_font(38, True)
font = make_font(25, True)
mid_font = make_font(21, True)
small_font = make_font(17, True)

# ----------------------------------------------------------
# GAME SETTINGS
# ----------------------------------------------------------
GRAVITY = 0.65
JUMP_POWER = -14
MAX_FALL = 15
SPEED = 5
GROUND_Y = 570
COYOTE_FRAMES = 6
JUMP_BUFFER = 6

# ----------------------------------------------------------
# SOUND (generated in code - no files needed)
# ----------------------------------------------------------
SOUND_OK = False
try:
    _init = pygame.mixer.get_init()
    if _init is not None and _init[1] == -16:
        SOUND_OK = True
except Exception:
    SOUND_OK = False


def make_sound(notes, volume=0.25, wave="sine"):
    if not SOUND_OK:
        return None
    try:
        rate, _fmt, channels = pygame.mixer.get_init()
        buf = array("h")
        phase = 0.0
        for f0, f1, ms in notes:
            n = int(rate * ms / 1000)
            for i in range(n):
                f = f0 + (f1 - f0) * i / n
                phase += 2 * math.pi * f / rate
                v = math.sin(phase)
                if wave == "square":
                    v = 1.0 if v >= 0 else -1.0
                attack = min(1.0, i / 120.0)
                env = ((1 - i / n) ** 1.4) * attack
                sample = int(v * env * volume * 32767)
                for _ in range(channels):
                    buf.append(sample)
                    return pygame.mixer.Sound(buffer=buf)   
    except Exception:
        return None


sounds = {
    "jump": make_sound([(300, 520, 110)], 0.22),
    "gem": make_sound([(880, 880, 70), (1320, 1320, 140)], 0.22),
    "death": make_sound([(420, 70, 450)], 0.18, "square"),
    "door": make_sound([(520, 520, 90), (780, 780, 170)], 0.22),
    "click": make_sound([(220, 220, 45)], 0.2),
    "win": make_sound([(523, 523, 120), (659, 659, 120), (784, 784, 120), (1047, 1047, 320)], 0.22),
}


def play(name):
    s = sounds.get(name)
    if s is not None:
        try:
            s.play()
        except Exception:
            pass


# ----------------------------------------------------------
# THEMES
# ----------------------------------------------------------
THEMES = {
    "forest": {"top": (26, 56, 50), "bottom": (12, 28, 30), "brick": (52, 98, 80),
               "glow": (120, 230, 150), "plat": (66, 90, 74), "edge": (112, 196, 100)},
    "candy": {"top": (78, 40, 96), "bottom": (40, 20, 62), "brick": (140, 84, 150),
              "glow": (255, 160, 220), "plat": (118, 72, 118), "edge": (255, 150, 210)},
    "ocean": {"top": (16, 58, 108), "bottom": (8, 26, 62), "brick": (40, 112, 150),
              "glow": (110, 220, 240), "plat": (42, 88, 116), "edge": (96, 214, 224)},
    "sky": {"top": (76, 108, 178), "bottom": (40, 60, 122), "brick": (120, 150, 215),
            "glow": (230, 240, 255), "plat": (94, 108, 166), "edge": (214, 228, 255)},
}

# Which element is safe in which hazard (None = nobody is safe)
SAFE = {"lava": "fire", "water": "water", "goo": None}

# ----------------------------------------------------------
# LEVELS
#  platforms : (x, y, w, h)
#  hazards   : (kind, x, y, w, h)  kind = lava / water / goo
#  gems      : (x, y, kind)        kind = fire / water
#  buttons   : (x, y, w, h)        every button opens every gate
#  gates     : (x, bottom, w, h)
# ----------------------------------------------------------
LEVELS = [
    {
        "name": "MAGIC FOREST",
        "theme": "forest",
        "platforms": [
            (0, 570, 1000, 80),
            (150, 465, 180, 18),
            (390, 380, 180, 18),
            (650, 465, 180, 18),
        ],
        "hazards": [
            ("lava", 290, 540, 85, 30),
            ("water", 560, 540, 85, 30),
        ],
        "gems": [(240, 430, "fire"), (480, 345, "water"),
                 (740, 430, "fire"), (470, 535, "water")],
    },
    {
        "name": "CANDY WORLD",
        "theme": "candy",
        "platforms": [
            (0, 570, 1000, 80),
            (100, 480, 150, 18),
            (300, 400, 160, 18),
            (530, 330, 160, 18),
            (770, 440, 160, 18),
        ],
        "hazards": [
            ("water", 210, 540, 85, 30),
            ("lava", 430, 540, 85, 30),
            ("water", 650, 540, 85, 30),
        ],
        "gems": [(175, 445, "fire"), (380, 365, "water"), (610, 295, "fire"),
                 (850, 405, "water"), (580, 535, "fire"), (360, 535, "water")],
    },
    {
        "name": "OCEAN TEMPLE",
        "theme": "ocean",
        "platforms": [
            (0, 570, 1000, 80),
            (110, 470, 160, 18),
            (330, 390, 160, 18),
            (540, 470, 130, 18),
        ],
        "hazards": [
            ("lava", 250, 540, 85, 30),
            ("water", 440, 540, 85, 30),
        ],
        "gems": [(190, 435, "fire"), (410, 355, "water"), (600, 435, "fire"),
                 (385, 535, "water"), (745, 535, "fire"), (795, 535, "water")],
        # Button A is on the platform, button B is behind the gate:
        # one player holds a button while the other walks through!
        "buttons": [(575, 462, 44, 8), (770, 562, 44, 8)],
        "gates": [(700, 570, 18, 280)],
    },
    {
        "name": "SKY CASTLE",
        "theme": "sky",
        "platforms": [
            (0, 570, 1000, 80),
            (90, 470, 150, 18),
            (280, 400, 150, 18),
            (480, 320, 150, 18),
            (700, 400, 150, 18),
            (860, 470, 100, 18),
        ],
        "hazards": [
            ("water", 190, 540, 80, 30),
            ("goo", 380, 540, 90, 30),
            ("lava", 600, 540, 80, 30),
        ],
        "gems": [(165, 435, "fire"), (355, 365, "water"), (555, 285, "fire"),
                 (775, 365, "water"), (910, 435, "fire"), (540, 535, "water")],
    },
]

# ----------------------------------------------------------
# HELPERS
# ----------------------------------------------------------
def draw_text(text, fnt, color, x, y, center=True, shadow=True, surface=None):
    surface = surface or screen
    img = fnt.render(text, True, color)
    rect = img.get_rect(center=(x, y)) if center else img.get_rect(topleft=(x, y))
    if shadow:
        sh = fnt.render(text, True, (8, 8, 24))
        surface.blit(sh, rect.move(2, 2))
    surface.blit(img, rect)
    return rect


def draw_star(cx, cy, r, color):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    pygame.draw.polygon(screen, color, pts)
    pygame.draw.polygon(screen, (90, 60, 20), pts, 2)


def draw_heart(x, y, color):
    pygame.draw.circle(screen, color, (x - 5, y - 3), 6)
    pygame.draw.circle(screen, color, (x + 5, y - 3), 6)
    pygame.draw.polygon(screen, color, [(x - 10, y), (x + 10, y), (x, y + 11)])


def draw_gem_shape(x, y, s, kind):
    if kind == "fire":
        main, light, dark = (235, 50, 50), (255, 160, 150), (140, 20, 35)
    else:
        main, light, dark = (50, 140, 255), (170, 220, 255), (25, 70, 170)

    pts = [(x - s, y - s * 0.3), (x - s * 0.55, y - s), (x + s * 0.55, y - s),
           (x + s, y - s * 0.3), (x, y + s)]
    pygame.draw.polygon(screen, main, pts)
    pygame.draw.polygon(screen, light, [(x - s * 0.55, y - s), (x + s * 0.55, y - s),
                                        (x + s * 0.25, y - s * 0.3), (x - s * 0.25, y - s * 0.3)])
    pygame.draw.polygon(screen, dark, [(x + s, y - s * 0.3), (x, y + s), (x + s * 0.25, y - s * 0.3)])
    pygame.draw.polygon(screen, dark, [(x - s, y - s * 0.3), (x, y + s), (x - s * 0.25, y - s * 0.3)])
    pygame.draw.polygon(screen, WHITE, pts, 1)


def dim_screen(alpha=150):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((10, 12, 32, alpha))
    screen.blit(overlay, (0, 0))


# ----------------------------------------------------------
# PARTICLES
# ----------------------------------------------------------
particles = []


def spawn_particle(x, y, vx, vy, life, color, size, grav=0.0):
    particles.append({"x": x, "y": y, "vx": vx, "vy": vy, "life": life,
                      "max": life, "c": color, "s": size, "g": grav})


def burst(x, y, colors, n=14, speed=4.0, life=34, size=5, grav=0.12):
    for _ in range(n):
        ang = random.uniform(0, math.tau)
        spd = random.uniform(1.0, speed)
        spawn_particle(x, y, math.cos(ang) * spd, math.sin(ang) * spd - 1,
                       random.randint(life // 2, life), random.choice(colors),
                       random.uniform(size * 0.6, size), grav)


def update_particles():
    global particles
    alive = []
    for p in particles:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["vy"] += p["g"]
        p["life"] -= 1
        if p["life"] > 0:
            alive.append(p)
    particles[:] = alive


def draw_particles():
    for p in particles:
        r = max(1, int(p["s"] * p["life"] / p["max"]))
        pygame.draw.circle(screen, p["c"], (int(p["x"]), int(p["y"])), r)


# ----------------------------------------------------------
# CHARACTER DRAWING (cute temple-style Fireboy & Watergirl)
# ----------------------------------------------------------
def draw_character(target, cx, y, element, facing=1, anim=0,
                   airborne=False, moving=False, t=0):
    if element == "fire":
        body, dark, light = (228, 58, 40), (130, 26, 22), (255, 160, 110)
    else:
        body, dark, light = (52, 124, 232), (24, 62, 160), (150, 210, 255)

    swing = math.sin(anim * 0.55) * 4 if (moving and not airborne) else 0

    if airborne:
        ly = ry = y + 38
    else:
        ly = int(y + 41 - max(0, swing))
        ry = int(y + 41 - max(0, -swing))

    # legs + shoes
    pygame.draw.rect(target, body, (cx - 9, y + 34, 7, max(3, ly - (y + 34) + 3)))
    pygame.draw.rect(target, body, (cx + 2, y + 34, 7, max(3, ry - (y + 34) + 3)))
    pygame.draw.ellipse(target, dark, (cx - 14 + facing, ly, 13, 8))
    pygame.draw.ellipse(target, dark, (cx + 1 + facing, ry, 13, 8))

    # arms
    arm_l = y + 31 + (-6 if airborne else int(swing))
    arm_r = y + 31 + (-6 if airborne else int(-swing))
    for ax, ay in ((cx - 15, arm_l), (cx + 15, arm_r)):
        pygame.draw.circle(target, body, (ax, ay), 4)
        pygame.draw.circle(target, dark, (ax, ay), 4, 1)

    # body
    pygame.draw.rect(target, body, (cx - 12, y + 26, 24, 16), border_radius=7)
    pygame.draw.rect(target, dark, (cx - 12, y + 26, 24, 16), 2, border_radius=7)

    # chest emblem
    if element == "fire":
        pygame.draw.polygon(target, light, [(cx, y + 28), (cx + 4, y + 35),
                                            (cx + 2, y + 39), (cx - 2, y + 39),
                                            (cx - 4, y + 35)])
    else:
        pygame.draw.circle(target, light, (cx, y + 36), 3)
        pygame.draw.polygon(target, light, [(cx, y + 28), (cx - 3, y + 35), (cx + 3, y + 35)])

    # head
    pygame.draw.circle(target, body, (cx, y + 17), 15)
    pygame.draw.circle(target, dark, (cx, y + 17), 15, 2)
    pygame.draw.circle(target, light, (cx - 8, y + 24), 3)
    pygame.draw.circle(target, light, (cx + 8, y + 24), 3)

    # hair
    if element == "fire":
        f = math.sin(t / 90.0) * 2
        g = math.cos(t / 70.0) * 2
        outer = [(cx - 13, y + 9), (cx - 12, y - 6 + f), (cx - 5, y + 1),
                 (cx - 2, y - 13 + g), (cx + 4, y + 0), (cx + 9, y - 9 - f),
                 (cx + 13, y + 9)]
        inner = [(cx - 8, y + 8), (cx - 6, y - 1), (cx - 2, y - 6 + g),
                 (cx + 3, y + 1), (cx + 7, y - 3), (cx + 9, y + 8)]
        pygame.draw.polygon(target, (255, 130, 30), outer)
        pygame.draw.polygon(target, (255, 218, 80), inner)
    else:
        bob = math.sin(t / 200.0) * 1.5
        pygame.draw.polygon(target, (110, 200, 255),
                            [(cx, y - 17 + bob), (cx - 10, y + 2), (cx + 10, y + 2)])
        pygame.draw.circle(target, (110, 200, 255), (cx, y + 3), 11)
        pygame.draw.circle(target, (190, 240, 255), (cx - 4, y), 3)

    # eyes
    ex = cx + facing * 3
    for ecx in (ex - 5, ex + 5):
        pygame.draw.ellipse(target, WHITE, (ecx - 4, y + 12, 8, 10))
        pygame.draw.circle(target, (20, 20, 45), (ecx + facing, y + 17), 2)

    # smile
    pygame.draw.arc(target, dark, (ex - 4, y + 20, 8, 6), 3.4, 6.0, 2)


# ----------------------------------------------------------
# PLAYER
# ----------------------------------------------------------
class Player:
    def __init__(self, x, element, controls):
        self.start_x = x
        self.element = element
        self.controls = controls  # (left, right, up)
        self.rect = pygame.Rect(x, GROUND_Y - 48, 34, 48)
        self.reset()

    def reset(self):
        self.rect.x = self.start_x
        self.rect.bottom = GROUND_Y
        self.pos_y = float(self.rect.y)
        self.vel_y = 0.0
        self.on_ground = True
        self.finished = False
        self.invulnerable = 90
        self.facing = 1 if self.element == "fire" else -1
        self.coyote = 0
        self.jump_buffer = 0
        self.anim = 0
        self.moving = False
        self.event_jump = False
        self.event_land = 0.0

    def update(self, keys, solids):
        if self.finished:
            return

        if self.invulnerable > 0:
            self.invulnerable -= 1

        # ---- horizontal movement ----
        dx = 0
        if keys[self.controls[0]]:
            dx -= SPEED
        if keys[self.controls[1]]:
            dx += SPEED

        self.moving = dx != 0
        if dx != 0:
            self.facing = 1 if dx > 0 else -1
            self.anim += 1
        else:
            self.anim = 0

        self.rect.x += dx
        for p in solids:
            if self.rect.colliderect(p):
                if dx > 0:
                    self.rect.right = p.left
                elif dx < 0:
                    self.rect.left = p.right

        self.rect.left = max(0, self.rect.left)
        self.rect.right = min(WIDTH, self.rect.right)

        # ---- jumping (coyote time + jump buffer) ----
        if self.on_ground:
            self.coyote = COYOTE_FRAMES
        elif self.coyote > 0:
            self.coyote -= 1

        if self.jump_buffer > 0:
            self.jump_buffer -= 1
            if self.coyote > 0:
                self.vel_y = JUMP_POWER
                self.coyote = 0
                self.jump_buffer = 0
                self.on_ground = False
                self.event_jump = True

        # release the key early = shorter hop
        if self.vel_y < -5.5 and not keys[self.controls[2]]:
            self.vel_y = -5.5

        # ---- vertical movement ----
        old_bottom = self.rect.bottom
        old_top = self.rect.top

        self.vel_y = min(self.vel_y + GRAVITY, MAX_FALL)
        fall_speed = self.vel_y
        self.pos_y += self.vel_y
        self.rect.y = int(round(self.pos_y))

        was_ground = self.on_ground
        self.on_ground = False

        for p in solids:
            if not self.rect.colliderect(p):
                continue

            if self.vel_y >= 0 and old_bottom <= p.top:
                self.rect.bottom = p.top
                self.vel_y = 0.0
                self.on_ground = True
                if not was_ground:
                    self.event_land = fall_speed
            elif self.vel_y < 0 and old_top >= p.bottom:
                self.rect.top = p.bottom
                self.vel_y = 0.0

            self.pos_y = float(self.rect.y)

    def request_jump(self):
        if not self.finished:
            self.jump_buffer = JUMP_BUFFER

    def draw(self):
        if self.finished:
            return
        if self.invulnerable > 0 and (self.invulnerable // 4) % 2 == 0:
            return

        cx = self.rect.centerx
        top = self.rect.y

        if self.on_ground:
            pygame.draw.ellipse(screen, (18, 20, 40), (cx - 16, self.rect.bottom - 4, 32, 8))

        draw_character(screen, cx, top, self.element, self.facing, self.anim,
                       not self.on_ground, self.moving, pygame.time.get_ticks())


fireboy = Player(40, "fire", (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP))
watergirl = Player(90, "water", (pygame.K_a, pygame.K_d, pygame.K_w))
players = [fireboy, watergirl]

# ----------------------------------------------------------
# GAME VARIABLES
# ----------------------------------------------------------
state = "menu"
state_time = pygame.time.get_ticks()

level_index = 0
lives = 3
score = 0
level_start_score = 0
level_frames = 0
shake = 0

platforms = []
hazards = []
gems = []
collected = set()
buttons = []
gates = []
ambient = []

fire_exit = pygame.Rect(840, 500, 46, 70)
water_exit = pygame.Rect(910, 500, 46, 70)

message = ""
message_timer = 0

last_bonus = 0
last_stars = 1

menu_button = pygame.Rect(350, 440, 300, 70)


def change_state(new_state):
    global state, state_time
    state = new_state
    state_time = pygame.time.get_ticks()


def state_age():
    return pygame.time.get_ticks() - state_time


def show_message(text, frames=110):
    global message, message_timer
    message = text
    message_timer = frames


# ----------------------------------------------------------
# BACKGROUNDS (built once, then cached)
# ----------------------------------------------------------
_bg_cache = {}


def make_background(theme):
    pal = THEMES[theme]
    surf = pygame.Surface((WIDTH, HEIGHT))

    # gradient
    for y in range(HEIGHT):
        t = y / HEIGHT
        c = tuple(int(pal["top"][i] * (1 - t) + pal["bottom"][i] * t) for i in range(3))
        pygame.draw.line(surf, c, (0, y), (WIDTH, y))

    # temple bricks
    rng = random.Random(sum(ord(ch) for ch in theme))
    bw, bh = 64, 30
    for row in range(HEIGHT // bh + 2):
        off = (bw // 2) if row % 2 else 0
        for col in range(-1, WIDTH // bw + 2):
            shade = rng.randint(-7, 7)
            base = pal["brick"]
            color = tuple(max(0, min(255, base[i] + shade)) for i in range(3))
            pygame.draw.rect(surf, color,
                             (col * bw + off + 2, row * bh + 2, bw - 4, bh - 4),
                             border_radius=4)

    # darken so the bricks stay subtle
    shade_s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    shade_s.fill((0, 0, 0, 100))
    surf.blit(shade_s, (0, 0))

    # soft magical glow in the middle
    glow = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for r in range(340, 0, -17):
        a = int(46 * (1 - r / 340))
        pygame.draw.circle(glow, (pal["glow"][0], pal["glow"][1], pal["glow"][2], a),
                           (WIDTH // 2, 320), r)
    surf.blit(glow, (0, 0))

    # stone pillars on both sides
    for px in (0, WIDTH - 30):
        pygame.draw.rect(surf, (36, 34, 50), (px, 82, 30, HEIGHT))
        pygame.draw.rect(surf, (62, 58, 80), (px + (4 if px == 0 else 6), 82, 6, HEIGHT))
        for yy in range(100, HEIGHT, 46):
            pygame.draw.line(surf, (24, 22, 36), (px, yy), (px + 30, yy), 2)

    # theme decorations
    if theme == "forest":
        for x in (80, 230, 430, 640, 830, 950):
            length = rng.randint(70, 150)
            sway = rng.randint(-14, 14)
            pygame.draw.line(surf, (36, 110, 66), (x, 82), (x + sway, 82 + length), 4)
            for k in range(0, length, 22):
                lx = x + sway * k // max(1, length)
                pygame.draw.circle(surf, (64, 168, 92), (lx + 6, 90 + k), 7)
                pygame.draw.circle(surf, (48, 138, 78), (lx - 6, 98 + k), 6)
    elif theme == "candy":
        for (lx, ly, col) in ((120, 340, PINK), (880, 310, CYAN), (480, 210, GOLD)):
            pygame.draw.rect(surf, (235, 225, 235), (lx - 3, ly, 6, 150))
            pygame.draw.circle(surf, col, (lx, ly), 34)
            pygame.draw.circle(surf, WHITE, (lx, ly), 22, 4)
            pygame.draw.circle(surf, col, (lx, ly), 11)
            pygame.draw.circle(surf, WHITE, (lx, ly), 3)
    elif theme == "ocean":
        for kx in (70, 320, 710, 945):
            pts = []
            for k in range(0, 200, 10):
                pts.append((kx + math.sin(k / 22.0 + kx) * 10, 570 - k))
            pygame.draw.lines(surf, (36, 150, 110), False, pts, 7)
            pygame.draw.lines(surf, (70, 190, 140), False, [(x - 3, y) for x, y in pts], 2)
    else:  # sky
        for cx_, cy_ in ((140, 170), (470, 130), (760, 190), (930, 130)):
            pygame.draw.circle(surf, (225, 236, 255), (cx_, cy_), 24)
            pygame.draw.circle(surf, (225, 236, 255), (cx_ + 28, cy_ - 12), 30)
            pygame.draw.circle(surf, (225, 236, 255), (cx_ + 58, cy_), 22)
        for tx in (70, 905):
            pygame.draw.rect(surf, (200, 214, 250), (tx, 300, 44, 270))
            pygame.draw.polygon(surf, PURPLE, [(tx - 12, 300), (tx + 22, 238), (tx + 56, 300)])
            pygame.draw.rect(surf, (90, 100, 160), (tx + 14, 340, 16, 28), border_radius=6)

    # vignette
    vig = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    for i in range(70):
        a = int(150 * (1 - i / 70.0) ** 2)
        pygame.draw.rect(vig, (0, 0, 0, a), (i, i, WIDTH - 2 * i, HEIGHT - 2 * i), 1)
    surf.blit(vig, (0, 0))
    return surf


def get_bg(theme):
    if theme not in _bg_cache:
        _bg_cache[theme] = make_background(theme)
    return _bg_cache[theme]


def make_ambient(seed):
    rng = random.Random(seed + 7)
    return [(rng.uniform(40, 960), rng.uniform(100, 540), rng.uniform(20, 50),
             rng.uniform(0, 6.28), rng.randint(2, 4)) for _ in range(26)]


def draw_ambient(theme, items):
    t = pygame.time.get_ticks() / 1000.0
    for a in items:
        if theme == "ocean":
            y = 560 - ((a[1] + t * a[2]) % 470)
            x = a[0] + math.sin(t * 1.5 + a[3]) * 8
            pygame.draw.circle(screen, (150, 220, 240), (int(x), int(y)), a[4] + 1, 1)
        else:
            x = a[0] + math.sin(t * 0.8 + a[3]) * 14
            y = a[1] + math.cos(t * 0.6 + a[3]) * 10
            tw = (math.sin(t * 3 + a[3]) + 1) / 2
            if theme == "forest":
                col = (int(150 + 100 * tw), 255, int(120 + 60 * tw))
            elif theme == "candy":
                col = (255, int(170 + 70 * tw), 235)
            else:
                col = (int(200 + 55 * tw), int(220 + 35 * tw), 255)
            pygame.draw.circle(screen, col, (int(x), int(y)), max(1, int(a[4] * (0.5 + tw * 0.7))))


# ----------------------------------------------------------
# LEVEL LOADING
# ----------------------------------------------------------
def load_level(index):
    global platforms, hazards, gems, collected, buttons, gates, ambient
    global level_frames, level_start_score, shake

    data = LEVELS[index]

    platforms = [pygame.Rect(*p) for p in data["platforms"]]
    hazards = [{"kind": k, "rect": pygame.Rect(x, y, w, h)}
               for (k, x, y, w, h) in data["hazards"]]
    gems = [{"id": i, "x": x, "y": y, "kind": k,
             "rect": pygame.Rect(x - 14, y - 14, 28, 28)}
            for i, (x, y, k) in enumerate(data["gems"])]
    collected = set()
    buttons = [{"rect": pygame.Rect(*b), "pressed": False} for b in data.get("buttons", [])]
    gates = [{"x": x, "bottom": b, "w": w, "h": h, "open": 0.0}
             for (x, b, w, h) in data.get("gates", [])]

    ambient = make_ambient(index)
    level_frames = 0
    level_start_score = score
    shake = 0
    particles.clear()

    for p in players:
        p.reset()


def gate_rect(g):
    h = int(g["h"] * (1 - g["open"]))
    return pygame.Rect(g["x"], g["bottom"] - h, g["w"], h)


def current_solids():
    solids = list(platforms)
    for g in gates:
        r = gate_rect(g)
        if r.height > 2:
            solids.append(r)
    return solids


def update_buttons_and_gates():
    any_pressed = False
    for b in buttons:
        pressed = any((not p.finished) and p.rect.colliderect(b["rect"]) for p in players)
        if pressed and not b["pressed"]:
            play("click")
        b["pressed"] = pressed
        if pressed:
            any_pressed = True

    for g in gates:
        full = pygame.Rect(g["x"], g["bottom"] - g["h"], g["w"], g["h"])
        blocked = any((not p.finished) and p.rect.colliderect(full) for p in players)
        if any_pressed or blocked:
            g["open"] = min(1.0, g["open"] + 0.04)
        else:
            g["open"] = max(0.0, g["open"] - 0.02)


# ----------------------------------------------------------
# GAMEPLAY LOGIC
# ----------------------------------------------------------
def collect_gems():
    global score
    for g in gems:
        if g["id"] in collected:
            continue
        owner = fireboy if g["kind"] == "fire" else watergirl
        if not owner.finished and owner.rect.colliderect(g["rect"]):
            collected.add(g["id"])
            score += 10
            cols = [(255, 120, 100), (255, 220, 120), WHITE] if g["kind"] == "fire" \
                else [(120, 190, 255), (180, 240, 255), WHITE]
            burst(g["x"], g["y"], cols, n=16, speed=4.5, life=34, size=5)
            play("gem")


def kill_players(who, cause):
    global lives, shake

    lives -= 1
    shake = 16
    play("death")

    cols = [(255, 120, 60), (255, 210, 90)] if who.element == "fire" \
        else [(90, 170, 255), (170, 230, 255)]
    burst(who.rect.centerx, who.rect.centery, cols, n=26, speed=5.5, life=40, size=6)

    if cause == "lava":
        show_message("Watergirl can't touch the lava!")
    elif cause == "water":
        show_message("Fireboy can't touch the water!")
    elif cause == "goo":
        show_message("Green goo is deadly for everyone!")
    else:
        show_message("Careful! Watch your step!")

    for p in players:
        p.reset()
    for g in gates:
        g["open"] = 0.0

    if lives <= 0:
        change_state("game_over")


def check_hazards():
    for hz in hazards:
        kill_rect = hz["rect"].inflate(-12, -10)
        for p in players:
            if p.finished or p.invulnerable > 0:
                continue
            if not p.rect.colliderect(kill_rect):
                continue
            safe = SAFE[hz["kind"]]
            if safe is None or p.element != safe:
                kill_players(p, hz["kind"])
                return


def check_exits():
    if not fireboy.finished and fireboy.rect.colliderect(fire_exit.inflate(-14, 0)):
        fireboy.finished = True
        play("door")
        burst(fire_exit.centerx, fire_exit.centery, [(255, 150, 60), (255, 220, 100)], 18, 4, 30, 5)
    if not watergirl.finished and watergirl.rect.colliderect(water_exit.inflate(-14, 0)):
        watergirl.finished = True
        play("door")
        burst(water_exit.centerx, water_exit.centery, [(90, 170, 255), (170, 235, 255)], 18, 4, 30, 5)
    return fireboy.finished and watergirl.finished


def finish_level():
    global score, last_bonus, last_stars

    secs = level_frames / FPS
    last_bonus = max(0, int(90 - secs)) * 2
    score += last_bonus

    ratio = len(collected) / max(1, len(gems))
    last_stars = 3 if ratio >= 1 else (2 if ratio >= 0.5 else 1)

    play("win")
    for _ in range(5):
        burst(random.randint(250, 750), random.randint(150, 350),
              [GOLD, PINK, CYAN, GREEN, ORANGE], n=14, speed=6, life=60, size=6)
    change_state("level_complete")


def restart_game():
    global level_index, lives, score
    level_index = 0
    lives = 3
    score = 0
    show_message("", 0)
    load_level(level_index)
    change_state("playing")


def restart_level():
    global score
    score = level_start_score
    load_level(level_index)
    show_message("Level restarted!", 70)


def next_level():
    global level_index
    if level_index < len(LEVELS) - 1:
        level_index += 1
        load_level(level_index)
        change_state("playing")
    else:
        play("win")
        change_state("victory")


def handle_player_effects(p):
    cx, bottom = p.rect.centerx, p.rect.bottom

    if p.event_jump:
        p.event_jump = False
        play("jump")
        for _ in range(5):
            spawn_particle(cx + random.uniform(-8, 8), bottom, random.uniform(-1.2, 1.2),
                           random.uniform(-0.6, 0), 18, (220, 220, 235), 4, 0.02)

    if p.event_land > 0:
        if p.event_land > 7:
            for _ in range(7):
                spawn_particle(cx + random.uniform(-10, 10), bottom, random.uniform(-2, 2),
                               random.uniform(-1, 0), 20, (220, 220, 235), 4, 0.03)
        p.event_land = 0.0

    if p.finished:
        return

    # little trail / hair particles
    if level_frames % 3 == 0:
        if p.element == "fire":
            spawn_particle(cx + random.uniform(-8, 8), p.rect.y - 4, random.uniform(-0.4, 0.4),
                           random.uniform(-1.8, -0.8), 22,
                           random.choice([(255, 140, 40), (255, 210, 80)]), 4, -0.02)
        elif level_frames % 6 == 0:
            spawn_particle(cx + random.uniform(-6, 6), p.rect.y + 10, random.uniform(-0.3, 0.3),
                           random.uniform(0.2, 0.8), 26, (130, 200, 255), 3, 0.08)

    if p.moving and p.on_ground and level_frames % 4 == 0:
        col = (255, 150, 70) if p.element == "fire" else (130, 200, 255)
        spawn_particle(cx - p.facing * 10, bottom - 3, -p.facing * 0.6,
                       random.uniform(-0.6, 0), 16, col, 3, 0.0)


def update_playing(keys):
    global level_frames
    level_frames += 1

    solids = current_solids()
    for p in players:
        p.update(keys, solids)
        handle_player_effects(p)

    update_buttons_and_gates()
    collect_gems()
    check_hazards()
    if state != "playing":
        return

    for p in players:
        if not p.finished and p.rect.top > HEIGHT:
            kill_players(p, "fall")
            return

    if check_exits():
        finish_level()


# ----------------------------------------------------------
# DRAWING
# ----------------------------------------------------------
def draw_platforms():
    pal = THEMES[LEVELS[level_index]["theme"]]
    base = pal["plat"]
    dark = tuple(max(0, c - 28) for c in base)
    light = tuple(min(255, c + 30) for c in base)

    for p in platforms:
        pygame.draw.rect(screen, base, p, border_radius=6)

        row = 0
        yy = p.y
        while yy < p.bottom:
            pygame.draw.line(screen, dark, (p.x + 2, yy), (p.right - 2, yy))
            xx = p.x + (20 if row % 2 else 0)
            while xx < p.right:
                pygame.draw.line(screen, dark, (xx, yy), (xx, min(yy + 18, p.bottom)))
                xx += 40
            yy += 18
            row += 1

        pygame.draw.rect(screen, pal["edge"], (p.x, p.y, p.width, 8),
                         border_top_left_radius=6, border_top_right_radius=6)
        pygame.draw.line(screen, light, (p.x + 4, p.y + 1), (p.right - 4, p.y + 1), 1)
        pygame.draw.rect(screen, (18, 18, 34), p, 2, border_radius=6)

        for x in range(p.x + 14, p.right - 8, 26):
            pygame.draw.circle(screen, light, (x, p.y + 3), 2)


def draw_hazards():
    t = pygame.time.get_ticks()
    for hz in hazards:
        r = hz["rect"]
        kind = hz["kind"]

        if kind == "lava":
            base, top, glow = (205, 50, 30), (255, 150, 40), (255, 210, 90)
        elif kind == "water":
            base, top, glow = (40, 110, 225), (80, 170, 255), (170, 230, 255)
        else:
            base, top, glow = (62, 150, 56), (100, 205, 80), (190, 255, 130)

        pts = [(r.left, r.bottom)]
        for x in range(r.left, r.right + 1, 5):
            pts.append((x, r.y + math.sin(t / 220.0 + x * 0.09) * 2.5))
        pts.append((r.right, r.bottom))
        pygame.draw.polygon(screen, base, pts)

        pygame.draw.rect(screen, top, (r.x, r.y + 6, r.width, 8))
        for x in range(r.x + 10, r.right - 5, 18):
            wave = math.sin(t / 180.0 + x) * 3
            pygame.draw.circle(screen, glow, (x, int(r.y + 6 + wave)), 3)

        # bubbles
        for k in range(2):
            bx = r.x + 14 + ((t // 12 + k * 37 + r.x) % max(1, r.width - 28))
            by = r.bottom - ((t // 20 + k * 11) % r.height)
            pygame.draw.circle(screen, glow, (int(bx), int(by)), 2, 1)

        # stone rims
        pygame.draw.rect(screen, (46, 44, 62), (r.x - 4, r.y - 3, 6, r.height + 3), border_radius=3)
        pygame.draw.rect(screen, (46, 44, 62), (r.right - 2, r.y - 3, 6, r.height + 3), border_radius=3)


def draw_gems():
    t = pygame.time.get_ticks()
    for g in gems:
        if g["id"] in collected:
            continue
        bob = math.sin(t / 250.0 + g["id"]) * 3
        size = 11 + math.sin(t / 200.0 + g["id"]) * 1.2

        glow_col = (255, 110, 90) if g["kind"] == "fire" else (110, 180, 255)
        pygame.draw.circle(screen, glow_col, (g["x"], int(g["y"] + bob)), int(size + 5), 1)
        draw_gem_shape(g["x"], int(g["y"] + bob), size, g["kind"])


def draw_door(rect, element, finished):
    t = pygame.time.get_ticks()

    frame = pygame.Rect(rect.x - 7, rect.y - 9, rect.w + 14, rect.h + 9)
    pygame.draw.rect(screen, (78, 72, 94), frame,
                     border_top_left_radius=28, border_top_right_radius=28)
    pygame.draw.rect(screen, (30, 28, 46), frame, 3,
                     border_top_left_radius=28, border_top_right_radius=28)

    if element == "fire":
        dark_c, bright_c, sym = (150, 34, 28), (255, 140, 50), (255, 220, 90)
    else:
        dark_c, bright_c, sym = (30, 76, 170), (90, 180, 255), (200, 240, 255)

    pygame.draw.rect(screen, dark_c, rect,
                     border_top_left_radius=24, border_top_right_radius=24)
    inner = rect.inflate(-12, -12)
    inner.y += 4
    pygame.draw.rect(screen, bright_c if finished else dark_c, inner,
                     border_top_left_radius=18, border_top_right_radius=18)

    cx, cy = rect.centerx, rect.centery - 6
    if element == "fire":
        pygame.draw.polygon(screen, sym, [(cx, cy - 14), (cx + 9, cy + 2), (cx + 5, cy + 12),
                                          (cx - 5, cy + 12), (cx - 9, cy + 2)])
    else:
        pygame.draw.circle(screen, sym, (cx, cy + 5), 8)
        pygame.draw.polygon(screen, sym, [(cx, cy - 14), (cx - 7, cy + 3), (cx + 7, cy + 3)])

    if finished:
        pulse = 4 + int(math.sin(t / 150.0) * 2)
        pygame.draw.rect(screen, sym, frame.inflate(pulse, pulse), 2,
                         border_top_left_radius=30, border_top_right_radius=30)


def draw_buttons():
    for b in buttons:
        r = b["rect"]
        pygame.draw.rect(screen, (60, 56, 78), (r.x - 4, r.bottom - 4, r.w + 8, 6), border_radius=3)
        h = 3 if b["pressed"] else r.h
        col = (110, 255, 130) if b["pressed"] else (255, 90, 90)
        pygame.draw.rect(screen, col, (r.x, r.bottom - h, r.w, h), border_radius=4)
        pygame.draw.rect(screen, (30, 28, 46), (r.x, r.bottom - h, r.w, h), 1, border_radius=4)


def draw_gates():
    t = pygame.time.get_ticks()
    for g in gates:
        r = gate_rect(g)
        if r.height <= 0:
            continue
        pygame.draw.rect(screen, (130, 105, 190), r, border_radius=4)
        for yy in range(r.y + 10, r.bottom, 16):
            pygame.draw.line(screen, (80, 62, 130), (r.x, yy), (r.right, yy), 2)
        pygame.draw.rect(screen, (190, 165, 240), (r.x + 3, r.y, 4, r.height))
        pygame.draw.rect(screen, (30, 24, 56), r, 2, border_radius=4)
        pygame.draw.rect(screen, GOLD, (r.x - 3, r.y - 6, r.w + 6, 8), border_radius=3)

        if g["open"] < 1.0:
            lamp = (255, 90, 90) if int(t / 300) % 2 == 0 else (150, 40, 40)
            pygame.draw.circle(screen, lamp, (r.centerx, r.y - 14), 5)


def draw_hud():
    pygame.draw.rect(screen, (26, 24, 44), (0, 0, WIDTH, 80))
    pygame.draw.rect(screen, (96, 82, 62), (0, 76, WIDTH, 6))
    pygame.draw.line(screen, GOLD, (0, 75), (WIDTH, 75), 1)

    data = LEVELS[level_index]
    draw_text(data["name"], font, GOLD, 24, 12, center=False)
    draw_text(f"LEVEL {level_index + 1} / {len(LEVELS)}", small_font, WHITE, 26, 46, center=False)

    fire_total = sum(1 for g in gems if g["kind"] == "fire")
    water_total = sum(1 for g in gems if g["kind"] == "water")
    fire_got = sum(1 for g in gems if g["kind"] == "fire" and g["id"] in collected)
    water_got = sum(1 for g in gems if g["kind"] == "water" and g["id"] in collected)

    draw_gem_shape(310, 38, 10, "fire")
    draw_text(f"{fire_got}/{fire_total}", mid_font, WHITE, 330, 26, center=False)
    draw_gem_shape(410, 38, 10, "water")
    draw_text(f"{water_got}/{water_total}", mid_font, WHITE, 430, 26, center=False)

    for i in range(3):
        draw_heart(540 + i * 30, 36, (255, 80, 110) if i < lives else (70, 60, 85))

    secs = int(level_frames / FPS)
    draw_text(f"TIME {secs // 60}:{secs % 60:02d}", mid_font, CYAN, 670, 26, center=False)
    img = mid_font.render(f"SCORE {score}", True, GOLD)
    screen.blit(img, (WIDTH - img.get_width() - 24, 26))


def draw_toast():
    if message_timer > 0 and message:
        img = big_font.render(message, True, PINK)
        box = img.get_rect(center=(WIDTH // 2, 125)).inflate(40, 18)
        s = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.rect(s, (15, 15, 35, 190), s.get_rect(), border_radius=16)
        screen.blit(s, box.topleft)
        screen.blit(img, img.get_rect(center=box.center))


def draw_game_scene():
    theme = LEVELS[level_index]["theme"]
    screen.blit(get_bg(theme), (0, 0))
    draw_ambient(theme, ambient)
    draw_platforms()
    draw_buttons()
    draw_hazards()
    draw_gems()
    draw_door(fire_exit, "fire", fireboy.finished)
    draw_door(water_exit, "water", watergirl.finished)
    draw_gates()
    fireboy.draw()
    watergirl.draw()
    draw_particles()
    draw_hud()
    draw_toast()


def draw_menu():
    screen.blit(get_bg("forest"), (0, 0))
    draw_ambient("forest", menu_ambient)

    t = pygame.time.get_ticks()

    # title
    for off, col in ((4, (140, 60, 20)), (0, GOLD)):
        img = title_font.render("FIREBOY & WATERGIRL", True, col)
        screen.blit(img, img.get_rect(center=(WIDTH // 2 + off // 2, 110 + off)))
    draw_text("MAGICAL TEMPLE ADVENTURE", font, CYAN, WIDTH // 2, 172)

    # big characters
    for element, x, face in (("fire", 380, 1), ("water", 620, -1)):
        bob = math.sin(t / 300.0 + (0 if element == "fire" else 1.5)) * 7
        tmp = pygame.Surface((60, 82), pygame.SRCALPHA)
        draw_character(tmp, 30, 24, element, face, t // 40, False, True, t)
        big = pygame.transform.smoothscale(tmp, (150, 205))
        screen.blit(big, big.get_rect(center=(x, 305 + bob)))

    # play button
    mouse = pygame.mouse.get_pos()
    hover = menu_button.collidepoint(mouse)
    pulse = int(math.sin(t / 250.0) * 3)
    btn = menu_button.inflate(pulse * 2 + (10 if hover else 0), pulse * 2 + (6 if hover else 0))
    pygame.draw.rect(screen, (30, 110, 70), btn.move(0, 5), border_radius=20)
    pygame.draw.rect(screen, (110, 235, 150) if hover else GREEN, btn, border_radius=20)
    pygame.draw.rect(screen, WHITE, btn, 3, border_radius=20)
    draw_text("PLAY", big_font, WHITE, btn.centerx, btn.centery)

    draw_text("Press ENTER or click PLAY", small_font, WHITE, WIDTH // 2, 530)
    draw_text("FIREBOY: Arrow keys     WATERGIRL: A / D + W to jump",
              small_font, GOLD, WIDTH // 2, 563)
    draw_text("P = pause    R = restart level    ESC = menu / quit",
              small_font, (190, 200, 230), WIDTH // 2, 590)
    draw_text("Fireboy loves LAVA, Watergirl loves WATER - green goo kills both!",
              small_font, (190, 200, 230), WIDTH // 2, 617)


def draw_panel(rect):
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (20, 20, 46, 225), s.get_rect(), border_radius=24)
    screen.blit(s, rect.topleft)
    pygame.draw.rect(screen, GOLD, rect, 4, border_radius=24)


def draw_level_complete():
    draw_game_scene()
    dim_screen(130)
    panel = pygame.Rect(250, 130, 500, 400)
    draw_panel(panel)

    draw_text("LEVEL COMPLETE!", big_font, GOLD, WIDTH // 2, 180)

    for i in range(3):
        col = GOLD if i < last_stars else (70, 66, 90)
        draw_star(WIDTH // 2 - 80 + i * 80, 255, 32, col)

    draw_text(f"Gems: {len(collected)} / {len(gems)}", mid_font, WHITE, WIDTH // 2, 330)
    secs = int(level_frames / FPS)
    draw_text(f"Time: {secs // 60}:{secs % 60:02d}   Bonus: +{last_bonus}",
              mid_font, CYAN, WIDTH // 2, 365)
    draw_text(f"Score: {score}", font, GOLD, WIDTH // 2, 410)

    if int(pygame.time.get_ticks() / 450) % 2 == 0 or state_age() < 600:
        label = "Press ENTER for next level" if level_index < len(LEVELS) - 1 \
            else "Press ENTER to finish!"
        draw_text(label, mid_font, GREEN, WIDTH // 2, 480)


def draw_game_over():
    screen.blit(get_bg("candy"), (0, 0))
    dim_screen(160)
    draw_text("GAME OVER!", title_font, PINK, WIDTH // 2, 200)
    draw_text(f"Final Score: {score}", big_font, WHITE, WIDTH // 2, 300)
    draw_text("Press ENTER to try again", font, GOLD, WIDTH // 2, 390)
    draw_text("ESC = main menu", small_font, (190, 200, 230), WIDTH // 2, 440)


def draw_victory():
    screen.blit(get_bg("sky"), (0, 0))
    draw_particles()
    draw_text("YOU DID IT!", title_font, GOLD, WIDTH // 2, 170)
    draw_text("ALL WORLDS COMPLETED!", big_font, WHITE, WIDTH // 2, 250)
    draw_text(f"FINAL SCORE: {score}", big_font, CYAN, WIDTH // 2, 330)
    for i in range(3):
        draw_star(WIDTH // 2 - 90 + i * 90, 420, 34, GOLD)
    draw_text("Press ENTER for main menu", font, GOLD, WIDTH // 2, 520)


def draw_paused():
    draw_game_scene()
    dim_screen(150)
    draw_text("PAUSED", title_font, GOLD, WIDTH // 2, 260)
    draw_text("Press P or ENTER to continue", font, WHITE, WIDTH // 2, 340)
    draw_text("R = restart level    ESC = menu", small_font, (190, 200, 230), WIDTH // 2, 385)


# ----------------------------------------------------------
# MAIN LOOP
# ----------------------------------------------------------
menu_ambient = make_ambient(99)
load_level(0)  # so the scene variables always exist
change_state("menu")

ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)

running = True
while running:
    clock.tick(FPS)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if state == "menu":
                    running = False
                else:
                    change_state("menu")

            elif state == "menu":
                if event.key in ENTER_KEYS:
                    restart_game()

            elif state == "playing":
                if event.key == pygame.K_UP:
                    fireboy.request_jump()
                elif event.key == pygame.K_w:
                    watergirl.request_jump()
                elif event.key == pygame.K_p:
                    change_state("paused")
                elif event.key == pygame.K_r:
                    restart_level()

            elif state == "paused":
                if event.key in (pygame.K_p, pygame.K_RETURN, pygame.K_KP_ENTER):
                    change_state("playing")
                elif event.key == pygame.K_r:
                    restart_level()
                    change_state("playing")

            elif state == "level_complete":
                if event.key in ENTER_KEYS and state_age() > 600:
                    next_level()

            elif state == "game_over":
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and state_age() > 600:
                    restart_game()

            elif state == "victory":
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and state_age() > 600:
                    change_state("menu")

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if state == "menu" and menu_button.collidepoint(event.pos):
                restart_game()

    keys = pygame.key.get_pressed()

    if state == "playing":
        update_playing(keys)

    update_particles()

    if message_timer > 0:
        message_timer -= 1

    # victory fireworks
    if state == "victory" and random.random() < 0.08:
        burst(random.randint(150, 850), random.randint(100, 300),
              [GOLD, PINK, CYAN, GREEN, ORANGE], n=16, speed=6, life=60, size=6)

    # ---- draw ----
    if state == "menu":
        draw_menu()
    elif state == "playing":
        draw_game_scene()
    elif state == "paused":
        draw_paused()
    elif state == "level_complete":
        draw_level_complete()
    elif state == "game_over":
        draw_game_over()
    elif state == "victory":
        draw_victory()

    # screen shake
    if shake > 0:
        shake -= 1
        if state in ("playing", "game_over"):
            frame_copy = screen.copy()
            screen.fill((0, 0, 0))
            screen.blit(frame_copy, (random.randint(-5, 5), random.randint(-5, 5)))

    pygame.display.flip()

pygame.quit()
sys.exit()
