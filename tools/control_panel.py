"""Lightweight Ukrainian desktop UI for VIERA Revival, Windows/Linux."""
import json
import logging
import os
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from queue import Empty
from panel_core import Controller,cpu_counters,cpu_percent
from live_lab import PROFILES

ROOT=Path(__file__).resolve().parents[1]
BG='#f1f4f7'
INK='#18293b'

class Panel:
    def __init__(self,root):
        self.root=root
        self.core=Controller()
        self.last_cpu=None
        self.closing=False
        self.buttons=[]
        root.title('VIERA Revival | Центр керування')
        root.geometry('960x680')
        root.minsize(760,560)
        root.configure(bg=BG)
        style=ttk.Style(root)
        style.configure('Title.TLabel',font=('TkDefaultFont',17,'bold'),foreground=INK)
        style.configure('Section.TLabel',font=('TkDefaultFont',11,'bold'),foreground=INK)
        self.status=tk.StringVar(value='Сервер вимкнено')
        self.cpu=tk.StringVar(value='CPU: —')
        self.task_status=tk.StringVar(value='Готово')
        header=ttk.Frame(root,padding=14);header.pack(fill='x')
        ttk.Label(header,text='VIERA Revival',style='Title.TLabel').pack(side='left')
        ttk.Label(header,textvariable=self.cpu).pack(side='right')
        ttk.Label(header,text='Panasonic TX-P50ST30E · лабораторія').pack(side='left',padx=18)
        body=ttk.Frame(root,padding=(14,0,14,10));body.pack(fill='both',expand=True)
        nav=ttk.Frame(body,padding=(0,0,12,0));nav.pack(side='left',fill='y')
        content=ttk.Frame(body);content.pack(side='left',fill='both',expand=True)
        self.pages={}
        for title in ('Огляд','Медіасервер','Перекодування','Каталог IPTV'):
            page=ttk.Frame(content,padding=10)
            self.pages[title]=page
            ttk.Button(nav,text=title,command=lambda t=title:self.show(t),width=19).pack(fill='x',pady=4)
        self.build_overview()
        self.build_server()
        self.build_transcode()
        self.build_catalog()
        self.show('Огляд')
        footer=ttk.Frame(root,padding=(14,0,14,10));footer.pack(fill='both')
        ttk.Label(footer,textvariable=self.task_status,style='Section.TLabel').pack(anchor='w')
        log_frame=ttk.Frame(footer);log_frame.pack(fill='both')
        self.log=tk.Text(log_frame,height=9,wrap='word',state='disabled',font=('TkFixedFont',10))
        self.log.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(log_frame,command=self.log.yview);scroll.pack(side='right',fill='y')
        self.log.configure(yscrollcommand=scroll.set)
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.update_ui()

    def show(self,name):
        for page in self.pages.values():page.pack_forget()
        self.pages[name].pack(fill='both',expand=True)

    def title(self,page,title,desc):
        ttk.Label(page,text=title,style='Title.TLabel').pack(anchor='w',pady=(0,8))
        ttk.Label(page,text=desc,wraplength=620,justify='left').pack(anchor='w',pady=(0,14))

    def fields(self,page):
        f=ttk.Frame(page);f.pack(fill='x');f.columnconfigure(1,weight=1);return f

    def field(self,frame,row,label,var,choices=None,browse=None):
        ttk.Label(frame,text=label).grid(row=row,column=0,sticky='w',padx=(0,10),pady=5)
        if choices:
            widget=ttk.Combobox(frame,textvariable=var,values=choices,state='readonly')
        else:widget=ttk.Entry(frame,textvariable=var)
        widget.grid(row=row,column=1,sticky='ew',pady=5)
        if browse:ttk.Button(frame,text='Обрати…',command=browse).grid(row=row,column=2,padx=5)

    def action(self,parent,label,fn):
        b=ttk.Button(parent,text=label,command=fn);b.pack(side='left',padx=(0,8),pady=8)
        self.buttons.append(b)
        return b

    def choose(self,var,mode):
        if mode=='dir':p=filedialog.askdirectory(parent=self.root)
        elif mode=='save':p=filedialog.asksaveasfilename(parent=self.root,defaultextension='.ts',filetypes=[('MPEG-TS','*.ts')])
        else:p=filedialog.askopenfilename(parent=self.root)
        if p:var.set(p)

    def build_overview(self):
        p=self.pages['Огляд']
        self.title(p,'Стан системи','Спочатку перевіряємо короткі кліпи, потім синтетичний канал. Справжні IPTV-джерела та YouTube поки не підключаються.')
        ttk.Label(p,textvariable=self.status,style='Section.TLabel').pack(anchor='w',pady=8)
        self.tools=tk.StringVar()
        ttk.Label(p,textvariable=self.tools).pack(anchor='w',pady=6)
        ttk.Label(p,text='Фізичний тест телевізора: не підтверджено.\nПрошивка: без змін.\nУсі операції виконуються на комп’ютері.',justify='left').pack(anchor='w',pady=12)

    def build_server(self):
        p=self.pages['Медіасервер']
        self.title(p,'Медіасервер DLNA','127.0.0.1 — тест лише на ПК. Для телевізора вкажи локальний IPv4 комп’ютера. Не відкривай порт в інтернет.')
        self.ip=tk.StringVar(value='127.0.0.1');self.port=tk.StringVar(value='8200')
        self.directory=tk.StringVar(value=str(ROOT/'media'))
        self.live_seconds=tk.StringVar(value='0');self.live_profile=tk.StringVar(value='h264-aac')
        self.ssdp=tk.BooleanVar(value=True)
        f=self.fields(p)
        self.field(f,0,'IPv4 комп’ютера',self.ip)
        self.field(f,1,'TCP порт',self.port)
        self.field(f,2,'Папка тестових кліпів',self.directory,browse=lambda:self.choose(self.directory,'dir'))
        self.field(f,3,'Тестовий канал, секунд',self.live_seconds,('0','30','900'))
        self.field(f,4,'Профіль каналу',self.live_profile,tuple(PROFILES))
        ttk.Checkbutton(f,text='Мережеве виявлення SSDP',variable=self.ssdp).grid(row=5,column=1,sticky='w')
        bar=ttk.Frame(p);bar.pack(fill='x')
        self.action(bar,'Створити кліпи',lambda:self.run('Генерація',self.core.generate,self.directory.get()))
        self.action(bar,'Запустити',self.start)
        self.action(bar,'Зупинити',lambda:self.run('Зупинка',self.core.stop_server))
        self.action(bar,'Діагностика',lambda:self.run('Діагностика',self.core.probe))

    def build_transcode(self):
        p=self.pages['Перекодування']
        self.title(p,'Перекодування відео','Лише власні або дозволені локальні незашифровані файли. Вихідний файл не перезаписується.')
        self.source=tk.StringVar();self.output=tk.StringVar()
        self.profile=tk.StringVar(value='h264-aac');self.seconds=tk.StringVar(value='30')
        self.threads=tk.StringVar(value='2');self.preset=tk.StringVar(value='veryfast')
        f=self.fields(p)
        self.field(f,0,'Вхідне відео',self.source,browse=lambda:self.choose(self.source,'open'))
        self.field(f,1,'Вихідний TS',self.output,browse=lambda:self.choose(self.output,'save'))
        self.field(f,2,'Профіль',self.profile,tuple(PROFILES))
        self.field(f,3,'Секунд',self.seconds,('8','30','60','120'))
        self.field(f,4,'Потоки CPU',self.threads,('1','2','3','4'))
        self.field(f,5,'Швидкість',self.preset,('veryfast','ultrafast'))
        bar=ttk.Frame(p);bar.pack(fill='x')
        self.action(bar,'Перекодувати й виміряти',self.convert)

    def build_catalog(self):
        p=self.pages['Каталог IPTV']
        self.title(p,'Каталог IPTV','Офлайн-перевірка локального JSON та ручних результатів тестування. Не завантажує і не транслює канали.')
        self.catalog=tk.StringVar(value=str(ROOT/'examples/channels.example.json'))
        self.evidence=tk.StringVar(value=str(ROOT/'examples/tv-evidence.example.json'))
        f=self.fields(p)
        self.field(f,0,'Каталог JSON',self.catalog,browse=lambda:self.choose(self.catalog,'open'))
        self.field(f,1,'Результати ТВ JSON',self.evidence,browse=lambda:self.choose(self.evidence,'open'))
        bar=ttk.Frame(p);bar.pack(fill='x')
        self.action(bar,'Перевірити каталог',lambda:self.run('Каталог',self.core.plan,self.catalog.get(),self.evidence.get() or None))

    def run(self,name,fn,*args):
        try:
            self.core.submit(name,lambda:fn(*args))
            self.task_status.set(name+'…')
            self.refresh_buttons()
        except ValueError:messagebox.showwarning('VIERA Revival','Дочекайся завершення поточної операції.')

    def start(self):
        try:port=int(self.port.get());seconds=int(self.live_seconds.get())
        except ValueError:messagebox.showerror('Помилка','Перевір числові параметри.');return
        if not 1<=port<=65535:messagebox.showerror('Помилка','Порт має бути 1–65535.');return
        self.run('Запуск сервера',self.core.start_server,self.ip.get(),port,self.directory.get(),seconds,self.live_profile.get(),self.ssdp.get())

    def convert(self):
        if not self.source.get() or not self.output.get():
            messagebox.showwarning('Файли','Обери вхідний та новий вихідний файл.');return
        self.run('Перекодування',self.core.transcode,self.source.get(),self.output.get(),self.profile.get(),int(self.seconds.get()),int(self.threads.get()),self.preset.get())

    def append(self,text):
        self.log.configure(state='normal')
        self.log.insert('end',text+'\n')
        lines=int(self.log.index('end-1c').split('.')[0])
        if lines>500:self.log.delete('1.0',f'{lines-500}.0')
        self.log.see('end');self.log.configure(state='disabled')

    def refresh_buttons(self):
        state='disabled' if self.core.busy or self.closing else 'normal'
        for b in self.buttons:b.configure(state=state)

    def update_ui(self):
        while True:
            try:kind,name,data=self.core.events.get_nowait()
            except Empty:break
            if kind=='done':
                self.task_status.set(name+': завершено')
                self.append(name+'\n'+json.dumps(data,ensure_ascii=False,indent=2))
            elif kind=='error':
                self.task_status.set(name+': помилка')
                self.append(name+': '+data+'. Перевір параметри, файли, FFmpeg і доступність порту.')
            else:self.append(name+': '+str(data))
        running=self.core.server is not None
        self.status.set('Сервер запущено' if running else 'Сервер вимкнено')
        current=cpu_counters();load=cpu_percent(self.last_cpu,current);self.last_cpu=current
        self.cpu.set('CPU: —' if load is None else f'CPU: {load:.1f}%')
        self.tools.set(f'FFmpeg: {"OK" if shutil.which("ffmpeg") else "не знайдено"}  |  ffprobe: {"OK" if shutil.which("ffprobe") else "не знайдено"}  |  Логічні CPU: {os.cpu_count() or "—"}')
        self.refresh_buttons()
        if self.closing and not self.core.busy:
            if self.core.server is not None:self.core.submit('Зупинка',self.core.stop_server)
            else:self.root.destroy();return
        self.root.after(500,self.update_ui)

    def close(self):
        if self.core.busy:
            messagebox.showinfo('Операція триває','Заверши поточну операцію перед закриттям.');return
        self.closing=True;self.refresh_buttons()

def main():
    logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    root=tk.Tk();Panel(root);root.mainloop()

if __name__=='__main__':main()
