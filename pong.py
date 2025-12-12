import pygame
import sys
import random
import pickle
import os

# Inicjalizacja Pygame
pygame.init()

# Kolory
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 50, 50) # Kolor AI, żeby się wyróżniało

# Wymiary ekranu
WIDTH, HEIGHT = 400, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pong - AI Training")

# Zegar do kontroli FPS
clock = pygame.time.Clock()

# Wymiary paletki
PADDLE_WIDTH = 70
PADDLE_HEIGHT = 10

# Gracz (dolna paletka)
player_x = (WIDTH - PADDLE_WIDTH) // 2
player_y = HEIGHT - PADDLE_HEIGHT - 10
player_score = 0

# Komputer AI (górna paletka)
computer_x = (WIDTH - PADDLE_WIDTH) // 2
computer_y = 10
computer_score = 0

# Piłka
ball_x = WIDTH // 2
ball_y = HEIGHT // 2
ball_radius = 7
ball_speed_x = 7
ball_speed_y = 7

# --- KLASA AI (Q-Learning) ---
class QLearningAgent:
    def __init__(self):
        self.q_table = {} # Pamięć agenta
        self.learning_rate = 0.1 # Jak szybko nadpisujemy starą wiedzę nową
        self.discount_factor = 0.95 # Jak bardzo zależy nam na przyszłych nagrodach
        self.epsilon = 0.1 # Szansa na losowy ruch (eksploracja)
        self.action_space = [-5, 0, 5] # Ruch: Lewo, Stój, Prawo (prędkość ruchu)
        self.filename = "brain.pkl"
        self.load_brain()

    def get_state(self, ball_x, ball_y, ball_dx, ball_dy, paddle_x):
        # Dyskretyzacja stanu - upraszczamy współrzędne do "kratek"
        # Dzielimy ekran na sektory, żeby zmniejszyć ilość kombinacji
        grid_size = 40
        state = (
            int(ball_x // grid_size),
            int(ball_y // grid_size),
            1 if ball_dx > 0 else -1, # Kierunek X piłki
            1 if ball_dy > 0 else -1, # Kierunek Y piłki
            int(paddle_x // grid_size)
        )
        return state

    def get_q_value(self, state, action):
        return self.q_table.get((state, action), 0.0)

    def choose_action(self, state):
        # Epsilon-greedy: Czasem losowy ruch, czasem najlepszy znany
        if random.random() < self.epsilon:
            return random.choice(self.action_space)
        
        # Wybierz akcję z największą wartością Q
        q_values = [self.get_q_value(state, action) for action in self.action_space]
        max_q = max(q_values)
        
        # Jeśli jest kilka najlepszych akcji, wybierz losową z nich
        best_actions = [self.action_space[i] for i in range(len(self.action_space)) if q_values[i] == max_q]
        return random.choice(best_actions)

    def learn(self, state, action, reward, next_state):
        old_q = self.get_q_value(state, action)
        next_max_q = max([self.get_q_value(next_state, a) for a in self.action_space])
        
        # Wzór Q-Learning
        new_q = old_q + self.learning_rate * (reward + self.discount_factor * next_max_q - old_q)
        self.q_table[(state, action)] = new_q

    def save_brain(self):
        with open(self.filename, 'wb') as f:
            pickle.dump(self.q_table, f)
        print("AI: Mózg zapisany.")

    def load_brain(self):
        if os.path.exists(self.filename):
            with open(self.filename, 'rb') as f:
                self.q_table = pickle.load(f)
            print("AI: Mózg załadowany.")

# Inicjalizacja agenta
agent = QLearningAgent()
last_state = None
last_action = 0

def reset_ball():
    global ball_x, ball_y, ball_speed_x, ball_speed_y
    ball_x = WIDTH // 2
    ball_y = HEIGHT // 2
    ball_speed_y *= -1 

running = True
while running:
    # 1. Obsługa zdarzeń
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            agent.save_brain() # Zapisz naukę przy wyjściu
            running = False
        elif event.type == pygame.MOUSEMOTION:
            mouse_x, _ = event.pos
            player_x = mouse_x - PADDLE_WIDTH // 2

    # Ograniczenie ruchu gracza
    if player_x < 0: player_x = 0
    if player_x > WIDTH - PADDLE_WIDTH: player_x = WIDTH - PADDLE_WIDTH

    # --- LOGIKA AI ---
    # 1. Pobierz obecny stan
    current_state = agent.get_state(ball_x, ball_y, ball_speed_x, ball_speed_y, computer_x)
    
    # 2. Wybierz akcję
    action = agent.choose_action(current_state)
    
    # 3. Wykonaj ruch
    computer_x += action
    if computer_x < 0: computer_x = 0
    if computer_x > WIDTH - PADDLE_WIDTH: computer_x = WIDTH - PADDLE_WIDTH

    # Zapisz stan i akcję do nauki w następnej klatce (lub po nagrodzie)
    # Uczymy się "krok po kroku", ale główne nagrody są przy odbiciu/stracie
    # Tutaj dajemy małą karę za samo istnienie, żeby zachęcać do szybszego kończenia? Nie, w Pongu chcemy przetrwać.
    # W prostym Q-learningu często uczymy się dopiero po zdarzeniu (odbicie/śmierć).
    
    # --- FIZYKA GRY ---
    # Przyspieszenie z czasem
    ball_speed_x *= 1.0005
    ball_speed_y *= 1.0005

    ball_x += ball_speed_x
    ball_y += ball_speed_y

    # Odbicie od ścian bocznych
    if ball_x - ball_radius < 0 or ball_x + ball_radius > WIDTH:
        ball_speed_x *= -1

    player_rect = pygame.Rect(player_x, player_y, PADDLE_WIDTH, PADDLE_HEIGHT)
    computer_rect = pygame.Rect(computer_x, computer_y, PADDLE_WIDTH, PADDLE_HEIGHT)
    ball_rect = pygame.Rect(int(ball_x) - ball_radius, int(ball_y) - ball_radius, ball_radius * 2, ball_radius * 2)

    reward = 0 # Nagroda dla AI w tej klatce

    # Kolizja z paletką gracza
    if ball_rect.colliderect(player_rect) and ball_speed_y > 0:
        ball_speed_y *= -1
        ball_speed_x *= 1.05
        ball_speed_y *= 1.05

    # Kolizja z paletką komputera (AI)
    if ball_rect.colliderect(computer_rect) and ball_speed_y < 0:
        ball_speed_y *= -1
        reward = 10 # DUŻA NAGRODA ZA ODBICIE!
        # print("AI: Odbicie! +10")

    # Punktacja
    if ball_y > HEIGHT: # AI zdobywa punkt (gracz traci)
        computer_score += 1
        reset_ball()
        ball_speed_x = 7 if ball_speed_x > 0 else -7
        ball_speed_y = 7 if ball_speed_y > 0 else -7
        
    elif ball_y < 0: # AI traci punkt (piłka uciekła górą)
        player_score += 1
        reward = -10 # KARA ZA PRZEPUSZCZENIE PIŁKI
        # print("AI: Strata! -10")
        reset_ball()
        ball_speed_x = 7 if ball_speed_x > 0 else -7
        ball_speed_y = 7 if ball_speed_y > 0 else -7

    # --- NAUKA AI ---
    # AI patrzy na nowy stan po wykonaniu ruchu i otrzymaniu ewentualnej nagrody
    next_state = agent.get_state(ball_x, ball_y, ball_speed_x, ball_speed_y, computer_x)
    agent.learn(current_state, action, reward, next_state)

    # --- RYSOWANIE ---
    screen.fill(BLACK)
    pygame.draw.rect(screen, WHITE, (player_x, player_y, PADDLE_WIDTH, PADDLE_HEIGHT))
    pygame.draw.rect(screen, RED, (computer_x, computer_y, PADDLE_WIDTH, PADDLE_HEIGHT)) # AI na czerwono
    pygame.draw.circle(screen, WHITE, (int(ball_x), int(ball_y)), ball_radius)
    pygame.draw.aaline(screen, WHITE, (0, HEIGHT // 2), (WIDTH, HEIGHT // 2))

    font = pygame.font.Font(None, 36)
    score_text = font.render(f"{player_score} - {computer_score}", True, WHITE)
    screen.blit(score_text, (10, HEIGHT // 2 - 50))

    pygame.display.flip()
    clock.tick(60) # 60 FPS - AI uczy się w czasie rzeczywistym

pygame.quit()
sys.exit()