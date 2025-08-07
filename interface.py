import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import threading
import time
import json
import os
import unicodedata
import copy

# BAUDRATE fixo
BAUDRATE = 115200
CONFIG_FILE = 'servos_config.json'

# Canais conforme MapeamentoServos.md
BOCA_CHANNEL = 0
NECK_CHANNEL = 1
OLHO1_Y_CHANNEL = 2
OLHO1_X_CHANNEL = 3
OLHO2_Y_CHANNEL = 4
OLHO2_X_CHANNEL = 5
PALP1_CIMA_CHANNEL = 6
PALP1_BAIXO_CHANNEL = 7
PALP2_CIMA_CHANNEL = 8
PALP2_BAIXO_CHANNEL = 9

# Lista de servos para interface
SERVOS = [
    {'nome': 'Boca', 'canal': BOCA_CHANNEL},
    {'nome': 'Pescoço', 'canal': NECK_CHANNEL},
    {'nome': 'Olho 1 Y', 'canal': OLHO1_Y_CHANNEL},
    {'nome': 'Olho 1 X', 'canal': OLHO1_X_CHANNEL},
    {'nome': 'Olho 2 Y', 'canal': OLHO2_Y_CHANNEL},
    {'nome': 'Olho 2 X', 'canal': OLHO2_X_CHANNEL},
    {'nome': 'Pálpebra 1 Cima', 'canal': PALP1_CIMA_CHANNEL},
    {'nome': 'Pálpebra 1 Baixo', 'canal': PALP1_BAIXO_CHANNEL},
    {'nome': 'Pálpebra 2 Cima', 'canal': PALP2_CIMA_CHANNEL},
    {'nome': 'Pálpebra 2 Baixo', 'canal': PALP2_BAIXO_CHANNEL},
]

# Limites e default padrão
DEFAULT_LIMITS = {
    'Boca': {'min': 0, 'max': 180, 'default': 90, 'Invert': False},
    'Pescoço': {'min': 0, 'max': 180, 'default': 90, 'Invert': False},
    'Olho 1 Y': {'min': 0, 'max': 180, 'default': 90, 'Invert': False},
    'Olho 1 X': {'min': 0, 'max': 180, 'default': 90, 'Invert': False},
    'Olho 2 Y': {'min': 0, 'max': 180, 'default': 90, 'Invert': False},
    'Olho 2 X': {'min': 0, 'max': 180, 'default': 90, 'Invert': False},
    'Pálpebra 1 Cima': {'min': 0, 'max': 180, 'default': 90, 'Invert': False},
    'Pálpebra 1 Baixo': {'min': 0, 'max': 180, 'default': 90, 'Invert': False},
    'Pálpebra 2 Cima': {'min': 0, 'max': 180, 'default': 90, 'Invert': False},
    'Pálpebra 2 Baixo': {'min': 0, 'max': 180, 'default': 90, 'Invert': False},
}

class ServoController:
    def __init__(self):
        self.ser = None
        self.lock = threading.Lock()

    def connect(self, port, baudrate):
        self.close()
        self.ser = serial.Serial(port, baudrate, timeout=1)

    def set_servos(self, values):
        if not self.ser or not self.ser.is_open:
            return
        cmd = 'S,' + ','.join(f'{c},{p}' for c, p in values) + '\n'
        with self.lock:
            self.ser.write(cmd.encode('utf-8'))

    def close(self):
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.ser = None

    def is_connected(self):
        return self.ser is not None and self.ser.is_open

class App:
    def __init__(self, root):
        # Salva o estado original para possível rollback
        self._original_send_servos = None
        self.controller = ServoController()
        self.root = root
        root.title('Controle de Servos - InMoov')
        
        # Flag para evitar envio durante salvamento
        self._saving_config = False

        self.limits = self.load_limits()
        self.servo_vars = {}
        self.servo_min_vars = {}
        self.servo_max_vars = {}
        self.servo_default_vars = {}
        self.servo_invert_vars = {}  # NOVO: para armazenar o estado do checkbox
        self.servo_value_labels = {}
        self.servo_sliders = {}

        # Frame de conexão
        conn_frame = ttk.Frame(root)
        conn_frame.pack(pady=10, fill='x')
        ttk.Label(conn_frame, text='Porta COM:').pack(side='left')
        self.combobox = ttk.Combobox(conn_frame, values=self.list_ports(), state='readonly', width=10)
        self.combobox.pack(side='left', padx=5)
        self.refresh_btn = ttk.Button(conn_frame, text='Atualizar', command=self.refresh_ports)
        self.refresh_btn.pack(side='left', padx=2)
        self.connect_btn = ttk.Button(conn_frame, text='Conectar', command=self.toggle_connection)
        self.connect_btn.pack(side='left', padx=5)

        # Notebook para organizar os grupos
        notebook = ttk.Notebook(root)
        notebook.pack(padx=10, pady=10, fill='both', expand=True)

        # Frame para cabeça (boca, pescoço)
        frame_cabeca = ttk.Frame(notebook)
        notebook.add(frame_cabeca, text='Cabeça')
        # Frame para olhos
        frame_olhos = ttk.Frame(notebook)
        notebook.add(frame_olhos, text='Olhos')


        # Frame para pálpebras
        frame_palpebras = ttk.Frame(notebook)
        notebook.add(frame_palpebras, text='Pálpebras')

        # Adiciona sliders e campos para cada servo
        olhos_sliders_row = 2  # Linha onde os sliders dos olhos vão começar
        for idx, servo in enumerate(SERVOS):
            nome = servo['nome']
            lim = self.limits.get(nome, DEFAULT_LIMITS[nome])
            # Variáveis
            self.servo_vars[nome] = tk.IntVar(value=lim['default'])
            self.servo_min_vars[nome] = tk.IntVar(value=lim['min'])
            self.servo_max_vars[nome] = tk.IntVar(value=lim['max'])
            self.servo_default_vars[nome] = tk.IntVar(value=lim.get('default', 90))
            self.servo_invert_vars[nome] = tk.BooleanVar(value=lim.get('Invert', False))
            # Frame destino
            if nome in ['Boca', 'Pescoço']:
                parent = frame_cabeca
                row = idx
            elif nome.startswith('Olho'):
                parent = frame_olhos
                row = olhos_sliders_row + (idx - 2)  # Sliders dos olhos começam na linha 2
            else:
                parent = frame_palpebras
                row = idx - 6
            # Layout
            ttk.Label(parent, text=nome).grid(row=row, column=0, sticky='w')
            self.servo_sliders[nome] = ttk.Scale(parent, from_=lim['min'], to=lim['max'], orient='horizontal', variable=self.servo_vars[nome], command=lambda e, n=nome: self.on_change(n), state='disabled')
            self.servo_sliders[nome].grid(row=row, column=1, sticky='ew', padx=10)
            parent.columnconfigure(1, weight=1)
            # Valor atual
            self.servo_value_labels[nome] = ttk.Label(parent, text=str(self.servo_vars[nome].get()))
            self.servo_value_labels[nome].grid(row=row, column=2, padx=5)
            # Limites
            ttk.Label(parent, text='Min').grid(row=row, column=3)
            ttk.Entry(parent, textvariable=self.servo_min_vars[nome], width=4).grid(row=row, column=4)
            ttk.Label(parent, text='Max').grid(row=row, column=5)
            ttk.Entry(parent, textvariable=self.servo_max_vars[nome], width=4).grid(row=row, column=6)
            ttk.Label(parent, text='Default').grid(row=row, column=7)
            ttk.Entry(parent, textvariable=self.servo_default_vars[nome], width=4).grid(row=row, column=8)
            # Checkbox Invert
            ttk.Checkbutton(parent, text='Invert', variable=self.servo_invert_vars[nome]).grid(row=row, column=9, padx=5)
            # Atualiza label ao arrastar
            self.servo_vars[nome].trace_add('write', lambda *args, n=nome: self.update_value_label(n))

        # Joystick virtual para os olhos (deve ser criado após os sliders)
        self.joystick_size = 120
        self.joystick_radius = 45
        self.joystick_center = self.joystick_size // 2
        self.joystick_canvas = tk.Canvas(frame_olhos, width=self.joystick_size, height=self.joystick_size, bg='#f0f0f0', highlightthickness=1, relief='ridge')
        # Coloca o joystick na linha 0, centralizado nas colunas 0 a 9
        self.joystick_canvas.grid(row=0, column=0, columnspan=10, pady=(10, 20))
        # Desenha base
        self.joystick_canvas.create_oval(self.joystick_center - self.joystick_radius, self.joystick_center - self.joystick_radius,
                                         self.joystick_center + self.joystick_radius, self.joystick_center + self.joystick_radius, outline='#888')
        # Ponteiro do joystick
        self.joystick_pointer = self.joystick_canvas.create_oval(self.joystick_center - 10, self.joystick_center - 10,
                                                               self.joystick_center + 10, self.joystick_center + 10, fill='#0077cc')
        self.joystick_dragging = False
        self.joystick_canvas.bind('<Button-1>', self.joystick_start)
        self.joystick_canvas.bind('<B1-Motion>', self.joystick_move)
        self.joystick_canvas.bind('<ButtonRelease-1>', self.joystick_release)

        # Guarda nomes dos servos dos olhos
        self.eye_servos = {
            'x': ['Olho 1 X', 'Olho 2 X'],
            'y': ['Olho 1 Y', 'Olho 2 Y']
        }
        # Posição inicial do joystick (centro)
        self.set_joystick_center()

        # Botões de configuração
        btn_frame = ttk.Frame(root)
        btn_frame.pack(pady=5)
        self.save_btn = ttk.Button(btn_frame, text='Salvar Configuração', command=self.save_limits)
        self.save_btn.pack(side='left', padx=5)
        self.default_btn = ttk.Button(btn_frame, text='Default', command=self.send_default)
        self.default_btn.pack(side='left', padx=5)

        # Botão Piscar na aba de pálpebras
        self.blink_btn = ttk.Button(frame_palpebras, text='Piscar', command=self.blink_eyelids)
        self.blink_btn.grid(row=10, column=0, columnspan=10, pady=10)

    def list_ports(self):
        return [port.device for port in serial.tools.list_ports.comports()]

    def refresh_ports(self):
        ports = self.list_ports()
        self.combobox['values'] = ports
        if ports:
            self.combobox.current(0)

    def toggle_connection(self):
        if self.controller.is_connected():
            self.controller.close()
            self.connect_btn.config(text='Conectar')
            self.set_sliders_state('disabled')
        else:
            port = self.combobox.get()
            if not port:
                messagebox.showerror('Erro', 'Selecione uma porta COM.')
                return
            try:
                self.controller.connect(port, BAUDRATE)
                self.connect_btn.config(text='Desconectar')
                self.set_sliders_state('normal')
                # Ao conectar, envia valores default
                for servo in SERVOS:
                    nome = servo['nome']
                    self.servo_vars[nome].set(self.servo_default_vars[nome].get())
                self.send_servos()
            except serial.SerialException:
                messagebox.showerror('Erro', f'Não foi possível conectar à porta {port}.')

    def set_sliders_state(self, state):
        for nome in self.servo_sliders:
            if hasattr(self.servo_sliders[nome], 'config'):
                self.servo_sliders[nome].config(state=state)

    def on_change(self, nome):
        # Não envia comandos durante salvamento de configuração
        if self._saving_config:
            print(f"DEBUG on_change {nome}: ignorando durante salvamento")
            return
            
        # Garante que o valor do slider não ultrapasse os limites
        minv = self.servo_min_vars[nome].get()
        maxv = self.servo_max_vars[nome].get()
        current_val = self.servo_vars[nome].get()
        
        # Só ajusta se realmente estiver fora dos limites
        if current_val < minv or current_val > maxv:
            print(f"DEBUG on_change {nome}: ajustando {current_val} para limites {minv}-{maxv}")
            self.servo_vars[nome].set(min(max(current_val, minv), maxv))
        
        if self.controller.is_connected():
            self.send_servos()

    def update_value_label(self, nome):
        self.servo_value_labels[nome].config(text=str(self.servo_vars[nome].get()))

    def send_servos(self):
        values = []
        for servo in SERVOS:
            nome = servo['nome']
            canal = servo['canal']
            valor = self.servo_vars[nome].get()
            minv = self.servo_min_vars[nome].get()
            maxv = self.servo_max_vars[nome].get()
            invert = self.servo_invert_vars[nome].get()
            
            valor_original = valor
            if invert:
                valor = maxv - (valor - minv)
            
            print(f"DEBUG send_servos {nome}: valor_slider={valor_original}, valor_enviado={valor}, min={minv}, max={maxv}, invert={invert}")
            values.append((canal, valor))
        
        print(f"DEBUG send_servos: comando completo = {values}")
        self.controller.set_servos(values)

    def send_default(self):
        for servo in SERVOS:
            nome = servo['nome']
            minv = self.servo_min_vars[nome].get()
            maxv = self.servo_max_vars[nome].get()
            defaultv = min(max(self.servo_default_vars[nome].get(), minv), maxv)
            self.servo_vars[nome].set(defaultv)
        if self.controller.is_connected():
            self.send_servos()

    def save_limits(self):
        # Atualiza limites, default, invert e sliders
        new_limits = {}
        
        # Ativa flag de salvamento para evitar envio de comandos
        self._saving_config = True
        
        # Desabilita temporariamente os callbacks dos sliders para evitar interferência
        slider_callbacks = {}
        for servo in SERVOS:
            nome = servo['nome']
            # Remove o callback temporariamente
            slider_callbacks[nome] = self.servo_sliders[nome].cget('command')
            self.servo_sliders[nome].config(command='')
        
        for servo in SERVOS:
            nome = servo['nome']
            try:
                minv = int(self.servo_min_vars[nome].get())
                maxv = int(self.servo_max_vars[nome].get())
                defaultv = int(self.servo_default_vars[nome].get())
                invertv = bool(self.servo_invert_vars[nome].get())
            except ValueError:
                messagebox.showerror('Erro', f'Os campos de {nome} devem ser números inteiros.')
                # Restaura callbacks antes de sair
                for s in SERVOS:
                    self.servo_sliders[s['nome']].config(command=slider_callbacks[s['nome']])
                return
            if minv >= maxv:
                messagebox.showerror('Erro', f'O valor mínimo deve ser menor que o máximo para {nome}.')
                # Restaura callbacks antes de sair
                for s in SERVOS:
                    self.servo_sliders[s['nome']].config(command=slider_callbacks[s['nome']])
                return
            if not (minv <= defaultv <= maxv):
                messagebox.showerror('Erro', f'O valor default deve estar entre min e max para {nome}.')
                # Restaura callbacks antes de sair
                for s in SERVOS:
                    self.servo_sliders[s['nome']].config(command=slider_callbacks[s['nome']])
                return
            
            # Preserva a posição atual do slider antes de atualizar os limites
            current_value = self.servo_vars[nome].get()
            print(f"DEBUG {nome}: valor atual antes = {current_value}, min={minv}, max={maxv}")
            
            new_limits[nome] = {'min': minv, 'max': maxv, 'default': defaultv, 'Invert': invertv}
            
            # Atualiza sliders
            self.servo_sliders[nome].config(from_=minv, to=maxv)
            
            # Mantém a posição atual do slider, mas garante que esteja dentro dos novos limites
            # Se o valor atual estiver fora dos novos limites, ajusta para o limite mais próximo
            if current_value < minv:
                current_value = minv
            elif current_value > maxv:
                current_value = maxv
            
            print(f"DEBUG {nome}: valor final = {current_value}")
            
            # Restaura a posição do slider
            self.servo_vars[nome].set(current_value)
            
        # Restaura os callbacks dos sliders
        for servo in SERVOS:
            nome = servo['nome']
            self.servo_sliders[nome].config(command=slider_callbacks[nome])
            
        self.limits = new_limits
        # Salva em arquivo
        with open(CONFIG_FILE, 'w') as f:
            json.dump(self.limits, f)
        
        # Desativa flag de salvamento
        self._saving_config = False
        
        messagebox.showinfo('Salvo', 'Configuração salva com sucesso!')

    def normalize_servo_name(self, name):
        # Remove acentos e deixa minúsculo para comparação
        return unicodedata.normalize('NFKD', name).encode('ASCII', 'ignore').decode('ASCII').lower()

    def load_limits(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    data = json.load(f)
                # Monta um dicionário normalizado para busca
                norm_data = {self.normalize_servo_name(k): v for k, v in data.items()}
                # Para cada servo da interface, busca o valor no arquivo (normalizado)
                result = {}
                for servo in SERVOS:
                    nome = servo['nome']
                    norm_nome = self.normalize_servo_name(nome)
                    if norm_nome in norm_data:
                        # Garante que o campo Invert exista
                        servo_data = norm_data[norm_nome]
                        if 'Invert' not in servo_data:
                            servo_data['Invert'] = False
                        result[nome] = servo_data
                    else:
                        result[nome] = DEFAULT_LIMITS[nome]
                return result
            except Exception:
                pass
        return DEFAULT_LIMITS.copy()

    def run(self):
        self.root.mainloop()

    def set_joystick_center(self):
        # Centraliza o ponteiro do joystick
        c = self.joystick_center
        self.joystick_canvas.coords(self.joystick_pointer, c-10, c-10, c+10, c+10)
        self.update_eyes_from_joystick(0, 0)

    def joystick_start(self, event):
        self.joystick_dragging = True
        self.joystick_move(event)

    def joystick_move(self, event):
        # Limita o ponteiro dentro do círculo
        dx = event.x - self.joystick_center
        dy = event.y - self.joystick_center
        dist = (dx**2 + dy**2) ** 0.5
        if dist > self.joystick_radius:
            scale = self.joystick_radius / dist
            dx = int(dx * scale)
            dy = int(dy * scale)
        x = self.joystick_center + dx
        y = self.joystick_center + dy
        self.joystick_canvas.coords(self.joystick_pointer, x-10, y-10, x+10, y+10)
        # Normaliza para [-1, 1]
        norm_x = dx / self.joystick_radius
        norm_y = -dy / self.joystick_radius  # Y invertido para cima ser positivo
        self.update_eyes_from_joystick(norm_x, norm_y)

    def joystick_release(self, event):
        self.joystick_dragging = False
        # Opcional: voltar ao centro ao soltar
        self.set_joystick_center()

    def update_eyes_from_joystick(self, norm_x, norm_y):
        # norm_x e norm_y variam de -1 a 1
        for eixo, norm in zip(['x', 'y'], [norm_x, norm_y]):
            for nome in self.eye_servos[eixo]:
                minv = self.servo_min_vars[nome].get()
                maxv = self.servo_max_vars[nome].get()
                # Calcula valor proporcional
                meio = (minv + maxv) / 2
                amplitude = (maxv - minv) / 2
                valor = int(meio + norm * amplitude)
                # Garante dentro dos limites
                valor = min(max(valor, minv), maxv)
                # Remover inversão aqui!
                self.servo_vars[nome].set(valor)
        if self.controller.is_connected():
            self.send_servos()

    def blink_eyelids(self):
        palpebras = [
            'Pálpebra 1 Cima', 'Pálpebra 1 Baixo',
            'Pálpebra 2 Cima', 'Pálpebra 2 Baixo'
        ]
        for nome in palpebras:
            minv = self.servo_min_vars[nome].get()
            maxv = self.servo_max_vars[nome].get()
            # Não considerar inversão aqui!
            if 'Cima' in nome:
                fechar = minv
            else:
                fechar = maxv
            self.servo_vars[nome].set(fechar)
        self.root.update_idletasks()
        if self.controller.is_connected():
            self.send_servos()
        self.root.after(200, self.open_eyelids)

    def open_eyelids(self):
        palpebras = [
            'Pálpebra 1 Cima', 'Pálpebra 1 Baixo',
            'Pálpebra 2 Cima', 'Pálpebra 2 Baixo'
        ]
        for nome in palpebras:
            defaultv = self.servo_default_vars[nome].get()
            self.servo_vars[nome].set(defaultv)
        self.root.update_idletasks()
        if self.controller.is_connected():
            self.send_servos()

if __name__ == '__main__':
    app = App(tk.Tk())
    app.run()
