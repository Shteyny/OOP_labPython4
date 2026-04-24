import sys
from typing import List, Optional, Type, Dict, Any
from math import sqrt, hypot

from PyQt5.QtWidgets import (QMainWindow, QApplication, QWidget, QToolBar,
                             QAction, QColorDialog, QMessageBox, QStatusBar)
from PyQt5.QtCore import Qt, QPoint, QRect, QRectF, QPointF
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QMouseEvent, QKeyEvent, QPolygonF

# ==================== Базовый класс фигуры ====================
class GraphicObject:
    """Абстрактный базовый класс для всех графических объектов."""
    def __init__(self, color: QColor = QColor(100, 150, 255)):
        self._selected = False
        self._color = color

    def draw(self, painter: QPainter) -> None:
        """Отрисовка объекта. Должен быть переопределён."""
        raise NotImplementedError

    def contains(self, point: QPoint) -> bool:
        """Проверяет, содержит ли объект заданную точку."""
        raise NotImplementedError

    def move(self, dx: int, dy: int) -> None:
        """Перемещает объект на dx, dy."""
        raise NotImplementedError

    def resize(self, delta: int) -> None:
        """Изменяет размер объекта на delta (положительное – увеличение)."""
        raise NotImplementedError

    def can_move(self, dx: int, dy: int, bounds_rect: QRect) -> bool:
        """Проверяет, можно ли переместить объект на dx, dy, не выходя за bounds_rect."""
        # Создаём временную копию (неглубокую, но для проверки границ достаточно перемещения)
        # Реализация по умолчанию – просто проверяем bounding box после перемещения.
        # Переопределяется в наследниках для более точной проверки.
        new_self = self._create_moved_copy(dx, dy)
        return new_self.is_within_bounds(bounds_rect)

    def can_resize(self, delta: int, bounds_rect: QRect) -> bool:
        """Проверяет, можно ли изменить размер на delta, не выходя за bounds_rect."""
        new_self = self._create_resized_copy(delta)
        return new_self.is_within_bounds(bounds_rect)

    def is_within_bounds(self, bounds_rect: QRect) -> bool:
        """Проверяет, полностью ли объект находится внутри bounds_rect."""
        return bounds_rect.contains(self.bounding_rect())

    def bounding_rect(self) -> QRect:
        """Возвращает ограничивающий прямоугольник объекта (QRect)."""
        raise NotImplementedError

    # Вспомогательные методы для создания копий при проверках
    def _create_moved_copy(self, dx: int, dy: int) -> 'GraphicObject':
        """Создаёт копию объекта, перемещённую на (dx, dy). Для проверки границ."""
        # Базовый метод – не поддерживается, наследники переопределяют.
        raise NotImplementedError

    def _create_resized_copy(self, delta: int) -> 'GraphicObject':
        """Создаёт копию объекта с изменённым размером. Для проверки границ."""
        raise NotImplementedError

    # Методы для работы с выделением
    def set_selected(self, selected: bool) -> None:
        self._selected = selected

    def is_selected(self) -> bool:
        return self._selected

    def set_color(self, color: QColor) -> None:
        self._color = color

    def get_color(self) -> QColor:
        return self._color


# ==================== Контейнер объектов (из ЛР3, обобщённый) ====================
class ObjectContainer:
    def __init__(self):
        self._objects: List[GraphicObject] = []

    def add(self, obj: GraphicObject) -> None:
        self._objects.append(obj)

    def remove(self, obj: GraphicObject) -> None:
        if obj in self._objects:
            self._objects.remove(obj)

    def remove_selected(self) -> None:
        self._objects = [obj for obj in self._objects if not obj.is_selected()]

    def get_all(self) -> List[GraphicObject]:
        return self._objects.copy()

    def clear_selection(self) -> None:
        for obj in self._objects:
            obj.set_selected(False)

    def get_selected(self) -> List[GraphicObject]:
        return [obj for obj in self._objects if obj.is_selected()]

    def count(self) -> int:
        return len(self._objects)

    # Итератор (для совместимости с ЛР3, не обязателен)
    def __iter__(self):
        return iter(self._objects)


# ==================== Конкретные фигуры ====================
class Circle(GraphicObject):
    MIN_RADIUS = 10
    MAX_RADIUS = 200
    DEFAULT_RADIUS = 40

    def __init__(self, center: QPoint, color: QColor = QColor(100, 150, 255)):
        super().__init__(color)
        self.center = center
        self.radius = self.DEFAULT_RADIUS

    def draw(self, painter: QPainter):
        if self.is_selected():
            painter.setBrush(QBrush(QColor(200, 200, 255)))
            painter.setPen(QPen(QColor(0, 0, 255), 2))
        else:
            painter.setBrush(QBrush(self._color))
            painter.setPen(QPen(Qt.black, 1))
        painter.drawEllipse(self.center, self.radius, self.radius)
        # Маленькая точка в центре (для удобства)
        painter.setBrush(QBrush(Qt.red))
        painter.drawEllipse(self.center, 3, 3)

    def contains(self, point: QPoint) -> bool:
        dx = point.x() - self.center.x()
        dy = point.y() - self.center.y()
        return dx*dx + dy*dy <= self.radius * self.radius

    def move(self, dx: int, dy: int):
        self.center += QPoint(dx, dy)

    def resize(self, delta: int):
        new_r = self.radius + delta
        if self.MIN_RADIUS <= new_r <= self.MAX_RADIUS:
            self.radius = new_r

    def bounding_rect(self) -> QRect:
        return QRect(self.center.x() - self.radius,
                     self.center.y() - self.radius,
                     2 * self.radius, 2 * self.radius)

    def _create_moved_copy(self, dx: int, dy: int) -> 'Circle':
        c = Circle(self.center + QPoint(dx, dy), self._color)
        c.radius = self.radius
        c.set_selected(self.is_selected())
        return c

    def _create_resized_copy(self, delta: int) -> 'Circle':
        c = Circle(self.center, self._color)
        c.radius = max(self.MIN_RADIUS, min(self.MAX_RADIUS, self.radius + delta))
        c.set_selected(self.is_selected())
        return c

    def can_resize(self, delta: int, bounds_rect: QRect) -> bool:
        new_r = self.radius + delta
        if new_r < self.MIN_RADIUS or new_r > self.MAX_RADIUS:
            return False
        # Временно создаём копию с новым радиусом и проверяем границы
        temp = Circle(self.center, self._color)
        temp.radius = new_r
        return bounds_rect.contains(temp.bounding_rect())


class Square(GraphicObject):
    MIN_SIDE = 10
    MAX_SIDE = 200
    DEFAULT_SIDE = 50

    def __init__(self, center: QPoint, color: QColor = QColor(100, 150, 255)):
        super().__init__(color)
        self.center = center
        self.side = self.DEFAULT_SIDE

    def draw(self, painter: QPainter):
        rect = QRect(self.center.x() - self.side//2,
                     self.center.y() - self.side//2,
                     self.side, self.side)
        if self.is_selected():
            painter.setBrush(QBrush(QColor(200, 200, 255)))
            painter.setPen(QPen(QColor(0, 0, 255), 2))
        else:
            painter.setBrush(QBrush(self._color))
            painter.setPen(QPen(Qt.black, 1))
        painter.drawRect(rect)
        painter.setBrush(QBrush(Qt.red))
        painter.drawEllipse(self.center, 3, 3)

    def contains(self, point: QPoint) -> bool:
        half = self.side // 2
        return (self.center.x() - half <= point.x() <= self.center.x() + half and
                self.center.y() - half <= point.y() <= self.center.y() + half)

    def move(self, dx: int, dy: int):
        self.center += QPoint(dx, dy)

    def resize(self, delta: int):
        new_side = self.side + delta
        if self.MIN_SIDE <= new_side <= self.MAX_SIDE:
            self.side = new_side

    def bounding_rect(self) -> QRect:
        half = self.side // 2
        return QRect(self.center.x() - half, self.center.y() - half, self.side, self.side)

    def _create_moved_copy(self, dx: int, dy: int) -> 'Square':
        s = Square(self.center + QPoint(dx, dy), self._color)
        s.side = self.side
        s.set_selected(self.is_selected())
        return s

    def _create_resized_copy(self, delta: int) -> 'Square':
        s = Square(self.center, self._color)
        s.side = max(self.MIN_SIDE, min(self.MAX_SIDE, self.side + delta))
        s.set_selected(self.is_selected())
        return s

    def can_resize(self, delta: int, bounds_rect: QRect) -> bool:
        new_side = self.side + delta
        if new_side < self.MIN_SIDE or new_side > self.MAX_SIDE:
            return False
        temp = Square(self.center, self._color)
        temp.side = new_side
        return bounds_rect.contains(temp.bounding_rect())


class Rectangle(GraphicObject):
    MIN_WIDTH = 10
    MIN_HEIGHT = 10
    MAX_WIDTH = 250
    MAX_HEIGHT = 250
    DEFAULT_WIDTH = 70
    DEFAULT_HEIGHT = 50

    def __init__(self, center: QPoint, color: QColor = QColor(100, 150, 255)):
        super().__init__(color)
        self.center = center
        self.width = self.DEFAULT_WIDTH
        self.height = self.DEFAULT_HEIGHT

    def draw(self, painter: QPainter):
        rect = QRect(self.center.x() - self.width//2,
                     self.center.y() - self.height//2,
                     self.width, self.height)
        if self.is_selected():
            painter.setBrush(QBrush(QColor(200, 200, 255)))
            painter.setPen(QPen(QColor(0, 0, 255), 2))
        else:
            painter.setBrush(QBrush(self._color))
            painter.setPen(QPen(Qt.black, 1))
        painter.drawRect(rect)
        painter.setBrush(QBrush(Qt.red))
        painter.drawEllipse(self.center, 3, 3)

    def contains(self, point: QPoint) -> bool:
        half_w = self.width // 2
        half_h = self.height // 2
        return (self.center.x() - half_w <= point.x() <= self.center.x() + half_w and
                self.center.y() - half_h <= point.y() <= self.center.y() + half_h)

    def move(self, dx: int, dy: int):
        self.center += QPoint(dx, dy)

    def resize(self, delta: int):
        # Изменяем и ширину, и высоту пропорционально
        new_w = self.width + delta
        new_h = self.height + delta
        if new_w >= self.MIN_WIDTH and new_w <= self.MAX_WIDTH and \
           new_h >= self.MIN_HEIGHT and new_h <= self.MAX_HEIGHT:
            self.width = new_w
            self.height = new_h

    def bounding_rect(self) -> QRect:
        half_w = self.width // 2
        half_h = self.height // 2
        return QRect(self.center.x() - half_w, self.center.y() - half_h,
                     self.width, self.height)

    def _create_moved_copy(self, dx: int, dy: int) -> 'Rectangle':
        r = Rectangle(self.center + QPoint(dx, dy), self._color)
        r.width, r.height = self.width, self.height
        r.set_selected(self.is_selected())
        return r

    def _create_resized_copy(self, delta: int) -> 'Rectangle':
        r = Rectangle(self.center, self._color)
        r.width = max(self.MIN_WIDTH, min(self.MAX_WIDTH, self.width + delta))
        r.height = max(self.MIN_HEIGHT, min(self.MAX_HEIGHT, self.height + delta))
        r.set_selected(self.is_selected())
        return r

    def can_resize(self, delta: int, bounds_rect: QRect) -> bool:
        new_w = self.width + delta
        new_h = self.height + delta
        if new_w < self.MIN_WIDTH or new_w > self.MAX_WIDTH or \
           new_h < self.MIN_HEIGHT or new_h > self.MAX_HEIGHT:
            return False
        temp = Rectangle(self.center, self._color)
        temp.width, temp.height = new_w, new_h
        return bounds_rect.contains(temp.bounding_rect())


class Ellipse(GraphicObject):
    MIN_RX = 10
    MIN_RY = 10
    MAX_RX = 150
    MAX_RY = 150
    DEFAULT_RX = 50
    DEFAULT_RY = 30

    def __init__(self, center: QPoint, color: QColor = QColor(100, 150, 255)):
        super().__init__(color)
        self.center = center
        self.rx = self.DEFAULT_RX
        self.ry = self.DEFAULT_RY

    def draw(self, painter: QPainter):
        rect = QRect(self.center.x() - self.rx,
                     self.center.y() - self.ry,
                     2*self.rx, 2*self.ry)
        if self.is_selected():
            painter.setBrush(QBrush(QColor(200, 200, 255)))
            painter.setPen(QPen(QColor(0, 0, 255), 2))
        else:
            painter.setBrush(QBrush(self._color))
            painter.setPen(QPen(Qt.black, 1))
        painter.drawEllipse(rect)
        painter.setBrush(QBrush(Qt.red))
        painter.drawEllipse(self.center, 3, 3)

    def contains(self, point: QPoint) -> bool:
        # Каноническое уравнение эллипса
        dx = point.x() - self.center.x()
        dy = point.y() - self.center.y()
        return (dx*dx) / (self.rx*self.rx) + (dy*dy) / (self.ry*self.ry) <= 1

    def move(self, dx: int, dy: int):
        self.center += QPoint(dx, dy)

    def resize(self, delta: int):
        new_rx = self.rx + delta
        new_ry = self.ry + delta
        if new_rx >= self.MIN_RX and new_rx <= self.MAX_RX and \
           new_ry >= self.MIN_RY and new_ry <= self.MAX_RY:
            self.rx = new_rx
            self.ry = new_ry

    def bounding_rect(self) -> QRect:
        return QRect(self.center.x() - self.rx, self.center.y() - self.ry,
                     2*self.rx, 2*self.ry)

    def _create_moved_copy(self, dx: int, dy: int) -> 'Ellipse':
        e = Ellipse(self.center + QPoint(dx, dy), self._color)
        e.rx, e.ry = self.rx, self.ry
        e.set_selected(self.is_selected())
        return e

    def _create_resized_copy(self, delta: int) -> 'Ellipse':
        e = Ellipse(self.center, self._color)
        e.rx = max(self.MIN_RX, min(self.MAX_RX, self.rx + delta))
        e.ry = max(self.MIN_RY, min(self.MAX_RY, self.ry + delta))
        e.set_selected(self.is_selected())
        return e

    def can_resize(self, delta: int, bounds_rect: QRect) -> bool:
        new_rx = self.rx + delta
        new_ry = self.ry + delta
        if new_rx < self.MIN_RX or new_rx > self.MAX_RX or \
           new_ry < self.MIN_RY or new_ry > self.MAX_RY:
            return False
        temp = Ellipse(self.center, self._color)
        temp.rx, temp.ry = new_rx, new_ry
        return bounds_rect.contains(temp.bounding_rect())


class Triangle(GraphicObject):
    MIN_SIZE = 15
    MAX_SIZE = 180
    DEFAULT_SIZE = 60

    def __init__(self, center: QPoint, color: QColor = QColor(100, 150, 255)):
        super().__init__(color)
        self.center = center
        self.size = self.DEFAULT_SIZE   # высота равностороннего треугольника

    def _get_points(self) -> List[QPoint]:
        """Возвращает три вершины равностороннего треугольника (центр в центре тяжести)."""
        h = self.size
        # Высота равностороннего треугольника = h, сторона = h * 2 / sqrt(3)
        side = h * 2 / sqrt(3)
        # Смещение вершин относительно центра
        y_offset = h / 3
        half_side = side / 2
        points = [
            QPoint(self.center.x(), self.center.y() - 2*y_offset),                # верхняя
            QPoint(self.center.x() - half_side, self.center.y() + y_offset),     # левая нижняя
            QPoint(self.center.x() + half_side, self.center.y() + y_offset)      # правая нижняя
        ]
        return points

    def draw(self, painter: QPainter):
        poly = QPolygonF([QPointF(p) for p in self._get_points()])
        if self.is_selected():
            painter.setBrush(QBrush(QColor(200, 200, 255)))
            painter.setPen(QPen(QColor(0, 0, 255), 2))
        else:
            painter.setBrush(QBrush(self._color))
            painter.setPen(QPen(Qt.black, 1))
        painter.drawPolygon(poly)
        painter.setBrush(QBrush(Qt.red))
        painter.drawEllipse(self.center, 3, 3)

    def contains(self, point: QPoint) -> bool:
        # Проверка принадлежности точки треугольнику (барицентрическая)
        pts = self._get_points()
        def sign(p1, p2, p3):
            return (p1.x() - p3.x()) * (p2.y() - p3.y()) - (p2.x() - p3.x()) * (p1.y() - p3.y())
        b1 = sign(point, pts[0], pts[1]) >= 0
        b2 = sign(point, pts[1], pts[2]) >= 0
        b3 = sign(point, pts[2], pts[0]) >= 0
        return (b1 == b2 == b3)

    def move(self, dx: int, dy: int):
        self.center += QPoint(dx, dy)

    def resize(self, delta: int):
        new_size = self.size + delta
        if self.MIN_SIZE <= new_size <= self.MAX_SIZE:
            self.size = new_size

    def bounding_rect(self) -> QRect:
        pts = self._get_points()
        xs = [p.x() for p in pts]
        ys = [p.y() for p in pts]
        return QRect(min(xs), min(ys), max(xs)-min(xs), max(ys)-min(ys))

    def _create_moved_copy(self, dx: int, dy: int) -> 'Triangle':
        t = Triangle(self.center + QPoint(dx, dy), self._color)
        t.size = self.size
        t.set_selected(self.is_selected())
        return t

    def _create_resized_copy(self, delta: int) -> 'Triangle':
        t = Triangle(self.center, self._color)
        t.size = max(self.MIN_SIZE, min(self.MAX_SIZE, self.size + delta))
        t.set_selected(self.is_selected())
        return t

    def can_resize(self, delta: int, bounds_rect: QRect) -> bool:
        new_size = self.size + delta
        if new_size < self.MIN_SIZE or new_size > self.MAX_SIZE:
            return False
        temp = Triangle(self.center, self._color)
        temp.size = new_size
        return bounds_rect.contains(temp.bounding_rect())


class LineSegment(GraphicObject):
    MIN_LEN = 20
    MAX_LEN = 250
    DEFAULT_LEN = 80

    def __init__(self, start: QPoint, color: QColor = QColor(100, 150, 255)):
        super().__init__(color)
        self.start = start
        # По умолчанию горизонтальный отрезок вправо
        self.end = QPoint(start.x() + self.DEFAULT_LEN, start.y())
        self._update_center()

    def _update_center(self):
        self.center = QPoint((self.start.x() + self.end.x()) // 2,
                             (self.start.y() + self.end.y()) // 2)

    def _update_from_center(self):
        # Сохраняем направление и длину, пересчитываем start и end относительно центра
        dx = self.end.x() - self.start.x()
        dy = self.end.y() - self.start.y()
        length = hypot(dx, dy)
        if length == 0:
            length = self.DEFAULT_LEN
        # Нормализованное направление
        if length > 0:
            dir_x = dx / length
            dir_y = dy / length
        else:
            dir_x, dir_y = 1.0, 0.0
        half_len = length / 2
        self.start = QPoint(int(self.center.x() - dir_x * half_len),
                            int(self.center.y() - dir_y * half_len))
        self.end = QPoint(int(self.center.x() + dir_x * half_len),
                          int(self.center.y() + dir_y * half_len))

    def draw(self, painter: QPainter):
        if self.is_selected():
            painter.setPen(QPen(QColor(0, 0, 255), 3))
        else:
            painter.setPen(QPen(self._color, 2))
        painter.drawLine(self.start, self.end)
        # Рисуем маленькие кружки на концах и в центре для наглядности
        painter.setBrush(QBrush(Qt.red))
        painter.drawEllipse(self.start, 3, 3)
        painter.drawEllipse(self.end, 3, 3)
        painter.setBrush(QBrush(Qt.darkRed))
        painter.drawEllipse(self.center, 3, 3)

    def contains(self, point: QPoint) -> bool:
        # Расстояние от точки до отрезка (с порогом 5 пикселей)
        def distance_point_to_segment(p, a, b):
            ax, ay = a.x(), a.y()
            bx, by = b.x(), b.y()
            px, py = p.x(), p.y()
            abx = bx - ax
            aby = by - ay
            t = ((px - ax) * abx + (py - ay) * aby) / (abx*abx + aby*aby + 1e-10)
            if t < 0:
                t = 0
            elif t > 1:
                t = 1
            proj_x = ax + t * abx
            proj_y = ay + t * aby
            return hypot(px - proj_x, py - proj_y)
        dist = distance_point_to_segment(point, self.start, self.end)
        return dist <= 5.0

    def move(self, dx: int, dy: int):
        self.start += QPoint(dx, dy)
        self.end += QPoint(dx, dy)
        self._update_center()

    def resize(self, delta: int):
        # Изменяем длину, сохраняя центр и направление
        dx = self.end.x() - self.start.x()
        dy = self.end.y() - self.start.y()
        length = hypot(dx, dy)
        if length == 0:
            length = self.DEFAULT_LEN
        new_len = length + delta
        if new_len < self.MIN_LEN or new_len > self.MAX_LEN:
            return
        # Масштабируем относительно центра
        scale = new_len / length
        self.start = QPoint(int(self.center.x() - (self.center.x() - self.start.x()) * scale),
                            int(self.center.y() - (self.center.y() - self.start.y()) * scale))
        self.end = QPoint(int(self.center.x() + (self.end.x() - self.center.x()) * scale),
                          int(self.center.y() + (self.end.y() - self.center.y()) * scale))
        self._update_center()

    def bounding_rect(self) -> QRect:
        return QRect(min(self.start.x(), self.end.x()),
                     min(self.start.y(), self.end.y()),
                     abs(self.end.x() - self.start.x()),
                     abs(self.end.y() - self.start.y())).normalized()

    def _create_moved_copy(self, dx: int, dy: int) -> 'LineSegment':
        ls = LineSegment(self.start + QPoint(dx, dy), self._color)
        ls.end = self.end + QPoint(dx, dy)
        ls._update_center()
        ls.set_selected(self.is_selected())
        return ls

    def _create_resized_copy(self, delta: int) -> 'LineSegment':
        # Сложнее – создаём копию и применяем resize
        ls = LineSegment(self.start, self._color)
        ls.end = self.end
        ls._update_center()
        ls.resize(delta)
        ls.set_selected(self.is_selected())
        return ls

    def can_resize(self, delta: int, bounds_rect: QRect) -> bool:
        dx = self.end.x() - self.start.x()
        dy = self.end.y() - self.start.y()
        length = hypot(dx, dy)
        if length == 0:
            length = self.DEFAULT_LEN
        new_len = length + delta
        if new_len < self.MIN_LEN or new_len > self.MAX_LEN:
            return False
        # Временно создаём копию и изменяем размер
        temp = LineSegment(self.start, self._color)
        temp.end = self.end
        temp._update_center()
        temp.resize(delta)
        return bounds_rect.contains(temp.bounding_rect())


# ==================== Виджет для рисования ====================
class DrawingWidget(QWidget):
    """Область рисования, обрабатывает взаимодействие с пользователем."""
    def __init__(self, container: ObjectContainer, parent=None):
        super().__init__(parent)
        self.container = container
        self.setMinimumSize(600, 400)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

        self.ctrl_pressed = False
        self.current_shape_type: Type[GraphicObject] = Circle   # тип создаваемой фигуры
        # Для отрезка (LineSegment) нужны два клика – упростим: создаём сразу с дефолтной длиной
        # Можно было бы сделать режим рисования отрезка двумя кликами, но для простоты оставляем как есть.

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QBrush(QColor(240, 240, 240)))
        for obj in self.container.get_all():
            obj.draw(painter)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            pos = event.pos()
            # Поиск объекта под курсором (сверху вниз – последний добавленный сверху)
            objects = self.container.get_all()
            clicked_obj = None
            for obj in reversed(objects):   # чтобы верхний (позже добавленный) был приоритетнее
                if obj.contains(pos):
                    clicked_obj = obj
                    break
            if clicked_obj:
                # Выделение существующего объекта
                if not self.ctrl_pressed:
                    self.container.clear_selection()
                clicked_obj.set_selected(True)
            else:
                # Создание нового объекта текущего типа
                new_obj = self._create_object_at(pos)
                if new_obj:
                    self.container.add(new_obj)
                    self.container.clear_selection()
                    # Можно выделить новый объект
                    new_obj.set_selected(True)
            self.update()

    def _create_object_at(self, pos: QPoint) -> Optional[GraphicObject]:
        """Создаёт объект текущего типа в заданной позиции."""
        if self.current_shape_type == Circle:
            return Circle(pos)
        elif self.current_shape_type == Square:
            return Square(pos)
        elif self.current_shape_type == Rectangle:
            return Rectangle(pos)
        elif self.current_shape_type == Ellipse:
            return Ellipse(pos)
        elif self.current_shape_type == Triangle:
            return Triangle(pos)
        elif self.current_shape_type == LineSegment:
            # Создаём горизонтальный отрезок заданной длины
            seg = LineSegment(pos)
            # Чтобы отрезок не выходил за границы, сразу подкорректируем
            seg.end = QPoint(pos.x() + seg.DEFAULT_LEN, pos.y())
            seg._update_center()
            # Проверяем границы, если выходит – уменьшаем длину
            if not seg.is_within_bounds(self.rect()):
                # Пробуем уменьшить длину до влезания
                for _ in range(10):
                    seg.resize(-5)
                    if seg.is_within_bounds(self.rect()):
                        break
            return seg
        else:
            return None

    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        if key == Qt.Key_Control:
            self.ctrl_pressed = True
        elif key == Qt.Key_Delete:
            self.container.remove_selected()
            self.update()
        elif key == Qt.Key_Plus or key == Qt.Key_Equal:
            self._resize_selected(5)
        elif key == Qt.Key_Minus:
            self._resize_selected(-5)
        elif key == Qt.Key_Left:
            self._move_selected(-5, 0)
        elif key == Qt.Key_Right:
            self._move_selected(5, 0)
        elif key == Qt.Key_Up:
            self._move_selected(0, -5)
        elif key == Qt.Key_Down:
            self._move_selected(0, 5)
        elif key == Qt.Key_C:
            self._change_selected_color()
        else:
            super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key_Control:
            self.ctrl_pressed = False
        super().keyReleaseEvent(event)

    def _move_selected(self, dx: int, dy: int):
        """Перемещает выделенные объекты, которые могут это сделать (проверка границ индивидуально)."""
        selected = self.container.get_selected()
        if not selected:
            return
        bounds = self.rect()
        updated = False
        for obj in selected:
            if obj.can_move(dx, dy, bounds):
                obj.move(dx, dy)
                updated = True
        if updated:
            self.update()

    def _resize_selected(self, delta: int):
        """Изменяет размер выделенных объектов, которые могут это сделать (индивидуально)."""
        selected = self.container.get_selected()
        if not selected:
            return
        bounds = self.rect()
        updated = False
        for obj in selected:
            if obj.can_resize(delta, bounds):
                obj.resize(delta)
                updated = True
        if updated:
            self.update()

    def _change_selected_color(self):
        """Открывает диалог выбора цвета и применяет его к выделенным объектам."""
        selected = self.container.get_selected()
        if not selected:
            return
        # Берём цвет первого выделенного как начальный
        initial = selected[0].get_color()
        color = QColorDialog.getColor(initial, self, "Выберите цвет")
        if color.isValid():
            for obj in selected:
                obj.set_color(color)
            self.update()

    def set_current_shape(self, shape_type: Type[GraphicObject]):
        self.current_shape_type = shape_type
        self.status_message(f"Текущая фигура: {shape_type.__name__}")

    def status_message(self, msg: str):
        if self.parent() and isinstance(self.parent(), QMainWindow):
            self.parent().statusBar().showMessage(msg)


# ==================== Главное окно ====================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Векторный редактор - Лабораторная работа 4")
        self.setMinimumSize(800, 600)

        self.container = ObjectContainer()
        self.drawing_widget = DrawingWidget(self.container, self)
        self.setCentralWidget(self.drawing_widget)

        self._create_toolbar()
        self.statusBar().showMessage("Выберите фигуру на панели инструментов. ЛКМ – создать. Ctrl+ЛКМ – добавить к выделению. Стрелки – перемещение, +/- – размер, Delete – удалить, C – цвет.")

    def _create_toolbar(self):
        toolbar = QToolBar("Инструменты")
        self.addToolBar(toolbar)

        # Словарь: название -> класс фигуры
        shapes = {
            "Круг": Circle,
            "Квадрат": Square,
            "Прямоугольник": Rectangle,
            "Эллипс": Ellipse,
            "Треугольник": Triangle,
            "Отрезок": LineSegment
        }
        for name, shape_cls in shapes.items():
            action = QAction(name, self)
            action.triggered.connect(lambda checked, cls=shape_cls: self.drawing_widget.set_current_shape(cls))
            toolbar.addAction(action)

        toolbar.addSeparator()
        color_action = QAction("Изменить цвет (C)", self)
        color_action.triggered.connect(self.drawing_widget._change_selected_color)
        toolbar.addAction(color_action)

        delete_action = QAction("Удалить (Del)", self)
        delete_action.triggered.connect(lambda: self.drawing_widget.keyPressEvent(QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Delete, Qt.NoModifier)))
        toolbar.addAction(delete_action)

        # Небольшая справка
        help_action = QAction("Справка", self)
        help_action.triggered.connect(self._show_help)
        toolbar.addAction(help_action)

    def _show_help(self):
        QMessageBox.information(self, "Управление",
            "ЛКМ по пустому месту – создать фигуру текущего типа.\n"
            "ЛКМ по фигуре – выделить (снять остальные).\n"
            "Ctrl+ЛКМ по фигуре – добавить к выделению.\n"
            "Стрелки – переместить выделенные фигуры.\n"
            "+ / - – увеличить/уменьшить размер выделенных фигур.\n"
            "Delete – удалить выделенные фигуры.\n"
            "C – изменить цвет выделенных фигур.\n"
            "Панель инструментов – выбор типа создаваемой фигуры.")


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()