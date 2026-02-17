"""
Hexbound - Windows Version
A strategic hex-grid based tactical game
Cross-platform (Windows, Mac, Linux)
"""

import pygame
import math

pygame.init()

# Constants
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
HEX_SIZE = 30
GRID_WIDTH = 15
GRID_HEIGHT = 12
FPS = 60

# Colors
COLOR_BG = (20, 25, 35)
COLOR_HEX = (60, 70, 90)
COLOR_HEX_SELECTED = (100, 150, 200)
COLOR_PLAYER = (100, 200, 255)
COLOR_ENEMY = (255, 100, 100)
COLOR_OBSTACLE = (80, 70, 60)
COLOR_UI = (200, 200, 220)

# Hex math functions
def hex_to_pixel(q, r, hex_size):
    x = hex_size * (3/2 * q)
    y = hex_size * (math.sqrt(3)/2 * q + math.sqrt(3) * r)
    return (x, y)

def pixel_to_hex(x, y, hex_size):
    q = (2/3 * x) / hex_size
    r = (-1/3 * x + math.sqrt(3)/3 * y) / hex_size
    return axial_round(q, r)

def axial_round(q, r):
    x = q
    z = r
    y = -x-z

    rx = round(x)
    ry = round(y)
    rz = round(z)

    x_diff = abs(rx - x)
    y_diff = abs(ry - y)
    z_diff = abs(rz - z)

    if x_diff > y_diff and x_diff > z_diff:
        rx = -ry-rz
    elif y_diff > z_diff:
        ry = -rx-rz
    else:
        rz = -rx-ry

    return (int(rx), int(rz))

def hex_distance(hex1, hex2):
    return (abs(hex1[0] - hex2[0]) + abs(hex1[0] + hex1[1] - hex2[0] - hex2[1]) + abs(hex1[1] - hex2[1])) // 2

def get_hex_neighbors(hex_pos):
    q, r = hex_pos
    return [
        (q+1, r), (q-1, r),
        (q, r+1), (q, r-1),
        (q+1, r-1), (q-1, r+1)
    ]

# Game class
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Hexbound")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 32)
        self.small_font = pygame.font.Font(None, 24)

        # Grid setup
        self.offset_x = 200
        self.offset_y = 100
        self.selected_hex = None
        self.selected_unit = None

        # Game state
        self.turn = 0  # 0 = player, 1 = enemy
        self.grid = {}
        self.units = {}
        self.obstacles = set()

        self.init_game()

    def init_game(self):
        # Create obstacles
        for _ in range(15):
            q = random.randint(-GRID_WIDTH//2, GRID_WIDTH//2)
            r = random.randint(-GRID_HEIGHT//2, GRID_HEIGHT//2)
            self.obstacles.add((q, r))

        # Place player units
        for i in range(3):
            self.units[(-5, i-1)] = {'type': 'player', 'hp': 100, 'moves': 3, 'attack': 20}

        # Place enemy units
        for i in range(3):
            self.units[(5, i-1)] = {'type': 'enemy', 'hp': 100, 'moves': 3, 'attack': 20}

    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                self.handle_input(event)

            self.draw()
            self.clock.tick(FPS)

        pygame.quit()

    def handle_input(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            # Convert mouse to hex
            mx, my = event.pos
            hex_pos = pixel_to_hex(mx - self.offset_x, my - self.offset_y, HEX_SIZE)

            if event.button == 1:  # Left click
                if hex_pos in self.units and self.units[hex_pos]['type'] == 'player' and self.turn == 0:
                    self.selected_unit = hex_pos
                    self.selected_hex = hex_pos
                elif self.selected_unit and self.turn == 0:
                    self.try_move(self.selected_unit, hex_pos)

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.end_turn()
            elif event.key == pygame.K_r:
                self.__init__()

    def try_move(self, from_hex, to_hex):
        if to_hex in self.obstacles:
            return

        dist = hex_distance(from_hex, to_hex)
        unit = self.units[from_hex]

        if dist <= unit['moves'] and to_hex not in self.units:
            # Move unit
            self.units[to_hex] = unit
            del self.units[from_hex]
            unit['moves'] = 0
            self.selected_unit = to_hex
        elif to_hex in self.units and self.units[to_hex]['type'] == 'enemy' and dist == 1:
            # Attack
            self.units[to_hex]['hp'] -= unit['attack']
            if self.units[to_hex]['hp'] <= 0:
                del self.units[to_hex]
            unit['moves'] = 0

    def end_turn(self):
        # Reset moves
        for unit in self.units.values():
            if unit['type'] == ('player' if self.turn == 0 else 'enemy'):
                unit['moves'] = 3

        self.turn = 1 - self.turn
        self.selected_unit = None

        if self.turn == 1:
            self.ai_turn()

    def ai_turn(self):
        # Simple AI: move toward player units and attack
        import random
        enemy_units = [(pos, unit) for pos, unit in self.units.items() if unit['type'] == 'enemy']
        player_units = [pos for pos, unit in self.units.items() if unit['type'] == 'player']

        if not player_units:
            return

        for pos, unit in enemy_units:
            if unit['moves'] == 0:
                continue

            # Find closest player
            closest = min(player_units, key=lambda p: hex_distance(pos, p))
            dist = hex_distance(pos, closest)

            if dist == 1:
                # Attack
                if closest in self.units:
                    self.units[closest]['hp'] -= unit['attack']
                    if self.units[closest]['hp'] <= 0:
                        del self.units[closest]
                        player_units.remove(closest)
                unit['moves'] = 0
            else:
                # Move closer
                neighbors = get_hex_neighbors(pos)
                valid_moves = [n for n in neighbors if n not in self.units and n not in self.obstacles]
                if valid_moves:
                    best_move = min(valid_moves, key=lambda n: hex_distance(n, closest))
                    self.units[best_move] = unit
                    del self.units[pos]
                    unit['moves'] = 0

        # End AI turn
        pygame.time.wait(500)
        self.end_turn()

    def draw(self):
        self.screen.fill(COLOR_BG)

        # Draw hex grid
        for q in range(-GRID_WIDTH//2, GRID_WIDTH//2):
            for r in range(-GRID_HEIGHT//2, GRID_HEIGHT//2):
                hex_pos = (q, r)
                self.draw_hex(hex_pos)

        # Draw UI
        turn_text = "Player Turn" if self.turn == 0 else "Enemy Turn"
        color = COLOR_PLAYER if self.turn == 0 else COLOR_ENEMY
        text = self.font.render(turn_text, True, color)
        self.screen.blit(text, (20, 20))

        inst = self.small_font.render("Click unit to select | Click to move/attack | SPACE: End turn | R: Restart", True, COLOR_UI)
        self.screen.blit(inst, (20, WINDOW_HEIGHT - 40))

        # Unit count
        player_count = sum(1 for u in self.units.values() if u['type'] == 'player')
        enemy_count = sum(1 for u in self.units.values() if u['type'] == 'enemy')
        count_text = self.small_font.render(f"Player: {player_count} | Enemy: {enemy_count}", True, COLOR_UI)
        self.screen.blit(count_text, (20, 60))

        pygame.display.flip()

    def draw_hex(self, hex_pos):
        x, y = hex_to_pixel(hex_pos[0], hex_pos[1], HEX_SIZE)
        x += self.offset_x
        y += self.offset_y

        points = []
        for i in range(6):
            angle = math.pi / 3 * i
            px = x + HEX_SIZE * math.cos(angle)
            py = y + HEX_SIZE * math.sin(angle)
            points.append((px, py))

        # Color based on state
        if hex_pos == self.selected_hex:
            color = COLOR_HEX_SELECTED
        elif hex_pos in self.obstacles:
            color = COLOR_OBSTACLE
        else:
            color = COLOR_HEX

        pygame.draw.polygon(self.screen, color, points)
        pygame.draw.polygon(self.screen, (40, 50, 70), points, 2)

        # Draw unit
        if hex_pos in self.units:
            unit = self.units[hex_pos]
            unit_color = COLOR_PLAYER if unit['type'] == 'player' else COLOR_ENEMY
            pygame.draw.circle(self.screen, unit_color, (int(x), int(y)), HEX_SIZE // 2)

            # HP bar
            hp_percent = unit['hp'] / 100
            bar_width = HEX_SIZE
            pygame.draw.rect(self.screen, (255, 0, 0), (x - bar_width//2, y - HEX_SIZE - 5, bar_width, 4))
            pygame.draw.rect(self.screen, (0, 255, 0), (x - bar_width//2, y - HEX_SIZE - 5, bar_width * hp_percent, 4))

import random
if __name__ == "__main__":
    game = Game()
    game.run()
