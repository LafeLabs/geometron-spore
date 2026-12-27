import json
import math
import os
import matplotlib.patches as patches
import matplotlib.pyplot as plt
from matplotlib.path import Path

class GVM:  # Geometron Virtual Machine
    def __init__(self):
        self.action = 0o177
        self.address = 0o220
        self.glyph = []
        self.cursor_stack = []
        self.hypercube = [[0o177] for _ in range(1024)]

        self.width = 200
        self.height = 200
        self.unit = 100
        self.x0 = 100
        self.y0 = 100
        self.theta0 = -math.pi / 2
        self.view_step = 50
        self.figure_size = (4, 4)
        self.border = True

        self.x = 100
        self.y = 100
        self.r = 100
        self.word = ""
        self.theta = -math.pi / 2
        self.theta_step = math.pi / 2
        self.scale_factor = 2
        self.font = "Arial"
        self.bezier = {
            "control_x1": 0,
            "control_y1": 0,
            "control_x2": 0,
            "control_y2": 0,
            "end_x": 0,
            "end_y": 0,
        }

        self.colors = ["black", "black", "red", "orange", "yellow", "green", "blue", "purple"]
        self.fills = ["black", "black", "red", "orange", "yellow", "green", "blue", "purple"]
        self.lines = [2, 6, 2, 2, 2, 2, 2, 2]
        self.stroke_color = "black"
        self.fill_color = "black"
        self.line_width = 2

        self.keyboard_mode = 0
        self.mouse = {"x": 0, "y": 0, "z": 0}
        self.path_vertices = []
        self.path_codes = []

    def save_hypercube(self, filename="hypercube.json"):
        with open(filename, "w", encoding="utf-8") as file:
            json.dump(self.hypercube, file, indent=4)

    def load_hypercube(self, source="hypercube.json"):
        if isinstance(source, str):
            with open(source, "r", encoding="utf-8") as file:
                data = json.load(file)
        else:
            data = source
        for index, slot in enumerate(data):
            self.hypercube[index] = [code for code in slot if code is not None]
        return self

    def import_shape_stack(self, shape_stack):
        for entry in shape_stack:
            if len(entry) > 1:
                address_text, actions_text = entry.split(":", 1)
                address = int(address_text, 8)
                self.hypercube[address] = [
                    int(code, 8) for code in actions_text.split(",") if len(code) > 1
                ]

    def reset_cursor(self):
        self.x = self.x0
        self.y = self.y0
        self.r = self.unit
        self.theta = self.theta0
        self.scale_factor = 2
        self.theta_step = math.pi / 2
        self.word = ""
        self.cursor_stack = []
        self.stroke_color = self.colors[0]
        self.fill_color = self.fills[0]
        self.line_width = self.lines[0]
        self.path_vertices = []
        self.path_codes = []

    def setup_axes(self, axes=None):
        if axes is None:
            figure, axes = plt.subplots(figsize=self.figure_size)
        else:
            figure = axes.figure
        axes.clear()
        axes.set_xlim(0, self.width)
        axes.set_ylim(self.height, 0)
        axes.set_aspect("equal", adjustable="box")
        axes.set_xticks([])
        axes.set_yticks([])
        for spine in axes.spines.values():
            spine.set_visible(self.border)
            spine.set_edgecolor("black")
            spine.set_linewidth(1)
        return figure, axes

    def draw_glyph(self, axes=None):
        self.reset_cursor()
        figure, axes = self.setup_axes(axes)
        for code in self.glyph:
            if code is not None:
                self.geometron_action(axes, code)
        return figure, axes

    def spell_glyph(self, axes=None):
        self.x0 = 30
        self.y0 = 50 + self.unit
        self.lines[0] = 2
        self.reset_cursor()
        figure, axes = self.setup_axes(axes)
        for code in self.glyph:
            if code is None:
                continue
            self.geometron_action(axes, code + 0o1000 if code < 0o1000 else code)
            if self.x > self.width - self.unit - 10:
                self.x = 10
                self.y += self.unit + 10
        return figure, axes

    def root_magic(self, action):
        match action:
            case 0o10:
                updated = []
                for code in self.glyph:
                    if code != 0o207:
                        updated.append(code)
                    else:
                        if updated:
                            updated.pop()
                        updated.append(0o207)
                self.glyph = updated
            case 0o11:
                self.glyph = [0o207]
                self.word = ""
            case 0o12:
                self.keyboard_mode = (self.keyboard_mode + 1) % 3
            case 0o20:
                if self.glyph and self.glyph[0] == 0o207:
                    self.glyph = [code for code in self.glyph if code != 0o207] + [0o207]
                else:
                    updated = []
                    for code in self.glyph:
                        if code != 0o207:
                            updated.append(code)
                        else:
                            previous = updated.pop()
                            updated.extend([0o207, previous])
                    self.glyph = updated
            case 0o21:
                if self.glyph and self.glyph[-1] == 0o207:
                    self.glyph = [0o207] + [code for code in self.glyph if code != 0o207]
                else:
                    updated = []
                    index = 0
                    while index < len(self.glyph):
                        if self.glyph[index] != 0o207:
                            updated.append(self.glyph[index])
                        else:
                            if index + 1 < len(self.glyph):
                                updated.append(self.glyph[index + 1])
                                index += 1
                            updated.append(0o207)
                        index += 1
                    self.glyph = updated
            case 0o22:
                self.address = 0o220 if self.address == 0o277 else self.address + 1
                self.glyph = [code for code in self.hypercube[self.address] if code != 0o207] + [0o207]
            case 0o23:
                if self.address == 0o220:
                    for index in range(0o277, 0o217, -1):
                        if len(self.hypercube[index]) > 0:
                            self.address = index
                            break
                else:
                    self.address -= 1
                self.glyph = [code for code in self.hypercube[self.address] if code != 0o207] + [0o207]
            case 0o24:
                self.address = self.address + 0o1000 if self.address < 0o1000 else self.address - 0o1000
                self.glyph = [code for code in self.hypercube[self.address] if code != 0o207] + [0o207]
            case 0o30:
                self.y0 -= self.view_step
            case 0o31:
                self.y0 += self.view_step
            case 0o32:
                self.x0 -= self.view_step
            case 0o33:
                self.x0 += self.view_step
            case 0o34:
                self.theta0 -= math.pi / 10
            case 0o35:
                self.theta0 += math.pi / 10
            case 0o36:
                self.unit /= 1.1
                self.x0 = 0.5 * self.width + (self.x0 - 0.5 * self.width) / 1.1
                self.y0 = 0.5 * self.height + (self.y0 - 0.5 * self.height) / 1.1
            case 0o37:
                self.unit *= 1.1
                self.x0 = 0.5 * self.width + (self.x0 - 0.5 * self.width) / 1.1
                self.y0 = 0.5 * self.height + (self.y0 - 0.5 * self.height) / 1.1

    def geometron_action(self, axes, action):
        if action is None:
            return
        if (0o200 <= action <= 0o277) or (0o1000 <= action <= 0o1777) or (0o500 <= action <= 0o677):
            for sub_action in self.hypercube[action]:
                self.geometron_action(axes, sub_action)
            return
        if 0o40 <= action < 0o177:
            self.word += chr(action)
            return

        match action:
            case 0o300:
                self.reset_cursor()
            case 0o304:
                self.theta_step = math.pi / 2
            case 0o305:
                self.theta_step = 2 * math.pi / 5
            case 0o306:
                self.theta_step = 2 * math.pi / 6
            case 0o310:
                self.scale_factor = math.sqrt(2)
            case 0o311:
                self.scale_factor = (math.sqrt(5) + 1) / 2
            case 0o312:
                self.scale_factor = math.sqrt(3)
            case 0o313:
                self.scale_factor = 2
            case 0o314:
                self.scale_factor = 3
            case 0o315:
                self.scale_factor = 1.1755705
            case 0o316:
                self.scale_factor = 5
            case 0o320 | 0o321 | 0o322 | 0o323 | 0o324 | 0o325 | 0o326 | 0o327:
                index = action - 0o320
                self.stroke_color = self.colors[index]
                self.fill_color = self.fills[index]
                self.line_width = self.lines[index]
            case 0o330:
                self.x += self.r * math.cos(self.theta)
                self.y += self.r * math.sin(self.theta)
            case 0o331:
                self.x -= self.r * math.cos(self.theta)
                self.y -= self.r * math.sin(self.theta)
            case 0o332:
                self.x += self.r * math.cos(self.theta - self.theta_step)
                self.y += self.r * math.sin(self.theta - self.theta_step)
            case 0o333:
                self.x += self.r * math.cos(self.theta + self.theta_step)
                self.y += self.r * math.sin(self.theta + self.theta_step)
            case 0o334:
                self.theta -= self.theta_step
            case 0o335:
                self.theta += self.theta_step
            case 0o336:
                self.r /= self.scale_factor
            case 0o337:
                self.r *= self.scale_factor
            case 0o340:
                axes.add_patch(patches.Circle((self.x, self.y), self.line_width, color=self.stroke_color))
            case 0o341:
                axes.add_patch(
                    patches.Circle(
                        (self.x, self.y),
                        self.r,
                        edgecolor=self.stroke_color,
                        facecolor="none",
                        linewidth=self.line_width,
                    )
                )
            case 0o342:
                end_x = self.x + self.r * math.cos(self.theta)
                end_y = self.y + self.r * math.sin(self.theta)
                axes.plot([self.x, end_x], [self.y, end_y], color=self.stroke_color, linewidth=self.line_width)
            case 0o343:
                axes.add_patch(
                    patches.Arc(
                        (self.x, self.y),
                        2 * self.r,
                        2 * self.r,
                        angle=0,
                        theta1=math.degrees(self.theta - self.theta_step),
                        theta2=math.degrees(self.theta + self.theta_step),
                        edgecolor=self.stroke_color,
                        linewidth=self.line_width,
                    )
                )
            case 0o344:
                end_x = self.x + self.r * math.cos(self.theta)
                end_y = self.y + self.r * math.sin(self.theta)
                self.path_vertices.append((end_x, end_y))
                self.path_codes.append(Path.LINETO)
            case 0o347:
                axes.add_patch(
                    patches.Circle(
                        (self.x, self.y),
                        self.r,
                        edgecolor=self.stroke_color,
                        facecolor=self.fill_color,
                        linewidth=self.line_width,
                    )
                )
            case 0o350:
                self.theta_step /= 2
            case 0o351:
                self.theta_step *= 2
            case 0o352:
                self.theta_step /= 3
            case 0o353:
                self.theta_step *= 3
            case 0o354:
                self.finish_path(axes, closed=True, filled=False)
            case 0o362:
                self.path_vertices = [(self.x, self.y)]
                self.path_codes = [Path.MOVETO]
            case 0o363:
                self.finish_path(axes, closed=True, filled=True)
            case 0o364:
                self.finish_path(axes, closed=False, filled=False)
            case 0o365:
                axes.text(
                    self.x,
                    self.y,
                    self.word,
                    color=self.stroke_color,
                    fontsize=self.r,
                    fontfamily=self.font,
                    rotation=-math.degrees(self.theta - self.theta0),
                    rotation_mode="anchor",
                )
                self.word = ""
            case 0o366:
                self.bezier["start_x"] = self.x
                self.bezier["start_y"] = self.y
                self.bezier["control_x1"] = self.x + self.r * math.cos(self.theta)
                self.bezier["control_y1"] = self.y + self.r * math.sin(self.theta)
            case 0o367:
                self.bezier["end_x"] = self.x
                self.bezier["end_y"] = self.y
                self.bezier["control_x2"] = self.x + self.r * math.cos(self.theta)
                self.bezier["control_y2"] = self.y + self.r * math.sin(self.theta)
                vertices = [
                    (self.bezier["start_x"], self.bezier["start_y"]),
                    (self.bezier["control_x1"], self.bezier["control_y1"]),
                    (self.bezier["control_x2"], self.bezier["control_y2"]),
                    (self.bezier["end_x"], self.bezier["end_y"]),
                ]
                codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]
                axes.add_patch(
                    patches.PathPatch(
                        Path(vertices, codes),
                        edgecolor=self.stroke_color,
                        facecolor="none",
                        linewidth=self.line_width,
                    )
                )
            case 0o370:
                self.cursor_stack.append(
                    (self.x, self.y, self.r, self.word, self.theta, self.theta_step, self.scale_factor, self.font, self.bezier.copy())
                )
            case 0o371:
                (
                    self.x,
                    self.y,
                    self.r,
                    self.word,
                    self.theta,
                    self.theta_step,
                    self.scale_factor,
                    self.font,
                    self.bezier,
                ) = self.cursor_stack.pop()

    def finish_path(self, axes, closed=False, filled=False):
        if not self.path_vertices:
            return
        if closed:
            self.path_vertices.append(self.path_vertices[0])
            self.path_codes.append(Path.CLOSEPOLY)
        axes.add_patch(
            patches.PathPatch(
                Path(self.path_vertices, self.path_codes),
                edgecolor=self.stroke_color,
                facecolor=self.fill_color if filled else "none",
                linewidth=self.line_width,
            )
        )
        self.path_vertices = []
        self.path_codes = []


gvm = GVM()
if os.path.exists("hypercube.json"):
    gvm.load_hypercube("hypercube.json")


def load(filename="hypercube.json"):
    return gvm.load_hypercube(filename)


def save(filename="hypercube.json"):
    gvm.save_hypercube(filename)


def draw(target=None, axes=None):
    if isinstance(target, int):
        gvm.glyph = gvm.hypercube[target]
    elif target is not None:
        gvm.glyph = target
    return gvm.draw_glyph(axes=axes)


def spell(target=None, axes=None):
    if isinstance(target, int):
        gvm.glyph = gvm.hypercube[target]
    elif target is not None:
        gvm.glyph = target
    return gvm.spell_glyph(axes=axes)


def magic(*actions):
    for action in actions:
        gvm.root_magic(action)
    return gvm
