import math
import random
import sys
import pygame

pygame.init()
try:
    pygame.mixer.init()
except pygame.error:
    pass

W, H, FPS, WIN_SCORE = 1000, 600, 60, 7
BG = (7, 9, 24)
WHITE = (238, 247, 255)
CYAN = (55, 235, 255)
PINK = (255, 65, 190)
PURPLE = (165, 105, 255)
YELLOW = (255, 220, 80)
MUTED = (115, 132, 165)
PANEL = (17, 22, 46)

screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("NEON PONG")
clock = pygame.time.Clock()
title_font = pygame.font.Font(None, 92)
large_font = pygame.font.Font(None, 58)
medium_font = pygame.font.Font(None, 34)
small_font = pygame.font.Font(None, 23)

def tone(frequency, duration=0.07):
    try:
        rate = 22050
        samples = [int(4500 * math.sin(2 * math.pi * frequency * i / rate) *
                       min(1, i / 250, (int(rate * duration) - i) / 450))
                   for i in range(int(rate * duration))]
        import array
        return pygame.mixer.Sound(buffer=array.array("h", samples).tobytes())
    except Exception:
        return None

sounds = {name: tone(freq, dur) for name, freq, dur in [
    ("hit", 650, .05), ("wall", 340, .05), ("score", 220, .15),
    ("power", 900, .12), ("win", 740, .28)]}

def sfx(name):
    if sounds.get(name):
        try:
            sounds[name].play()
        except pygame.error:
            pass

def text(label, font, color, center):
    image = font.render(label, True, color)
    screen.blit(image, image.get_rect(center=center))

def background(t):
    screen.fill(BG)
    for y in range(0, H, 5):
        pygame.draw.line(screen, (10, 14, 31), (0, y), (W, y))
    pygame.draw.line(screen, (38, 65, 100), (W // 2, 20), (W // 2, H - 20), 2)
    for y in range(25, H - 20, 30):
        pygame.draw.circle(screen, (45, 65, 95), (W // 2, y), 2)

def button(rect, label, active=False):
    color = CYAN if active else MUTED
    pygame.draw.rect(screen, PANEL, rect, border_radius=9)
    pygame.draw.rect(screen, color, rect, 2, border_radius=9)
    text(label, medium_font, WHITE, rect.center)

def fresh_ball(direction=None):
    direction = direction if direction is not None else random.choice([-1, 1])
    ball = pygame.Rect(W // 2 - 8, H // 2 - 8, 16, 16)
    return ball, 5.2 * direction, random.choice([-3.5, -2.5, 2.5, 3.5])

def draw_menu(selection, t):
    background(t)
    text("NEON PONG", title_font, CYAN, (W // 2, 145))
    text("TWO-PLAYER ARCADE", small_font, MUTED, (W // 2, 205))
    labels = ["START GAME", "HOW TO PLAY", "QUIT"]
    rects = [pygame.Rect(W // 2 - 145, 270 + i * 66, 290, 50) for i in range(3)]
    for i, (r, label) in enumerate(zip(rects, labels)):
        button(r, label, i == selection)
    text("PLAYER 1: W / S      PLAYER 2: UP / DOWN", small_font, MUTED, (W // 2, 535))
    return rects

def draw_help(t):
    background(t)
    text("HOW TO PLAY", large_font, CYAN, (W // 2, 110))
    lines = [
        "Player 1 moves with W and S.",
        "Player 2 moves with the UP and DOWN arrows.",
        "First player to 7 points wins.",
        "Collect a glowing power-up with your paddle.",
        "WIDE enlarges your paddle. SLOW slows the ball.",
        "BOOST makes the ball faster. Effects last 6 seconds.",
        "Press ENTER or ESC to return to the menu."
    ]
    for i, line in enumerate(lines):
        text(line, small_font, WHITE if i < 3 else MUTED, (W // 2, 195 + i * 43))

def draw_game(left, right, ball, scores, power, effects, paused, over, winner, t):
    background(t)
    for paddle, color in ((left, CYAN), (right, PINK)):
        pygame.draw.rect(screen, color, paddle.inflate(10, 10), 2, border_radius=7)
        pygame.draw.rect(screen, WHITE, paddle, border_radius=5)
    pygame.draw.circle(screen, CYAN, ball.center, 16, 2)
    pygame.draw.ellipse(screen, WHITE, ball)
    text(str(scores[0]), title_font, CYAN, (W // 2 - 90, 78))
    text(str(scores[1]), title_font, PINK, (W // 2 + 90, 78))
    if power:
        x, y, kind, color = power
        pygame.draw.circle(screen, color, (int(x), int(y)), 22, 3)
        pygame.draw.circle(screen, color, (int(x), int(y)), 16)
        text({"WIDE": "W", "SLOW": "S", "BOOST": "B"}[kind], small_font, BG, (int(x), int(y)))
    for player, effect in effects.items():
        if effect:
            color = CYAN if player == 0 else PINK
            text(f"P{player+1} {effect[0]} {max(0, effect[1]):.1f}s", small_font,
                 color, (145 if player == 0 else W - 145, 32))
    text("SPACE: PAUSE     ESC: MENU     R: REMATCH", small_font, MUTED, (W // 2, H - 24))
    if paused or over:
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 180))
        screen.blit(shade, (0, 0))
        if over:
            text(f"PLAYER {winner} WINS!", large_font, YELLOW, (W // 2, H // 2 - 30))
            text("ENTER: MENU     R: REMATCH", small_font, WHITE, (W // 2, H // 2 + 35))
        else:
            text("PAUSED", large_font, CYAN, (W // 2, H // 2))

def main():
    state, selection = "menu", 0
    left = pygame.Rect(42, H // 2 - 52, 14, 104)
    right = pygame.Rect(W - 56, H // 2 - 52, 14, 104)
    ball, vx, vy = fresh_ball()
    scores = [0, 0]
    effects = {0: None, 1: None}
    power = None
    power_timer = 7.0
    paused = over = False
    winner = 0

    def reset():
        nonlocal left, right, ball, vx, vy, scores, effects, power, power_timer, paused, over, winner
        left = pygame.Rect(42, H // 2 - 52, 14, 104)
        right = pygame.Rect(W - 56, H // 2 - 52, 14, 104)
        ball, vx, vy = fresh_ball()
        scores, effects, power, power_timer = [0, 0], {0: None, 1: None}, None, 7.0
        paused = over = False
        winner = 0

    running = True
    while running:
        dt = clock.tick(FPS) / 1000
        t = pygame.time.get_ticks() / 1000
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if state == "menu":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        selection = (selection - 1) % 3
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        selection = (selection + 1) % 3
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        if selection == 0:
                            reset()
                            state = "game"
                        elif selection == 1:
                            state = "help"
                        else:
                            running = False
                    elif event.key == pygame.K_ESCAPE:
                        running = False
                elif state == "help":
                    if event.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_SPACE):
                        state = "menu"
                else:
                    if event.key == pygame.K_ESCAPE:
                        state = "menu"
                    elif event.key == pygame.K_SPACE and not over:
                        paused = not paused
                    elif event.key == pygame.K_r:
                        reset()
                    elif event.key == pygame.K_RETURN and over:
                        state = "menu"

        if state == "menu":
            rects = draw_menu(selection, t)
            mouse = pygame.mouse.get_pos()
            for i, r in enumerate(rects):
                if r.collidepoint(mouse):
                    selection = i
            if pygame.mouse.get_pressed()[0] and rects[selection].collidepoint(mouse):
                if selection == 0:
                    reset()
                    state = "game"
                elif selection == 1:
                    state = "help"
                else:
                    running = False
        elif state == "help":
            draw_help(t)
        else:
            if not paused and not over:
                keys = pygame.key.get_pressed()
                if keys[pygame.K_w]: left.y -= 7
                if keys[pygame.K_s]: left.y += 7
                if keys[pygame.K_UP]: right.y -= 7
                if keys[pygame.K_DOWN]: right.y += 7

                for player, paddle in ((0, left), (1, right)):
                    effect = effects[player]
                    if effect:
                        effect[1] -= dt
                        if effect[1] <= 0:
                            effects[player] = None
                    paddle.height = 160 if effects[player] and effects[player][0] == "WIDE" else 104
                    paddle.clamp_ip(pygame.Rect(0, 0, W, H))

                factor = 1.0
                if any(e and e[0] == "SLOW" for e in effects.values()): factor *= .68
                if any(e and e[0] == "BOOST" for e in effects.values()): factor *= 1.35
                ball.x += round(vx * factor)
                ball.y += round(vy * factor)

                if ball.top <= 0 or ball.bottom >= H:
                    vy *= -1
                    ball.clamp_ip(pygame.Rect(0, 0, W, H))
                    sfx("wall")
                if ball.colliderect(left) and vx < 0:
                    ball.left = left.right
                    vx = abs(vx) * 1.035
                    vy += (ball.centery - left.centery) / 24
                    sfx("hit")
                if ball.colliderect(right) and vx > 0:
                    ball.right = right.left
                    vx = -abs(vx) * 1.035
                    vy += (ball.centery - right.centery) / 24
                    sfx("hit")
                vy = max(-8, min(8, vy))

                if power is None:
                    power_timer -= dt
                    if power_timer <= 0:
                        kind, color = random.choice([("WIDE", CYAN), ("SLOW", PURPLE), ("BOOST", PINK)])
                        power = [W // 2 + random.randint(-90, 90), random.randint(100, H - 100), kind, color]
                        power_timer = random.uniform(10, 14)
                else:
                    power[1] += math.sin(t * 4) * .4
                    if ball.collidepoint(int(power[0]), int(power[1])):
                        player = 0 if ball.centerx < W // 2 else 1
                        effects[player] = [power[2], 6.0]
                        power = None
                        sfx("power")

                if ball.right < 0:
                    scores[1] += 1
                    ball, vx, vy = fresh_ball(1)
                    power = None
                    sfx("score")
                elif ball.left > W:
                    scores[0] += 1
                    ball, vx, vy = fresh_ball(-1)
                    power = None
                    sfx("score")
                if max(scores) >= WIN_SCORE:
                    over = True
                    winner = 1 if scores[0] > scores[1] else 2
                    sfx("win")

            draw_game(left, right, ball, scores, power, effects, paused, over, winner, t)
        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
