import sys
import cv2
import time
import serial
import mediapipe as mp
from html import escape
from pathlib import Path

from PyQt6.QtCore import QRect, Qt, QThread, pyqtSignal, pyqtSlot, QSortFilterProxyModel
from PyQt6.QtGui import QIcon, QImage, QPainter, QPixmap, QStandardItem, QStandardItemModel
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QFrame, QHeaderView, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QSizePolicy, QSplitter, QTableWidget,
    QTableWidgetItem, QTextEdit, QTreeView, QVBoxLayout, QWidget,
)

# Import the parser
from irdb_parser import parse_ir_file

# --- Configuración ---
BAUD_RATE = 115200
CAMERA_INDEX = 0

ROOT = Path(__file__).resolve().parent
DEVICE_PATH = Qt.ItemDataRole.UserRole + 1

APP_STYLE = """
QMainWindow { background: #0c1519; }
QWidget { color: #e5f3f0; font-size: 13px; }
QFrame#header, QFrame#panel {
    background: #142126;
    border: 1px solid #294047;
    border-radius: 14px;
}
QLabel#brand { font-size: 28px; font-weight: bold; }
QLabel#section { font-size: 17px; font-weight: bold; }
QLabel#hint { color: #a8bdbd; }
QLabel#status {
    background: #26353c; color: #d7e6eb; border-radius: 11px;
    font-weight: bold; padding: 8px 12px;
}
QLabel#status[state="live"] { background: #193d35; color: #a5ffdf; }
QLabel#status[state="offline"] { background: #3d3020; color: #ffe1a2; }
QLabel#preview {
    background: #0b1519; color: #a8bdbd; border: 1px solid #294047;
    border-radius: 8px;
}
QLineEdit, QTreeView, QTableWidget, QTextEdit {
    background: #0f1b20; border: 1px solid #294047; border-radius: 8px;
    selection-background-color: #28554e; selection-color: #f0fff9;
}
QLineEdit { padding: 9px; placeholder-text-color: #a8bdbd; }
QLineEdit:focus, QTreeView:focus, QTableWidget:focus, QTextEdit:focus {
    border-color: #48e2ac;
}
QTreeView { show-decoration-selected: 1; }
QTreeView::item { padding: 5px 2px; }
QTreeView::item:hover:!selected { background: #1b3439; }
QTableWidget { alternate-background-color: #17282e; }
QHeaderView { background: #1e3339; }
QHeaderView::section {
    background: #1e3339; color: #c5e1dd; font-weight: bold;
    border: 0; padding: 8px 6px;
}
QTextEdit { padding: 4px; }
QSplitter::handle { background: transparent; }
QSplitter::handle:hover { background: #294047; }
QScrollBar:vertical { background: #142126; width: 10px; }
QScrollBar:horizontal { background: #142126; height: 10px; }
QScrollBar::handle { background: #466369; border-radius: 4px; min-height: 20px; min-width: 20px; }
QScrollBar::handle:hover { background: #65988d; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
"""


def styled_label(text, role):
    label = QLabel(text)
    label.setObjectName(role)
    return label


def make_panel(title):
    panel = QFrame()
    panel.setObjectName("panel")
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(14, 14, 14, 14)
    layout.setSpacing(10)
    layout.addWidget(styled_label(title, "section"))
    return panel, layout


def device_model(root, parent):
    model = QStandardItemModel(parent)
    folders = {root: model.invisibleRootItem()}

    def folder_item(path):
        if path not in folders:
            item = QStandardItem(path.name.replace("_", " "))
            folder_item(path.parent).appendRow(item)
            folders[path] = item
        return folders[path]

    for path in sorted(root.rglob("*.ir"), key=lambda p: p.as_posix().casefold()):
        item = QStandardItem(path.stem)
        item.setData(str(path), DEVICE_PATH)
        folder_item(path.parent).appendRow(item)
    return model


class CameraPreview(QLabel):
    def __init__(self):
        super().__init__("Esperando imagen de la cámara…")
        self.setObjectName("preview")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(200)
        self.frame = QImage()

    def set_frame(self, image):
        if self.frame.isNull() and not image.isNull():
            self.clear()
        self.frame = image
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.frame.isNull():
            return

        area = self.contentsRect().adjusted(2, 2, -2, -2)
        size = self.frame.size()
        size.scale(area.size(), Qt.AspectRatioMode.KeepAspectRatio)
        target = QRect(area.topLeft(), size)
        target.moveCenter(area.center())
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(target, self.frame)

# --- Mapeo de Gestos a Comandos ---
GESTURE_TO_IR_NAMES = {
    "ENCENDIDO": ["Power", "power", "POWER", "On", "Off", "On/Off"],
    "SILENCIAR": ["Mute", "mute", "MUTE", "Silence", "A/V_Mute"],
    "SUBIR VOLUMEN": ["Vol_up", "Vol+", "Volume_up", "Volume+", "vol_up", "VOL_UP", "VOL+"],
    "BAJAR VOLUMEN": ["Vol_dn", "Vol-", "Volume_down", "Volume-", "vol_dn", "VOL_DN", "Vol_down", "VOL-"],
    "CANAL SIGUIENTE": ["Ch_next", "Ch+", "Channel_up", "Channel+", "ch_next", "CH_NEXT", "Up"],
    "CANAL ANTERIOR": ["Ch_prev", "Ch-", "Channel_down", "Channel-", "ch_prev", "CH_PREV", "Down"],
    "FUENTE": ["Source", "source", "SOURCE", "Input", "input", "INPUT", "Hdmi_1", "HDMI"]
}

# --- Lógica de Gestos ---
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

def get_euclidean_distance(p1, p2):
    return math.sqrt((p1.x - p2.x)**2 + (p1.y - p2.y)**2)

def is_finger_extended(landmarks, finger_tip_idx, finger_pip_idx, wrist_idx=0):
    """
    Comprobación robusta: El dedo está extendido si la punta está más lejos de la muñeca que la articulación PIP.
    Funciona independientemente de la rotación de la mano.
    """
    wrist = landmarks[wrist_idx]
    tip = landmarks[finger_tip_idx]
    pip = landmarks[finger_pip_idx]
    
    return get_euclidean_distance(tip, wrist) > get_euclidean_distance(pip, wrist) * 1.1

def count_fingers_robust(landmarks):
    """Cuenta los dedos extendidos (Índice, Medio, Anular, Meñique) usando lógica de distancia."""
    # Tips: 8, 12, 16, 20. PIPs: 6, 10, 14, 18
    tips = [8, 12, 16, 20]
    pips = [6, 10, 14, 18]
    count = 0
    for tip, pip in zip(tips, pips):
        if is_finger_extended(landmarks, tip, pip):
            count += 1
    return count

def get_gesture_robust(landmarks):
    import math
    
    # 1. Analizar Dedos
    fingers_up = count_fingers_robust(landmarks)
    
    # 2. Analizar Pulgar
    # El pulgar es complicado. Comprobamos si la punta está 'lejos' de la base del índice (MCP)
    # y si el ángulo sugiere 'Arriba' o 'Abajo' relativo a la mano.
    wrist = landmarks[0]
    thumb_tip = landmarks[4]
    thumb_ip = landmarks[3]
    index_mcp = landmarks[5]
    
    # Comprobación de Extensión del Pulgar
    thumb_extended = get_euclidean_distance(thumb_tip, index_mcp) > 0.15
    
    # Total de dedos efectivos
    total_fingers = fingers_up + (1 if thumb_extended else 0)
    
    # --- Árbol de Lógica ---
    # Detecta: Encendido (5), Mute (0), Vol+/- (Pulgar), Canal+/- (Índice), Fuente (3)
    
    # 1. Palma Abierta (Encender)
    if total_fingers == 5:
        return "ENCENDIDO"
        
    # 2. Puño / Gestos con Pulgar (0 dedos arriba)
    if fingers_up == 0:
        # Comprobar Orientación del Pulgar
        # Vector desde Muñeca a Punta del Pulgar
        dy = thumb_tip.y - wrist.y
        dx = thumb_tip.x - wrist.x
        
        # Si el pulgar está extendido significativamente
        if thumb_extended:
            # Comprobación de ángulo: -90 es Arriba, +90 es Abajo (en coords de imagen y aumenta hacia abajo)
            # Pero más simple: comparar Y relativo a otros nudillos
            
            # Pulgar Arriba: La punta está significativamente arriba de IP y MCP del Índice
            if thumb_tip.y < thumb_ip.y and thumb_tip.y < index_mcp.y:
                return "SUBIR VOLUMEN"
            
            # Pulgar Abajo: La punta está significativamente abajo de IP y MCP del Índice
            if thumb_tip.y > thumb_ip.y and thumb_tip.y > index_mcp.y:
                return "BAJAR VOLUMEN"
                
        return "SILENCIAR" # Puño Cerrado
        
    # 3. Apuntando (1 dedo: Índice)
    if fingers_up == 1 and is_finger_extended(landmarks, 8, 6):
        # Comprobar si apunta a Izquierda o Derecha
        index_tip = landmarks[8]
        index_pip = landmarks[6]
        
        # Umbral para apuntar horizontalmente
        if abs(index_tip.x - index_pip.x) > 0.05:
            if index_tip.x < index_pip.x: # Izquierda (en pantalla)
                return "CANAL ANTERIOR"
            else:
                return "CANAL SIGUIENTE"
        
        # If vertical
        # Apuntando verticalmente (por defecto Siguiente)
        return "CANAL SIGUIENTE"
    
    if fingers_up == 2:
        return "CANAL ANTERIOR"
        
    if fingers_up == 3:
        return "FUENTE"
        
    if fingers_up == 4:
        return "ENCENDIDO" # Alternativa para 4 dedos

    return "NINGUNO"

from collections import deque
import math

# --- Hilo de Video ---
class VideoThread(QThread):
    change_pixmap_signal = pyqtSignal(QImage)
    gesture_signal = pyqtSignal(str)
    send_serial_signal = pyqtSignal(str)
    serial_response_signal = pyqtSignal(str)
    connection_status_signal = pyqtSignal(bool)
    camera_status_signal = pyqtSignal(bool)

    def __init__(self):
        super().__init__()
        self._run_flag = True
        self.ser = None
        self.last_reconnect_attempt = 0
        self.RECONNECT_INTERVAL = 5.0
        self.send_serial_signal.connect(self.send_serial)
        
        self.gesture_buffer = deque(maxlen=7)

    def try_connect(self):
        """Intenta auto-descubrir y conectar al puerto serial"""
        if self.ser is not None:
            return True
            
        import serial.tools.list_ports
        ports = serial.tools.list_ports.comports()
        
        candidate_ports = [p.device for p in ports if 'USB' in p.description or 'ACM' in p.description or 'USB' in p.device or 'ACM' in p.device]
        
        if not candidate_ports:
            candidate_ports = [p.device for p in ports]
            
        print(f"Buscando ESP32 en: {candidate_ports}")
        
        for port in candidate_ports:
            try:
                print(f"Intentando conectar a {port}...")
                self.ser = serial.Serial(port, BAUD_RATE, timeout=1)
                time.sleep(2) 
                
                
                print(f"¡Conectado exitosamente a {port}!")
                self.connection_status_signal.emit(True)
                return True
            except Exception as e:
                print(f"Falló conexión a {port}: {e}")
                if self.ser:
                    self.ser.close()
                self.ser = None
        
        self.connection_status_signal.emit(False)
        return False

    @pyqtSlot(str)
    def send_serial(self, command):
        if self.ser:
            try:
                self.ser.write(command.encode())
                self.ser.flush() # Asegurar que se envía inmediatamente
            except Exception as e:
                print(f"Error enviando serial: {e}")

    def run(self):
        cap = cv2.VideoCapture(CAMERA_INDEX)
        
        hands = mp_hands.Hands(
            model_complexity=1, 
            min_detection_confidence=0.8,
            min_tracking_confidence=0.5,
            max_num_hands=1
        )
        
        last_sent_time = 0
        SEND_COOLDOWN = 0.8 # Respuesta ligeramente más rápida

        self.try_connect()
        self.last_reconnect_attempt = time.monotonic()
        camera_ready = None

        while self._run_flag:
            now = time.monotonic()
            if self.ser is None and now - self.last_reconnect_attempt > self.RECONNECT_INTERVAL:
                self.last_reconnect_attempt = now
                self.try_connect()

            success, image = cap.read()
            if success != camera_ready:
                camera_ready = success
                self.camera_status_signal.emit(success)
            if not success:
                self.msleep(100)
                continue
            image = cv2.flip(image, 1)
            image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            results = hands.process(image_rgb)

            current_gesture = "NINGUNO"
            display_gesture = "..."

            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    mp_drawing.draw_landmarks(
                        image_rgb,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS)
                    
                    # Obtener gesto crudo de la geometría
                    current_gesture = get_gesture_robust(hand_landmarks.landmark)
            
            # --- Suavizado / Debouncing ---
            self.gesture_buffer.append(current_gesture)
            
            # Encontrar gesto más común en buffer
            from collections import Counter
            if len(self.gesture_buffer) == self.gesture_buffer.maxlen:
                most_common, count = Counter(self.gesture_buffer).most_common(1)[0]
                
                # Umbral de confianza: 5 de 7 frames deben coincidir
                if count >= 5:
                    display_gesture = most_common
                    
                    # Solo enviar si es un comando válido y pasó el enfriamiento
                    if display_gesture != "NINGUNO" and (time.time() - last_sent_time > SEND_COOLDOWN):
                        self.gesture_signal.emit(display_gesture)
                        last_sent_time = time.time()
                        # Limpiar buffer para evitar doble disparo
                        self.gesture_buffer.clear()

            # Superposición UI
            cv2.putText(image_rgb, f"Gesto: {display_gesture}", (10, 50), 
                        cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2, cv2.LINE_AA)

            h, w, ch = image_rgb.shape
            bytes_per_line = ch * w
            convert_to_Qt_format = QImage(image_rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
            self.change_pixmap_signal.emit(convert_to_Qt_format.copy())
            
            # Leer respuestas ESP32
            if self.ser and self.ser.in_waiting > 0:
                try:
                    response = self.ser.readline().decode('utf-8').strip()
                    if response:
                        self.serial_response_signal.emit(response)
                except Exception:
                    self.ser = None
                    self.connection_status_signal.emit(False)
            
        cap.release()
        if self.ser:
            self.ser.close()

    def stop(self):
        self._run_flag = False
        self.wait()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Remote IR Hand")
        logo_svg = QSvgRenderer(str(ROOT / "logo.svg"))
        logo_pixmap = QPixmap(104, 104)
        logo_pixmap.fill(Qt.GlobalColor.transparent)
        with QPainter(logo_pixmap) as painter:
            logo_svg.render(painter)
        logo_pixmap.setDevicePixelRatio(2)
        self.setWindowIcon(QIcon(logo_pixmap))
        self.setStyleSheet(APP_STYLE)
        self.resize(1180, 700)
        self.setMinimumSize(890, 520)
        self.ir_commands = {}

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(14)

        header = QFrame()
        header.setObjectName("header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 12, 16, 12)
        header_layout.setSpacing(12)
        logo = QLabel()
        logo.setPixmap(logo_pixmap)
        header_layout.addWidget(logo)
        brand = QVBoxLayout()
        brand.setSpacing(2)
        brand.addWidget(styled_label("Remote IR Hand", "brand"))
        brand.addWidget(styled_label("Control infrarrojo por gestos", "hint"))
        header_layout.addLayout(brand, stretch=1)
        self.status_label = styled_label("Buscando ESP32…", "status")
        header_layout.addWidget(self.status_label)
        main_layout.addWidget(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(10)
        main_layout.addWidget(splitter, stretch=1)

        file_browser_widget, file_browser_layout = make_panel("Dispositivos")
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Buscar marca o modelo")
        self.search_box.setAccessibleName("Buscar dispositivo")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self.filter_files)
        file_browser_layout.addWidget(self.search_box)

        self.file_model = device_model(ROOT / "IRDB", self)
        
        self.proxy_model = QSortFilterProxyModel()
        self.proxy_model.setSourceModel(self.file_model)
        self.proxy_model.setRecursiveFilteringEnabled(True)
        self.proxy_model.setAutoAcceptChildRows(True)
        self.proxy_model.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        
        self.tree_view = QTreeView()
        self.tree_view.setModel(self.proxy_model)
        self.tree_view.setAccessibleName("Dispositivos de IRDB")
        self.tree_view.setUniformRowHeights(True)
        self.tree_view.setHeaderHidden(True)
        self.tree_view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tree_view.selectionModel().currentChanged.connect(self.on_device_selected)
        file_browser_layout.addWidget(self.tree_view)
        if not self.file_model.rowCount():
            self.search_box.setEnabled(False)
            self.tree_view.hide()
            hint = styled_label("No se encontró IRDB. Ejecuta git submodule update --init IRDB.", "hint")
            hint.setWordWrap(True)
            file_browser_layout.addWidget(hint)
            file_browser_layout.addStretch()
        
        splitter.addWidget(file_browser_widget)

        video_widget, video_layout = make_panel("Vista de cámara")
        self.image_label = CameraPreview()
        video_layout.addWidget(self.image_label, stretch=1)
        video_layout.addWidget(styled_label("Actividad", "section"))
        self.gesture_log = QTextEdit()
        self.gesture_log.setReadOnly(True)
        self.gesture_log.setAccessibleName("Actividad de gestos y ESP32")
        self.gesture_log.document().setMaximumBlockCount(200)
        self.gesture_log.setFixedHeight(95)
        self.gesture_log.setPlaceholderText("Aquí aparecerán los gestos y las respuestas del ESP32.")
        video_layout.addWidget(self.gesture_log)
        
        splitter.addWidget(video_widget)

        commands_widget, commands_layout = make_panel("Comandos IR")
        self.file_label = styled_label("Selecciona un dispositivo para ver sus comandos.", "hint")
        self.file_label.setTextFormat(Qt.TextFormat.PlainText)
        self.file_label.setWordWrap(True)
        commands_layout.addWidget(self.file_label)

        self.table = QTableWidget()
        self.table.setAccessibleName("Comandos del dispositivo")
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Nombre", "Protocolo", "Código"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        commands_layout.addWidget(self.table)
        
        splitter.addWidget(commands_widget)

        splitter.setSizes([236, 524, 368])
        splitter.setStretchFactor(1, 1)

        # Iniciar Hilo de Video
        self.thread = VideoThread()
        self.thread.change_pixmap_signal.connect(self.update_image)
        self.thread.gesture_signal.connect(self.on_gesture_detected)
        self.thread.serial_response_signal.connect(self.on_serial_response)
        self.thread.connection_status_signal.connect(self.on_connection_status)
        self.thread.camera_status_signal.connect(self.on_camera_status)
        self.thread.start()

    def filter_files(self, text):
        """Filtrar vista de árbol"""
        self.proxy_model.setFilterFixedString(text)
        # Expandir todo si se busca
        if text:
            self.tree_view.expandAll()
        else:
            self.tree_view.collapseAll()

    def on_device_selected(self, index):
        file_path = index.data(DEVICE_PATH)
        if file_path:
            self.load_ir_file(file_path)

    @pyqtSlot(bool)
    def on_connection_status(self, connected):
        if connected and self.thread.ser:
            self.status_label.setText("ESP32 conectado")
            self.status_label.setToolTip(self.thread.ser.port)
            state = "live"
        else:
            self.status_label.setText("ESP32 · Simulación")
            self.status_label.setToolTip("El ESP32 no está conectado; no se enviarán señales IR.")
            state = "offline"
        self.status_label.setProperty("state", state)
        style = self.status_label.style()
        style.unpolish(self.status_label)
        style.polish(self.status_label)
        self.status_label.update()

    @pyqtSlot(bool)
    def on_camera_status(self, ready):
        if not ready:
            self.image_label.set_frame(QImage())
            self.image_label.setText("Sin imagen de la cámara.\nComprueba la conexión y los permisos.")

    @pyqtSlot(QImage)
    def update_image(self, qt_img):
        self.image_label.set_frame(qt_img)

    @pyqtSlot(str)
    def on_serial_response(self, response):
        """Mostrar respuesta ESP32 en log"""
        self.gesture_log.append(f"<b>ESP32:</b> {escape(response)}")
        sb = self.gesture_log.verticalScrollBar()
        sb.setValue(sb.maximum())

    @pyqtSlot(str)
    def on_gesture_detected(self, gesture_name):
        """Manejar detección de gesto y enviar comando IR"""
        if not self.ir_commands:
            self.gesture_log.append(f"<b>{gesture_name}</b> · Selecciona un dispositivo primero.")
            return
            
        ir_cmd = self.find_ir_command_for_gesture(gesture_name)
        
        if ir_cmd:
            # Ayudante para analizar cadena hex Little Endian de IRDB
            def parse_ir_hex(hex_str):
                # "34 12 00 00" -> ["34", "12", "00", "00"]
                parts = hex_str.strip().split()
                # Eliminar "00"s finales (pero mantener al menos un byte si todo es 00)
                while len(parts) > 1 and parts[-1] == "00":
                    parts.pop()
                # Invertir para Big Endian (así "34 12" pasa a ser "1234" -> 0x1234)
                parts.reverse()
                return "".join(parts)

            # Construir comando extendido: !PROTOCOLO:DIRECCION:COMANDO
            protocol = ir_cmd.get('protocol', 'NEC')
            
            raw_address = ir_cmd.get('address', '00 00 00 00')
            raw_command = ir_cmd.get('command', '00 00 00 00')
            
            address = parse_ir_hex(raw_address)
            command = parse_ir_hex(raw_command)
            
            serial_cmd = f"!{protocol}:{address}:{command}\n"
            self.thread.send_serial_signal.emit(serial_cmd)
            
            self.gesture_log.append(f"<b>{gesture_name}</b> → {escape(ir_cmd['name'])}")
        else:
            self.gesture_log.append(f"<b>{gesture_name}</b> · Sin comando asociado.")
        
        sb = self.gesture_log.verticalScrollBar()
        sb.setValue(sb.maximum())

    def find_ir_command_for_gesture(self, gesture_name):
        """Encontrar comando IR que coincida con el gesto"""
        possible_names = GESTURE_TO_IR_NAMES.get(gesture_name, [])
        
        for name in possible_names:
            if name in self.ir_commands:
                return self.ir_commands[name]
        
        return None

    def load_ir_file(self, file_path):
        model_name = Path(file_path).stem
        
        if self.thread.isRunning():
            self.thread.send_serial_signal.emit(f"#{model_name}\n")
            
        commands = parse_ir_file(file_path)
        self.file_label.setText(f"{model_name} · {len(commands)} comandos")
        
        self.ir_commands = {}
        for cmd in commands:
            name = cmd.get('name', '')
            if name:
                self.ir_commands[name] = cmd
        
        self.populate_table(commands)
        self.gesture_log.append(f"<b>Dispositivo cargado:</b> {escape(model_name)}")

    def populate_table(self, commands):
        self.table.setRowCount(len(commands))
        for row, cmd in enumerate(commands):
            for column, key in enumerate(("name", "protocol", "command")):
                value = cmd.get(key, "")
                item = QTableWidgetItem(value)
                item.setToolTip(escape(value))
                self.table.setItem(row, column, item)

    def closeEvent(self, event):
        self.thread.stop()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
