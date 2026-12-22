"""Crossing — native Tkinter frontend for the Quoridor rules and AI.

The view never changes a game state directly. Session validates every action;
computer search runs on a copy of the game in a worker thread.
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from ai import choose
from session import Session
from game_state import MOVE, WALL
from movement import HORIZONTAL, VERTICAL
from walls import is_valid_wall_placement

BG = '#f4f1e7'
INK = '#173c36'
BOARD = '#173f39'
CELL = '#416b62'
CELL_ALT = '#456f66'
MUTED = '#65756b'
LINE = '#d5d9ca'
PAPER = '#fffdf7'
CORAL = '#f08061'
AQUA = '#6dd6ce'
GOLD = '#f5cf7c'
RED = '#f66d70'
NAMES = {1: 'Coral', 2: 'Aqua'}
COLORS = {1: CORAL, 2: AQUA}
SANS = 'Arial'
SERIF = 'Georgia'


def rounded(canvas, x1, y1, x2, y2, radius=8, **kw):
    """A rounded rectangle using a smoothed Tk canvas polygon."""
    r = max(0, min(radius, (x2-x1)/2, (y2-y1)/2))
    points = (x1+r,y1, x2-r,y1, x2,y1, x2,y1+r, x2,y2-r,
              x2,y2, x2-r,y2, x1+r,y2, x1,y2, x1,y2-r, x1,y1+r, x1,y1)
    return canvas.create_polygon(points, smooth=True, splinesteps=16, **kw)


class App:
    def __init__(self, root):
        self.root = root
        root.title('Crossing | Quoridor with Classical AI')
        root.geometry('1120x790')
        root.minsize(900, 700)
        root.configure(bg=BG)
        self.session = Session()
        self.epoch = 0
        self.pending = None
        self.paused = False
        self.hover = None
        self.pawn_hover = None
        self.last_ai = ''
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.mode = tk.StringVar(value=self.session.mode)
        self.level = tk.StringVar(value=self.session.level)
        self.size = tk.StringVar(value='9')
        self.count = tk.StringVar(value='10')
        self.tool = tk.StringVar(value='Pawn')
        self.message = tk.StringVar(value='Select a highlighted square to move your pawn.')
        self.opponent_buttons = {}
        self.tool_buttons = {}
        self._build_ui()
        for var in (self.mode, self.level, self.size, self.count):
            var.trace_add('write', lambda *_: self.update_setup())
        self.tool.trace_add('write', lambda *_: self.clear_hover())
        self.refresh()

    @property
    def game(self):
        return self.session.game

    def label(self, parent, text='', size=10, bold=False, color=INK, bg=BG, **kw):
        return tk.Label(parent, text=text, bg=bg, fg=color,
                        font=(SANS, size, 'bold' if bold else 'normal'), **kw)

    def button(self, parent, text, command, primary=False, **kw):
        return tk.Button(parent, text=text, command=command, font=(SANS, 10, 'bold'),
                         relief='flat', bd=0, highlightthickness=1,
                         highlightbackground=INK if primary else LINE,
                         bg=INK if primary else PAPER, fg=PAPER if primary else INK,
                         activebackground='#2e6256' if primary else '#e2e7da',
                         activeforeground=PAPER if primary else INK,
                         disabledforeground='#a6ada0', cursor='hand2', padx=10, pady=6, **kw)

    def section(self, parent, text):
        self.label(parent, text, 9, True, MUTED, anchor='w').pack(fill='x', pady=(12, 5))

    def separator(self, parent, pady=9):
        tk.Frame(parent, bg=LINE, height=1).pack(fill='x', pady=pady)

    def _build_ui(self):
        root = self.root
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('Crossing.TCombobox', fieldbackground=PAPER, background=PAPER,
                        foreground=INK, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE,
                        arrowcolor=INK, padding=4, font=(SANS, 10))
        style.map('Crossing.TCombobox', fieldbackground=[('readonly', PAPER)],
                  foreground=[('readonly', INK)], selectbackground=[('readonly', PAPER)],
                  selectforeground=[('readonly', INK)])
        top = tk.Frame(root, bg=BG)
        top.pack(fill='x', padx=30, pady=(16, 7))
        brand = tk.Frame(top, bg=BG)
        brand.pack(side='left')
        tk.Label(brand, text='Crossing', font=(SERIF, 29, 'bold'), bg=BG, fg=INK).pack(side='left')
        tk.Label(brand, text='.', font=(SERIF, 29, 'bold'), bg=BG, fg=CORAL).pack(side='left')
        self.button(top, 'New game', self.new_game, primary=True).pack(side='right', pady=8)
        self.label(top, 'QUORIDOR  /  CLASSICAL AI', 10, True, MUTED).pack(side='right', padx=22)
        tk.Frame(root, bg=LINE, height=1).pack(fill='x', padx=30)
        footer = tk.Frame(root, bg=BG)
        footer.pack(side='bottom', fill='x', padx=30, pady=(4, 12))
        self.label(footer, 'CSE472s  •  Artificial Intelligence', 9, color=MUTED).pack(side='left')
        self.label(footer, 'M  Pawn     H  Horizontal     V  Vertical     Ctrl+Z / Ctrl+Y', 9,
                   color=MUTED).pack(side='right')
        body = tk.Frame(root, bg=BG)
        body.pack(fill='both', expand=True, padx=24, pady=(8, 0))
        side = tk.Frame(body, bg=BG, width=325)
        side.pack(side='right', fill='y', padx=(16, 5), pady=(10, 0))
        side.pack_propagate(False)
        self.canvas = tk.Canvas(body, bg=BG, highlightthickness=0, cursor='hand2')
        self.canvas.pack(side='left', fill='both', expand=True)
        self.meta = self.label(side, size=9, bold=True, color=MUTED, anchor='w')
        self.meta.pack(fill='x', pady=(0, 4))
        self.turn_label = tk.Label(side, text='', bg=BG, fg=INK, font=(SERIF, 23), anchor='w')
        self.turn_label.pack(fill='x')
        self.player_rows = {}
        for player in (1, 2):
            frame = tk.Frame(side, bg=PAPER, highlightthickness=1, highlightbackground=LINE)
            frame.pack(fill='x', pady=(7, 0))
            dot = tk.Canvas(frame, width=20, height=26, bg=PAPER, highlightthickness=0)
            dot.create_oval(5, 8, 16, 19, fill=COLORS[player], outline='')
            dot.pack(side='left', padx=(8, 2))
            name = self.label(frame, size=11, bold=True, bg=PAPER, anchor='w')
            name.pack(side='left', fill='x', expand=True, pady=4)
            stock = self.label(frame, size=10, bold=True, bg=PAPER)
            stock.pack(side='right', padx=10)
            self.player_rows[player] = frame, dot, name, stock
        self.section(side, 'OPPONENT')
        row = tk.Frame(side, bg=BG)
        row.pack(fill='x')
        for name in ('Local', 'Easy', 'Medium', 'Hard'):
            b = self.button(row, name, lambda v=name: self.select_opponent(v))
            b.pack(side='left', fill='x', expand=True, padx=(0, 3))
            self.opponent_buttons[name] = b
        row = tk.Frame(side, bg=BG)
        row.pack(fill='x', pady=(8, 0))
        for title, var, values in [('Board', self.size, ('5','7','9','11','13')),
                                   ('Walls / player', self.count, tuple(map(str, range(31))))]:
            f = tk.Frame(row, bg=BG)
            f.pack(side='left', fill='x', expand=True, padx=(0, 5))
            self.label(f, title, 9, color=MUTED, anchor='w').pack(fill='x')
            ttk.Combobox(f, textvariable=var, values=values, state='readonly', width=8,
                         style='Crossing.TCombobox').pack(fill='x', pady=(2, 0))
        self.setup_note = self.label(side, '', 9, color=MUTED, anchor='w')
        self.setup_note.pack(fill='x', pady=(4, 0))
        self.section(side, 'YOUR ACTION')
        row = tk.Frame(side, bg=BG)
        row.pack(fill='x')
        for name, tool in [('Pawn', 'Pawn'), ('Horizontal', 'Horizontal wall'), ('Vertical', 'Vertical wall')]:
            b = self.button(row, name, lambda v=tool: self.tool.set(v))
            b.pack(side='left', fill='x', expand=True, padx=(0, 3))
            self.tool_buttons[tool] = b
        self.hint = self.label(side, '', 9, color=MUTED, wraplength=305, justify='left', anchor='nw')
        self.hint.pack(fill='x', pady=(6, 0))
        self.separator(side, 8)
        row = tk.Frame(side, bg=BG)
        row.pack(fill='x')
        self.undo_btn = self.button(row, 'Undo', self.undo)
        self.redo_btn = self.button(row, 'Redo', self.redo)
        self.save_btn = self.button(row, 'Save', self.save)
        self.load_btn = self.button(row, 'Load', self.load)
        for b in (self.undo_btn, self.redo_btn, self.save_btn, self.load_btn):
            b.pack(side='left', fill='x', expand=True, padx=(0, 3))
        self.resume_btn = self.button(side, 'Resume computer', self.resume, primary=True)
        status = tk.Frame(side, bg='#e7ece0', highlightthickness=1, highlightbackground=LINE)
        self.status = status
        status.pack(fill='x', pady=(10, 0))
        self.label(status, 'GAME MESSAGE', 9, True, MUTED, bg='#e7ece0', anchor='w').pack(fill='x', padx=10, pady=(7, 2))
        tk.Label(status, textvariable=self.message, bg='#e7ece0', fg=INK, font=(SANS,10),
                 wraplength=292, justify='left', anchor='nw').pack(fill='x', padx=10, pady=(0, 5))
        self.ai_stats = self.label(status, '', 9, color=MUTED, bg='#e7ece0', anchor='w')
        self.ai_stats.pack(fill='x', padx=10, pady=(0, 6))
        self.canvas.bind('<Configure>', lambda e: self.draw())
        self.canvas.bind('<Motion>', self.motion)
        self.canvas.bind('<Leave>', lambda e: self.clear_hover())
        self.canvas.bind('<Button-1>', self.click)
        for key, tool in [('m','Pawn'), ('h','Horizontal wall'), ('v','Vertical wall')]:
            root.bind(key, lambda e, t=tool: self.select_tool(t))
        root.bind('<Control-z>', lambda e: self.undo())
        root.bind('<Control-y>', lambda e: self.redo())
        root.bind('<Control-s>', lambda e: self.save())
        root.bind('<Control-o>', lambda e: self.load())
        root.protocol('WM_DELETE_WINDOW', self.close)

    def select_tool(self, tool):
        if not self.game.winner and not self.computer_turn() and (tool == 'Pawn' or self.game.remaining_walls):
            self.tool.set(tool)

    def select_opponent(self, opponent):
        if opponent == 'Local':
            self.mode.set('Human vs Human')
        else:
            self.level.set(opponent)
            self.mode.set('Human vs Computer')

    def selected(self, button, on):
        button.config(bg=INK if on else PAPER, fg=PAPER if on else INK,
                      highlightbackground=INK if on else LINE,
                      activebackground='#2e6256' if on else '#e2e7da',
                      activeforeground=PAPER if on else INK)

    def update_setup(self):
        selected = 'Local' if self.mode.get() == 'Human vs Human' else self.level.get()
        for name, b in self.opponent_buttons.items():
            self.selected(b, name == selected)
        g = self.game
        dirty = (self.mode.get() != self.session.mode or
                 (self.mode.get() == 'Human vs Computer' and self.level.get() != self.session.level) or
                 self.size.get() != str(g.size) or self.count.get() != str(g.wall_count))
        self.setup_note.config(text='Press New game to apply changes.' if dirty else 'Settings apply when starting a new game.',
                               fg='#a44d35' if dirty else MUTED)

    def computer_turn(self):
        return self.session.mode == 'Human vs Computer' and self.game.current_player == 2 and not self.game.winner

    def close(self):
        self.invalidate()
        self.executor.shutdown(wait=False, cancel_futures=True)
        self.root.destroy()

    def invalidate(self):
        self.epoch += 1
        if self.pending:
            self.pending.cancel()
        self.pending = None
        self.hover = self.pawn_hover = None
        self.last_ai = ''

    def new_game(self):
        self.invalidate()
        self.session = Session(int(self.size.get()), int(self.count.get()), self.mode.get(), self.level.get())
        self.paused = False
        self.tool.set('Pawn')
        self.message.set('New game. Coral moves first.')
        self.refresh()

    def refresh(self):
        g = self.game
        player = g.winner or g.current_player
        mode = 'LOCAL' if self.session.mode == 'Human vs Human' else self.session.level.upper() + ' AI'
        self.meta.config(text=f'TURN {len(g.history)+(0 if g.winner else 1)}  /  {mode}  /  {g.size} x {g.size}')
        self.turn_label.config(text=f'{NAMES[player]} wins!' if g.winner else f'{NAMES[player]} to play')
        for p, (frame, dot, name, stock) in self.player_rows.items():
            active = p == player
            bg = PAPER if active else BG
            frame.config(bg=bg, highlightbackground=COLORS[p] if active else LINE)
            dot.config(bg=bg)
            role = ('  /  AI' if p == 2 else '  /  You') if self.session.mode == 'Human vs Computer' else ''
            name.config(bg=bg, text=NAMES[p]+role)
            stock.config(bg=bg, text=f'{g.player1_walls if p==1 else g.player2_walls} walls')
        self.undo_btn.config(state='normal' if g.history else 'disabled')
        self.redo_btn.config(state='normal' if self.session.future else 'disabled')
        if self.paused and self.computer_turn():
            self.resume_btn.pack(fill='x', pady=(7, 0), before=self.status)
        else:
            self.resume_btn.pack_forget()
        self.ai_stats.config(text=self.last_ai or ('AI search statistics appear here.' if self.session.mode == 'Human vs Computer' else 'Reach the opposite baseline to win.'))
        self.update_setup()
        self.update_tool()
        self.draw()
        if self.computer_turn() and not self.paused and self.pending is None:
            self.start_ai()

    def update_tool(self):
        blocked = bool(self.game.winner or self.computer_turn())
        for t,b in self.tool_buttons.items():
            self.selected(b, self.tool.get() == t)
            b.config(state='disabled' if blocked or (t != 'Pawn' and not self.game.remaining_walls) else 'normal')
        hints = {'Pawn': 'Click a highlighted ring to move your pawn.',
                 'Horizontal wall': 'Hover over an intersection; click to place a horizontal wall.',
                 'Vertical wall': 'Hover over an intersection; click to place a vertical wall.'}
        self.hint.config(text='Game over. Start a new game or undo.' if self.game.winner else
                         ('Computer turn — please wait or resume.' if blocked else hints[self.tool.get()]))

    def start_ai(self):
        self.message.set(f'{self.session.level} computer is thinking…')
        token = self.epoch
        future = self.executor.submit(choose, deepcopy(self.game), self.session.level)
        self.pending = future
        def poll():
            if token != self.epoch:
                return
            if not future.done():
                self.root.after(25, poll)
                return
            self.pending = None
            try:
                result = future.result()
                if not self.session.play(result.action):
                    raise ValueError('Computer returned an illegal action')
                self.last_ai = f'AI: depth {result.depth}  |  {result.nodes:,} nodes  |  {result.elapsed:.3f}s'
                self.message.set('Aqua wins!' if self.game.winner else 'Aqua played a ' + ('pawn move.' if result.action[0] == MOVE else 'wall.'))
            except Exception as exc:
                self.paused = True
                self.message.set(f'AI error: {exc}')
            self.refresh()
        self.root.after(25, poll)

    def resume(self):
        self.paused = False
        self.refresh()

    def undo(self):
        if self.session.undo():
            self.invalidate()
            self.paused = True
            self.tool.set('Pawn')
            self.message.set('Action undone. Redo or resume AI if needed.')
            self.refresh()

    def redo(self):
        if self.session.redo():
            self.invalidate()
            self.paused = True
            self.tool.set('Pawn')
            self.message.set('Action restored.')
            self.refresh()

    def save(self):
        path = filedialog.asksaveasfilename(defaultextension='.json', filetypes=[('Crossing save', '*.json')])
        if path:
            try:
                self.session.save(path)
                self.message.set('Game saved successfully.')
            except Exception as exc:
                messagebox.showerror('Save failed', str(exc))

    def load(self):
        path = filedialog.askopenfilename(filetypes=[('Crossing save', '*.json')])
        if path:
            try:
                self.load_path(path)
            except Exception as exc:
                messagebox.showerror('Load failed', str(exc))

    def load_path(self, path):
        session = Session.load(path)  # Validate fully before replacing the live game.
        self.invalidate()
        self.session = session
        self.mode.set(session.mode)
        self.level.set(session.level)
        self.size.set(str(self.game.size))
        self.count.set(str(self.game.wall_count))
        self.paused = True
        self.tool.set('Pawn')
        self.message.set('Game loaded. Resume AI if needed.')
        self.refresh()

    def geometry(self):
        n = self.game.size
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        pitch = max(12, min((w-76)/n, (h-82)/n))
        return (w-n*pitch)/2, (h-n*pitch)/2, pitch, max(4, pitch*.19)

    def wall_rect(self, r, col, orientation):
        x,y,p,gap = self.geometry()
        cx,cy = x+(col+1)*p,y+(r+1)*p
        half = gap*.36
        return (cx-p+gap/2,cy-half,cx+p-gap/2,cy+half) if orientation == HORIZONTAL else (cx-half,cy-p+gap/2,cx+half,cy+p-gap/2)

    def draw(self):
        c,g = self.canvas,self.game
        c.delete('all')
        if c.winfo_width() < 20 or c.winfo_height() < 20:
            return
        n = g.size
        x,y,p,gap = self.geometry()
        pad = max(12,p*.29)
        edge = x+n*p
        bottom = y+n*p
        rounded(c,x-pad+2,y-pad+5,edge+pad+2,bottom+pad+5,14,fill='#d8d9cd',outline='')
        rounded(c,x-pad,y-pad,edge+pad,bottom+pad,14,fill=BOARD,outline='#10352e',width=1)
        # Goal rails use the color of the player who must reach that baseline.
        for i in range(n):
            l,r = x+i*p+gap/2,x+(i+1)*p-gap/2
            c.create_line(l,y-pad*.52,r,y-pad*.52,fill=AQUA,width=max(2,int(p*.055)),capstyle='round')
            c.create_line(l,bottom+pad*.52,r,bottom+pad*.52,fill=CORAL,width=max(2,int(p*.055)),capstyle='round')
        c.create_text((x+edge)/2,y-pad-12,text='AQUA GOAL',font=(SANS,9,'bold'),fill=MUTED)
        c.create_text((x+edge)/2,bottom+pad+12,text='CORAL GOAL',font=(SANS,9,'bold'),fill=MUTED)
        valid = set(g.get_valid_moves()) if not g.winner and not self.computer_turn() and self.tool.get() == 'Pawn' else set()
        last = g.history[-1][1] if g.history else None
        color = COLORS[g.current_player]
        for r in range(n):
            for col in range(n):
                xx,yy = x+col*p,y+r*p
                fill = CELL if (r+col)%2 == 0 else CELL_ALT
                if (r,col) == self.pawn_hover and (r,col) in valid:
                    fill = '#5b8779'
                rounded(c,xx+gap/2,yy+gap/2,xx+p-gap/2,yy+p-gap/2,min(6,p*.11),fill=fill,outline='')
                if last and last[0] == MOVE and last[1:] == (r,col):
                    rounded(c,xx+gap/2+1,yy+gap/2+1,xx+p-gap/2-1,yy+p-gap/2-1,min(6,p*.11),fill='',outline='#9db4a0',width=1)
                if (r,col) in valid:
                    radius = p*.14
                    cx,cy = xx+p/2,yy+p/2
                    c.create_oval(cx-radius,cy-radius,cx+radius,cy+radius,outline=color,width=max(2,int(p*.045)))
                    c.create_oval(cx-2,cy-2,cx+2,cy+2,fill=color,outline='')
        for r,row in enumerate(g.walls):
            for col,o in enumerate(row):
                if o:
                    rect = self.wall_rect(r,col,o)
                    rounded(c,*rect,3,fill=GOLD,outline='#dcae59',width=1)
        for player,pos in ((1,g.player1_pos),(2,g.player2_pos)):
            r,col = pos
            cx,cy = x+(col+.5)*p,y+(r+.5)*p
            rad = p*.32
            c.create_oval(cx-rad,cy-rad+2,cx+rad,cy+rad+2,fill='#204a42',outline='')
            c.create_oval(cx-rad,cy-rad,cx+rad,cy+rad,fill=COLORS[player],outline='#f0dfbf' if player==1 else '#b8f3e7',width=max(1,int(p*.035)))
            inner = rad*.64
            c.create_oval(cx-inner,cy-inner,cx+inner,cy+inner,fill='#ffac8d' if player==1 else '#a1ece5',outline='')
            if (g.winner or g.current_player) == player:
                r2 = rad+max(2,p*.045)
                c.create_oval(cx-r2,cy-r2,cx+r2,cy+r2,outline=COLORS[player],width=1)
        if self.hover and self.tool.get() != 'Pawn' and not g.winner and not self.computer_turn():
            r,col,o = self.hover
            ok = is_valid_wall_placement(g.walls,r,col,o,g.remaining_walls,g.player1_pos,g.player2_pos)
            rounded(c,*self.wall_rect(r,col,o),3,fill='#a9e1a8' if ok else RED,outline='')
        if g.winner:
            w = min(n*p*.7,300)
            cx,cy = (x+edge)/2,(y+bottom)/2
            rounded(c,cx-w/2,cy-34,cx+w/2,cy+34,12,fill=INK,outline=COLORS[g.winner],width=2)
            c.create_text(cx,cy-8,text=f'{NAMES[g.winner]} wins!',font=(SERIF,20,'bold'),fill=PAPER)
            c.create_text(cx,cy+16,text='New game or undo to continue',font=(SANS,9),fill='#c6d9c9')

    def cell_at(self, event):
        x,y,p,_ = self.geometry()
        r,col = int((event.y-y)//p),int((event.x-x)//p)
        if 0 <= r < self.game.size and 0 <= col < self.game.size:
            return r,col
        return None

    def wall_at(self,event):
        x,y,p,_ = self.geometry()
        if not (x <= event.x <= x+self.game.size*p and y <= event.y <= y+self.game.size*p):
            return None
        r,col = round((event.y-y)/p)-1,round((event.x-x)/p)-1
        if 0 <= r < self.game.size-1 and 0 <= col < self.game.size-1:
            return r,col,HORIZONTAL if self.tool.get() == 'Horizontal wall' else VERTICAL
        return None

    def motion(self,event):
        if self.tool.get() == 'Pawn':
            hover = self.cell_at(event)
            if hover != self.pawn_hover:
                self.pawn_hover = hover
                self.draw()
        else:
            hover = self.wall_at(event)
            if hover != self.hover:
                self.hover = hover
                self.draw()

    def clear_hover(self):
        self.hover = self.pawn_hover = None
        self.update_tool()
        self.draw()

    def click(self,event):
        if self.game.winner or self.computer_turn():
            return
        if self.tool.get() == 'Pawn':
            pos = self.cell_at(event)
            action = (MOVE,*pos) if pos else None
        else:
            wall = self.wall_at(event)
            action = (WALL,*wall) if wall else None
        player = self.game.current_player
        if action and self.session.play(action):
            self.paused = False
            self.hover = self.pawn_hover = None
            self.tool.set('Pawn')
            self.message.set(f'{NAMES[player]} wins!' if self.game.winner else f'{NAMES[player]} ' + ('moved their pawn.' if action[0] == MOVE else 'placed a wall.'))
            self.refresh()
        else:
            self.message.set('Illegal action. Choose a highlighted cell or an open wall intersection.')
            self.draw()


if __name__ == '__main__':
    root = tk.Tk()
    App(root)
    root.mainloop()
