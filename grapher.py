import sys
import numpy as np
import math  

from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLineEdit, QLabel, QSlider, QFrame)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QIcon, QAction


from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qtagg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

class MathEngine:
    """Handles the dangerous work of evaluating user expressions safely."""
    def __init__(self):
       
        self._safe_dict = {
            'x': 0, 'a': 0, 'b': 0, 'pi': np.pi, 'e': np.e,
            'sin': np.sin, 'cos': np.cos, 'tan': np.tan,
            'arcsin': np.asin, 'arccos': np.acos, 'arctan': np.atan,
            'sinh': np.sinh, 'cosh': np.cosh, 'tanh': np.tanh,
            'sqrt': np.sqrt, 'log': np.log, 'log10': np.log10,
            'exp': np.exp, 'abs': np.abs, 'floor': np.floor, 'ceil': np.ceil,
            'round': np.round
        }

    def evaluate(self, expression, x_values, a, b):
        """Evaluates y = expression(x) for an array of x, given parameters a, b."""
        self._safe_dict['x'] = x_values
        self._safe_dict['a'] = a
        self._safe_dict['b'] = b
        
        try:
        
            y_values = eval(expression, {"__builtins__": None}, self._safe_dict)
            return y_values
        except SyntaxError:
            raise ValueError("Invalid Syntax (e.g., missing '*' or matching bracket)")
        except NameError as e:
            raise ValueError(f"Unknown function or variable: {e}")
        except TypeError:
          
            raise ValueError("Evaluation Error: Check expression format.")
        except Exception as e:
            raise ValueError(f"Error: {str(e)}")

class MplotlibCanvas(FigureCanvas):
    """The Matplotlib widget integration."""
    def __init__(self, parent=None, width=5, height=4, dpi=100):
       
        self.fig = Figure(figsize=(width, height), dpi=dpi, facecolor='#1e1e1e')
        self.axes = self.fig.add_subplot(111)
        self.setup_axes_style()
        
        super().__init__(self.fig)
        self.setParent(parent)

    def setup_axes_style(self):
        """Applies a dark, clean, mathematical style."""
        self.axes.set_facecolor('#1e1e1e')
        self.axes.grid(True, color='#444444', linestyle='-', linewidth=0.5)
        
       
        for spine in self.axes.spines.values():
            spine.set_color('#aaaaaa')
            
       
        self.axes.spines['left'].set_position('zero')
        self.axes.spines['bottom'].set_position('zero')
      
        self.axes.spines['right'].set_color('none')
        self.axes.spines['top'].set_color('none')
        
       
        self.axes.tick_params(axis='x', colors='#cccccc', labelsize=9)
        self.axes.tick_params(axis='y', colors='#cccccc', labelsize=9)
        
       
        self.axes.set_xlim(-10, 10)
        self.axes.set_ylim(-10, 10)

class ParameterSlider(QWidget):
    """A custom compound widget combining Label, Slider, and Value display."""
    def __init__(self, name, min_val, max_val, default_val, parent=None):
        super().__init__(parent)
        self.name = name
        self.conversion_factor = 100 
        
        layout = QHBoxLayout()
        layout.setContentsMargins(5, 0, 5, 0)
        
        # Style
        lbl_style = "color: #aaaaaa; font-weight: bold; font-size: 11pt;"
        val_style = "color: #00cccc; font-family: Consolas; font-weight: bold; font-size: 11pt;"
        slider_qss = """
            QSlider::groove:horizontal { border: 1px solid #3a3a3a; height: 6px; background: #2d2d2d; margin: 2px 0; border-radius: 3px; }
            QSlider::handle:horizontal { background: #00ffff; border: 1px solid #00cccc; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; }
            QSlider::handle:horizontal:hover { background: #ffffff; }
        """
        
        self.label = QLabel(f"{name} = ")
        self.label.setStyleSheet(lbl_style)
        
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setStyleSheet(slider_qss)
        self.slider.setRange(min_val * self.conversion_factor, max_val * self.conversion_factor)
        self.slider.setValue(default_val * self.conversion_factor)
        
        self.val_display = QLabel(f"{default_val:.2f}")
        self.val_display.setStyleSheet(val_style)
        self.val_display.setFixedWidth(50)
        self.val_display.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        
        layout.addWidget(self.label)
        layout.addWidget(self.slider)
        layout.addWidget(self.val_display)
        self.setLayout(layout)

    def value(self):
        """Returns the float value of the slider."""
        return self.slider.value() / self.conversion_factor

    def set_value_display(self, val):
        self.val_display.setText(f"{val:.2f}")

class GraphingApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Python Graphing Calculator")
        self.resize(1100, 850)
        self.setAcceptDrops(True)
        
        self.engine = MathEngine()
        self.x_res = 1000 
        
      
        self.current_expression = "a * sin(x + b)"
        self.error_state = False
        self.plot_line = None 
        
        self.init_ui()
        self.setup_styling()
        
       
        self.eval_timer = QTimer()
        self.eval_timer.setSingleShot(True)
        self.eval_timer.timeout.connect(self.update_plot)
        
       
        self.update_plot()

    def init_ui(self):
        """Assemble the application layout."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(5)

        input_frame = QFrame()
        input_frame.setObjectName("InputFrame")
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(15, 10, 15, 10)
        
        f_lbl = QLabel("y = f(x) = ")
        f_lbl.setStyleSheet("color: #ffffff; font-size: 14pt; font-family: 'Cambria Math', 'Times New Roman';")
        
        self.equation_input = QLineEdit(self.current_expression)
        self.equation_input.setPlaceholderText("Enter function e.g., x**2, sin(x), sqrt(x+a)...")
        self.equation_input.textChanged.connect(self.on_input_changed)
        
        self.status_lbl = QLabel("Ready")
        self.status_lbl.setObjectName("StatusLabel")
        self.status_lbl.setFixedWidth(180)
        
        input_layout.addWidget(f_lbl)
        input_layout.addWidget(self.equation_input)
        input_layout.addWidget(self.status_lbl)
        
        main_layout.addWidget(input_frame)

       
        self.canvas = MplotlibCanvas(self, width=5, height=4, dpi=100)
       
        self.toolbar = NavigationToolbar(self.canvas, self)
        self.toolbar.setStyleSheet("background-color: #2d2d2d; color: white; border: none;")
        
        main_layout.addWidget(self.toolbar)
        main_layout.addWidget(self.canvas, stretch=1) 

        
        param_frame = QFrame()
        param_frame.setObjectName("ParamFrame")
        param_layout = QVBoxLayout(param_frame)
        
        self.slider_a = ParameterSlider("a", -10, 10, 1)
        self.slider_a.slider.valueChanged.connect(self.on_slider_changed)
        
        self.slider_b = ParameterSlider("b", -10, 10, 0)
        self.slider_b.slider.valueChanged.connect(self.on_slider_changed)
        
        param_layout.addWidget(self.slider_a)
        param_layout.addWidget(self.slider_b)
        
        main_layout.addWidget(param_frame)

    def setup_styling(self):
        """Apply CSS styling to the application."""
        qss = """
            QMainWindow { background-color: #121212; }
            QFrame#InputFrame { background-color: #1e1e1e; border-radius: 8px; border: 1px solid #333333; }
            QFrame#ParamFrame { background-color: #1e1e1e; border-radius: 8px; padding: 5px; border: 1px solid #333333; }
            
            QLineEdit { 
                background-color: #2d2d2d; color: #ffffff; border: 2px solid #3a3a3a; 
                border-radius: 5px; padding: 8px; font-size: 12pt; font-family: Consolas, monospace;
            }
            QLineEdit:focus { border: 2px solid #00ffff; background-color: #252525; }
            
            QLabel#StatusLabel { color: #888888; font-size: 10pt; font-weight: bold; padding-left: 10px;}
            QLabel#StatusError { color: #ff5555; font-size: 10pt; font-weight: bold; padding-left: 10px;}
            QLabel#StatusValid { color: #00ffaa; font-size: 10pt; font-weight: bold; padding-left: 10px;}
        """
        self.setStyleSheet(qss)

   

    def on_input_changed(self, text):
        """Triggered when the user types. Restarts the debounce timer."""
        self.current_expression = text
        self.status_lbl.setText("Thinking...")
        self.status_lbl.setObjectName("StatusLabel")
        self.status_lbl.style().unpolish(self.status_lbl) 
        self.status_lbl.style().polish(self.status_lbl)
        self.eval_timer.start(300) 

    def on_slider_changed(self, value):
        """Triggered instantly when sliders move (no debounce needed)."""
        
        self.slider_a.set_value_display(self.slider_a.value())
        self.slider_b.set_value_display(self.slider_b.value())
        
        
        if not self.error_state:
            self.update_plot()

    def update_plot(self):
        """Core logic: Evaluates expression, updates graph data, and redraws."""
        expr = self.current_expression.strip()
        if not expr:
            self.set_status("Enter an equation", "Error")
            return

        
        expr = expr.replace('^', '**')

       
        xlim = self.canvas.axes.get_xlim()
        x = np.linspace(xlim[0], xlim[1], self.x_res)
        
        a = self.slider_a.value()
        b = self.slider_b.value()

        try:
            
            y = self.engine.evaluate(expr, x, a, b)
            
            
            if not isinstance(y, (np.ndarray, list, int, float)):
                raise ValueError("Expression did not return numbers.")
            
            if isinstance(y, np.ndarray):
                y = np.ma.masked_invalid(y) 
            
            self.error_state = False
            self.set_status("Valid", "Valid")

           
            if self.plot_line and self.plot_line[0] in self.canvas.axes.lines:
                self.plot_line[0].set_data(x, y)
            else:
                self.canvas.axes.cla() 
                self.canvas.setup_axes_style() 
                self.plot_line = self.canvas.axes.plot(x, y, color='#00ffff', linewidth=2.5, antialiased=True)

            # Draw the new data
            self.canvas.draw_idle()

        except ValueError as e:
            self.error_state = True
            self.set_status(str(e), "Error")
        except Exception as e:
            self.error_state = True
            self.set_status(f"Unexpected Error: {str(e)}", "Error")

    def set_status(self, message, state):
        """Updates the status label text and CSS ID."""
        self.status_lbl.setText(message)
        if state == "Error":
            self.status_lbl.setObjectName("StatusError")
        elif state == "Valid":
            self.status_lbl.setObjectName("StatusValid")
        else:
            self.status_lbl.setObjectName("StatusLabel")
        
        
        self.status_lbl.style().unpolish(self.status_lbl)
        self.status_lbl.style().polish(self.status_lbl)

if __name__ == "__main__":
    
    if sys.platform == 'win32':
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
        
    app = QApplication(sys.argv)
    app.setStyle("Fusion") 
    
    window = GraphingApp()
    window.show()
    
    sys.exit(app.exec())