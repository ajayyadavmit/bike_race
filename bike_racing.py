"""A top-down arcade bike racer built with pygame.

The game loop, physics, traffic, drawing, and keyboard controls are kept in
this file so the game can be run directly with Python or packaged with
PyInstaller.

Controls: arrow keys or WASD to drive, P to pause, Enter/Space to start or
restart, and Esc to quit. Avoid traffic, stay on the road, and travel as far
as possible before using all three lives.
"""

import random
import sys

import pygame

# ----------------------------------------------------------------------------
# Game settings
# ----------------------------------------------------------------------------
# Window dimensions are in pixels. Change these together if you want a
# differently sized game window.
WIDTH, HEIGHT = 800, 700
FPS = 60

# Road layout: ROAD_W is the road width in pixels and LANES controls the
# number of traffic lanes and painted lane dividers.
ROAD_W = 440
ROAD_X = (WIDTH - ROAD_W) // 2
LANES = 3

# Sprite sizes, in pixels.
BIKE_W, BIKE_H = 22, 64
CAR_W, CAR_H = 46, 84

# Driving physics. Speeds are in km/h; drag slows the bike, and
# PX_PER_KMH converts speed into the rate that the scenery scrolls.
ACC = 190.0            # km/h per second at full throttle
DRAG = 0.6             # air/rolling drag on tarmac (top speed ~ ACC / DRAG)
OFFROAD_DRAG = 2.6     # much more drag on grass
BRAKE = 280.0          # km/h per second when braking
PX_PER_KMH = 2.2       # how fast the world scrolls per km/h
START_LIVES = 3

# All colors use pygame's RGB tuple format: (red, green, blue), with each
# channel between 0 and 255. These settings are the main visual customization
# points for the road, scenery, bike, and traffic.
GRASS = (46, 139, 60)
GRASS_DARK = (40, 125, 54)
ROAD = (62, 62, 68)
WHITE = (240, 240, 240)
RED = (214, 48, 49)
YELLOW = (250, 204, 21)
BLACK = (20, 20, 24)
BIKE_FRAME_COLOUR = RED
BIKE_HANDLEBAR_COLOUR = (200, 200, 205)
BIKE_RIDER_COLOUR = (41, 128, 185)
BIKE_HELMET_COLOUR = YELLOW
CAR_COLOURS = [(52, 152, 219), (155, 89, 182), (230, 126, 34),
               (26, 188, 156), (241, 196, 15), (236, 240, 241)]


class Keys(dict):
    """Tiny helper so the game can be driven without a real keyboard (tests)."""

    def __missing__(self, key):
        return False


def pressed(keys, *codes):
    return any(keys[c] for c in codes)


# ----------------------------------------------------------------------------
# Game objects
# ----------------------------------------------------------------------------
class Bike:
    """Player bike state, movement physics, collision box, and sprite."""

    def __init__(self):
        self.sprite = self._make_sprite()
        self.reset()

    def reset(self):
        self.x = WIDTH / 2
        self.y = HEIGHT - 130
        self.speed = 0.0       # km/h
        self.throttle = 0.0    # 0..1, the "accelerator"
        self.lean = 0.0        # radians-ish, only for drawing

    @staticmethod
    def _make_sprite():
        """Draw the bike and rider once; the resulting image is reused."""
        s = pygame.Surface((BIKE_W + 14, BIKE_H), pygame.SRCALPHA)
        cx = s.get_width() // 2
        pygame.draw.rect(s, BLACK, (cx - 3, 0, 6, 17), border_radius=3)        # front wheel
        pygame.draw.rect(s, BLACK, (cx - 4, BIKE_H - 18, 8, 18), border_radius=3)  # rear wheel
        pygame.draw.rect(s, BIKE_FRAME_COLOUR, (cx - 5, 12, 10, 40), border_radius=5)
        pygame.draw.line(s, BIKE_HANDLEBAR_COLOUR, (cx - 15, 17), (cx + 15, 17), 4)
        pygame.draw.ellipse(s, BIKE_RIDER_COLOUR, (cx - 8, 22, 16, 24))
        pygame.draw.circle(s, BIKE_HELMET_COLOUR, (cx, 26), 6)
        return s

    def on_road(self):
        return ROAD_X + 8 <= self.x <= ROAD_X + ROAD_W - 8

    def rect(self):
        return pygame.Rect(int(self.x - BIKE_W / 2 + 3), int(self.y - BIKE_H / 2 + 5),
                           BIKE_W - 6, BIKE_H - 10)

    def update(self, dt, up, down, left, right):
        # --- accelerator ------------------------------------------------
        if up:
            self.throttle = min(1.0, self.throttle + 1.4 * dt)
        else:
            self.throttle = max(0.0, self.throttle - 1.2 * dt)
        if down:
            self.throttle = max(0.0, self.throttle - 3.0 * dt)

        drag = DRAG if self.on_road() else OFFROAD_DRAG
        accel = self.throttle * ACC - drag * self.speed
        if down and self.speed > 0:
            accel -= BRAKE
        self.speed = max(0.0, self.speed + accel * dt)

        # --- steering (needs some speed to turn) ------------------------
        steer = (1 if right else 0) - (1 if left else 0)
        grip = min(1.0, self.speed / 50.0)
        self.x += steer * grip * (230 + self.speed * 0.5) * dt
        self.x = max(25, min(WIDTH - 25, self.x))
        target_lean = steer * grip * 0.35
        self.lean += (target_lean - self.lean) * min(1.0, 8 * dt)

    def draw(self, surf, blink=False):
        if blink:
            return
        # exhaust flame grows with throttle
        if self.throttle > 0.05:
            h = int(8 + 26 * self.throttle)
            fx, fy = int(self.x), int(self.y + BIKE_H / 2 - 2)
            pygame.draw.polygon(surf, (255, 140, 0), [(fx - 4, fy), (fx + 4, fy), (fx, fy + h)])
            pygame.draw.polygon(surf, YELLOW, [(fx - 2, fy), (fx + 2, fy), (fx, fy + h // 2)])
        img = pygame.transform.rotate(self.sprite, -self.lean * 57.3)
        surf.blit(img, img.get_rect(center=(int(self.x), int(self.y))))


class Car:
    """A traffic car with a position, speed, and randomly chosen body color."""

    def __init__(self, x, y, speed, colour):
        self.x, self.y = x, y
        self.speed = speed
        self.colour = colour

    def rect(self):
        return pygame.Rect(int(self.x - CAR_W / 2 + 3), int(self.y - CAR_H / 2 + 4),
                           CAR_W - 6, CAR_H - 8)

    def draw(self, surf):
        r = pygame.Rect(0, 0, CAR_W, CAR_H)
        r.center = (int(self.x), int(self.y))
        pygame.draw.rect(surf, (15, 15, 15), r.inflate(4, -14), border_radius=6)   # tyres
        pygame.draw.rect(surf, self.colour, r, border_radius=10)
        pygame.draw.rect(surf, (30, 40, 55), (r.x + 6, r.y + 14, CAR_W - 12, 14), border_radius=4)  # windscreen
        pygame.draw.rect(surf, (30, 40, 55), (r.x + 8, r.y + CAR_H - 24, CAR_W - 16, 10), border_radius=4)
        pygame.draw.rect(surf, RED, (r.x + 4, r.bottom - 5, 8, 4))                  # tail lights
        pygame.draw.rect(surf, RED, (r.right - 12, r.bottom - 5, 8, 4))


# ----------------------------------------------------------------------------
# Game
# ----------------------------------------------------------------------------
class Game:
    """Owns the game state and coordinates simulation, drawing, and UI."""

    def __init__(self, screen=None):
        self.screen = screen
        self.world = pygame.Surface((WIDTH, HEIGHT))
        self.big = pygame.font.Font(None, 72)
        self.med = pygame.font.Font(None, 40)
        self.small = pygame.font.Font(None, 26)
        self.bike = Bike()
        self.best = 0
        self.state = "menu"      # menu | play | pause | over
        self.scenery = [self._new_tree(random.uniform(0, HEIGHT)) for _ in range(14)]
        self.new_run()

    # -- setup ------------------------------------------------------------
    def new_run(self):
        self.bike.reset()
        self.cars = []
        self.spawn_timer = 1.0
        self.road_offset = 0.0
        self.distance = 0.0     # metres
        self.passed = 0
        self.lives = START_LIVES
        self.invuln = 0.0
        self.shake = 0.0

    @staticmethod
    def _new_tree(y):
        side = random.choice((-1, 1))
        if side < 0:
            x = random.uniform(15, ROAD_X - 35)
        else:
            x = random.uniform(ROAD_X + ROAD_W + 35, WIDTH - 15)
        return [x, y, random.randint(12, 22)]

    # -- input ------------------------------------------------------------
    def handle_key(self, key):
        if key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.state in ("menu", "over"):
                self.new_run()
                self.state = "play"
        elif key == pygame.K_p:
            if self.state == "play":
                self.state = "pause"
            elif self.state == "pause":
                self.state = "play"

    # -- simulation -------------------------------------------------------
    def update(self, dt, keys):
        """Advance the active game by dt seconds using the current key state."""
        if self.state != "play":
            return
        up = pressed(keys, pygame.K_UP, pygame.K_w)
        down = pressed(keys, pygame.K_DOWN, pygame.K_s)
        left = pressed(keys, pygame.K_LEFT, pygame.K_a)
        right = pressed(keys, pygame.K_RIGHT, pygame.K_d)

        bike = self.bike
        bike.update(dt, up, down, left, right)

        scroll = bike.speed * PX_PER_KMH * dt
        self.road_offset = (self.road_offset + scroll) % 80
        self.distance += bike.speed / 3.6 * dt
        self.invuln = max(0.0, self.invuln - dt)
        self.shake = max(0.0, self.shake - dt)
        if not bike.on_road():
            self.shake = max(self.shake, 0.05)

        for t in self.scenery:
            t[1] += scroll
            if t[1] > HEIGHT + 40:
                t[:] = self._new_tree(-random.uniform(20, 200))

        # traffic
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self.spawn_timer = random.uniform(0.7, 1.5) / max(0.6, bike.speed / 140)
            if bike.speed > 20:
                lane_w = ROAD_W / LANES
                lane = random.randrange(LANES)
                x = ROAD_X + lane_w * (lane + 0.5) + random.uniform(-14, 14)
                self.cars.append(Car(x, -CAR_H - 20, random.uniform(40, 120),
                                     random.choice(CAR_COLOURS)))

        for car in self.cars[:]:
            car.y += (bike.speed - car.speed) * PX_PER_KMH * dt
            if car.y > HEIGHT + 120:
                self.cars.remove(car)
                self.passed += 1
            elif car.y < -400:
                self.cars.remove(car)
            elif self.invuln <= 0 and bike.rect().colliderect(car.rect()):
                self.cars.remove(car)
                self.crash()

    def crash(self):
        self.lives -= 1
        self.bike.speed = 0.0
        self.bike.throttle = 0.0
        self.invuln = 2.0
        self.shake = 0.4
        if self.lives <= 0:
            self.best = max(self.best, int(self.distance))
            self.state = "over"

    # -- drawing ----------------------------------------------------------
    def draw(self):
        """Render the road, scenery, vehicles, bike, HUD, and state overlays."""
        w = self.world
        w.fill(GRASS)
        off = int(self.road_offset)
        for y in range(-80, HEIGHT + 80, 80):                      # grass stripes
            pygame.draw.rect(w, GRASS_DARK, (0, y + off, WIDTH, 40))

        for x, y, r in self.scenery:                               # trees
            pygame.draw.circle(w, (28, 100, 44), (int(x) + 3, int(y) + 4), r)
            pygame.draw.circle(w, (34, 120, 52), (int(x), int(y)), r)

        pygame.draw.rect(w, ROAD, (ROAD_X, 0, ROAD_W, HEIGHT))     # road
        for y in range(-80, HEIGHT + 80, 80):                      # rumble strips
            for x in (ROAD_X - 10, ROAD_X + ROAD_W):
                pygame.draw.rect(w, RED, (x, y + off, 10, 40))
                pygame.draw.rect(w, WHITE, (x, y + off + 40, 10, 40))
        for i in range(1, LANES):                                  # lane dashes
            x = ROAD_X + ROAD_W / LANES * i
            for y in range(-80, HEIGHT + 80, 80):
                pygame.draw.rect(w, WHITE, (int(x) - 3, y + off, 6, 40))

        for car in self.cars:
            car.draw(w)
        blink = self.invuln > 0 and int(self.invuln * 10) % 2 == 0
        self.bike.draw(w, blink)

        self._hud(w)
        if self.state == "menu":
            self._overlay(w, "BIKE RACING", [
                "UP = accelerate     DOWN = brake",
                "LEFT / RIGHT = steer",
                "Stay on the road, dodge the traffic",
                "",
                "Press ENTER or SPACE to start"])
        elif self.state == "pause":
            self._overlay(w, "PAUSED", ["Press P to continue"])
        elif self.state == "over":
            self._overlay(w, "GAME OVER", [
                f"Distance: {int(self.distance)} m     Cars passed: {self.passed}",
                f"Best: {self.best} m",
                "",
                "Press ENTER or SPACE to race again"])

        ox = oy = 0
        if self.shake > 0:
            ox, oy = random.randint(-5, 5), random.randint(-5, 5)
        if self.screen is not None:
            self.screen.fill(BLACK)
            self.screen.blit(w, (ox, oy))

    def _hud(self, w):
        """Draw the speed, distance, passed-car count, throttle, and lives."""
        b = self.bike
        # panels
        panel = pygame.Surface((190, 118), pygame.SRCALPHA)
        panel.fill((0, 0, 0, 150))
        w.blit(panel, (12, HEIGHT - 130))
        w.blit(self.big.render(f"{int(b.speed)}", True, WHITE), (24, HEIGHT - 124))
        w.blit(self.small.render("km/h", True, (190, 190, 190)), (120, HEIGHT - 100))
        w.blit(self.small.render("ACCELERATOR", True, (190, 190, 190)), (24, HEIGHT - 66))
        bar = pygame.Rect(24, HEIGHT - 42, 166, 18)
        pygame.draw.rect(w, (70, 70, 70), bar, border_radius=6)
        fill = bar.copy()
        fill.width = int(bar.width * b.throttle)
        colour = (int(80 + 175 * b.throttle), int(220 - 150 * b.throttle), 60)
        if fill.width > 0:
            pygame.draw.rect(w, colour, fill, border_radius=6)
        pygame.draw.rect(w, WHITE, bar, 2, border_radius=6)

        w.blit(self.med.render(f"{int(self.distance)} m", True, WHITE), (14, 12))
        w.blit(self.small.render(f"Cars passed: {self.passed}", True, WHITE), (14, 46))
        w.blit(self.small.render(f"Best: {self.best} m", True, (200, 200, 200)), (14, 70))
        for i in range(START_LIVES):                                  # lives
            col = RED if i < self.lives else (80, 80, 80)
            pygame.draw.rect(w, col, (WIDTH - 40 - i * 30, 16, 20, 20), border_radius=5)

    def _overlay(self, w, title, lines):
        """Place a dimmed title/message panel over the current game scene."""
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 150))
        w.blit(dim, (0, 0))
        t = self.big.render(title, True, YELLOW)
        w.blit(t, t.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 110)))
        for i, line in enumerate(lines):
            s = self.med.render(line, True, WHITE)
            w.blit(s, s.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30 + i * 40)))


# ----------------------------------------------------------------------------
def main():
    """Initialize pygame and run the event, update, and render loop."""
    pygame.init()
    pygame.display.set_caption("Bike Racing")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    game = Game(screen)

    running = True
    while running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                else:
                    game.handle_key(event.key)
        game.update(dt, pygame.key.get_pressed())
        game.draw()
        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
