import math
import random
import sys
import pygame

# Neon Pong V2.1
# Controls:
#   Player 1: W / S
#   Player 2: Up / Down
#   Space: Pause
#   Enter: Select / Start
#   R: Restart after a game
#   Escape: Return to menu (or quit from menu)

pygame.init()

WIDTH, HEIGHT = 1000, 620
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Neon Pong")
CLOCK = pygame.time.Clock()
FPS = 60

BG = (8, 10, 25)
GRID = (17, 22, 48)
WHITE = (235, 245, 255)
MUTED = (130, 150, 185)
CYAN = (35, 235, 255)
PINK = (255, 55, 190)
PURPLE = (160, 90, 255)
YELLOW = (255, 225, 75)
GREEN = (80, 255, 160)
RED = (255, 90, 100)

PADDLE_W, PADDLE_H = 15, 105
PADDLE_SPEED = 7
BALL_SIZE = 16
BASE_SPEED_X = 5.2
BASE_SPEED_Y = 3.4
WINNING_SCORE = 7

FONT = pygame.font.Font(None, 64)
MED_FONT = pygame.font.Font(None, 38)
SMALL_FONT = pygame.font.Font(None, 25)
TINY_FONT = pygame.font.Font(None, 20)

left_paddle = pygame.Rect(42, HEIGHT // 2 - PADDLE_H // 2, PADDLE_W, PADDLE_H)
right_paddle = pygame.Rect(WIDTH - 42 - PADDLE_W, HEIGHT // 2 - PADDLE_H // 2, PADDLE_W, PADDLE_H)

POWERUP_TYPES = {
    "SLOW": {"color": CYAN, "label": "SLOW", "duration": 6.0},
    "FAST": {"color": YELLOW, "label": "FAST", "duration": 6.0},
    "MULTI": {"color": PURPLE, "label": "MULTI", "duration": 0.0},
    "INVIS": {"color": PINK, "label": "INVIS", "duration": 1.0},
}

balls = []
powerups = []
spawn_timer = 0.0
left_score = 0
right_score = 0
paused = False
game_over = False
scene = "menu"
last_point_text = ""
message_timer = 0.0
active_effects = {1: [], 2: []}


class Ball:
    def __init__(self, x=None, y=None, direction=1, speed_scale=1.0, angle=None):
        self.rect = pygame.Rect(0, 0, BALL_SIZE, BALL_SIZE)
        self.rect.center = (WIDTH // 2 if x is None else x,
                            HEIGHT // 2 if y is None else y)
        self.direction = 1 if direction >= 0 else -1
        self.speed_scale = speed_scale
        self.vx = BASE_SPEED_X * self.direction * speed_scale
        if angle is None:
            angle = random.uniform(-0.55, 0.55)
        self.vy = BASE_SPEED_Y * math.sin(angle) * speed_scale
        if abs(self.vy) < 1.5 * speed_scale:
            self.vy = random.choice([-1, 1]) * 1.5 * speed_scale
        self.invisible_until = 0.0
        self.effect_until = 0.0
        self.effect_kind = None
        self.trail = []

    def update(self, dt):
        now = pygame.time.get_ticks() / 1000.0
        if self.effect_until and now >= self.effect_until:
            # Restore the ball's pre-effect velocity without changing its direction.
            if self.speed_scale:
                self.vx /= self.speed_scale
                self.vy /= self.speed_scale
            self.effect_until = 0.0
            self.effect_kind = None
            self.speed_scale = 1.0

        self.rect.x += round(self.vx)
        self.rect.y += round(self.vy)

        if self.rect.top <= 14:
            self.rect.top = 14
            self.vy = abs(self.vy)
        elif self.rect.bottom >= HEIGHT - 14:
            self.rect.bottom = HEIGHT - 14
            self.vy = -abs(self.vy)

        self.trail.append(self.rect.center)
        if len(self.trail) > 7:
            self.trail.pop(0)

    def _rescale_velocity(self):
        direction = 1 if self.vx >= 0 else -1
        self.vx = abs(self.vx) * direction
        self.vy = self.vy

    def apply_speed(self, kind):
        now = pygame.time.get_ticks() / 1000.0
        direction = 1 if self.vx >= 0 else -1
        if kind == "SLOW":
            self.speed_scale = 0.68
        elif kind == "FAST":
            self.speed_scale = 1.38
        self.vx = BASE_SPEED_X * self.speed_scale * direction
        self.vy = max(-5.5, min(5.5, self.vy * self.speed_scale))
        self.effect_kind = kind
        self.effect_until = now + POWERUP_TYPES[kind]["duration"]

    def draw(self, surface):
        now = pygame.time.get_ticks() / 1000.0
        if now < self.invisible_until:
            # Briefly invisible, but still fully active for collisions.
            return
        for i, pos in enumerate(self.trail[:-1]):
            trail_color = (20 + i * 3, 80 + i * 8, 110 + i * 10)
            pygame.draw.circle(surface, trail_color, pos, max(2, i + 2))

        # A compact animated tornado replaces the plain Pong ball.
        cx, cy = self.rect.center
        spin = now * 5.5
        cloud_y = cy - 5
        pygame.draw.circle(surface, (95, 220, 245), (cx - 5, cloud_y), 5)
        pygame.draw.circle(surface, (175, 245, 255), (cx + 1, cloud_y - 2), 6)
        pygame.draw.circle(surface, (95, 220, 245), (cx + 6, cloud_y + 1), 4)
        funnel = [(cx - 7, cy - 3), (cx + 7, cy - 3),
                  (cx + 3, cy + 7), (cx + 1, cy + 10),
                  (cx - 1, cy + 10), (cx - 3, cy + 7)]
        pygame.draw.polygon(surface, CYAN, funnel)
        pygame.draw.polygon(surface, WHITE, [(cx - 4, cy), (cx + 4, cy),
                                             (cx + 1, cy + 6), (cx - 1, cy + 6)])
        # Small rotating wind streaks make the funnel read as a tornado.
        for radius, phase in ((8, 0.0), (5, 2.2)):
            a = spin + phase
            start = (cx + math.cos(a) * radius, cy + math.sin(a) * radius * 0.55)
            end = (cx + math.cos(a + 1.0) * (radius - 2),
                   cy + math.sin(a + 1.0) * (radius - 2) * 0.55)
            pygame.draw.line(surface, WHITE, start, end, 2)


class PowerUp:
    def __init__(self):
        self.kind = random.choice(list(POWERUP_TYPES.keys()))
        self.rect = pygame.Rect(0, 0, 28, 28)
        self.rect.center = (
            random.randint(WIDTH // 4, WIDTH * 3 // 4),
            random.randint(90, HEIGHT - 90),
        )
        self.created = pygame.time.get_ticks() / 1000.0
        self.color = POWERUP_TYPES[self.kind]["color"]

    def draw(self, surface):
        now = pygame.time.get_ticks() / 1000.0
        pulse = 1 + int(1.5 * math.sin(now * 5))
        cx, cy = self.rect.center
        # Keep the pickup compact: a small neon halo around a tiny Miku-inspired
        # chibi sprite. Hair color is the visual identifier for each power-up.
        pygame.draw.circle(surface, self.color, (cx, cy), 17 + pulse, 1)
        hair = {
            "SLOW": (55, 225, 255),       # aqua
            "FAST": (255, 190, 65),       # golden orange
            "MULTI": (175, 105, 255),     # violet
            "INVIS": (255, 90, 190),      # pink
        }[self.kind]

        # Twin tails, head, face and tiny outfit; all drawn in-game so no
        # external image assets are required.
        pygame.draw.line(surface, hair, (cx - 5, cy - 1), (cx - 9, cy + 7), 3)
        pygame.draw.line(surface, hair, (cx + 5, cy - 1), (cx + 9, cy + 7), 3)
        pygame.draw.ellipse(surface, hair, (cx - 8, cy - 10, 16, 14))
        pygame.draw.ellipse(surface, (255, 220, 205), (cx - 5, cy - 7, 10, 10))
        pygame.draw.rect(surface, (35, 45, 75), (cx - 5, cy + 3, 10, 9), border_radius=3)
        pygame.draw.line(surface, CYAN if self.kind != "INVIS" else PINK,
                         (cx - 4, cy + 5), (cx + 4, cy + 5), 2)
        pygame.draw.circle(surface, WHITE, (cx - 2, cy - 3), 1)
        pygame.draw.circle(surface, WHITE, (cx + 2, cy - 3), 1)


def make_ball(direction=1):
    return Ball(direction=direction)


def reset_rally(direction=1):
    global balls, powerups, spawn_timer, active_effects
    balls = [make_ball(direction)]
    powerups = []
    spawn_timer = random.uniform(3.0, 5.0)
    active_effects = {1: [], 2: []}


def reset_game():
    global left_score, right_score, paused, game_over, scene, last_point_text
    left_score = 0
    right_score = 0
    paused = False
    game_over = False
    last_point_text = ""
    left_paddle.centery = HEIGHT // 2
    right_paddle.centery = HEIGHT // 2
    reset_rally(1)
    scene = "game"


def add_powerup_effect(ball, owner, kind):
    global balls
    if kind in ("SLOW", "FAST"):
        ball.apply_speed(kind)
    elif kind == "INVIS":
        ball.invisible_until = pygame.time.get_ticks() / 1000.0 + 1.0
    elif kind == "MULTI" and len(balls) == 1:
        # The original ball keeps its current speed. The new ball is deliberately slower.
        new_direction = -1 if ball.vx >= 0 else 1
        new_ball = Ball(
            x=ball.rect.centerx,
            y=ball.rect.centery,
            direction=new_direction,
            speed_scale=0.68,
            angle=random.choice([-0.9, -0.55, 0.55, 0.9]),
        )
        balls.append(new_ball)


def collect_powerup(ball, powerup):
    # Award to the player on the side the ball is moving AWAY FROM:
    # left-to-right => Player 1 (left); right-to-left => Player 2 (right).
    owner = 1 if ball.vx > 0 else 2
    add_powerup_effect(ball, owner, powerup.kind)
    powerups.remove(powerup)


def score_point(scoring_player):
    global left_score, right_score, game_over, last_point_text, message_timer
    if scoring_player == 1:
        left_score += 1
        last_point_text = "PLAYER 1 SCORES"
    else:
        right_score += 1
        last_point_text = "PLAYER 2 SCORES"
    message_timer = 0.9
    reset_rally(-1 if scoring_player == 1 else 1)
    if left_score >= WINNING_SCORE or right_score >= WINNING_SCORE:
        game_over = True


def draw_background():
    SCREEN.fill(BG)
    for x in range(0, WIDTH, 40):
        pygame.draw.line(SCREEN, GRID, (x, 0), (x, HEIGHT), 1)
    for y in range(0, HEIGHT, 40):
        pygame.draw.line(SCREEN, GRID, (0, y), (WIDTH, y), 1)
    pygame.draw.line(SCREEN, (45, 65, 105), (WIDTH // 2, 18), (WIDTH // 2, HEIGHT - 18), 2)
    for y in range(20, HEIGHT, 24):
        pygame.draw.line(SCREEN, (25, 37, 68), (WIDTH // 2 - 2, y), (WIDTH // 2 + 2, y + 10), 2)


def draw_text_center(text, font, color, y):
    image = font.render(text, True, color)
    SCREEN.blit(image, image.get_rect(center=(WIDTH // 2, y)))


def draw_game():
    draw_background()
    pygame.draw.rect(SCREEN, CYAN, left_paddle, border_radius=7)
    pygame.draw.rect(SCREEN, PINK, right_paddle, border_radius=7)
    pygame.draw.rect(SCREEN, (15, 65, 80), left_paddle.inflate(8, 8), 2, border_radius=9)
    pygame.draw.rect(SCREEN, (75, 25, 65), right_paddle.inflate(8, 8), 2, border_radius=9)

    for powerup in powerups:
        powerup.draw(SCREEN)
    for ball in balls:
        ball.draw(SCREEN)

    draw_text_center(str(left_score), FONT, CYAN, 62)
    draw_text_center(str(right_score), FONT, PINK, 62)
    SCREEN.blit(SMALL_FONT.render("PLAYER 1", True, CYAN), (WIDTH // 2 - 180, 35))
    SCREEN.blit(SMALL_FONT.render("PLAYER 2", True, PINK), (WIDTH // 2 + 85, 35))

    controls = "P1 W/S   |   P2 UP/DOWN   |   SPACE PAUSE   |   ESC MENU"
    draw_text_center(controls, TINY_FONT, MUTED, HEIGHT - 20)

    if len(balls) > 1:
        tag = SMALL_FONT.render("MULTI-BALL", True, PURPLE)
        SCREEN.blit(tag, tag.get_rect(center=(WIDTH // 2, 112)))

    if message_timer > 0:
        draw_text_center(last_point_text, SMALL_FONT, WHITE, HEIGHT // 2 - 55)

    if paused:
        draw_text_center("PAUSED", FONT, WHITE, HEIGHT // 2)
        draw_text_center("Press SPACE to resume", SMALL_FONT, MUTED, HEIGHT // 2 + 45)

    if game_over:
        winner = "PLAYER 1 WINS!" if left_score >= WINNING_SCORE else "PLAYER 2 WINS!"
        draw_text_center(winner, FONT, YELLOW, HEIGHT // 2 - 20)
        draw_text_center("Press R to play again  |  ESC for menu", SMALL_FONT, WHITE, HEIGHT // 2 + 35)


def draw_menu():
    draw_background()
    draw_text_center("NEON PONG", FONT, CYAN, 155)
    draw_text_center("ARCADE EDITION", SMALL_FONT, PINK, 205)
    draw_text_center("PRESS ENTER TO START", MED_FONT, WHITE, 330)
    draw_text_center("HOW TO PLAY: H", SMALL_FONT, MUTED, 390)
    draw_text_center("ESC TO QUIT", SMALL_FONT, MUTED, 430)
    draw_text_center("FIRST TO 7 POINTS WINS", TINY_FONT, PURPLE, 510)


def draw_instructions():
    draw_background()
    draw_text_center("HOW TO PLAY", FONT, CYAN, 95)
    lines = [
        ("PLAYER 1", "W / S", CYAN),
        ("PLAYER 2", "UP / DOWN", PINK),
        ("PAUSE", "SPACE", WHITE),
        ("MENU", "ESC", WHITE),
        ("SLOW / FAST", "Changes the ball speed for 6 seconds", CYAN),
        ("MULTI-BALL", "Adds a second, slower ball", PURPLE),
        ("INVISIBILITY", "Hides the ball for 1 second; collisions still count", PINK),
    ]
    y = 180
    for heading, detail, color in lines:
        left = MED_FONT.render(heading, True, color)
        right = SMALL_FONT.render(detail, True, WHITE)
        SCREEN.blit(left, (180, y))
        SCREEN.blit(right, (470, y + 7))
        y += 48
    draw_text_center("POWER-UPS ARE COLLECTED BY THE BALL", SMALL_FONT, YELLOW, 545)
    draw_text_center("Press H or ESC to return", TINY_FONT, MUTED, 585)


def update_game(dt):
    global spawn_timer, message_timer
    if message_timer > 0:
        message_timer = max(0, message_timer - dt)

    keys = pygame.key.get_pressed()
    if keys[pygame.K_w]:
        left_paddle.y -= PADDLE_SPEED
    if keys[pygame.K_s]:
        left_paddle.y += PADDLE_SPEED
    if keys[pygame.K_UP]:
        right_paddle.y -= PADDLE_SPEED
    if keys[pygame.K_DOWN]:
        right_paddle.y += PADDLE_SPEED

    left_paddle.top = max(14, left_paddle.top)
    left_paddle.bottom = min(HEIGHT - 14, left_paddle.bottom)
    right_paddle.top = max(14, right_paddle.top)
    right_paddle.bottom = min(HEIGHT - 14, right_paddle.bottom)

    for ball in list(balls):
        ball.update(dt)

        if ball.rect.colliderect(left_paddle) and ball.vx < 0:
            ball.rect.left = left_paddle.right
            ball.vx = abs(ball.vx) * 1.035
            offset = (ball.rect.centery - left_paddle.centery) / (PADDLE_H / 2)
            ball.vy += offset * 1.35
            ball.vy = max(-6.5, min(6.5, ball.vy))

        if ball.rect.colliderect(right_paddle) and ball.vx > 0:
            ball.rect.right = right_paddle.left
            ball.vx = -abs(ball.vx) * 1.035
            offset = (ball.rect.centery - right_paddle.centery) / (PADDLE_H / 2)
            ball.vy += offset * 1.35
            ball.vy = max(-6.5, min(6.5, ball.vy))

        for powerup in list(powerups):
            if ball.rect.colliderect(powerup.rect):
                collect_powerup(ball, powerup)
                break

        # A point ends the rally immediately. If two balls are active, only
        # the first ball to cross a boundary can score; all balls are reset.
        if ball.rect.right < 0:
            score_point(2)
            return
        if ball.rect.left > WIDTH:
            score_point(1)
            return

    spawn_timer -= dt
    if spawn_timer <= 0 and len(powerups) < 2:
        powerups.append(PowerUp())
        spawn_timer = random.uniform(5.0, 8.0)

    now = pygame.time.get_ticks() / 1000.0
    powerups[:] = [p for p in powerups if now - p.created < 10.0]


reset_rally(1)

while True:
    dt = CLOCK.tick(FPS) / 1000.0
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if scene == "menu":
                    pygame.quit()
                    sys.exit()
                scene = "menu"
                paused = False
            elif scene == "menu":
                if event.key == pygame.K_RETURN:
                    reset_game()
                elif event.key == pygame.K_h:
                    scene = "instructions"
            elif scene == "instructions":
                if event.key in (pygame.K_h, pygame.K_RETURN):
                    scene = "menu"
            elif scene == "game":
                if event.key == pygame.K_SPACE and not game_over:
                    paused = not paused
                elif event.key == pygame.K_r and game_over:
                    reset_game()

    if scene == "menu":
        draw_menu()
    elif scene == "instructions":
        draw_instructions()
    elif scene == "game":
        if not paused and not game_over:
            update_game(dt)
        draw_game()

    pygame.display.flip()
