import copy
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib.patches as patches
import matplotlib.pyplot as pyplot
from matplotlib.path import Path as MatplotlibPath


@dataclass
class BezierState:
    control_x1: float = 0.0
    control_y1: float = 0.0
    control_x2: float = 0.0
    control_y2: float = 0.0
    end_x: float = 0.0
    end_y: float = 0.0


@dataclass
class Cursor:
    x: float = 100.0
    y: float = 100.0
    r: float = 100.0
    word: str = ""
    theta: float = -math.pi / 2
    theta_step: float = math.pi / 2
    scale_factor: float = 2.0
    font: str = "Arial"
    bezier: BezierState = field(default_factory=BezierState)


@dataclass
class CanvasConfig:
    width: float = 200.0
    height: float = 200.0
    unit: float = 100.0
    x0: float = 100.0
    y0: float = 100.0
    theta0: float = -math.pi / 2
    view_step: float = 50.0


@dataclass
class StylePalette:
    colors: list = field(
        default_factory=lambda: [
            "black", "black", "red", "orange",
            "yellow", "green", "blue", "purple",
        ]
    )
    fills: list = field(
        default_factory=lambda: [
            "black", "black", "red", "orange",
            "yellow", "green", "blue", "purple",
        ]
    )
    lines: list = field(
        default_factory=lambda: [2.0, 6.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0]
    )
    stroke_style: str = "black"
    fill_style: str = "black"
    line_width: float = 2.0

    def select_slot(self, index):
        self.stroke_style = self.colors[index]
        self.fill_style = self.fills[index]
        self.line_width = self.lines[index]


class MatplotlibRenderer:
    def __init__(self, axes, canvas, style):
        self.axes = axes
        self.canvas = canvas
        self.style = style
        self.path_vertices = []
        self.path_codes = []

    def setup_axes(self):
        self.axes.clear()
        self.axes.set_xlim(0, self.canvas.width)
        self.axes.set_ylim(self.canvas.height, 0)
        self.axes.set_aspect("equal", adjustable="box")
        self.axes.axis("off")

    def draw_dot(self, x, y):
        circle = patches.Circle(
            (x, y),
            radius=self.style.line_width,
            edgecolor=self.style.stroke_style,
            facecolor=self.style.stroke_style,
            linewidth=self.style.line_width,
        )
        self.axes.add_patch(circle)

    def draw_circle(self, x, y, radius, filled=False):
        circle = patches.Circle(
            (x, y),
            radius=radius,
            edgecolor=self.style.stroke_style,
            facecolor=self.style.fill_style if filled else "none",
            linewidth=self.style.line_width,
        )
        self.axes.add_patch(circle)

    def draw_line(self, start_x, start_y, end_x, end_y):
        self.axes.plot(
            [start_x, end_x],
            [start_y, end_y],
            color=self.style.stroke_style,
            linewidth=self.style.line_width,
            solid_capstyle="round",
        )

    def draw_arc(self, x, y, radius, theta, theta_step):
        arc = patches.Arc(
            (x, y),
            width=2 * radius,
            height=2 * radius,
            angle=0.0,
            theta1=math.degrees(theta - theta_step),
            theta2=math.degrees(theta + theta_step),
            edgecolor=self.style.stroke_style,
            linewidth=self.style.line_width,
        )
        self.axes.add_patch(arc)

    def begin_path(self, x, y):
        self.path_vertices = [(x, y)]
        self.path_codes = [MatplotlibPath.MOVETO]

    def line_to(self, x, y):
        if not self.path_vertices:
            self.begin_path(x, y)
            return
        self.path_vertices.append((x, y))
        self.path_codes.append(MatplotlibPath.LINETO)

    def end_path(self, closed=False, filled=False):
        if not self.path_vertices:
            return
        if closed:
            self.path_vertices.append(self.path_vertices[0])
            self.path_codes.append(MatplotlibPath.CLOSEPOLY)

        path = MatplotlibPath(self.path_vertices, self.path_codes)
        patch = patches.PathPatch(
            path,
            edgecolor=self.style.stroke_style,
            facecolor=self.style.fill_style if filled else "none",
            linewidth=self.style.line_width,
        )
        self.axes.add_patch(patch)
        self.path_vertices = []
        self.path_codes = []

    def draw_cubic_bezier(self, start_x, start_y, bezier):
        vertices = [
            (start_x, start_y),
            (bezier.control_x1, bezier.control_y1),
            (bezier.control_x2, bezier.control_y2),
            (bezier.end_x, bezier.end_y),
        ]
        codes = [
            MatplotlibPath.MOVETO,
            MatplotlibPath.CURVE4,
            MatplotlibPath.CURVE4,
            MatplotlibPath.CURVE4,
        ]
        patch = patches.PathPatch(
            MatplotlibPath(vertices, codes),
            edgecolor=self.style.stroke_style,
            facecolor="none",
            linewidth=self.style.line_width,
        )
        self.axes.add_patch(patch)

    def draw_text(self, cursor, theta0):
        if not cursor.word:
            return
        angle_degrees = -math.degrees(cursor.theta - theta0)
        self.axes.text(
            cursor.x,
            cursor.y,
            cursor.word,
            color=self.style.stroke_style,
            fontsize=cursor.r,
            fontfamily=cursor.font,
            rotation=angle_degrees,
            rotation_mode="anchor",
            horizontalalignment="left",
            verticalalignment="baseline",
        )


class Geometron:
    CURSOR_MARKER = 0o207
    DO_NOTHING = 0o177

    def __init__(self, hypercube_size=1024):
        self.action = self.DO_NOTHING
        self.address = 0o220
        self.glyph = []
        self.cursor_stack = []
        self.hypercube = [[self.DO_NOTHING] for _ in range(hypercube_size)]

        self.canvas = CanvasConfig()
        self.cursor = Cursor()
        self.style = StylePalette()
        self.keyboard_mode = 0
        self.mouse = {"x": 0.0, "y": 0.0, "z": 0.0}

        self.renderer = None
        self.bezier_start = (0.0, 0.0)

    def clean_slot(self, slot):
        if not slot:
            return []
        return [int(action) for action in slot if action is not None]

    def clean_hypercube(self):
        self.hypercube = [self.clean_slot(slot) for slot in self.hypercube]
        self.glyph = self.clean_slot(self.glyph)
        return self

    def load_hypercube(self, data):
        for index, slot in enumerate(data):
            cleaned = self.clean_slot(slot)
            if index >= len(self.hypercube):
                self.hypercube.append(cleaned)
            else:
                self.hypercube[index] = cleaned
        self.select_address(self.address)
        return self

    @classmethod
    def from_json_file(cls, file_path="hypercube.json"):
        raw_data = json.loads(Path(file_path).read_text(encoding="utf-8"))
        machine = cls(hypercube_size=max(1024, len(raw_data)))
        return machine.load_hypercube(raw_data)

    def save_hypercube(self, file_path="hypercube.json"):
        self.clean_hypercube()
        output_path = Path(file_path)
        output_path.write_text(json.dumps(self.hypercube, indent=4) + "\n", encoding="utf-8")
        return output_path

    def select_address(self, address):
        self.address = address
        cleaned = [
            action for action in self.clean_slot(self.hypercube[self.address])
            if action != self.CURSOR_MARKER
        ]
        self.glyph = cleaned + [self.CURSOR_MARKER]
        return self

    def sync_to_hypercube(self):
        self.hypercube[self.address] = [
            action for action in self.glyph
            if action is not None and action != self.CURSOR_MARKER
        ]

    def insert_action(self, action):
        if self.CURSOR_MARKER not in self.glyph:
            self.glyph.append(self.CURSOR_MARKER)
        marker_index = self.glyph.index(self.CURSOR_MARKER)
        self.glyph.insert(marker_index, action)
        self.sync_to_hypercube()
        return self

    def reset_cursor(self):
        self.cursor = Cursor(
            x=self.canvas.x0,
            y=self.canvas.y0,
            r=self.canvas.unit,
            word="",
            theta=self.canvas.theta0,
            theta_step=math.pi / 2,
            scale_factor=2.0,
            font=self.cursor.font,
        )
        self.cursor_stack = []
        self.style.select_slot(0)

    def root_magic(self, action):
        match action:
            case 0o10:
                new_glyph = []
                for item in self.glyph:
                    if item != self.CURSOR_MARKER:
                        new_glyph.append(item)
                    else:
                        if new_glyph:
                            new_glyph.pop()
                        new_glyph.append(self.CURSOR_MARKER)
                self.glyph = new_glyph
                self.sync_to_hypercube()

            case 0o11:
                self.glyph = [self.CURSOR_MARKER]
                self.cursor.word = ""
                self.sync_to_hypercube()

            case 0o12:
                self.keyboard_mode = (self.keyboard_mode + 1) % 3

            case 0o20:
                if self.glyph and self.glyph[0] == self.CURSOR_MARKER:
                    self.glyph = [item for item in self.glyph if item != self.CURSOR_MARKER]
                    self.glyph.append(self.CURSOR_MARKER)
                else:
                    new_glyph = []
                    for item in self.glyph:
                        if item != self.CURSOR_MARKER:
                            new_glyph.append(item)
                        else:
                            previous_item = new_glyph.pop()
                            new_glyph.append(self.CURSOR_MARKER)
                            new_glyph.append(previous_item)
                    self.glyph = new_glyph
                self.sync_to_hypercube()

            case 0o21:
                if self.glyph and self.glyph[-1] == self.CURSOR_MARKER:
                    self.glyph = [item for item in self.glyph if item != self.CURSOR_MARKER]
                    self.glyph.insert(0, self.CURSOR_MARKER)
                else:
                    new_glyph = []
                    index = 0
                    while index < len(self.glyph):
                        item = self.glyph[index]
                        if item != self.CURSOR_MARKER:
                            new_glyph.append(item)
                        else:
                            if index + 1 < len(self.glyph):
                                new_glyph.append(self.glyph[index + 1])
                                index += 1
                            new_glyph.append(self.CURSOR_MARKER)
                        index += 1
                    self.glyph = new_glyph
                self.sync_to_hypercube()

            case 0o22:
                next_address = 0o220 if self.address == 0o277 else self.address + 1
                self.select_address(next_address)

            case 0o23:
                if self.address == 0o220:
                    for index in range(0o277, 0o217, -1):
                        if len(self.hypercube[index]) > 0:
                            self.select_address(index)
                            break
                else:
                    self.select_address(self.address - 1)

            case 0o24:
                next_address = self.address + 0o1000 if self.address < 0o1000 else self.address - 0o1000
                self.select_address(next_address)

            case 0o30:
                self.canvas.y0 -= self.canvas.view_step

            case 0o31:
                self.canvas.y0 += self.canvas.view_step

            case 0o32:
                self.canvas.x0 -= self.canvas.view_step

            case 0o33:
                self.canvas.x0 += self.canvas.view_step

            case 0o34:
                self.canvas.theta0 -= math.pi / 10

            case 0o35:
                self.canvas.theta0 += math.pi / 10

            case 0o36:
                self.canvas.unit /= 1.1
                self.canvas.x0 = 0.5 * self.canvas.width + (self.canvas.x0 - 0.5 * self.canvas.width) / 1.1
                self.canvas.y0 = 0.5 * self.canvas.height + (self.canvas.y0 - 0.5 * self.canvas.height) / 1.1

            case 0o37:
                self.canvas.unit *= 1.1
                self.canvas.x0 = 0.5 * self.canvas.width + (self.canvas.x0 - 0.5 * self.canvas.width) / 1.1
                self.canvas.y0 = 0.5 * self.canvas.height + (self.canvas.y0 - 0.5 * self.canvas.height) / 1.1

        return self

    def magic(self, *actions):
        for action in actions:
            self.root_magic(action)
        return self

    def execute_action(self, action):
        if action is None:
            return

        if (
            (0o200 <= action <= 0o277)
            or (0o500 <= action <= 0o677)
            or (0o1000 <= action <= 0o1777)
        ):
            for sub_action in self.hypercube[action]:
                self.execute_action(sub_action)
            return

        if 0o40 <= action < 0o177:
            self.cursor.word += chr(action)
            return

        match action:
            case 0o300:
                self.reset_cursor()

            case 0o304:
                self.cursor.theta_step = math.pi / 2
            case 0o305:
                self.cursor.theta_step = 2 * math.pi / 5
            case 0o306:
                self.cursor.theta_step = 2 * math.pi / 6

            case 0o310:
                self.cursor.scale_factor = math.sqrt(2)
            case 0o311:
                self.cursor.scale_factor = (math.sqrt(5) + 1) / 2
            case 0o312:
                self.cursor.scale_factor = math.sqrt(3)
            case 0o313:
                self.cursor.scale_factor = 2.0
            case 0o314:
                self.cursor.scale_factor = 3.0
            case 0o315:
                self.cursor.scale_factor = 1.1755705
            case 0o316:
                self.cursor.scale_factor = 5.0

            case 0o320 | 0o321 | 0o322 | 0o323 | 0o324 | 0o325 | 0o326 | 0o327:
                self.style.select_slot(action - 0o320)

            case 0o330:
                self.cursor.x += self.cursor.r * math.cos(self.cursor.theta)
                self.cursor.y += self.cursor.r * math.sin(self.cursor.theta)
            case 0o331:
                self.cursor.x -= self.cursor.r * math.cos(self.cursor.theta)
                self.cursor.y -= self.cursor.r * math.sin(self.cursor.theta)
            case 0o332:
                angle = self.cursor.theta - self.cursor.theta_step
                self.cursor.x += self.cursor.r * math.cos(angle)
                self.cursor.y += self.cursor.r * math.sin(angle)
            case 0o333:
                angle = self.cursor.theta + self.cursor.theta_step
                self.cursor.x += self.cursor.r * math.cos(angle)
                self.cursor.y += self.cursor.r * math.sin(angle)
            case 0o334:
                self.cursor.theta -= self.cursor.theta_step
            case 0o335:
                self.cursor.theta += self.cursor.theta_step
            case 0o336:
                self.cursor.r /= self.cursor.scale_factor
            case 0o337:
                self.cursor.r *= self.cursor.scale_factor

            case 0o340:
                self.renderer.draw_dot(self.cursor.x, self.cursor.y)
            case 0o341:
                self.renderer.draw_circle(self.cursor.x, self.cursor.y, self.cursor.r, filled=False)
            case 0o342:
                end_x = self.cursor.x + self.cursor.r * math.cos(self.cursor.theta)
                end_y = self.cursor.y + self.cursor.r * math.sin(self.cursor.theta)
                self.renderer.draw_line(self.cursor.x, self.cursor.y, end_x, end_y)
            case 0o343:
                self.renderer.draw_arc(
                    self.cursor.x,
                    self.cursor.y,
                    self.cursor.r,
                    self.cursor.theta,
                    self.cursor.theta_step,
                )
            case 0o344:
                end_x = self.cursor.x + self.cursor.r * math.cos(self.cursor.theta)
                end_y = self.cursor.y + self.cursor.r * math.sin(self.cursor.theta)
                self.renderer.line_to(end_x, end_y)
            case 0o347:
                self.renderer.draw_circle(self.cursor.x, self.cursor.y, self.cursor.r, filled=True)

            case 0o350:
                self.cursor.theta_step /= 2
            case 0o351:
                self.cursor.theta_step *= 2
            case 0o352:
                self.cursor.theta_step /= 3
            case 0o353:
                self.cursor.theta_step *= 3
            case 0o354:
                self.renderer.end_path(closed=True, filled=False)

            case 0o362:
                self.renderer.begin_path(self.cursor.x, self.cursor.y)
            case 0o363:
                self.renderer.end_path(closed=True, filled=True)
            case 0o364:
                self.renderer.end_path(closed=False, filled=False)
            case 0o365:
                self.renderer.draw_text(self.cursor, self.canvas.theta0)
                self.cursor.word = ""
            case 0o366:
                self.bezier_start = (self.cursor.x, self.cursor.y)
                self.cursor.bezier.control_x1 = self.cursor.x + self.cursor.r * math.cos(self.cursor.theta)
                self.cursor.bezier.control_y1 = self.cursor.y + self.cursor.r * math.sin(self.cursor.theta)
            case 0o367:
                self.cursor.bezier.end_x = self.cursor.x
                self.cursor.bezier.end_y = self.cursor.y
                self.cursor.bezier.control_x2 = self.cursor.x + self.cursor.r * math.cos(self.cursor.theta)
                self.cursor.bezier.control_y2 = self.cursor.y + self.cursor.r * math.sin(self.cursor.theta)
                start_x, start_y = self.bezier_start
                self.renderer.draw_cubic_bezier(start_x, start_y, self.cursor.bezier)

            case 0o370:
                self.cursor_stack.append(copy.deepcopy(self.cursor))
            case 0o371:
                if self.cursor_stack:
                    self.cursor = self.cursor_stack.pop()

    def draw_glyph(self, glyph=None, axes=None):
        target = self.clean_slot(glyph if glyph is not None else self.glyph)
        if axes is None:
            figure, axes = pyplot.subplots(figsize=(4, 4))
        else:
            figure = axes.figure
        self.reset_cursor()
        self.renderer = MatplotlibRenderer(axes, self.canvas, self.style)
        self.renderer.setup_axes()
        for action in target:
            self.execute_action(action)
        return figure, axes

    def spell_glyph(self, glyph=None, axes=None):
        target = self.clean_slot(glyph if glyph is not None else self.glyph)
        self.canvas.x0 = 30.0
        self.canvas.y0 = 50.0 + self.canvas.unit
        self.style.lines[0] = 2.0
        if axes is None:
            figure, axes = pyplot.subplots(figsize=(6, 4))
        else:
            figure = axes.figure
        self.reset_cursor()
        self.renderer = MatplotlibRenderer(axes, self.canvas, self.style)
        self.renderer.setup_axes()
        for action in target:
            self.execute_action(action + 0o1000 if action < 0o1000 else action)
            if self.cursor.x > self.canvas.width - self.canvas.unit - 10:
                self.cursor.x = 10.0
                self.cursor.y += self.canvas.unit + 10.0
        return figure, axes

    def show(self, spell=False):
        if spell:
            self.spell_glyph()
        else:
            self.draw_glyph()
        pyplot.show()


default_machine = None


def load(file_path="hypercube.json"):
    global default_machine
    default_machine = Geometron.from_json_file(file_path)
    return default_machine


def machine():
    global default_machine
    if default_machine is None:
        if Path("hypercube.json").exists():
            default_machine = Geometron.from_json_file("hypercube.json")
        else:
            default_machine = Geometron()
    return default_machine


def draw(address_or_glyph=None, axes=None):
    current_machine = machine()
    if isinstance(address_or_glyph, int):
        current_machine.select_address(address_or_glyph)
        return current_machine.draw_glyph(axes=axes)
    return current_machine.draw_glyph(glyph=address_or_glyph, axes=axes)


def spell(address_or_glyph=None, axes=None):
    current_machine = machine()
    if isinstance(address_or_glyph, int):
        current_machine.select_address(address_or_glyph)
        return current_machine.spell_glyph(axes=axes)
    return current_machine.spell_glyph(glyph=address_or_glyph, axes=axes)


def magic(*actions):
    return machine().magic(*actions)


def save(file_path="hypercube.json"):
    return machine().save_hypercube(file_path)
