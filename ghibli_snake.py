import pygame, random, sys, math

# ----------------------- Setup -----------------------
pygame.init()
WIDTH, HEIGHT = 720, 480
TILE = 20
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Ghibli-Style Snake")
clock = pygame.time.Clock()

# Palette (soft, warm)
PAPER = (238, 241, 223)
SKY_TOP = (187, 215, 238)      # pale sky blue
SKY_BOT = (245, 240, 226)      # warm cream near horizon
HILL_FAR = (154, 187, 154)     # distant desaturated green
HILL_NEAR = (120, 168, 126)    # nearer green
GRASS = (102, 155, 109)        # foreground grass
GRID = (205, 212, 198)
SNAKE = (88, 146, 109)
FOOD = (216, 123, 91)
CLOUD = (255, 255, 255)
FIREFLY = (255, 241, 163)

# ----------------------- Scenic helpers -----------------------
def lerp(a, b, t):
    return int(a + (b - a) * t)

def draw_vertical_gradient(surf, c1, c2):
    h = surf.get_height()
    for y in range(h):
        t = y / (h - 1)
        col = (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))
        pygame.draw.line(surf, col, (0, y), (surf.get_width(), y))

def make_soft_cloud(radius=28):
    # Build a soft oval cloud using multiple blurred circles
    cloud = pygame.Surface((radius*6, radius*3), pygame.SRCALPHA)
    centers = [(radius*1.2, radius*1.3), (radius*2.2, radius*1.0),
               (radius*3.1, radius*1.5), (radius*4.1, radius*1.1),
               (radius*5.0, radius*1.4)]
    for r_mul, alpha in [(1.0, 90), (1.3, 65), (1.6, 38)]:
        for (cx, cy) in centers:
            pygame.draw.circle(cloud, (255, 255, 255, alpha), (int(cx), int(cy)), int(radius*r_mul))
    return cloud

def draw_hills(surf, base_y, amplitude, color, phase, scale_x=1.0):
    pts = []
    for x in range(0, surf.get_width()+1, 4):
        y = base_y + math.sin((x*0.006*scale_x)+phase)*amplitude * (0.6 + 0.4*math.sin((x*0.001)+phase*0.5))
        pts.append((x, int(y)))
    pts += [(surf.get_width(), surf.get_height()), (0, surf.get_height())]
    pygame.draw.polygon(surf, color, pts)

def draw_grass_blades(surf, y_line, density=32):
    rnd = random.Random(1337)  # stable layout
    for i in range(density):
        x = rnd.randint(0, surf.get_width())
        h = rnd.randint(8, 18)
        sway = math.sin(pygame.time.get_ticks()*0.001 + x*0.02)*2
        pygame.draw.line(surf, GRASS, (x, y_line), (x+sway, y_line-h), 2)

# ----------------------- Ambient actors -----------------------
class Cloud:
    def __init__(self, img, y, speed):
        self.img = img
        self.x = random.randint(-200, WIDTH)
        self.y = y
        self.speed = speed
    def update(self, dt):
        self.x += self.speed * dt
        if self.x > WIDTH + 100:
            self.x = -200 - random.randint(0, 200)
            self.y += random.randint(-6, 6)
            self.y = max(20, min(HEIGHT//2, self.y))
    def draw(self, surf):
        surf.blit(self.img, (self.x, self.y))

class Firefly:
    def __init__(self):
        self.x = random.uniform(0, WIDTH)
        self.y = random.uniform(HEIGHT*0.55, HEIGHT*0.9)
        self.seed = random.uniform(0, 10)
    def update(self, dt):
        t = pygame.time.get_ticks()/1000.0 + self.seed
        self.x += math.sin(t*1.2)*0.12
        self.y += math.cos(t*1.5)*0.10
    def draw(self, surf):
        t = pygame.time.get_ticks()/1000.0 + self.seed
        a = int((math.sin(t*3.0)*0.5+0.5)*180) + 40
        r = 2 + int((math.sin(t*2.0)*0.5+0.5)*2)
        glow = pygame.Surface((r*6, r*6), pygame.SRCALPHA)
        pygame.draw.circle(glow, (FIREFLY[0], FIREFLY[1], FIREFLY[2], a//3), (r*3, r*3), r*3)
        pygame.draw.circle(glow, (FIREFLY[0], FIREFLY[1], FIREFLY[2], a), (r*3, r*3), r)
        surf.blit(glow, (self.x - r*3, self.y - r*3))

# Prepare clouds and fireflies
cloud_img_big = make_soft_cloud(26)
cloud_img_small = make_soft_cloud(18)
clouds = [
    Cloud(cloud_img_big, 60, 15),
    Cloud(cloud_img_small, 100, 12),
    Cloud(cloud_img_small, 140, 10),
    Cloud(cloud_img_big, 80, 16),
]
fireflies = [Firefly() for _ in range(24)]

# ----------------------- Snake & Food -----------------------
snake = [(WIDTH//2, HEIGHT//2)]
dir_vec = (0, 0)
def new_food():
    return (random.randrange(0, WIDTH, TILE), random.randrange(0, HEIGHT, TILE))
food = new_food()

def draw_grid():
    for x in range(0, WIDTH, TILE):
        pygame.draw.line(screen, GRID, (x, 0), (x, HEIGHT))
    for y in range(0, HEIGHT, TILE):
        pygame.draw.line(screen, GRID, (0, y), (WIDTH, y))

def draw_snake():
    for i, seg in enumerate(snake):
        br = 6 if i == 0 else 4
        pygame.draw.rect(screen, SNAKE, (*seg, TILE, TILE), border_radius=br)

def draw_food():
    pygame.draw.rect(screen, FOOD, (*food, TILE, TILE), border_radius=5)

# ----------------------- Main Loop -----------------------
SPEED = 12   # fps (game pace)
accum = 0.0
step_time = 1/10  # snake step per ~0.1s

while True:
    dt_ms = clock.tick(SPEED)
    dt = dt_ms / 1000.0
    accum += dt

    # --- Input ---
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            pygame.quit(); sys.exit()
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_w, pygame.K_UP) and dir_vec != (0, TILE):
                dir_vec = (0, -TILE)
            elif e.key in (pygame.K_s, pygame.K_DOWN) and dir_vec != (0, -TILE):
                dir_vec = (0, TILE)
            elif e.key in (pygame.K_a, pygame.K_LEFT) and dir_vec != (TILE, 0):
                dir_vec = (-TILE, 0)
            elif e.key in (pygame.K_d, pygame.K_RIGHT) and dir_vec != (-TILE, 0):
                dir_vec = (TILE, 0)

    # --- Update snake on fixed time steps for crisp movement ---
    while accum >= step_time:
        accum -= step_time
        if dir_vec != (0, 0):
            head = (snake[0][0] + dir_vec[0], snake[0][1] + dir_vec[1])
            # Collisions
            if (head[0] < 0 or head[0] >= WIDTH or head[1] < 0 or head[1] >= HEIGHT or head in snake):
                pygame.quit(); sys.exit()
            snake.insert(0, head)
            if head == food:
                food = new_food()
            else:
                snake.pop()

    # --- Ambient update ---
    for c in clouds: c.update(dt)
    for f in fireflies: f.update(dt)

    # --- Scenic background ---
    screen.fill(PAPER)
    # 1) Sky gradient
    sky = pygame.Surface((WIDTH, HEIGHT))
    draw_vertical_gradient(sky, SKY_TOP, SKY_BOT)
    screen.blit(sky, (0, 0))

    # 2) Distant & near hills (parallax with time)
    t = pygame.time.get_ticks()/1000.0
    draw_hills(screen, base_y=int(HEIGHT*0.68), amplitude=20, color=HILL_FAR,  phase=t*0.15, scale_x=0.8)
    draw_hills(screen, base_y=int(HEIGHT*0.74), amplitude=28, color=HILL_NEAR, phase=t*0.22, scale_x=1.0)

    # 3) Clouds
    for c in clouds: c.draw(screen)

    # 4) Grass line + soft blades
    pygame.draw.rect(screen, GRASS, (0, int(HEIGHT*0.80), WIDTH, HEIGHT))
    draw_grass_blades(screen, int(HEIGHT*0.80), density=38)

    # Optional faint grid to keep the snake readable
    draw_grid()

    # --- Gameplay draws ---
    draw_snake()
    draw_food()

    # 5) Fireflies glow layer (subtle, above everything)
    if True:
        for f in fireflies: f.draw(screen)

    pygame.display.flip()
