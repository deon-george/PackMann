import pygame
import sys
import os
import random
import time
import heapq
from collections import deque
import logging

# Set up logging
logging.basicConfig(level=logging.ERROR, format='%(levelname)s: %(message)s')

# Initialize Pygame
pygame.init()
logging.info("Pygame initialized")

# Constants
TILE_SIZE = 32
GRID_WIDTH = 28
GRID_HEIGHT = 31
SCREEN_WIDTH = GRID_WIDTH * TILE_SIZE
SCREEN_HEIGHT = GRID_HEIGHT * TILE_SIZE + 150
FPS = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
YELLOW = (255, 255, 0)
RED = (255, 0, 0)
PINK = (255, 105, 180)
CYAN = (0, 255, 255)
ORANGE = (255, 165, 0)
BLUE = (0, 0, 255)
GREEN = (0, 255, 0)
BUTTON_COLOR = (70, 130, 180)
BUTTON_HOVER_COLOR = (100, 160, 210)

# Game States
STATE_NAME_INPUT = "name_input"
STATE_START = "start"
STATE_READY = "ready"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"
STATE_LEVEL_CLEAR = "level_clear"
STATE_GAME_OVER = "game_over"
STATE_WIN = "win"  # New win state

# Directions
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

# Game Setup
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("Pac-Man Enhanced")
clock = pygame.time.Clock()
is_fullscreen = True

# Fonts
font = pygame.font.Font(None, 36)
small_font = pygame.font.Font(None, 24)
input_font = pygame.font.Font(None, 48)
large_font = pygame.font.Font(None, 72)

# High Score Persistence
HIGH_SCORE_FILE = "highscore.txt"

def load_high_scores():
    if os.path.exists(HIGH_SCORE_FILE):
        with open(HIGH_SCORE_FILE, "r") as f:
            lines = f.readlines()
            scores = [(line.split(":")[0], int(line.split(":")[1])) for line in lines if line.strip()]
            scores.sort(key=lambda x: x[1], reverse=True)
            return scores[:5]
    return [("None", 0)] * 5

def save_high_scores(scores):
    scores.sort(key=lambda x: x[1], reverse=True)
    with open(HIGH_SCORE_FILE, "w") as f:
        for name, score in scores[:5]:
            f.write(f"{name}:{score}\n")

# Maze (unchanged)
LEVELS = {
    1: [
        "1111111111111111111111111111",
        "0002222222221222222222222000",
        "1222112221122221222112221221",
        "1211122112222211122112211121",
        "1221122221122221122221122121",
        "1212222229222222229222222121",
        "1221122211122211122112221221",
        "1211122112222211122112211121",
        "1222222221122221122222222221",
        "1112211112211221122111122111",
        "0002212222215221126221222000",
        "1112211112211221122111122111",
        "1222222222222222222222222221",
        "1211122211122211122211122121",
        "1221122211122211122211122221",
        "1211122211122211122211122121",
        "1222222222222222222222222221",
        "1211122211122211122211122121",
        "1221122211122211122211122221",
        "1211122211122211122211122121",
        "1222222222222222222222222221",
        "1112211112211221122111122111",
        "0002212222211221122221222000",
        "1112211112211221122111122111",
        "1222222222228222222222222221",
        "1211122211124211127211122121",
        "1221122211122211122211122221",
        "1211122211122211122211122121",
        "1322222222222222222222222231",
        "0002222222221222222222222000",
        "1111111111111111111111111111"
    ],
}

class Button:
    def __init__(self, x, y, width, height, text, action):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action = action
        self.is_hovered = False

    def draw(self, surface):
        color = BUTTON_HOVER_COLOR if self.is_hovered else BUTTON_COLOR
        pygame.draw.rect(surface, color, self.rect)
        pygame.draw.rect(surface, BLACK, self.rect, 2)
        text_surf = small_font.render(self.text, True, WHITE)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def check_hover(self, pos):
        self.is_hovered = self.rect.collidepoint(pos)
        return self.is_hovered

    def handle_click(self):
        if self.is_hovered and self.action:
            self.action()

class PacMan:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.direction = LEFT
        self.next_direction = LEFT
        self.base_speed = 3  # Increased from 2 to 3
        self.speed = self.base_speed
        self.animation_frame = 0
        self.animation_speed = 0.2
        self.lives = 3
        self.dead = False
        self.speed_boost_timer = 0
        self.slow_motion_timer = 0

    def move(self, grid, portals):
        if self.speed_boost_timer > 0:
            self.speed_boost_timer -= 1
            if self.speed_boost_timer <= 0:
                self.speed = self.base_speed

        if self.slow_motion_timer > 0:
            self.slow_motion_timer -= 1

        next_x = self.x + self.next_direction[0] * self.speed
        next_y = self.y + self.next_direction[1] * self.speed
        if not self.collides_with_wall(next_x, next_y, grid):
            self.direction = self.next_direction
            self.x = next_x
            self.y = next_y
        else:
            next_x = self.x + self.direction[0] * self.speed
            next_y = self.y + self.direction[1] * self.speed
            if not self.collides_with_wall(next_x, next_y, grid):
                self.x = next_x
                self.y = next_y

        grid_x = int(self.x // TILE_SIZE)
        grid_y = int(self.y // TILE_SIZE)
        if (grid_x, grid_y) in portals:
            portal_exit = portals[(grid_x, grid_y)]
            self.x = portal_exit[0] * TILE_SIZE
            self.y = portal_exit[1] * TILE_SIZE

        if self.x < -TILE_SIZE:
            self.x = GRID_WIDTH * TILE_SIZE
        elif self.x > GRID_WIDTH * TILE_SIZE:
            self.x = -TILE_SIZE
        if self.y <= 0 and (self.x >= 13 * TILE_SIZE and self.x <= 14 * TILE_SIZE):
            self.y = (GRID_HEIGHT - 1) * TILE_SIZE
        elif self.y >= (GRID_HEIGHT - 1) * TILE_SIZE and (self.x >= 13 * TILE_SIZE and self.x <= 14 * TILE_SIZE):
            self.y = 0

    def collides_with_wall(self, x, y, grid):
        corners = [(x, y), (x + TILE_SIZE - 1, y), (x, y + TILE_SIZE - 1), (x + TILE_SIZE - 1, y + TILE_SIZE - 1)]
        for corner_x, corner_y in corners:
            grid_x = int(corner_x // TILE_SIZE)
            grid_y = int(corner_y // TILE_SIZE)
            if 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT and grid[grid_y][grid_x] in [1, 8]:
                return True
        return False

    def update_animation(self):
        self.animation_frame += self.animation_speed
        if self.animation_frame >= 2:
            self.animation_frame = 0

    def draw(self, screen):
        if not self.dead:
            center = (int(self.x + TILE_SIZE // 2), int(self.y + TILE_SIZE // 2))
            mouth_angle = 45 if int(self.animation_frame) == 0 else 0
            if self.direction == RIGHT:
                start_angle = 315 - mouth_angle
                end_angle = 45 + mouth_angle
            elif self.direction == LEFT:
                start_angle = 135 - mouth_angle
                end_angle = 225 + mouth_angle
            elif self.direction == UP:
                start_angle = 45 - mouth_angle
                end_angle = 135 + mouth_angle
            else:
                start_angle = 225 - mouth_angle
                end_angle = 315 + mouth_angle
            pygame.draw.circle(screen, YELLOW, center, TILE_SIZE // 2)
            pygame.draw.polygon(screen, BLACK, [
                center,
                (center[0] + TILE_SIZE // 2 * pygame.math.Vector2(1, 0).rotate(start_angle).x,
                 center[1] + TILE_SIZE // 2 * pygame.math.Vector2(1, 0).rotate(start_angle).y),
                (center[0] + TILE_SIZE // 2 * pygame.math.Vector2(1, 0).rotate(end_angle).x,
                 center[1] + TILE_SIZE // 2 * pygame.math.Vector2(1, 0).rotate(end_angle).y)
            ])

class Ghost:
    def __init__(self, x, y, color, behavior, exit_delay, initial_position):
        self.x = x
        self.y = y
        self.color = color
        self.behavior = behavior
        self.base_speed = 2.5  # Increased from 1.9 to 2.5
        self.speed = self.base_speed
        self.frightened_speed = 1.5  # Increased from 1.2 to 1.5
        self.direction = UP
        self.afraid_timer = 0
        self.scatter_timer = random.randint(200, 400)
        self.path = []
        self.exit_delay = exit_delay
        self.exit_timer = 0
        self.exiting_house = True
        self.pacman_patterns = {UP: 0, DOWN: 0, LEFT: 0, RIGHT: 0}
        self.initial_position = initial_position
        self.active = True  # Track if ghost is still in play

    def get_grid_position(self):
        return (int(self.x // TILE_SIZE), int(self.y // TILE_SIZE))

    def a_star(self, start, target, grid):
        def heuristic(a, b):
            return abs(a[0] - b[0]) + abs(a[1] - b[1])

        open_set = [(0, start)]
        came_from = {}
        g_score = {start: 0}
        f_score = {start: heuristic(start, target)}
        closed_set = set()

        while open_set:
            _, current = heapq.heappop(open_set)
            if current == target:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                return path[::-1]

            closed_set.add(current)
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                neighbor = (current[0] + dx, current[1] + dy)
                if (0 <= neighbor[0] < GRID_WIDTH and 0 <= neighbor[1] < GRID_HEIGHT and
                        grid[neighbor[1]][neighbor[0]] not in [1, 8] and neighbor not in closed_set):
                    tentative_g_score = g_score[current] + 1
                    if neighbor not in [pos for _, pos in open_set] or tentative_g_score < g_score.get(neighbor, float('inf')):
                        came_from[neighbor] = current
                        g_score[neighbor] = tentative_g_score
                        f_score[neighbor] = g_score[neighbor] + heuristic(neighbor, target)
                        heapq.heappush(open_set, (f_score[neighbor], neighbor))
        return []

    def move(self, grid, pacman, level, blinky=None):
        if not self.active or self.exit_timer < self.exit_delay:
            self.exit_timer += 1
            return

        current_speed = self.frightened_speed if self.behavior == "afraid" else self.speed + (level - 1) * 0.2
        if self.behavior == "afraid":
            self.afraid_timer -= 1
            if self.afraid_timer <= 0:
                self.behavior = "chase"

        current_pos = self.get_grid_position()

        if self.exiting_house:
            target_x, target_y = 14 * TILE_SIZE, 11 * TILE_SIZE
            dx = target_x - self.x
            dy = target_y - self.y
            distance = (dx ** 2 + dy ** 2) ** 0.5
            if distance > current_speed:
                dx = (dx / distance) * current_speed
                dy = (dy / distance) * current_speed
            else:
                self.x, self.y = target_x, target_y
                self.exiting_house = False
            next_x, next_y = self.x + dx, self.y + dy
            if not self.collides_with_wall(next_x, next_y, grid):
                self.x, self.y = next_x, next_y
                self.direction = RIGHT if dx > 0 else LEFT if dx < 0 else UP if dy < 0 else DOWN
            return

        self.pacman_patterns[pacman.direction] += 1

        if not self.path or random.random() < 0.3:
            pacman_pos = (int(pacman.x // TILE_SIZE), int(pacman.y // TILE_SIZE))
            blinky_pos = (int(blinky.x // TILE_SIZE), int(blinky.y // TILE_SIZE)) if blinky else pacman_pos

            if self.behavior == "afraid":
                target_pos = max(self.pacman_patterns, key=self.pacman_patterns.get)
                target_pos = (pacman_pos[0] - target_pos[0] * 4, pacman_pos[1] - target_pos[1] * 4)
            elif self.behavior == "scatter":
                self.scatter_timer -= 1
                if self.scatter_timer <= 0:
                    self.behavior = "chase"
                    self.scatter_timer = random.randint(200, 400)
                scatter_positions = {RED: (GRID_WIDTH - 1, 0), PINK: (0, 0), CYAN: (GRID_WIDTH - 1, GRID_HEIGHT - 1), ORANGE: (0, GRID_HEIGHT - 1)}
                target_pos = scatter_positions.get(self.color, pacman_pos)
            else:
                self.scatter_timer -= 1
                if self.scatter_timer <= 0:
                    self.behavior = "scatter"
                    self.scatter_timer = random.randint(100, 200)
                if self.color == RED:
                    target_pos = pacman_pos
                elif self.color == PINK:
                    target_pos = (pacman_pos[0] + pacman.direction[0] * 4, pacman_pos[1] + pacman.direction[1] * 4)
                elif self.color == CYAN:
                    target_pos = blinky_pos
                else:
                    target_pos = pacman_pos if ((current_pos[0] - pacman_pos[0]) ** 2 + (current_pos[1] - pacman_pos[1]) ** 2) ** 0.5 > 8 else (0, GRID_HEIGHT - 1)

            target_pos = (max(0, min(GRID_WIDTH - 1, target_pos[0])), max(0, min(GRID_HEIGHT - 1, target_pos[1])))
            self.path = self.a_star(current_pos, target_pos, grid)

        if self.path:
            next_pos = self.path[0]
            target_x, target_y = next_pos[0] * TILE_SIZE, next_pos[1] * TILE_SIZE
            dx, dy = target_x - self.x, target_y - self.y
            distance = (dx ** 2 + dy ** 2) ** 0.5
            if distance > current_speed:
                dx, dy = (dx / distance) * current_speed, (dy / distance) * current_speed
            else:
                self.path.pop(0)
            next_x, next_y = self.x + dx, self.y + dy
            if not self.collides_with_wall(next_x, next_y, grid):
                self.x, self.y = next_x, next_y
                self.direction = RIGHT if dx > 0 else LEFT if dx < 0 else UP if dy < 0 else DOWN

        if self.x < -TILE_SIZE:
            self.x = GRID_WIDTH * TILE_SIZE
        elif self.x > GRID_WIDTH * TILE_SIZE:
            self.x = -TILE_SIZE
        if self.y <= 0 and (self.x >= 13 * TILE_SIZE and self.x <= 14 * TILE_SIZE):
            self.y = (GRID_HEIGHT - 1) * TILE_SIZE
        elif self.y >= (GRID_HEIGHT - 1) * TILE_SIZE and (self.x >= 13 * TILE_SIZE and self.x <= 14 * TILE_SIZE):
            self.y = 0

    def collides_with_wall(self, x, y, grid):
        corners = [(x, y), (x + TILE_SIZE - 1, y), (x, y + TILE_SIZE - 1), (x + TILE_SIZE - 1, y + TILE_SIZE - 1)]
        for corner_x, corner_y in corners:
            grid_x, grid_y = int(corner_x // TILE_SIZE), int(corner_y // TILE_SIZE)
            if 0 <= grid_x < GRID_WIDTH and 0 <= grid_y < GRID_HEIGHT and grid[grid_y][grid_x] in [1, 8]:
                return True
        return False

    def draw(self, screen):
        if self.active:
            center = (int(self.x + TILE_SIZE // 2), int(self.y + TILE_SIZE // 2))
            color = BLUE if self.behavior == "afraid" and self.afraid_timer > 60 else WHITE if self.behavior == "afraid" else self.color
            pygame.draw.circle(screen, color, center, TILE_SIZE // 2, draw_top_left=True, draw_top_right=True)
            pygame.draw.rect(screen, color, (self.x, self.y + TILE_SIZE // 2, TILE_SIZE, TILE_SIZE // 2))
            eye_size = TILE_SIZE // 6
            eye_offset = TILE_SIZE // 4
            pygame.draw.circle(screen, WHITE, (center[0] - eye_offset, center[1] - eye_offset), eye_size)
            pygame.draw.circle(screen, WHITE, (center[0] + eye_offset, center[1] - eye_offset), eye_size)
            pupil_size = eye_size // 2
            pupil_x = center[0] - eye_offset + (self.direction[0] * pupil_size)
            pupil_y = center[1] - eye_offset + (self.direction[1] * pupil_size)
            pygame.draw.circle(screen, BLACK, (int(pupil_x), int(pupil_y)), pupil_size)
            pygame.draw.circle(screen, BLACK, (int(pupil_x + 2 * eye_offset), int(pupil_y)), pupil_size)

class Game:
    def __init__(self):
        self.state = STATE_NAME_INPUT
        self.level = 1
        self.score = 0
        self.dots_eaten = 0
        self.high_scores = load_high_scores()
        self.dots = []
        self.power_pellets = []
        self.bonus_fruits = []
        self.slow_motion_pellets = []
        self.speed_boost_pellets = []
        self.portals = {}
        self.grid = []
        self.dynamic_walls = []
        self.temp_paths = []
        self.load_level(self.level)
        self.pacman_initial_position = (14 * TILE_SIZE, 24 * TILE_SIZE)
        self.pacman = PacMan(*self.pacman_initial_position)
        self.ghost_initials = [
            (14 * TILE_SIZE, 11 * TILE_SIZE, RED, "chase", 0, (14 * TILE_SIZE, 11 * TILE_SIZE)),
            (12 * TILE_SIZE, 13 * TILE_SIZE, CYAN, "chase", 120, (12 * TILE_SIZE, 13 * TILE_SIZE))
        ]
        self.ghost_initial_positions = [(initial[0], initial[1]) for initial in self.ghost_initials]
        self.ghosts = [Ghost(*initial) for initial in self.ghost_initials]
        self.bonus_timer = 0
        self.level_clear_timer = 0
        self.game_over_timer = 0
        self.player_name = ""
        self.input_active = True
        self.wall_color_phase = 0
        self.dynamic_timer = 0
        self.temp_path_timer = 0
        self.buttons = [
            Button(SCREEN_WIDTH - 60, GRID_HEIGHT * TILE_SIZE, 30, 30, "-", lambda: pygame.display.iconify()),
            Button(SCREEN_WIDTH - 30, GRID_HEIGHT * TILE_SIZE, 30, 30, "X", lambda: sys.exit()),
            Button(SCREEN_WIDTH - 140, GRID_HEIGHT * TILE_SIZE + 90, 60, 30, "Restart (R)", self.restart_game),
            Button(SCREEN_WIDTH - 70, GRID_HEIGHT * TILE_SIZE + 90, 60, 30, "Quit (Q)", lambda: sys.exit()),
            Button(SCREEN_WIDTH - 210, GRID_HEIGHT * TILE_SIZE + 90, 60, 30, "Toggle FS (F)", self.toggle_fullscreen)
        ]
        self.control_indicators = [
            Button(10, GRID_HEIGHT * TILE_SIZE + 60, 100, 30, "Left Arrow: Left", None),
            Button(120, GRID_HEIGHT * TILE_SIZE + 60, 100, 30, "Right Arrow: Right", None),
            Button(230, GRID_HEIGHT * TILE_SIZE + 60, 100, 30, "Up Arrow: Up", None),
            Button(340, GRID_HEIGHT * TILE_SIZE + 60, 100, 30, "Down Arrow: Down", None)
        ]

    def restart_game(self):
        self.__init__()

    def toggle_fullscreen(self):
        global screen, is_fullscreen
        is_fullscreen = not is_fullscreen
        screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN if is_fullscreen else 0)

    def load_level(self, level):
        self.grid = []
        self.dots = []
        self.power_pellets = []
        self.slow_motion_pellets = []
        self.speed_boost_pellets = []
        self.portals = {}
        self.dynamic_walls = []
        self.temp_paths = []
        level_data = LEVELS.get(level, LEVELS[1])
        portal_positions = {}
        for y, line in enumerate(level_data):
            row = []
            for x, char in enumerate(line):
                value = int(char) if char.isdigit() else 0
                row.append(value)
                if char == "2":
                    self.dots.append((x * TILE_SIZE + TILE_SIZE // 4, y * TILE_SIZE + TILE_SIZE // 4))
                elif char == "3":
                    self.power_pellets.append((x * TILE_SIZE + TILE_SIZE // 4, y * TILE_SIZE + TILE_SIZE // 4))
                elif char == "4":
                    self.slow_motion_pellets.append((x * TILE_SIZE + TILE_SIZE // 4, y * TILE_SIZE + TILE_SIZE // 4))
                elif char == "5" or char == "6":
                    portal_positions[(x, y)] = char
                elif char == "7":
                    self.speed_boost_pellets.append((x * TILE_SIZE + TILE_SIZE // 4, y * TILE_SIZE + TILE_SIZE // 4))
                elif char == "8":
                    self.dynamic_walls.append((x, y))
                elif char == "9":
                    self.temp_paths.append((x, y))
            self.grid.append(row)

        portal_5 = [pos for pos, char in portal_positions.items() if char == "5"][0]
        portal_6 = [pos for pos, char in portal_positions.items() if char == "6"][0]
        self.portals[portal_5] = portal_6
        self.portals[portal_6] = portal_5

        while len(self.grid) < GRID_HEIGHT:
            self.grid.append([0] * GRID_WIDTH)
        for row in self.grid:
            row[:] = row[:GRID_WIDTH] + [0] * (GRID_WIDTH - len(row)) if len(row) < GRID_WIDTH else row[:GRID_WIDTH]

    def draw_grid(self):
        screen.fill(BLACK)
        color_value = 255 - int(50 * abs((self.wall_color_phase % 100 - 50) / 50))
        wall_color = (color_value, color_value, color_value)
        self.wall_color_phase = (self.wall_color_phase + 1) % 100

        for y in range(GRID_HEIGHT):
            for x in range(GRID_WIDTH):
                if self.grid[y][x] == 1 or ((x, y) in self.dynamic_walls and self.grid[y][x] == 8):
                    pygame.draw.rect(screen, wall_color, (x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE))
                elif (x, y) in self.temp_paths and self.grid[y][x] != 0:
                    pygame.draw.rect(screen, GRAY, (x * TILE_SIZE, y * TILE_SIZE, TILE_SIZE, TILE_SIZE))

    def update(self):
        mouse_pos = pygame.mouse.get_pos()
        for button in self.buttons + self.control_indicators:
            button.check_hover(mouse_pos)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for button in self.buttons:
                    if button.is_hovered:
                        button.handle_click()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if self.state == STATE_NAME_INPUT:
                    if event.key == pygame.K_RETURN and self.player_name:
                        self.state = STATE_START
                        self.input_active = False
                    elif event.key == pygame.K_BACKSPACE:
                        self.player_name = self.player_name[:-1]
                    elif event.key in range(pygame.K_a, pygame.K_z + 1) and len(self.player_name) < 10:
                        self.player_name += chr(event.key).upper()
                elif event.key == pygame.K_SPACE and self.state == STATE_START:
                    self.state = STATE_READY
                elif event.key == pygame.K_p and self.state == STATE_PLAYING:
                    self.state = STATE_PAUSED
                elif event.key == pygame.K_p and self.state == STATE_PAUSED:
                    self.state = STATE_PLAYING
                elif event.key == pygame.K_r and self.state in [STATE_PLAYING, STATE_PAUSED, STATE_GAME_OVER, STATE_WIN]:
                    self.restart_game()
                elif event.key == pygame.K_q and self.state in [STATE_PLAYING, STATE_PAUSED, STATE_GAME_OVER, STATE_WIN]:
                    pygame.quit()
                    sys.exit()
                elif event.key == pygame.K_f:
                    self.toggle_fullscreen()
                elif self.state == STATE_PLAYING:
                    if event.key == pygame.K_LEFT:
                        self.pacman.next_direction = LEFT
                    elif event.key == pygame.K_RIGHT:
                        self.pacman.next_direction = RIGHT
                    elif event.key == pygame.K_UP:
                        self.pacman.next_direction = UP
                    elif event.key == pygame.K_DOWN:
                        self.pacman.next_direction = DOWN

        if self.state == STATE_READY:
            time.sleep(2)
            self.state = STATE_PLAYING

        elif self.state == STATE_PLAYING:
            if not self.pacman.dead:
                self.pacman.move(self.grid, self.portals)
                self.pacman.update_animation()

            self.dynamic_timer += 1
            if self.dynamic_timer >= 300:
                for x, y in self.dynamic_walls:
                    self.grid[y][x] = 0 if self.grid[y][x] == 8 else 8
                self.dynamic_timer = 0

            self.temp_path_timer += 1
            if self.temp_path_timer >= 180:
                for x, y in self.temp_paths:
                    self.grid[y][x] = 0 if self.grid[y][x] == 9 else 9
                self.temp_path_timer = 0

            pacman_rect = pygame.Rect(self.pacman.x, self.pacman.y, TILE_SIZE, TILE_SIZE)
            for dot in self.dots[:]:
                if pacman_rect.colliderect(pygame.Rect(dot[0], dot[1], TILE_SIZE // 2, TILE_SIZE // 2)):
                    self.dots.remove(dot)
                    self.score += 10
                    self.dots_eaten += 1

            for pellet in self.power_pellets[:]:
                if pacman_rect.colliderect(pygame.Rect(pellet[0], pellet[1], TILE_SIZE // 2, TILE_SIZE // 2)):
                    self.power_pellets.remove(pellet)
                    self.score += 50
                    for ghost in self.ghosts:
                        ghost.behavior = "afraid"
                        ghost.afraid_timer = 300

            for pellet in self.slow_motion_pellets[:]:
                if pacman_rect.colliderect(pygame.Rect(pellet[0], pellet[1], TILE_SIZE // 2, TILE_SIZE // 2)):
                    self.slow_motion_pellets.remove(pellet)
                    self.score += 50
                    self.pacman.slow_motion_timer = 600
                    for ghost in self.ghosts:
                        ghost.speed = ghost.base_speed * 0.5

            for pellet in self.speed_boost_pellets[:]:
                if pacman_rect.colliderect(pygame.Rect(pellet[0], pellet[1], TILE_SIZE // 2, TILE_SIZE // 2)):
                    self.speed_boost_pellets.remove(pellet)
                    self.score += 50
                    self.pacman.speed_boost_timer = 600
                    self.pacman.speed = self.pacman.base_speed * 1.5

            if self.pacman.slow_motion_timer > 0:
                self.pacman.slow_motion_timer -= 1
                if self.pacman.slow_motion_timer <= 0:
                    for ghost in self.ghosts:
                        ghost.speed = ghost.base_speed

            self.bonus_timer -= 1
            if self.bonus_timer <= 0 and not self.bonus_fruits:
                fruit_types = [("cherry", RED, 100), ("strawberry", PINK, 300), ("orange", ORANGE, 500)]
                fruit = random.choice(fruit_types)
                self.bonus_fruits.append((14 * TILE_SIZE + TILE_SIZE // 4, 17 * TILE_SIZE + TILE_SIZE // 4, *fruit))
                self.bonus_timer = random.randint(600 - self.level * 100, 1200 - self.level * 100)

            for i, (fruit_x, fruit_y, _, _, points) in enumerate(self.bonus_fruits[:]):
                if pacman_rect.colliderect(pygame.Rect(fruit_x, fruit_y, TILE_SIZE // 2, TILE_SIZE // 2)):
                    self.bonus_fruits.pop(i)
                    self.score += points

            reset_needed = False
            blinky = self.ghosts[0] if any(g.active and g.color == RED for g in self.ghosts) else None
            for index, ghost in enumerate(self.ghosts):
                if ghost.active:
                    ghost.move(self.grid, self.pacman, self.level, blinky)
                    if pacman_rect.colliderect(pygame.Rect(ghost.x, ghost.y, TILE_SIZE, TILE_SIZE)) and not self.pacman.dead:
                        if ghost.behavior == "afraid":
                            ghost.x, ghost.y = self.ghost_initial_positions[index]
                            ghost.active = False  # Ghost is "killed"
                            self.score += 200
                        else:
                            self.pacman.dead = True
                            self.pacman.lives -= 1
                            reset_needed = True
                            break

            if reset_needed:
                if self.pacman.lives > 0:
                    self.pacman = PacMan(*self.pacman_initial_position)
                    self.pacman.dead = False
                    self.ghosts = [Ghost(*initial) for initial in self.ghost_initials]
                else:
                    self.state = STATE_GAME_OVER
                    self.game_over_timer = float('inf')
                    self.high_scores.append((self.player_name, self.score))
                    save_high_scores(self.high_scores)

            # Check win condition: all ghosts killed
            if all(not ghost.active for ghost in self.ghosts):
                self.state = STATE_WIN
                self.high_scores.append((self.player_name, self.score))
                save_high_scores(self.high_scores)

            if not self.dots and not self.power_pellets:
                self.state = STATE_LEVEL_CLEAR
                self.level_clear_timer = 180

        elif self.state == STATE_LEVEL_CLEAR:
            self.level_clear_timer -= 1
            if self.level_clear_timer <= 0:
                self.level += 1
                self.dots_eaten = 0
                if self.level > 4:
                    self.state = STATE_GAME_OVER
                    self.game_over_timer = float('inf')
                    self.high_scores.append((self.player_name, self.score))
                    save_high_scores(self.high_scores)
                else:
                    self.load_level(self.level)
                    self.pacman = PacMan(*self.pacman_initial_position)
                    self.ghosts = [Ghost(*initial) for initial in self.ghost_initials]
                    self.state = STATE_READY

    def draw(self):
        screen.fill(BLACK)
        self.draw_grid()

        if self.state not in [STATE_GAME_OVER, STATE_WIN]:
            # Draw lives in the top-left corner
            for i in range(self.pacman.lives):
                pygame.draw.circle(screen, YELLOW, (10 + i * 25, 10), 10)
                pygame.draw.polygon(screen, BLACK, [
                    (10 + i * 25, 10),
                    (10 + i * 25 + 10 * pygame.math.Vector2(1, 0).rotate(135).x, 10 + 10 * pygame.math.Vector2(1, 0).rotate(135).y),
                    (10 + i * 25 + 10 * pygame.math.Vector2(1, 0).rotate(225).x, 10 + 10 * pygame.math.Vector2(1, 0).rotate(225).y)
                ])

            # Draw black background and red control instructions
            pygame.draw.rect(screen, BLACK, (0, 0, 200, 130))  # Black rectangle around controls
            control_texts = [
                "Controls:",
                "Left Arrow: Left",
                "Right Arrow: Right",
                "Up Arrow: Up",
                "Down Arrow: Down"
            ]
            for i, text in enumerate(control_texts):
                control_text = small_font.render(text, True, RED)
                screen.blit(control_text, (10, 30 + i * 20))

            for dot in self.dots:
                pygame.draw.circle(screen, WHITE, (int(dot[0] + TILE_SIZE // 4), int(dot[1] + TILE_SIZE // 4)), 4)
            for pellet in self.power_pellets:
                pygame.draw.circle(screen, WHITE, (int(pellet[0] + TILE_SIZE // 4), int(pellet[1] + TILE_SIZE // 4)), 8)
            for pellet in self.slow_motion_pellets:
                pygame.draw.circle(screen, BLUE, (int(pellet[0] + TILE_SIZE // 4), int(pellet[1] + TILE_SIZE // 4)), 8)
            for pellet in self.speed_boost_pellets:
                pygame.draw.circle(screen, GREEN, (int(pellet[0] + TILE_SIZE // 4), int(pellet[1] + TILE_SIZE // 4)), 8)
            for (x, y) in self.portals.keys():
                pygame.draw.circle(screen, CYAN, (x * TILE_SIZE + TILE_SIZE // 2, y * TILE_SIZE + TILE_SIZE // 2), TILE_SIZE // 3)
            for fruit_x, fruit_y, _, color, _ in self.bonus_fruits:
                pygame.draw.circle(screen, color, (int(fruit_x + TILE_SIZE // 4), int(fruit_y + TILE_SIZE // 4)), TILE_SIZE // 3)

            for ghost in self.ghosts:
                ghost.draw(screen)
            self.pacman.draw(screen)

        # Score below the play zone
        score_text = font.render(f"Score: {self.score}", True, WHITE)
        screen.blit(score_text, (10, GRID_HEIGHT * TILE_SIZE + 10))

        # High Scores below the play zone
        high_score_text = small_font.render("High Scores:", True, WHITE)
        screen.blit(high_score_text, (SCREEN_WIDTH // 2 - 100, GRID_HEIGHT * TILE_SIZE + 10))
        for i, (name, score) in enumerate(self.high_scores):
            score_entry = small_font.render(f"{i+1}. {name}: {score}", True, WHITE)
            screen.blit(score_entry, (SCREEN_WIDTH // 2 - 100, GRID_HEIGHT * TILE_SIZE + 30 + i * 20))

        # Control Indicators
        for indicator in self.control_indicators:
            indicator.draw(screen)

        # Instructions Bar
        pygame.draw.rect(screen, GRAY, (0, GRID_HEIGHT * TILE_SIZE + 90, SCREEN_WIDTH, 60))
        instructions = ["P to Pause", "F to Toggle Fullscreen", "ESC to Exit"]
        for i, line in enumerate(instructions):
            text = small_font.render(line, True, WHITE)
            screen.blit(text, (10, GRID_HEIGHT * TILE_SIZE + 95 + i * 20))

        # Buttons
        for button in self.buttons:
            button.draw(screen)

        # State-specific overlays
        if self.state == STATE_NAME_INPUT:
            pygame.draw.rect(screen, GRAY, (SCREEN_WIDTH // 4, SCREEN_HEIGHT // 3, SCREEN_WIDTH // 2, 200), border_radius=10)
            title_text = font.render("Enter Your Name", True, WHITE)
            name_text = input_font.render(self.player_name + ("_" if self.input_active and int(time.time() * 2) % 2 == 0 else ""), True, YELLOW)
            screen.blit(title_text, (SCREEN_WIDTH // 2 - title_text.get_width() // 2, SCREEN_HEIGHT // 3 + 20))
            screen.blit(name_text, (SCREEN_WIDTH // 2 - name_text.get_width() // 2, SCREEN_HEIGHT // 3 + 100))
        elif self.state == STATE_START:
            screen.blit(font.render("Press SPACE to Start", True, WHITE), (SCREEN_WIDTH // 2 - 150, SCREEN_HEIGHT // 2 - 50))
        elif self.state == STATE_READY:
            screen.blit(font.render("Ready!", True, YELLOW), (SCREEN_WIDTH // 2 - 50, SCREEN_HEIGHT // 2 - 50))
        elif self.state == STATE_LEVEL_CLEAR:
            screen.blit(font.render("Level Clear!", True, WHITE), (SCREEN_WIDTH // 2 - 100, SCREEN_HEIGHT // 2 - 50))
        elif self.state == STATE_PAUSED:
            screen.blit(font.render("Paused", True, WHITE), (SCREEN_WIDTH // 2 - 50, SCREEN_HEIGHT // 2 - 50))
        elif self.state == STATE_GAME_OVER:
            pygame.draw.rect(screen, BLACK, (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
            game_over_text = large_font.render("Game Over", True, RED)
            instruction_text = font.render("Press Q to Quit, R to Restart, ESC to Exit", True, WHITE)
            screen.blit(game_over_text, (SCREEN_WIDTH // 2 - game_over_text.get_width() // 2, SCREEN_HEIGHT // 2 - 100))
            screen.blit(instruction_text, (SCREEN_WIDTH // 2 - instruction_text.get_width() // 2, SCREEN_HEIGHT // 2))
            high_score_text = font.render("High Scores:", True, WHITE)
            screen.blit(high_score_text, (SCREEN_WIDTH // 2 - high_score_text.get_width() // 2, SCREEN_HEIGHT // 2 + 40))
            for i, (name, score) in enumerate(self.high_scores):
                score_entry = font.render(f"{i+1}. {name}: {score}", True, WHITE)
                screen.blit(score_entry, (SCREEN_WIDTH // 2 - score_entry.get_width() // 2, SCREEN_HEIGHT // 2 + 80 + i * 40))
        elif self.state == STATE_WIN:
            pygame.draw.rect(screen, BLACK, (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
            win_text = large_font.render("You Win!", True, GREEN)
            instruction_text = font.render("Press Q to Quit, R to Restart, ESC to Exit", True, WHITE)
            screen.blit(win_text, (SCREEN_WIDTH // 2 - win_text.get_width() // 2, SCREEN_HEIGHT // 2 - 100))
            screen.blit(instruction_text, (SCREEN_WIDTH // 2 - instruction_text.get_width() // 2, SCREEN_HEIGHT // 2))
            high_score_text = font.render("High Scores:", True, WHITE)
            screen.blit(high_score_text, (SCREEN_WIDTH // 2 - high_score_text.get_width() // 2, SCREEN_HEIGHT // 2 + 40))
            for i, (name, score) in enumerate(self.high_scores):
                score_entry = font.render(f"{i+1}. {name}: {score}", True, WHITE)
                screen.blit(score_entry, (SCREEN_WIDTH // 2 - score_entry.get_width() // 2, SCREEN_HEIGHT // 2 + 80 + i * 40))

        pygame.display.flip()

# Game Loop
game = Game()
try:
    while True:
        game.update()
        game.draw()
        clock.tick(FPS)
except Exception as e:
    logging.error(f"Error in game loop: {e}")
finally:
    pygame.quit()
    logging.info("Resources cleaned up")