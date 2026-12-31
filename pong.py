import pygame
import sys

pygame.init()

WIDTH, HEIGHT = 1000, 600
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pong")
CLOCK = pygame.time.Clock()

WHITE = (245, 245, 245)
BLACK = (15, 18, 25)
GRAY = (90, 96, 110)

PADDLE_W, PADDLE_H = 14, 100
BALL_SIZE = 16
PADDLE_SPEED = 7
BALL_SPEED_X = 5
BALL_SPEED_Y = 4
WINNING_SCORE = 7

font = pygame.font.Font(None, 64)
small_font = pygame.font.Font(None, 28)

left_paddle = pygame.Rect(40, HEIGHT // 2 - PADDLE_H // 2, PADDLE_W, PADDLE_H)
right_paddle = pygame.Rect(WIDTH - 40 - PADDLE_W, HEIGHT // 2 - PADDLE_H // 2, PADDLE_W, PADDLE_H)
ball = pygame.Rect(WIDTH // 2 - BALL_SIZE // 2, HEIGHT // 2 - BALL_SIZE // 2, BALL_SIZE, BALL_SIZE)

left_score = 0
right_score = 0
ball_dx = BALL_SPEED_X
ball_dy = BALL_SPEED_Y
paused = False
game_over = False


def reset_ball(direction):
    global ball_dx, ball_dy
    ball.center = (WIDTH // 2, HEIGHT // 2)
    ball_dx = BALL_SPEED_X * direction
    ball_dy = BALL_SPEED_Y


def draw():
    SCREEN.fill(BLACK)
    pygame.draw.line(SCREEN, GRAY, (WIDTH // 2, 20), (WIDTH // 2, HEIGHT - 20), 2)
    pygame.draw.rect(SCREEN, WHITE, left_paddle, border_radius=5)
    pygame.draw.rect(SCREEN, WHITE, right_paddle, border_radius=5)
    pygame.draw.ellipse(SCREEN, WHITE, ball)

    left_text = font.render(str(left_score), True, WHITE)
    right_text = font.render(str(right_score), True, WHITE)
    SCREEN.blit(left_text, (WIDTH // 2 - 90, 35))
    SCREEN.blit(right_text, (WIDTH // 2 + 55, 35))

    help_text = small_font.render("Player 1: W / S     Player 2: UP / DOWN     SPACE: Pause     R: Restart     ESC: Quit", True, GRAY)
    SCREEN.blit(help_text, help_text.get_rect(center=(WIDTH // 2, HEIGHT - 24)))

    if paused and not game_over:
        message = font.render("PAUSED", True, WHITE)
        SCREEN.blit(message, message.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 50)))

    if game_over:
        winner = "Player 1" if left_score >= WINNING_SCORE else "Player 2"
        message = font.render(f"{winner} wins!", True, WHITE)
        restart = small_font.render("Press R to play again", True, WHITE)
        SCREEN.blit(message, message.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 45)))
        SCREEN.blit(restart, restart.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 10)))

    pygame.display.flip()


def restart_game():
    global left_score, right_score, paused, game_over
    left_score = 0
    right_score = 0
    paused = False
    game_over = False
    left_paddle.centery = HEIGHT // 2
    right_paddle.centery = HEIGHT // 2
    reset_ball(1)


reset_ball(1)

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                pygame.quit()
                sys.exit()
            if event.key == pygame.K_SPACE and not game_over:
                paused = not paused
            if event.key == pygame.K_r:
                restart_game()

    keys = pygame.key.get_pressed()

    if not paused and not game_over:
        if keys[pygame.K_w]:
            left_paddle.y -= PADDLE_SPEED
        if keys[pygame.K_s]:
            left_paddle.y += PADDLE_SPEED
        if keys[pygame.K_UP]:
            right_paddle.y -= PADDLE_SPEED
        if keys[pygame.K_DOWN]:
            right_paddle.y += PADDLE_SPEED

        left_paddle.top = max(0, left_paddle.top)
        left_paddle.bottom = min(HEIGHT, left_paddle.bottom)
        right_paddle.top = max(0, right_paddle.top)
        right_paddle.bottom = min(HEIGHT, right_paddle.bottom)

        ball.x += ball_dx
        ball.y += ball_dy

        if ball.top <= 0 or ball.bottom >= HEIGHT:
            ball_dy *= -1

        if ball.colliderect(left_paddle) and ball_dx < 0:
            ball.left = left_paddle.right
            ball_dx = abs(ball_dx)
        if ball.colliderect(right_paddle) and ball_dx > 0:
            ball.right = right_paddle.left
            ball_dx = -abs(ball_dx)

        if ball.right < 0:
            right_score += 1
            reset_ball(1)
        elif ball.left > WIDTH:
            left_score += 1
            reset_ball(-1)

        if left_score >= WINNING_SCORE or right_score >= WINNING_SCORE:
            game_over = True

    draw()
    CLOCK.tick(60)
