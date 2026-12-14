"""SMB1 (infidelity NES->SNES port) level layout editor.

Edits which metatiles make up each level (terrain, scenery, pipes, blocks, ledges...),
not the tile graphics. Data format = NES SMB1 area objects stored in the ROM.

Usage:  python tools/level_editor.py [rom.sfc]
Mouse:  click = select object / set cursor, drag = move, double-click empty = add object
Keys:   Delete = remove, arrows = nudge, Ctrl+Z = undo, Ctrl+S = save ROM as...
Background: right panel 'Area background / header' (per area), 'Change terrain + background' /
        'Change foreground / bg colour' objects (mid-level), and Background > Edit scenery patterns
        (global cloud / mountain / tree layouts shared by all areas).
"""
import os, sys, tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import ImageTk, Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import smb_level as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_ROM = os.path.join(ROOT, 'base', 'smb_snes_clean.sfc')
SHORT = {'lock_w': 'LKw', 'lock': 'LK', 'lock2': 'LK2', 'frenzy_f': 'FZf', 'frenzy_b': 'FZb',
         'frenzy_s': 'FZs', 'loop': 'LOOP', 'alter': 'ALT', 'alter_fg': 'FG', 'raw': '??'}
KIND_LABELS = [L.K[k][0] for k in L.K if k != 'raw']
LABEL2KEY = {v[0]: k for k, v in L.K.items()}


class Editor(tk.Tk):
    def __init__(self, rom_path):
        super().__init__()
        self.title('SMB level layout editor')
        self.geometry('1500x760')
        self.zoom = 2
        self.rom = None; self.R = None
        self.area_idx = None; self.area = None; self.orig_area = None
        self.sel = None; self.cursor = (0, 0)
        self.undo = []; self.loading = False
        self.out_path = None; self.photo = None
        self.hits = []
        self.build_ui()
        self.open_rom(rom_path)

    # ---------------------------------------------------------------- UI
    def build_ui(self):
        m = tk.Menu(self); self.config(menu=m)
        fm = tk.Menu(m, tearoff=0); m.add_cascade(label='File', menu=fm)
        fm.add_command(label='Open ROM...', command=self.menu_open)
        fm.add_command(label='Save ROM as...  (Ctrl+S)', command=self.save_as)
        fm.add_separator(); fm.add_command(label='Export level PNG...', command=self.export_png)
        em = tk.Menu(m, tearoff=0); m.add_cascade(label='Edit', menu=em)
        em.add_command(label='Undo  (Ctrl+Z)', command=self.do_undo)
        em.add_command(label='Revert area to ROM version', command=self.revert_area)
        bm = tk.Menu(m, tearoff=0); m.add_cascade(label='Background', menu=bm)
        bm.add_command(label='Edit scenery patterns (global)...', command=self.open_bscene_editor)
        bm.add_command(label='Insert terrain/background change at cursor',
                       command=lambda: self.add_obj(kind='alter'))
        bm.add_command(label='Insert foreground/bg colour change at cursor',
                       command=lambda: self.add_obj(kind='alter_fg'))
        vm = tk.Menu(m, tearoff=0); m.add_cascade(label='Zoom', menu=vm)
        for z in (1, 2, 3): vm.add_command(label=f'{z}x', command=lambda z=z: self.set_zoom(z))

        pw = ttk.PanedWindow(self, orient='horizontal'); pw.pack(fill='both', expand=True)
        left = ttk.Frame(pw, width=270); pw.add(left, weight=0)
        ttk.Label(left, text='Areas').pack(anchor='w')
        self.alist = tk.Listbox(left, exportselection=False, width=38)
        self.alist.pack(fill='both', expand=True)
        self.alist.bind('<<ListboxSelect>>', self.on_area_pick)

        mid = ttk.Frame(pw); pw.add(mid, weight=1)
        self.canvas = tk.Canvas(mid, bg='#222', highlightthickness=0, height=13 * 16 * 3 + 4)
        hs = ttk.Scrollbar(mid, orient='horizontal', command=self.canvas.xview)
        self.canvas.configure(xscrollcommand=hs.set)
        self.canvas.pack(side='top', fill='x'); hs.pack(side='top', fill='x')
        self.canvas.bind('<Button-1>', self.on_press)
        self.canvas.bind('<B1-Motion>', self.on_drag)
        self.canvas.bind('<ButtonRelease-1>', self.on_release)
        self.canvas.bind('<Double-Button-1>', self.on_dbl)
        self.canvas.bind('<Motion>', self.on_hover)
        self.bind('<Delete>', lambda e: self.delete_obj())
        self.bind('<Control-z>', lambda e: self.do_undo())
        self.bind('<Control-s>', lambda e: self.save_as())
        for key, dx, dy in (('Left', -1, 0), ('Right', 1, 0), ('Up', 0, -1), ('Down', 0, 1)):
            self.bind(f'<{key}>', lambda e, dx=dx, dy=dy: self.nudge(dx, dy))
        # object list under the canvas
        cols = ('#', 'pos', 'type', 'row', 'param')
        self.tree = ttk.Treeview(mid, columns=cols, show='headings', height=12, selectmode='browse')
        for c, w in zip(cols, (40, 60, 260, 50, 70)):
            self.tree.heading(c, text=c); self.tree.column(c, width=w, anchor='w')
        self.tree.pack(fill='both', expand=True)
        self.tree.bind('<<TreeviewSelect>>', self.on_tree_pick)

        right = ttk.Frame(pw, width=300); pw.add(right, weight=0)
        hf = ttk.LabelFrame(right, text='Area background / header'); hf.pack(fill='x', padx=4, pady=4)
        self.hv = {}
        self.atype_v = tk.StringVar()
        ttk.Label(hf, textvariable=self.atype_v, foreground='#555', wraplength=280).pack(anchor='w')
        def combo(parent, label, vals, key):
            r = ttk.Frame(parent); r.pack(fill='x', pady=1)
            ttk.Label(r, text=label, width=17).pack(side='left')
            v = tk.StringVar(); cb = ttk.Combobox(r, textvariable=v, values=vals, state='readonly', width=24)
            cb.pack(side='left'); cb.bind('<<ComboboxSelected>>', lambda e, k=key: self.on_header(k))
            self.hv[key] = (v, vals)
        combo(hf, 'Terrain', L.TERRAIN_NAMES, 'terrain')
        combo(hf, 'Background scenery', L.BGSCENE_NAMES, 'bgscene')
        combo(hf, 'Foreground / bg col', L.FG_NAMES, 'fg')
        ttk.Button(hf, text='Edit scenery pattern...', command=self.open_bscene_editor).pack(anchor='e', pady=2)
        combo(hf, 'Ledge style', L.STYLE_NAMES, 'style')
        combo(hf, 'Timer', L.TIME_NAMES, 'time')
        combo(hf, 'Entrance (0-7)', [str(i) for i in range(8)], 'entrance')

        of = ttk.LabelFrame(right, text='Selected object'); of.pack(fill='x', padx=4, pady=4)
        r = ttk.Frame(of); r.pack(fill='x', pady=1)
        ttk.Label(r, text='Type', width=10).pack(side='left')
        self.kind_v = tk.StringVar()
        self.kind_cb = ttk.Combobox(r, textvariable=self.kind_v, values=KIND_LABELS, state='readonly', width=30)
        self.kind_cb.pack(side='left'); self.kind_cb.bind('<<ComboboxSelected>>', self.on_obj_edit)
        self.sp = {}
        for key, label in (('x', 'Column (abs)'), ('row', 'Row (0-11)'), ('param', 'Length'), ('param2', 'Background')):
            r = ttk.Frame(of); r.pack(fill='x', pady=1)
            lb = ttk.Label(r, text=label, width=14); lb.pack(side='left')
            v = tk.IntVar(); s = ttk.Spinbox(r, from_=0, to=511 if key == 'x' else 255, textvariable=v, width=6,
                                             command=self.on_obj_edit)
            s.pack(side='left'); s.bind('<Return>', self.on_obj_edit); s.bind('<FocusOut>', self.on_obj_edit)
            self.sp[key] = (v, s, lb, r)
        # named pickers for the background-changing objects (replace raw number spinboxes)
        self.oc = {}
        for key, label, vals in (('a_terr', 'Terrain', L.TERRAIN_NAMES), ('a_bg', 'Background', L.BGSCENE_NAMES),
                                 ('a_fg', 'Fg / bg colour', L.FG_NAMES)):
            r = ttk.Frame(of)
            ttk.Label(r, text=label, width=14).pack(side='left')
            v = tk.StringVar(); cb = ttk.Combobox(r, textvariable=v, values=vals, state='readonly', width=24)
            cb.pack(side='left'); cb.bind('<<ComboboxSelected>>', self.on_obj_edit)
            self.oc[key] = (v, vals, r)
        bf = self.btnf = ttk.Frame(of); bf.pack(fill='x', pady=4)
        ttk.Button(bf, text='Delete', command=self.delete_obj).pack(side='left')
        ttk.Button(bf, text='Duplicate', command=self.dup_obj).pack(side='left', padx=4)

        nf = ttk.LabelFrame(right, text='Add object at cursor'); nf.pack(fill='x', padx=4, pady=4)
        self.new_v = tk.StringVar(value=L.K['rbrick'][0])
        ttk.Combobox(nf, textvariable=self.new_v, values=KIND_LABELS, state='readonly', width=34).pack(padx=4, pady=2)
        ttk.Button(nf, text='Add', command=self.add_obj).pack(pady=2)
        self.info = tk.StringVar()
        ttk.Label(right, textvariable=self.info, wraplength=280, justify='left').pack(fill='x', padx=6, pady=6)
        self.status = tk.StringVar()
        ttk.Label(self, textvariable=self.status, relief='sunken', anchor='w').pack(fill='x', side='bottom')

    # ---------------------------------------------------------------- ROM / areas
    def menu_open(self):
        p = filedialog.askopenfilename(filetypes=[('SNES ROM', '*.sfc *.smc'), ('All', '*.*')])
        if p: self.open_rom(p)

    def open_rom(self, path):
        try:
            self.rom = L.Rom(path)
        except Exception as e:
            messagebox.showerror('Cannot open', f'{path}\n\n{e}'); return
        self.R = L.Renderer(self.rom)
        self.rom_path = path
        self.alist.delete(0, 'end')
        for i in range(len(self.rom.area_ptr)): self.alist.insert('end', self.rom.area_label(i))
        self.title(f'SMB level layout editor - {os.path.basename(path)}')
        first = 8  # world 1 slot 1 = 1-1
        self.alist.selection_set(first); self.load_area(first)

    def on_area_pick(self, e):
        s = self.alist.curselection()
        if not s or s[0] == self.area_idx: return
        if not self.commit():
            self.alist.selection_clear(0, 'end'); self.alist.selection_set(self.area_idx); return
        self.load_area(s[0])

    def load_area(self, idx):
        self.area_idx = idx
        self.area = self.rom.load_area(idx); L.make_area_for_render(self.rom, idx, self.area)
        self.orig_area = self.area.copy(); self.undo = []; self.sel = None
        self.refresh()

    def commit(self):
        """Write the current area into the in-memory ROM image."""
        if self.area is None: return True
        if self.area.key() == self.orig_area.key(): return True   # untouched: keep original bytes exactly
        try: self.rom.save_area(self.area_idx, self.area)
        except ValueError as e:
            messagebox.showerror('Area too large', f'{e}\n\nRemove objects or shorten the level before switching/saving.')
            return False
        return True

    def revert_area(self):
        if self.area is None: return
        self.push_undo(); self.area = self.orig_area.copy(); L.make_area_for_render(self.rom, self.area_idx, self.area)
        self.sel = None; self.refresh()

    def save_as(self):
        if not self.commit(): return
        init = os.path.join(ROOT, 'build'); os.makedirs(init, exist_ok=True)
        p = filedialog.asksaveasfilename(initialdir=init, initialfile='smb_leveled.sfc', defaultextension='.sfc',
                                         filetypes=[('SNES ROM', '*.sfc')])
        if not p: return
        if os.path.abspath(p) == os.path.abspath(DEFAULT_ROM):
            messagebox.showerror('Refused', 'Not overwriting the clean base ROM.'); return
        self.rom.write(p); self.out_path = p
        self.status.set(f'Saved {p}')

    def export_png(self):
        p = filedialog.asksaveasfilename(defaultextension='.png', filetypes=[('PNG', '*.png')])
        if p:
            img, _, _ = self.R.render(self.area, L.level_columns(self.area)); img.save(p)

    # ---------------------------------------------------------------- state changes
    def push_undo(self):
        self.undo.append(self.area.copy())
        if len(self.undo) > 100: self.undo.pop(0)

    def do_undo(self):
        if not self.undo: return
        self.area = self.undo.pop(); L.make_area_for_render(self.rom, self.area_idx, self.area)
        self.sel = None; self.refresh()

    def set_zoom(self, z): self.zoom = z; self.refresh()

    def on_header(self, key):
        if self.loading: return
        v, vals = self.hv[key]; val = vals.index(v.get())
        self.push_undo(); self.area.set_header(**{key: val}); self.refresh()

    def selobj(self): return self.area.objs[self.sel] if self.sel is not None and self.sel < len(self.area.objs) else None

    def on_obj_edit(self, e=None):
        if self.loading: return
        o = self.selobj()
        if not o: return
        self.push_undo()
        newkey = LABEL2KEY[self.kind_v.get()] if self.kind_v.get() in LABEL2KEY else o.kind
        kind_changed = newkey != o.kind
        if kind_changed:
            o.kind = newkey; o.raw = None
        _, fam, code, hasrow, pl, pmax = L.K[o.kind]
        if o.kind in ('alter', 'alter_fg'):
            try: o.x = max(0, min(511, self.sp['x'][0].get()))
            except tk.TclError: pass
            o.row = 14
            if kind_changed:   # fresh defaults: alter keeps what is active there, fg change = none
                o.param, o.param2 = self.active_bg_at(o.x) if o.kind == 'alter' else (0, 0)
            else:
                def pick(k, d):
                    v, vals, _ = self.oc[k]
                    return vals.index(v.get()) if v.get() in vals else d
                if o.kind == 'alter': o.param = pick('a_terr', o.param); o.param2 = pick('a_bg', o.param2)
                else: o.param = pick('a_fg', o.param)   # param2 holds unused bits; preserved
            self.refresh(); return
        try:
            o.x = max(0, min(511, self.sp['x'][0].get()))   # 32 pages max (page ctrl is 5 bits)
            if hasrow: o.row = max(0, min(11, self.sp['row'][0].get()))
            else: o.row = {'C': 12, 'F': 15, 'D': 13, 'A': 14, 'B': 14}.get(fam, o.row)
            o.param = max(0, min(pmax, self.sp['param'][0].get())) if pmax else 0
            o.param2 = 0
        except tk.TclError: pass
        self.refresh()

    def new_obj_at(self, kind, col, row):
        label, fam, code, hasrow, pl, pmax = L.K[kind]
        r = min(row, 11) if hasrow else {'C': 12, 'F': 15, 'D': 13, 'A': 14, 'B': 14}.get(fam, 0)
        return L.Obj(col, kind, r, 0, 0)

    def add_obj(self, col=None, row=None, kind=None):
        if col is None: col, row = self.cursor
        kind = kind or LABEL2KEY[self.new_v.get()]
        self.push_undo()
        o = self.new_obj_at(kind, col, row)
        if kind == 'alter':   # default to what is already active here, so inserting it changes nothing yet
            o.param, o.param2 = self.active_bg_at(col)
        # insert after the last object with x <= col so stream order stays sensible
        pos = len(self.area.objs)
        for i, ob in enumerate(self.area.objs):
            if ob.x > col: pos = i; break
        self.area.objs.insert(pos, o); self.sel = pos; self.refresh()

    def delete_obj(self):
        if self.selobj() is None: return
        self.push_undo(); del self.area.objs[self.sel]; self.sel = None; self.refresh()

    def dup_obj(self):
        o = self.selobj()
        if not o: return
        self.push_undo(); c = o.copy(); c.x += 1; self.area.objs.insert(self.sel + 1, c); self.sel += 1; self.refresh()

    def nudge(self, dx, dy):
        o = self.selobj()
        if not o or isinstance(self.focus_get(), (ttk.Spinbox, ttk.Combobox, tk.Listbox)): return
        self.push_undo()
        o.x = max(0, o.x + dx)
        if dy and o.uses_row(): o.row = max(0, min(11, o.row + dy))
        self.refresh()

    # ---------------------------------------------------------------- canvas events
    def cell(self, e):
        cs = 16 * self.zoom
        return int(self.canvas.canvasx(e.x) // cs), int(e.y // cs)

    def hit(self, col, row):
        for (c, r, idx) in self.hits:
            if c == col and r == row: return idx
        if 0 <= col < len(self.owner) and 0 <= row < 13:
            o = self.owner[col][row]
            if o >= 0: return o
        return None

    def on_press(self, e):
        self.canvas.focus_set()
        col, row = self.cell(e); self.cursor = (col, row)
        idx = self.hit(col, row)
        self.sel = idx
        self.drag = None
        if idx is not None:
            o = self.area.objs[idx]; self.drag = (col - o.x, row - o.row); self.drag_undo = False
        self.redraw_overlay(); self.load_obj_panel()
        self.sync_tree()

    def on_drag(self, e):
        o = self.selobj()
        if not o or not self.drag: return
        col, row = self.cell(e)
        nx = max(0, col - self.drag[0]); nr = max(0, min(11, row - self.drag[1]))
        if nx != o.x or (o.uses_row() and nr != o.row):
            if not self.drag_undo: self.push_undo(); self.drag_undo = True
            o.x = nx
            if o.uses_row(): o.row = nr
            self.refresh(keep_scroll=True)

    def on_release(self, e): self.drag = None

    def on_dbl(self, e):
        col, row = self.cell(e)
        if self.hit(col, row) is None: self.add_obj(col, row)

    def on_hover(self, e):
        col, row = self.cell(e)
        if 0 <= col < len(self.owner) and 0 <= row < 13:
            mt = self.grid[col][row]
            self.status.set(f'col {col} (page {col // 16} x {col % 16})  row {row}   metatile ${mt:02X}   '
                            f'{self.used_text}')

    # ---------------------------------------------------------------- drawing
    def refresh(self, keep_scroll=False):
        a = self.area
        xv = self.canvas.xview()[0]
        ncols = L.level_columns(a)
        img, self.owner, markers = self.R.render(a, ncols)
        self.grid = self.R.grid
        z = self.zoom; cs = 16 * z
        self.photo = ImageTk.PhotoImage(img.resize((img.width * z, img.height * z), Image.NEAREST))
        self.canvas.delete('all')
        self.canvas.create_image(0, 0, image=self.photo, anchor='nw')
        self.canvas.configure(scrollregion=(0, 0, ncols * cs, 13 * cs), height=13 * cs + 2)
        for p in range(ncols // 16):
            self.canvas.create_line(p * 16 * cs, 0, p * 16 * cs, 13 * cs, fill='#ffffff', dash=(2, 4))
            self.canvas.create_text(p * 16 * cs + 3, 2, text=f'p{p}', anchor='nw', fill='#fff', font=('TkDefaultFont', 7))
        # markers for objects without tiles
        self.hits = []; slot = {}
        for (c, kind, idx) in markers:
            s = slot.get(c, 0); slot[c] = s + 1
            r = 1 + s
            self.hits.append((c, r, idx))
            self.canvas.create_rectangle(c * cs, r * cs, c * cs + cs, r * cs + cs // 2, fill='#c0392b', outline='#fff')
            o = a.objs[idx]
            txt = {'alter': f'T{o.param:X}B{o.param2}', 'alter_fg': f'FG{o.param}'}.get(kind, SHORT.get(kind, '?'))
            if kind in ('alter', 'alter_fg'):   # green line = where the background setting changes
                self.canvas.create_line(c * cs, 0, c * cs, 13 * cs, fill='#2ecc71', width=2)
            self.canvas.create_text(c * cs + 2, r * cs + 2, text=txt, anchor='nw', fill='#fff',
                                    font=('TkDefaultFont', 7, 'bold'))
        self.redraw_overlay()
        # header widgets
        self.loading = True
        for key, (v, vals) in self.hv.items():
            val = {'terrain': a.terrain, 'bgscene': a.bgscene, 'fg': a.fg, 'style': a.style,
                   'time': a.time, 'entrance': a.entrance}[key]
            v.set(vals[val])
        self.loading = False
        self.atype_v.set(f'Area type: {L.AREA_TYPES[a.atype]} (fixed by the area slot; picks palette + ground tiles)')
        # object list
        self.tree.delete(*self.tree.get_children())
        for i, o in enumerate(a.objs):
            self.tree.insert('', 'end', iid=str(i), values=(i, f'{o.x // 16}:{o.x % 16}', o.label(),
                             o.row if o.uses_row() else '-', self.param_text(o)))
        size = self.rom.area_size_for(a); _, avail = self.rom.area_span(self.area_idx)
        self.used_text = f'area data {size}/{avail} bytes'
        self.info.set(f'{self.used_text}' + ('   OVER BUDGET - cannot be saved!' if size > avail else '')
                      + '\n\nTip: a level may only use as many bytes as the original area did; '
                        'objects must stay in ascending column order (handled automatically).')
        self.status.set(self.used_text)
        self.canvas.xview_moveto(xv)
        self.load_obj_panel(); self.sync_tree()

    def param_text(self, o):
        pl = L.K[o.kind][4]
        if o.kind == 'alter': return f'terr {o.param:X} / {L.BGSCENE_NAMES[o.param2][2:]}'
        if o.kind == 'alter_fg': return L.FG_NAMES[o.param]
        return f'{pl} {o.param}' if pl else ''

    def redraw_overlay(self):
        self.canvas.delete('ov')
        cs = 16 * self.zoom
        o = self.selobj()
        if o is not None:
            for c, col in enumerate(self.owner):
                for r, ow in enumerate(col):
                    if ow == self.sel:
                        self.canvas.create_rectangle(c * cs, r * cs, c * cs + cs, r * cs + cs, outline='#ffff00',
                                                     width=2, tags='ov')
            for (c, r, idx) in self.hits:
                if idx == self.sel:
                    self.canvas.create_rectangle(c * cs, r * cs, c * cs + cs, r * cs + cs // 2, outline='#ffff00',
                                                 width=2, tags='ov')
        c, r = self.cursor
        self.canvas.create_rectangle(c * cs, r * cs, c * cs + cs, r * cs + cs, outline='#00ffff', dash=(3, 3), tags='ov')

    def load_obj_panel(self):
        self.loading = True
        o = self.selobj()
        if o:
            label, fam, code, hasrow, pl, pmax = L.K[o.kind]
            self.kind_v.set(label)
            self.sp['x'][0].set(o.x); self.sp['row'][0].set(o.row)
            self.sp['param'][0].set(o.param); self.sp['param2'][0].set(o.param2)
            self.sp['row'][3].pack_forget(); self.sp['param'][3].pack_forget(); self.sp['param2'][3].pack_forget()
            self.sp['row'][3].pack(fill='x', pady=1) if hasrow else None
            if pmax:
                self.sp['param'][2].config(text={'alter': 'Terrain (0-15)'}.get(o.kind, pl.capitalize()))
                self.sp['param'][1].config(to=pmax); self.sp['param'][3].pack(fill='x', pady=1)
            for k in self.oc: self.oc[k][2].pack_forget()
            if o.kind in ('alter', 'alter_fg'):
                self.sp['param'][3].pack_forget()
                keys = ('a_terr', 'a_bg') if o.kind == 'alter' else ('a_fg',)
                vals = (o.param, o.param2) if o.kind == 'alter' else (o.param,)
                for k, val in zip(keys, vals):
                    self.oc[k][0].set(self.oc[k][1][val]); self.oc[k][2].pack(fill='x', pady=1)
            self.btnf.pack_forget(); self.btnf.pack(fill='x', pady=4)
        else:
            self.kind_v.set('')
        self.loading = False

    def sync_tree(self):
        if self.sel is not None and self.tree.exists(str(self.sel)):
            self.tree.selection_set(str(self.sel)); self.tree.see(str(self.sel))
        else:
            self.tree.selection_remove(self.tree.selection())

    def on_tree_pick(self, e):
        s = self.tree.selection()
        if not s or self.loading: return
        idx = int(s[0])
        if idx != self.sel:
            self.sel = idx; o = self.area.objs[idx]
            self.cursor = (o.x, o.row if o.uses_row() else 0)
            cs = 16 * self.zoom
            self.canvas.xview_moveto(max(0, (o.x * cs - 200)) / (len(self.owner) * cs))
            self.redraw_overlay(); self.load_obj_panel()

    # ---------------------------------------------------------------- background helpers
    def active_bg_at(self, col):
        """(terrain, bgscene) in effect just before column col (header + earlier alter objects)."""
        t, b = self.area.terrain, self.area.bgscene
        for o in sorted(self.area.objs, key=lambda o: o.x):
            if o.x >= col: break
            if o.kind == 'alter': t, b = o.param, o.param2
        return t, b

    def open_bscene_editor(self):
        if self.rom is not None and self.area is not None: BSceneEditor(self)

    def bscene_changed(self):
        self.R.reload_tables(); self.refresh(keep_scroll=True)


class BSceneEditor(tk.Toplevel):
    """Edit the global BackSceneryData patterns: 48-column (3-page) repeating layouts for
    clouds / mountains+bushes / trees+fences. One item (up to 3 metatiles tall) per column."""
    def __init__(self, ed):
        super().__init__(ed); self.ed = ed; self.rom = ed.rom
        self.title('Background scenery patterns (GLOBAL - affects every area using that type)')
        self.zoom = 2; self.col = 0; self.loading = False
        top = ttk.Frame(self); top.pack(fill='x', padx=4, pady=4)
        ttk.Label(top, text='Pattern').pack(side='left')
        cur = ed.area.bgscene or 1
        self.type_v = tk.StringVar(value=L.BGSCENE_NAMES[cur])
        cb = ttk.Combobox(top, textvariable=self.type_v, values=L.BGSCENE_NAMES[1:], state='readonly', width=24)
        cb.pack(side='left', padx=4); cb.bind('<<ComboboxSelected>>', lambda e: self.redraw())
        ttk.Button(top, text='Revert this pattern to ROM', command=self.revert).pack(side='right')
        cs = 16 * self.zoom
        self.cv = tk.Canvas(self, bg='#222', highlightthickness=0, width=L.BSCENE_COLS * cs, height=13 * cs)
        self.cv.pack(padx=4); self.cv.bind('<Button-1>', self.on_click)
        f = ttk.Frame(self); f.pack(fill='x', padx=4, pady=4)
        self.col_v = tk.StringVar(); ttk.Label(f, textvariable=self.col_v, width=20).pack(side='left')
        ttk.Label(f, text='Item').pack(side='left')
        self.item_v = tk.StringVar()
        icb = ttk.Combobox(f, textvariable=self.item_v, values=L.BSCENE_ITEMS[:13], state='readonly', width=18)
        icb.pack(side='left', padx=4); icb.bind('<<ComboboxSelected>>', self.on_edit)
        ttk.Label(f, text='Top row (0-10)').pack(side='left')
        self.row_v = tk.IntVar()
        sp = ttk.Spinbox(f, from_=0, to=10, textvariable=self.row_v, width=4, command=self.on_edit)
        sp.pack(side='left', padx=4); sp.bind('<Return>', self.on_edit)
        ttk.Label(self, wraplength=L.BSCENE_COLS * cs, justify='left',
                  text='Click a column to select it. Each pattern repeats every 3 pages (48 columns). Items are '
                       'drawn behind terrain/objects. Edits go into the in-memory ROM - use File > Save ROM as... '
                       'in the main window to write them.').pack(anchor='w', padx=4, pady=2)
        self.redraw()

    def bgs(self): return L.BGSCENE_NAMES.index(self.type_v.get())

    def redraw(self):
        ea = self.ed.area
        a = L.Area(); a.set_header(bgscene=self.bgs(), terrain=1, fg=ea.fg if ea.fg >= 4 else 0)
        a.atype = ea.atype
        img, _, _ = self.ed.R.render(a, L.BSCENE_COLS)
        z = self.zoom; cs = 16 * z
        self.photo = ImageTk.PhotoImage(img.resize((img.width * z, img.height * z), Image.NEAREST))
        self.cv.delete('all'); self.cv.create_image(0, 0, image=self.photo, anchor='nw')
        for p in range(3):
            self.cv.create_line(p * 16 * cs, 0, p * 16 * cs, 13 * cs, fill='#fff', dash=(2, 4))
        row, item = self.rom.bscene_pattern(self.bgs())[self.col]
        self.cv.create_rectangle(self.col * cs, 0, self.col * cs + cs, 13 * cs, outline='#00ffff', width=2)
        if item:
            self.cv.create_rectangle(self.col * cs, row * cs, self.col * cs + cs, min(row + 3, 11) * cs,
                                     outline='#ffff00', width=2)
        self.loading = True
        self.col_v.set(f'Column {self.col}  (p{self.col // 16} x{self.col % 16})')
        self.item_v.set(L.BSCENE_ITEMS[item]); self.row_v.set(row)
        self.loading = False

    def on_click(self, e):
        self.col = max(0, min(L.BSCENE_COLS - 1, int(e.x // (16 * self.zoom)))); self.redraw()

    def on_edit(self, e=None):
        if self.loading: return
        try:
            item = L.BSCENE_ITEMS.index(self.item_v.get()); row = max(0, min(10, int(self.row_v.get())))
        except (ValueError, tk.TclError): return
        if item > 12: return
        self.rom.set_bscene(self.bgs(), self.col, row, item)
        self.ed.bscene_changed(); self.redraw()

    def revert(self):
        self.rom.revert_bscene(self.bgs()); self.ed.bscene_changed(); self.redraw()


if __name__ == '__main__':
    rp = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_ROM
    Editor(rp).mainloop()
