"""SMB1 (infidelity NES->SNES port) level layout editor.

Edits which metatiles make up each level (terrain, scenery, pipes, blocks, ledges...),
not the tile graphics. Data format = NES SMB1 area objects stored in the ROM.

Usage:  python tools/level_editor.py [rom.sfc]
Mouse:  click = select object / set cursor, drag = move, double-click empty = add object
Keys:   Delete = remove, arrows = nudge, Ctrl+Z = undo, Ctrl+S = save ROM as...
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
        def combo(parent, label, vals, key):
            r = ttk.Frame(parent); r.pack(fill='x', pady=1)
            ttk.Label(r, text=label, width=17).pack(side='left')
            v = tk.StringVar(); cb = ttk.Combobox(r, textvariable=v, values=vals, state='readonly', width=24)
            cb.pack(side='left'); cb.bind('<<ComboboxSelected>>', lambda e, k=key: self.on_header(k))
            self.hv[key] = (v, vals)
        combo(hf, 'Terrain', L.TERRAIN_NAMES, 'terrain')
        combo(hf, 'Background scenery', L.BGSCENE_NAMES, 'bgscene')
        combo(hf, 'Foreground / bg col', L.FG_NAMES, 'fg')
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
            v = tk.IntVar(); s = ttk.Spinbox(r, from_=0, to=255, textvariable=v, width=6, command=self.on_obj_edit)
            s.pack(side='left'); s.bind('<Return>', self.on_obj_edit); s.bind('<FocusOut>', self.on_obj_edit)
            self.sp[key] = (v, s, lb, r)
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
        if newkey != o.kind:
            o.kind = newkey; o.raw = None
        _, fam, code, hasrow, pl, pmax = L.K[o.kind]
        try:
            o.x = max(0, min(255, self.sp['x'][0].get()))
            if hasrow: o.row = max(0, min(11, self.sp['row'][0].get()))
            else: o.row = {'C': 12, 'F': 15, 'D': 13, 'A': 14, 'B': 14}.get(fam, o.row)
            o.param = max(0, min(pmax, self.sp['param'][0].get())) if pmax else 0
            o.param2 = max(0, min(3, self.sp['param2'][0].get())) if o.kind == 'alter' else 0
        except tk.TclError: pass
        self.refresh()

    def new_obj_at(self, kind, col, row):
        label, fam, code, hasrow, pl, pmax = L.K[kind]
        r = min(row, 11) if hasrow else {'C': 12, 'F': 15, 'D': 13, 'A': 14, 'B': 14}.get(fam, 0)
        return L.Obj(col, kind, r, 0, 0)

    def add_obj(self, col=None, row=None):
        if col is None: col, row = self.cursor
        kind = LABEL2KEY[self.new_v.get()]
        self.push_undo()
        o = self.new_obj_at(kind, col, row)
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
            self.canvas.create_text(c * cs + 2, r * cs + 2, text=SHORT.get(kind, '?'), anchor='nw', fill='#fff',
                                    font=('TkDefaultFont', 7, 'bold'))
        self.redraw_overlay()
        # header widgets
        self.loading = True
        for key, (v, vals) in self.hv.items():
            val = {'terrain': a.terrain, 'bgscene': a.bgscene, 'fg': a.fg, 'style': a.style,
                   'time': a.time, 'entrance': a.entrance}[key]
            v.set(vals[val])
        self.loading = False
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
        if o.kind == 'alter': return f'terr {o.param} bg {o.param2}'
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
            if o.kind == 'alter': self.sp['param2'][3].pack(fill='x', pady=1)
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


if __name__ == '__main__':
    rp = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_ROM
    Editor(rp).mainloop()
