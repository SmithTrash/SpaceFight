import pygame
import random
import os
import sys
import sqlite3
from io import BytesIO

# importação e uso da biblioteca rembg e pil para tratar e manupular os fundos das imagens
try:
    from rembg import remove
    from PIL import Image
    HAS_REMBG = True
except Exception:
    HAS_REMBG = False

#  CONFIG
WIDTH, HEIGHT = 800, 600
FPS = 60
ASSETS_DIR = "assets"
PROCESSED_DIR = "processed_assets"

# Cores
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED   = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE  = (0, 0, 255)
YELLOW = (255, 255, 0)

# Inicialização do Pygame + Mixer
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Space Fight")
clock = pygame.time.Clock()

# FUNÇÃO PARA CORRIGIR CAMINHOS NO EXECUTÁVEL
def get_resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ÁUDIO
def load_sounds():
    sounds = {'menu': None, 'game': None}
    # Tentar carregar mesmo se a extensão for diferente
    for key in sounds.keys():
        # Procurar por várias extensões possíveis
        for ext in ['.wav', '.ogg', '.mp3']:
            path = get_resource_path(os.path.join(ASSETS_DIR, f"{key}{ext}"))
            if os.path.exists(path):
                sounds[key] = path
                print(f"[ÁUDIO] Carregado: {path}")
                break
        else:
            print(f"[ÁUDIO] Arquivo de áudio não encontrado para: {key}")
    return sounds

def play_music(path, volume=0.5, loops=-1):
    if path and os.path.exists(path):
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(loops)
        except Exception as e:
            print(f"[ÁUDIO] Erro ao tocar música {path}: {e}")

def stop_music():
    try:
        pygame.mixer.music.stop()
    except:
        pass


# IMAGENS
def process_image_with_rembg(input_path, output_path, size):
    if not HAS_REMBG:
        return False
    try:
        with open(input_path, "rb") as f:
            input_bytes = f.read()
        output_bytes = remove(input_bytes)
        # usa PIL só aqui, para salvar como PNG já no tamanho certo
        img = Image.open(BytesIO(output_bytes)).convert("RGBA")
        img = img.resize(size, Image.Resampling.LANCZOS)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        img.save(output_path, "PNG")
        return True
    except Exception as e:
        print(f"[REMBG] Falha ao processar {input_path}: {e}")
        return False

def ensure_processed_assets():
    #
    # Cria a pasta processed_assets e processa APENAS naves e inimigos com rembg.
    # Background NÃO é processado para não afetar o fundo do jogo.
    os.makedirs(get_resource_path(PROCESSED_DIR), exist_ok=True)

    # assets padronizado para tirar fundo
    items = {
        "player1.png": (50, 50),
        "player2.png": (50, 50),
        "enemy1.png":  (50, 50),
        "enemy2.png":  (50, 50),
    }

    for name, size in items.items():
        src = get_resource_path(os.path.join(ASSETS_DIR, name))
        dst = get_resource_path(os.path.join(PROCESSED_DIR, name))
        if not os.path.exists(src):
            # Tenta sem .png (alguns Windows escondem extensão no Explorer)
            src_alt = get_resource_path(os.path.join(ASSETS_DIR, name.replace(".png", "")))
            if os.path.exists(src_alt):
                src = src_alt
        if os.path.exists(src) and not os.path.exists(dst):
            ok = process_image_with_rembg(src, dst, size)
            if not ok:
                # fallback: só redimensiona no Pygame quando carregar
                pass  # deixamos para o load_image lidar

def load_image(name, size=None):
    # Carrega primeiro de processed_assets (se existir),
    # senão carrega assets direto. Mantendo transparência com convert_alpha().
    # tentativa com .png e sem .png
    candidates = [
        get_resource_path(os.path.join(PROCESSED_DIR, name)),
        get_resource_path(os.path.join(ASSETS_DIR, name)),
        get_resource_path(os.path.join(PROCESSED_DIR, name.replace(".png", ""))),
        get_resource_path(os.path.join(ASSETS_DIR, name.replace(".png", ""))),
    ]
    path = None
    for c in candidates:
        if os.path.exists(c):
            path = c
            break

    if path is None:
        # fallback simples por cor
        surf = pygame.Surface(size if size else (50, 50), pygame.SRCALPHA)
        if "player" in name:
            surf.fill(GREEN)
        elif "enemy" in name:
            surf.fill(RED)
        else:
            surf.fill(BLUE)
        return surf

    try:
        img = pygame.image.load(path).convert_alpha()
        if size:
            img = pygame.transform.smoothscale(img, size)
        return img
    except Exception as e:
        print(f"[IMG] Erro ao carregar {path}: {e}")
        surf = pygame.Surface(size if size else (50, 50), pygame.SRCALPHA)
        surf.fill(RED if "enemy" in name else GREEN)
        return surf

def load_background():
    # Carrega o fundo da pasta assets e escala para preenchimento da tela.
    # NÃO usa rembg e não passa por processed_assets.
    # possíveis nomes
    candidates = [
        get_resource_path(os.path.join(ASSETS_DIR, "background.png")),
        get_resource_path(os.path.join(ASSETS_DIR, "background")),
        get_resource_path(os.path.join(ASSETS_DIR, "level1.png")),
        get_resource_path(os.path.join(ASSETS_DIR, "level1")),
    ]
    path = None
    for c in candidates:
        if os.path.exists(c):
            path = c
            break

    if path:
        try:
            bg = pygame.image.load(path).convert()  # fundo não precisa alpha
            if bg.get_size() != (WIDTH, HEIGHT):
                bg = pygame.transform.smoothscale(bg, (WIDTH, HEIGHT))
            return bg
        except Exception as e:
            print(f"[BG] Erro ao carregar background {path}: {e}")

    # fallback programático
    bg = pygame.Surface((WIDTH, HEIGHT))
    bg.fill((8, 10, 24))
    for i in range(0, HEIGHT, 4):
        c = 8 + int(i / HEIGHT * 40)
        pygame.draw.line(bg, (c, c, c + 16), (0, i), (WIDTH, i))
    return bg

def draw_overlay(surface, alpha=180):
    #Cria um retângulo semi-transparente que NÃO esconde o background.

    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, alpha))
    surface.blit(overlay, (0, 0))


# BANCO DE DADOS
def init_db():
    conn = sqlite3.connect("scores.db")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS scores(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player TEXT,
            score INTEGER,
            time INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def save_score(player, score, time):
    conn = sqlite3.connect("scores.db")
    c = conn.cursor()
    c.execute("INSERT INTO scores (player, score, time) VALUES (?, ?, ?)",
              (player, score, time))
    conn.commit()
    conn.close()

def get_high_scores(limit=5):
    conn = sqlite3.connect("scores.db")
    c = conn.cursor()
    c.execute("SELECT player, score, time FROM scores ORDER BY score DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows


# SPRITES
class Player(pygame.sprite.Sprite):
    def __init__(self, player_type=1):
        super().__init__()
        # carrega da pasta processada (sem fundo), se houver
        self.image = load_image(f"player{player_type}.png", (50, 50))
        self.rect = self.image.get_rect()
        self.rect.centerx = WIDTH // 4
        self.rect.centery = HEIGHT // 2
        self.speed = 5
        self.health = 3
        self.shoot_delay = 250
        self.last_shot = pygame.time.get_ticks()
        self.player_type = player_type  # 1 ou 2 (só pra label de score)

    def update(self):
        keys = pygame.key.get_pressed()
        # setas OU WASD (movem igual, para facilitar testar)
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.rect.y -= self.speed
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.rect.y += self.speed
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.rect.x -= self.speed
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.rect.x += self.speed
        self.rect.clamp_ip(pygame.Rect(0, 0, WIDTH, HEIGHT))

    def shoot(self):
        now = pygame.time.get_ticks()
        if now - self.last_shot >= self.shoot_delay:
            self.last_shot = now
            bullet = Bullet(self.rect.right, self.rect.centery, 10, "player")
            all_sprites.add(bullet)
            player_bullets.add(bullet)

class Enemy(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        et = random.choice([1, 2])
        self.image = load_image(f"enemy{et}.png", (50, 50))
        self.rect = self.image.get_rect()
        self.rect.x = random.randrange(WIDTH, WIDTH + 120)
        self.rect.y = random.randrange(HEIGHT - self.rect.height)
        self.speed = random.randrange(2, 5)
        self.shoot_delay = random.randrange(1200, 2600)
        self.last_shot = pygame.time.get_ticks()

    def update(self):
        self.rect.x -= self.speed
        if self.rect.right < 0:
            self.kill()
        now = pygame.time.get_ticks()
        if now - self.last_shot >= self.shoot_delay:
            self.last_shot = now
            if random.random() < 0.35:
                bullet = Bullet(self.rect.left, self.rect.centery, -8, "enemy")
                all_sprites.add(bullet)
                enemy_bullets.add(bullet)

class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, speed, owner):
        super().__init__()
        self.owner = owner
        # para simplificar e não depender de arquivos de tiro,
        # criamos uma superfície pequena colorida
        self.image = pygame.Surface((18, 6), pygame.SRCALPHA)
        self.image.fill(YELLOW if owner == "player" else (0, 200, 255))
        self.rect = self.image.get_rect()
        if owner == "player":
            self.rect.left = x
        else:
            self.rect.right = x
        self.rect.centery = y
        self.speed = speed

    def update(self):
        self.rect.x += self.speed
        if self.rect.left > WIDTH or self.rect.right < 0:
            self.kill()


# TELAS
def draw_text(surface, text, size, x, y, color=WHITE):
    font = pygame.font.SysFont("arial", size)
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect()
    text_rect.midtop = (x, y)
    surface.blit(text_surface, text_rect)

def show_menu():
    global all_sprites, player_bullets, enemy_bullets, enemies, background
    all_sprites = pygame.sprite.Group()
    player_bullets = pygame.sprite.Group()
    enemy_bullets = pygame.sprite.Group()
    enemies = pygame.sprite.Group()
    background = load_background()

    if sounds.get("menu"):
        play_music(sounds["menu"])

    player_type = 1
    while True:
        # fundo visível
        screen.blit(background, (0, 0))
        # overlay semi-transparente (corrige o bug do fundo sumir)
        draw_overlay(screen, alpha=160)

        draw_text(screen, "SPACE FIGHT", 64, WIDTH // 2, HEIGHT // 4, YELLOW)

        p1_img = load_image("player1.png", (80, 80))
        p2_img = load_image("player2.png", (80, 80))
        screen.blit(p1_img, (WIDTH // 2 - 150, HEIGHT // 2))
        screen.blit(p2_img, (WIDTH // 2 + 70, HEIGHT // 2))

        if player_type == 1:
            pygame.draw.rect(screen, GREEN, (WIDTH // 2 - 160, HEIGHT // 2 - 10, 100, 100), 3)
        else:
            pygame.draw.rect(screen, GREEN, (WIDTH // 2 + 60, HEIGHT // 2 - 10, 100, 100), 3)

        draw_text(screen, "← → para selecionar nave", 24, WIDTH // 2, HEIGHT // 2 + 100)
        draw_text(screen, "ENTER para começar", 24, WIDTH // 2, HEIGHT // 2 + 130)

        highs = get_high_scores(5)
        draw_text(screen, "RECORDES", 28, WIDTH // 2, HEIGHT // 2 + 200, YELLOW)
        y = HEIGHT // 2 + 230
        for i, (player, sc, t) in enumerate(highs, 1):
            draw_text(screen, f"{i}. {player}: {sc} pts ({t}s)", 22, WIDTH // 2, y)
            y += 26

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                stop_music()
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:
                    player_type = 1
                elif event.key == pygame.K_RIGHT:
                    player_type = 2
                elif event.key == pygame.K_RETURN:
                    stop_music()
                    return player_type
                elif event.key == pygame.K_q:
                    stop_music()
                    pygame.quit()
                    sys.exit()

        clock.tick(FPS)

def game_loop(player_type):
    global background
    background = load_background()

    if sounds.get("game"):
        play_music(sounds["game"])

    player = Player(player_type)
    all_sprites.add(player)

    score = 0
    enemy_timer = 0
    start_time = pygame.time.get_ticks()
    running = True

    while running:
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    player.shoot()
                if event.key == pygame.K_ESCAPE:
                    running = False

        enemy_timer += 1
        if enemy_timer >= 45:
            enemy_timer = 0
            e = Enemy()
            enemies.add(e)
            all_sprites.add(e)

        all_sprites.update()

        # colisões tiros x inimigos
        hits = pygame.sprite.groupcollide(enemies, player_bullets, True, True)
        if hits:
            score += 10 * len(hits)

        # colisões jogador x tiros inimigos
        if pygame.sprite.spritecollide(player, enemy_bullets, True):
            player.health -= 1
            if player.health <= 0:
                running = False

        # colisões jogador x inimigos
        if pygame.sprite.spritecollide(player, enemies, True):
            player.health -= 1
            if player.health <= 0:
                running = False

        # desenha
        screen.blit(background, (0, 0))
        all_sprites.draw(screen)

        time_elapsed = (pygame.time.get_ticks() - start_time) // 1000
        draw_text(screen, f"Score: {score}", 24, 70, 10)
        draw_text(screen, f"Time: {time_elapsed}s", 24, 70, 40)

        # barra de vida simples
        pygame.draw.rect(screen, RED, (10, 70, 120, 20))
        pygame.draw.rect(screen, GREEN, (10, 70, max(0, 40 * player.health), 20))
        pygame.draw.rect(screen, WHITE, (10, 70, 120, 20), 2)

        pygame.display.flip()

    stop_music()
    time_elapsed = (pygame.time.get_ticks() - start_time) // 1000
    save_score(f"Player{player_type}", score, time_elapsed)
    return score, time_elapsed

def game_over_screen(score, time):
    global background
    background = load_background()
    while True:
        screen.blit(background, (0, 0))
        draw_overlay(screen, alpha=160)

        draw_text(screen, "GAME OVER", 64, WIDTH // 2, HEIGHT // 4, RED)
        draw_text(screen, f"Score: {score}", 36, WIDTH // 2, HEIGHT // 2)
        draw_text(screen, f"Time: {time}s", 36, WIDTH // 2, HEIGHT // 2 + 40)
        draw_text(screen, "ENTER para voltar ao menu", 24, WIDTH // 2, HEIGHT // 2 + 120)

        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                return

        clock.tick(FPS)


# INICIALIZAÇÃO
def initialize_game():
    global sounds, all_sprites, player_bullets, enemy_bullets, enemies

    # Banco de dados
    init_db()

    # Músicas
    sounds = load_sounds()

    # Processa apenas players e inimigos com rembg (se disponível)
    ensure_processed_assets()

    # Grupos
    all_sprites = pygame.sprite.Group()
    player_bullets = pygame.sprite.Group()
    enemy_bullets = pygame.sprite.Group()
    enemies = pygame.sprite.Group()


# MAIN
def main():
    initialize_game()
    while True:
        ptype = show_menu()
        score, t = game_loop(ptype)
        game_over_screen(score, t)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Erro no jogo: {e}")
    finally:
        pygame.quit()
