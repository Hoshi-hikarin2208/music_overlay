import re
import math
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

try:
    import pygame
except ImportError:
    raise SystemExit('Install pygame first: py -m pip install pygame-ce')

ROOT = Path(__file__).resolve().parent
MP3 = ROOT / 'mp3'
LRC = ROOT / 'lrc'
for folder in (MP3, LRC):
    folder.mkdir(exist_ok=True)


def read_lrc(path):
    text = path.read_text(encoding='utf-8-sig', errors='replace')
    offset = re.search(r'\[offset:([+-]?\d+)\]', text, re.I)
    shift = int(offset[1])/1000 if offset else 0
    pattern = r'\[(\d+):(\d+(?:[.:]\d+)?)\]'
    result = []
    word_pattern = r'<(\d+):(\d+(?:[.:]\d+)?)>'
    for line in text.splitlines():
        words = re.sub(pattern, '', line).strip()
        if not words:
            continue
        for minute, second in re.findall(pattern, line):
            start = max(0, int(minute)*60 + float(second.replace(':','.')) + shift)
            marks = []
            clean = ''
            cursor = 0
            for mark in re.finditer(word_pattern, words):
                clean += words[cursor:mark.start()]
                when = int(mark[1])*60 + float(mark[2].replace(':','.')) + shift
                marks.append((max(start, when), len(clean)))
                cursor = mark.end()
            clean += words[cursor:]
            result.append((start, clean, marks))
    return sorted(result, key=lambda item: item[0])


# Animation settings (seconds)
COLOR_INTERVAL = 5.0
SLIDE_DURATION = 9.0
LAST_LINE_DURATION = 3.0  # fallback when no following timestamp exists
NAVY = '#092951'
CREAM = '#f1edc4'


class Player:
    def __init__(self):
        pygame.mixer.init()
        self.root = tk.Tk()
        self.root.title('Floating Lyrics')
        self.root.geometry('1000x700')
        self.root.configure(bg='#101217')
        self.root.protocol('WM_DELETE_WINDOW', self.close)
        self.root.bind('<Escape>', lambda e: self.library())
        self.job = None
        self.cards = {}
        self.overlay = None
        self.library()

    def clear(self):
        if self.job is not None:
            self.root.after_cancel(self.job)
            self.job = None
        pygame.mixer.music.stop()
        for window, label in self.cards.values():
            window.destroy()
        self.cards.clear()
        if self.overlay is not None:
            self.overlay.destroy()
            self.overlay = None
        for widget in self.root.winfo_children():
            widget.destroy()

    def library(self):
        self.clear()
        self.root.deiconify()
        self.root.lift()
        tk.Label(self.root, text='Music library', font=('Segoe UI', 25, 'bold'), bg='#101217', fg='#f1edc4').pack(pady=(35,10))
        tk.Label(self.root, text='Choose a song • Add files to mp3/ and lrc/', bg='#101217', fg='#aeb8c8').pack()
        self.songs = sorted((p for p in MP3.iterdir() if p.is_file() and p.suffix.lower() in {'.mp3','.wav','.ogg','.flac'}), key=lambda p:p.name.casefold())
        self.listbox = tk.Listbox(self.root, bg='#171e29', fg='#f1edc4', selectbackground='#24466c', font=('Segoe UI', 15), relief='flat', highlightthickness=0)
        self.listbox.pack(fill='both', expand=True, padx=70, pady=20)
        for song in self.songs:
            self.listbox.insert('end', song.stem)
        self.listbox.bind('<Double-Button-1>', lambda e: self.choose())
        self.listbox.bind('<Return>', lambda e: self.choose())
        tk.Button(self.root, text='Play selected song', command=self.choose).pack(pady=5)
        tk.Button(self.root, text='Refresh library', command=self.library).pack(pady=(5,25))

    def choose(self):
        selection = self.listbox.curselection()
        if not selection:
            return
        song = self.songs[selection[0]]
        match = next((p for p in LRC.iterdir() if p.is_file() and p.suffix.lower()=='.lrc' and p.stem.casefold()==song.stem.casefold()), None)
        try:
            self.lines = read_lrc(match) if match else []
            self.clear()
            pygame.mixer.music.load(str(song))
            pygame.mixer.music.play()
        except Exception as exc:
            self.library()
            messagebox.showerror('Playback error', str(exc))
            return
        self.root.withdraw()
        self.overlay = tk.Toplevel(self.root)
        self.overlay.overrideredirect(True)
        self.overlay.attributes('-topmost', True)
        self.overlay.geometry('+20+20')
        tk.Button(self.overlay, text='Exit' if self.lines else 'No LRC found • Exit', command=self.library,
                  bg='#222a36', fg='white', relief='flat', padx=18, pady=8).pack()
        self.overlay.bind('<Escape>', lambda e: self.library())
        self.tick()

    def tick(self):
        self.job = None
        if not pygame.mixer.music.get_busy():
            self.library()
            return
        t = max(0, pygame.mixer.music.get_pos()/1000)
        w, h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        size = int(min(260, w*.24, h*.32))
        active = set()
        bg, fg = (CREAM, NAVY) if int(t / COLOR_INTERVAL) % 2 == 0 else (NAVY, CREAM)
        for i, (start, words, marks) in enumerate(self.lines):
            age = t-start
            if age < 0:
                break
            following = next((line[0] for line in self.lines[i+1:] if line[0] > start), start + LAST_LINE_DURATION)
            duration = max(.05, following - start)
            travel = max(SLIDE_DURATION, duration + .4)
            if age >= travel:
                continue
            active.add(i)
            if i not in self.cards:
                window = tk.Toplevel(self.root)
                window.withdraw()
                window.overrideredirect(True)
                window.attributes('-topmost', True)
                label = tk.Label(window, bg=bg, fg=fg, wraplength=int(size*.85),
                                 font=('Segoe UI', max(10,int(size/12)), 'bold'), justify='center')
                label.pack(fill='both', expand=True)
                window.bind('<Escape>', lambda e: self.library())
                self.cards[i] = (window, label)
            window, label = self.cards[i]
            x = int(w*(.24 if i%2==0 else .76)-size/2)
            y = int((h-size)*(1-age/travel))
            window.geometry(f'{size}x{size}+{x}+{max(0,y)}')
            if window.state() == 'withdrawn':
                window.deiconify()
                window.update_idletasks()
            window.configure(bg=bg)
            if label.cget('bg') != bg:
                label.configure(bg=bg, fg=fg)
            # Destroy at the top edge; never pin a card there.
            # Enhanced LRC word timestamps override interpolated line timing.
            if marks:
                count = 0
                for j, (when, first) in enumerate(marks):
                    if t < when:
                        break
                    end, last = marks[j+1] if j+1 < len(marks) else (max(following, when+.05), len(words))
                    fraction = min(1, max(0, (t-when)/max(.05,end-when)))
                    count = first + math.ceil((last-first)*fraction)
            else:
                count = min(len(words), math.ceil(len(words)*min(1, age/duration)))
            shown = words[:count]
            if label.cget('text') != shown:
                label.configure(text=shown)
        for i in list(self.cards):
            if i not in active:
                self.cards.pop(i)[0].destroy()
        self.job = self.root.after(16,self.tick)

    def close(self):
        self.clear()
        pygame.quit()
        self.root.destroy()


if __name__ == '__main__':
    Player().root.mainloop()
