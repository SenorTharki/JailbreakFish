import tkinter as tk
import math
import random
import time


W, H       = 560, 620
GW, GH     = 560, 480   
TILE       = 40
COLS       = GW // TILE  
ROWS       = GH // TILE  
SPEED      = 3.5         
FPS        = 60
SHIELD_DURATION = 180  
SHIELD_COOLDOWN = 600   

# Colours
C_BG       = "#04111c"
C_WALL     = "#081c2a"
C_WALLBAR  = "#0d2a40"
C_TEAL     = "#00e5c0"
C_ORANGE   = "#ff6b2b"
C_GOLD     = "#ffd700"
C_RED      = "#ff3333"
C_HUD      = "#020d18"
C_TEXT     = "#2a7090"
C_WHITE    = "#ffffff"


LAYOUTS = [
    # Level 1
    [(3,1),(3,2),(3,3),(3,4),(7,3),(8,3),(9,3),(10,3),(10,1),(10,2),
     (4,7),(5,7),(6,7),(7,7),(2,9),(3,9),(4,9),(8,7),(8,8),(8,9),(11,5),(12,5),(5,5),(6,5)],
    # Level 2
    [(2,2),(2,3),(2,4),(4,1),(5,1),(6,1),(6,3),(6,4),(6,5),(8,1),(8,2),(8,3),(8,4),
     (10,3),(11,3),(12,3),(3,6),(4,6),(5,6),(9,6),(9,7),(9,8),(11,8),(12,8),
     (2,8),(3,8),(4,8),(5,9),(7,10),(8,10),(9,10)],
    # Level 3
    [(2,1),(3,1),(5,1),(6,1),(7,1),(9,1),(10,1),(11,1),(2,3),(2,4),(2,5),
     (4,4),(5,4),(6,4),(8,3),(9,3),(11,3),(11,4),(3,6),(3,7),(6,6),(7,6),(8,6),
     (10,5),(10,6),(10,7),(2,8),(3,8),(4,8),(5,7),(5,8),(5,9),(7,9),(8,9),
     (11,8),(11,9),(11,10),(8,7)],
]


def dist(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


class Game:
    def __init__(self, root):
        self.root = root
        root.title("FISH CRIME")
        root.configure(bg=C_BG)
        root.resizable(False, False)

        self.canvas = tk.Canvas(root, width=W, height=H,
                                bg=C_BG, highlightthickness=0)
        self.canvas.pack()

        self.keys = set()
        root.bind("<KeyPress>",   self.key_down)
        root.bind("<KeyRelease>", self.key_up)
        root.bind("<Button-1>",   self.click)

        self.state = "title"
        self.score = 0
        self.lives = 3
        self.level = 1
        self.escaped = 0
        self.flash_t  = 0
        self.shield_t  = 0
        self.shield_cd = 0
        self.msg      = ""
        self.msg_t    = 0
        self.last_time = time.time()

        # game objects
        self.walls   = set()
        self.player  = {}
        self.sharks  = []
        self.items   = []
        self.keys_got  = 0
        self.keys_need = 0
        self.door    = {}
        self.bubbles = []

        self.after_id = None
        self.tick()

    # Input
    def key_down(self, e):
        self.keys.add(e.keysym)
        if self.state == 'playing' and e.keysym == 'space':
            if self.shield_cd == 0 and self.shield_t == 0:
                self.shield_t  = SHIELD_DURATION
                self.shield_cd = SHIELD_COOLDOWN
        if self.state == "gameover" and e.keysym in ("space", "Return"):
            self.start_game()

    def key_up(self, e):
        self.keys.discard(e.keysym)

    def click(self, e):
        if self.state == "title":
            self.start_game()
        elif self.state == "gameover":
            self.start_game()

    # Game setup
    def start_game(self):
        self.score   = 0
        self.lives   = 3
        self.level   = 1
        self.escaped = 0
        self.flash_t = 0
        self.shield_t  = 0
        self.shield_cd = 0
        self.make_level(1)
        self.state = "playing"

    def make_level(self, lvl):
        self.walls = set()
        # border
        for x in range(COLS):
            self.walls.add((x, 0))
            self.walls.add((x, ROWS - 1))
        for y in range(ROWS):
            self.walls.add((0, y))
            self.walls.add((COLS - 1, y))
        # interior
        layout = LAYOUTS[min(lvl - 1, len(LAYOUTS) - 1)]
        for cell in layout:
            self.walls.add(cell)
        # clear exit corner
        for x in range(COLS - 3, COLS):
            for y in range(ROWS - 3, ROWS):
                self.walls.discard((x, y))

        # player
        self.player = dict(x=1.5, y=1.5, dir=1, wob=0.0, inv=120, trail=[])

        # door
        self.door = dict(x=COLS - 2.0, y=ROWS - 2.0, open=False, pulse=0.0)

        # keys
        self.keys_need = 2 + lvl
        self.keys_got  = 0
        self.items     = []
        attempts = 0
        while len(self.items) < self.keys_need and attempts < 600:
            attempts += 1
            kx = random.randint(1, COLS - 2)
            ky = random.randint(1, ROWS - 2)
            cx, cy = kx + 0.5, ky + 0.5
            if ((kx, ky) not in self.walls
                    and dist(cx, cy, 1.5, 1.5) > 2.5
                    and dist(cx, cy, COLS - 2, ROWS - 2) > 2.5
                    and all(dist(cx, cy, k['x'], k['y']) > 2.2 for k in self.items)):
                self.items.append(dict(x=cx, y=cy, got=False, bob=random.uniform(0, math.tau)))

        # sharks
        n_sharks = min(1 + lvl, 5)
        self.sharks = []
        attempts = 0
        while len(self.sharks) < n_sharks and attempts < 400:
            attempts += 1
            sx = random.randint(2, COLS - 3)
            sy = random.randint(2, ROWS - 3)
            cx, cy = sx + 0.5, sy + 0.5
            if ((sx, sy) not in self.walls and dist(cx, cy, 1.5, 1.5) > 4):
                self.sharks.append(dict(
                    x=cx, y=cy, dir=1, wob=random.uniform(0, math.tau),
                    spd=0.8 + lvl * 0.15, alert=0,
                    pa=random.uniform(0, math.tau)))

        # bubbles
        self.bubbles = [dict(
            x=random.uniform(0, GW), y=random.uniform(0, GH),
            r=random.uniform(0.5, 2.5),
            spd=random.uniform(0.3, 0.8),
            op=random.uniform(0.04, 0.18))
            for _ in range(22)]

    # Collision
    def is_wall(self, tx, ty):
        return (int(tx), int(ty)) in self.walls

    def slide(self, ent, dx, dy):
        r = 0.3
        nx = ent['x'] + dx
        if 0.5 < nx < COLS - 0.5:
            if dx > 0:
                hit = self.is_wall(nx + r, ent['y'] - r + .05) or self.is_wall(nx + r, ent['y'] + r - .05)
            else:
                hit = self.is_wall(nx - r, ent['y'] - r + .05) or self.is_wall(nx - r, ent['y'] + r - .05)
            if not hit:
                ent['x'] = nx
        ny = ent['y'] + dy
        if 0.5 < ny < ROWS - 0.5:
            if dy > 0:
                hit = self.is_wall(ent['x'] - r + .05, ny + r) or self.is_wall(ent['x'] + r - .05, ny + r)
            else:
                hit = self.is_wall(ent['x'] - r + .05, ny - r) or self.is_wall(ent['x'] + r - .05, ny - r)
            if not hit:
                ent['y'] = ny

    # Update
    def update(self, dt):
        if self.state != "playing":
            return

        p = self.player
        dx = dy = 0
        if 'Left'  in self.keys or 'a' in self.keys: dx -= 1
        if 'Right' in self.keys or 'd' in self.keys: dx += 1
        if 'Up'    in self.keys or 'w' in self.keys: dy -= 1
        if 'Down'  in self.keys or 's' in self.keys: dy += 1

        if dx or dy:
            length = math.hypot(dx, dy)
            dx = dx / length * SPEED * dt
            dy = dy / length * SPEED * dt
            if dx > 0.01:  p['dir'] = 1
            elif dx < -0.01: p['dir'] = -1

        p['wob'] += 0.1
        p['trail'].insert(0, (p['x'], p['y']))
        if len(p['trail']) > 7:
            p['trail'].pop()
        self.slide(p, dx, dy)
        if p['inv'] > 0:
            p['inv'] -= 1

        # collect keys
        for k in self.items:
            k['bob'] += 0.05
            if not k['got'] and dist(p['x'], p['y'], k['x'], k['y']) < 0.75:
                k['got'] = True
                self.keys_got += 1
                self.score += 50 * self.level
                if self.keys_got >= self.keys_need:
                    self.door['open'] = True

        # reach door
        d = self.door
        d['pulse'] += 0.05
        if d['open'] and dist(p['x'], p['y'], d['x'], d['y']) < 1.0:
            self.score += 200 * self.level
            self.escaped += 1
            self.level += 1
            self.msg   = f"ESCAPED!  LEVEL {self.level}"
            self.msg_t = 100
            self.make_level(self.level)
            return

        # sharks
        for s in self.sharks:
            s['wob'] += 0.06
            ddx = p['x'] - s['x']
            ddy = p['y'] - s['y']
            dd  = dist(s['x'], s['y'], p['x'], p['y'])
            if dd < 7:
                s['alert'] = 80
                mx = (ddx / dd) * s['spd'] * dt
                my = (ddy / dd) * s['spd'] * dt
                s['dir'] = 1 if ddx > 0 else -1
            elif s['alert'] > 0:
                s['alert'] -= 1
                mx = (ddx / dd) * s['spd'] * dt * 0.5
                my = (ddy / dd) * s['spd'] * dt * 0.5
            else:
                s['pa'] += 0.013
                mx = math.cos(s['pa']) * s['spd'] * dt * 0.45
                my = math.sin(s['pa']) * s['spd'] * dt * 0.45
                if mx > 0.01:  s['dir'] = 1
                elif mx < -0.01: s['dir'] = -1
            self.slide(s, mx, my)

            if p['inv'] <= 0 and self.shield_t == 0 and dist(s['x'], s['y'], p['x'], p['y']) < 0.7:
                self.lives -= 1
                p['inv'] = 150
                self.flash_t = 20
                if self.lives <= 0:
                    self.state = "gameover"

        # bubbles
        for b in self.bubbles:
            b['y'] -= b['spd']
            if b['y'] < -4:
                b['y'] = GH + 4
                b['x'] = random.uniform(0, GW)

        if self.flash_t > 0:
            self.flash_t -= 1
        if self.shield_t  > 0: self.shield_t  -= 1
        if self.shield_cd > 0: self.shield_cd -= 1
        if self.msg_t > 0:
            self.msg_t -= 1

    
    def _hex_alpha(self, hex_color, alpha):
        
        r1 = int(hex_color[1:3], 16)
        g1 = int(hex_color[3:5], 16)
        b1 = int(hex_color[5:7], 16)
        r0, g0, b0 = 4, 17, 28   
        r = int(r0 + (r1 - r0) * alpha)
        g = int(g0 + (g1 - g0) * alpha)
        b = int(b0 + (b1 - b0) * alpha)
        return f"#{r:02x}{g:02x}{b:02x}"

    def draw_fish(self, cx, cy, direction, wob_offset, stripe=True, inv=0):
        
        c  = self.canvas
        ox = direction  
        wo = math.sin(wob_offset) * 2

        # tail
        tx = cx - ox * 18
        c.create_polygon(
            tx, cy + wo - 9,
            tx - ox * 6, cy + wo,
            tx, cy + wo + 9,
            fill=C_ORANGE if stripe else "#485868",
            outline="")

        # body
        bw, bh = 14, 9
        
        if stripe:
            c.create_oval(cx - bw, cy + wo - bh, cx + bw, cy + wo + bh,
                          fill=C_ORANGE, outline="")
            # white middle stripe
            c.create_rectangle(
                cx - bw // 2, cy + wo - bh,
                cx + bw // 2, cy + wo + bh,
                fill="#f0ede0", outline="")
            
            c.create_oval(cx - bw, cy + wo - bh, cx + bw, cy + wo + bh,
                          fill="", outline=C_ORANGE, width=2)
        else:
            c.create_oval(cx - bw, cy + wo - bh, cx + bw, cy + wo + bh,
                          fill="#5a6878", outline="")
            # belly
            c.create_oval(cx - 10, cy + wo - 6, cx + 12, cy + wo + 6,
                          fill="#bfd0dc", outline="")

        # eye
        ex = cx + ox * 8
        c.create_oval(ex - 4, cy + wo - 7, ex + 4, cy + wo + 1,
                      fill="white", outline="")
        c.create_oval(ex - 2, cy + wo - 6, ex + 2, cy + wo,
                      fill="#111111", outline="")

        if stripe:
            
            chx = cx - ox * 18
            chy = cy + wo + 5
            c.create_line(chx, chy, chx - ox * 7, chy + 7,
                          fill="#888888", width=2)
            c.create_oval(chx - ox * 7 - 4, chy + 4,
                          chx - ox * 7 + 4, chy + 12,
                          fill="#555555", outline="")
            # prison cap
            c.create_rectangle(cx - 2, cy + wo - 17, cx + 10, cy + wo - 12,
                                fill="#222222", outline="")
            c.create_rectangle(cx - 4, cy + wo - 12, cx + 12, cy + wo - 10,
                                fill="#333333", outline="")
        else:
            # dorsal fin
            c.create_polygon(
                cx - ox * 2, cy + wo - 10,
                cx + ox * 5, cy + wo - 22,
                cx + ox * 11, cy + wo - 10,
                fill="#485868", outline="")
            # badge star
            c.create_text(cx + ox * 3, cy + wo + 2,
                          text="★", fill=C_GOLD, font=("Arial", 8, "bold"))
            # red eye
            eye_x = cx + ox * 10
            c.create_oval(eye_x - 3, cy + wo - 7, eye_x + 3, cy + wo,
                          fill="white", outline="")
            c.create_oval(eye_x - 1.5, cy + wo - 6, eye_x + 1.5, cy + wo - 1,
                          fill="#cc0000", outline="")

    # Render
    def render(self):
        c = self.canvas
        c.delete("all")

        if self.state == "title":
            self.draw_title()
            return
        if self.state == "gameover":
            self.draw_gameover()
            return

        # background
        c.create_rectangle(0, 0, GW, GH, fill=C_BG, outline="")

        # bubbles
        for b in self.bubbles:
            alpha = b['op']
            col = self._hex_alpha(C_TEAL, alpha)
            r = b['r']
            c.create_oval(b['x'] - r, b['y'] - r,
                          b['x'] + r, b['y'] + r,
                          outline=col, width=1)

        # walls
        for (wx, wy) in self.walls:
            px, py = wx * TILE, wy * TILE
            c.create_rectangle(px, py, px + TILE, py + TILE,
                                fill=C_WALL, outline="")
            for i in range(3):
                c.create_rectangle(px + 5 + i * 12, py,
                                   px + 10 + i * 12, py + TILE,
                                   fill=C_WALLBAR, outline="")

        # keys
        for k in self.items:
            if k['got']:
                continue
            kpx = k['x'] * TILE
            kpy = k['y'] * TILE + math.sin(k['bob']) * 3
            # key head (circle)
            c.create_oval(kpx - 8, kpy - 8, kpx + 8, kpy + 8,
                          fill="#ffdd00", outline="#ffaa00", width=2)
            c.create_oval(kpx - 3, kpy - 3, kpx + 3, kpy + 3,
                          fill="#ffaa00", outline="")
            # key shaft
            c.create_rectangle(kpx + 6, kpy - 3, kpx + 18, kpy + 3,
                                fill="#ffdd00", outline="#ffaa00", width=1)
            
            c.create_rectangle(kpx + 12, kpy + 3, kpx + 15, kpy + 8,
                                fill="#ffdd00", outline="#ffaa00", width=1)
            c.create_rectangle(kpx + 16, kpy + 3, kpx + 19, kpy + 7,
                                fill="#ffdd00", outline="#ffaa00", width=1)

        # door
        dpx = self.door['x'] * TILE
        dpy = self.door['y'] * TILE
        if self.door['open']:
            pulse_r = 28 + math.sin(self.door['pulse']) * 5
            glow = self._hex_alpha(C_TEAL, 0.35)
            c.create_oval(dpx - pulse_r, dpy - pulse_r,
                          dpx + pulse_r, dpy + pulse_r,
                          fill=glow, outline=C_TEAL, width=1)
        c.create_text(dpx, dpy, text="🚪",
                      font=("Arial", 20),
                      fill="white" if self.door['open'] else "#555555")

        
        p = self.player
        for i, (tx, ty) in enumerate(p['trail']):
            alpha = (1 - i / len(p['trail'])) * 0.1
            col = self._hex_alpha(C_TEAL, alpha)
            c.create_oval(tx * TILE - 9, ty * TILE - 5,
                          tx * TILE + 9, ty * TILE + 5,
                          fill=col, outline="")

        # player
        ppx = p['x'] * TILE
        ppy = p['y'] * TILE
        if p['inv'] == 0 or (p['inv'] // 6) % 2 == 0:
            self.draw_fish(ppx, ppy, p['dir'], p['wob'], stripe=True)

        # shield glow
        if self.shield_t > 0:
            pulse = math.sin(self.shield_t * 0.2) * 3
            c.create_oval(ppx - 24 - pulse, ppy - 24 - pulse,
                          ppx + 24 + pulse, ppy + 24 + pulse,
                          outline=C_TEAL, width=3)

        # sharks
        for s in self.sharks:
            spx = s['x'] * TILE
            spy = s['y'] * TILE
            if s['alert'] > 0:
                glow = self._hex_alpha(C_RED, 0.12)
                c.create_oval(spx - 26, spy - 26, spx + 26, spy + 26,
                              fill=glow, outline="")
            self.draw_fish(spx, spy, s['dir'], s['wob'], stripe=False)
            if s['alert'] > 0:
                c.create_text(spx, spy - 30, text="!",
                              font=("Arial", 14, "bold"), fill=C_RED)

        # flash overlay
        if self.flash_t > 0:
            alpha = self.flash_t / 20 * 0.4
            col = self._hex_alpha(C_RED, alpha)
            c.create_rectangle(0, 0, GW, GH, fill=col, outline="")

        # level transition message
        if self.msg_t > 0:
            alpha = min(1.0, self.msg_t / 40)
            col = self._hex_alpha(C_TEAL, alpha)
            c.create_rectangle(0, GH // 2 - 40, W, GH // 2 + 40,
                                fill=self._hex_alpha("#000000", 0.7 * alpha), outline="")
            c.create_text(W // 2, GH // 2, text=self.msg,
                          font=("Times New Roman", 22, "bold"), fill=col)

        # HUD bar
        c.create_rectangle(0, GH, W, H, fill=C_HUD, outline="")
        c.create_line(0, GH, W, GH, fill="#0a2030", width=2)

        # HUD text
        hearts = ["♥ ♥ ♥", "♥ ♥", "♥", "☠"][max(0, 3 - self.lives)]
        c.create_text(12, GH + 20, anchor="w",
                      text=f"SCORE: {self.score}",
                      font=("Times New Roman", 13, "bold"), fill=C_TEAL)
        c.create_text(W // 2 - 50, GH + 20, anchor="center",
                      text=hearts,
                      font=("Times New Roman", 13, "bold"), fill=C_ORANGE)
        c.create_text(W // 2 + 30, GH + 20, anchor="center",
                      text=f"LVL {self.level}",
                      font=("Times New Roman", 13, "bold"), fill="#5090b0")
        key_col = C_TEAL if self.keys_got >= self.keys_need else C_GOLD
        c.create_text(W - 12, GH + 20, anchor="e",
                      text=f"🔑 {self.keys_got}/{self.keys_need}",
                      font=("Times New Roman", 13, "bold"), fill=key_col)

        if self.door['open']:
            c.create_rectangle(0, GH - 28, W, GH,
                               fill=self._hex_alpha(C_TEAL, 0.08), outline="")
            c.create_text(W // 2, GH - 14,
                          text="🚪  REACH THE EXIT!",
                          font=("Times New Roman", 12, "bold"), fill=C_TEAL)

        # escaped counter
        c.create_text(W - 12, GH + 50, anchor="e",
                      text=f"Escaped: {self.escaped}",
                      font=("Times New Roman", 10), fill="#1a5070")

        # shield
        if self.shield_t > 0:
            shield_txt = "SHIELD: ACTIVE"
            shield_col = C_TEAL
        elif self.shield_cd > 0:
            shield_txt = f"SHIELD: {self.shield_cd // 60 + 1}s"
            shield_col = "#555555"
        else:
            shield_txt = "SHIELD READY  [space]"
            shield_col = C_GOLD
        c.create_text(12, GH + 50, anchor="w",
                      text=shield_txt,
                      font=("Times New Roman", 10), fill=shield_col)

    def draw_title(self):
        c = self.canvas
        c.create_rectangle(0, 0, W, H, fill=C_BG, outline="")

        # grid 
        for x in range(0, W, TILE):
            c.create_line(x, 0, x, H, fill="#071828", width=1)
        for y in range(0, H, TILE):
            c.create_line(0, y, W, y, fill="#071828", width=1)

        c.create_text(W // 2, 110,
                      text="JAILBREAK",
                      font=("Times New Roman", 60, "bold"), fill=C_TEAL)
        c.create_text(W // 2, 165,
                      text="★  MOST  WANTED  ★",
                      font=("Times New Roman", 12), fill="#1a5070")

        # draw a big fish
        self.draw_fish(W // 2, 240, 1, time.time() * 2, stripe=True)

        c.create_text(W // 2, 320,
                      text="You're a prisoner fish. Shark cops hunt you.",
                      font=("Times New Roman", 12), fill=C_TEXT)
        c.create_text(W // 2, 345,
                      text="Collect all  🔑  keys  to unlock the  🚪  exit.",
                      font=("Times New Roman", 12), fill=C_TEXT)
        c.create_text(W // 2, 370,
                      text="WASD or Arrow Keys to swim.",
                      font=("Times New Roman", 12), fill=C_TEXT)

        # button
        c.create_rectangle(W // 2 - 110, 410, W // 2 + 110, 456,
                           fill=C_TEAL, outline="")
        c.create_text(W // 2, 433,
                      text="EATEN",
                      font=("Times New Roman", 18, "bold"), fill=C_BG)

    def draw_gameover(self):
        c = self.canvas
        c.create_rectangle(0, 0, W, H, fill=C_BG, outline="")

        c.create_text(W // 2, 140,
                      text="BUSTED!",
                      font=("Times New Roman", 64, "bold"), fill=C_RED)
        c.create_text(W // 2, 240,
                      text=f"FINAL SCORE:  {self.score}",
                      font=("Times New Roman", 22, "bold"), fill="#607080")
        c.create_text(W // 2, 290,
                      text=f"Levels Escaped:  {self.escaped}",
                      font=("Times New Roman", 16), fill="#2a6080")

        # button
        c.create_rectangle(W // 2 - 120, 360, W // 2 + 120, 406,
                           fill=C_TEAL, outline="")
        c.create_text(W // 2, 383,
                      text="PLAY AGAIN",
                      font=("Times New Roman", 18, "bold"), fill=C_BG)

    # Main loop
    def tick(self):
        now = time.time()
        dt  = min(now - self.last_time, 0.05)
        self.last_time = now

        self.update(dt)
        self.render()

        self.root.after(1000 // FPS, self.tick)


def main():
    root = tk.Tk()
    game = Game(root)
    root.mainloop()


if __name__ == "__main__":
    main()
