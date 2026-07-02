import sys
import numpy as np
import logging
from PyQt5 import QtWidgets, QtCore

from instruments import FakeMultimeter
from plot import RealTimePlot
from data_logger import save_measurements

MAX_POINTS = 5000

logging.basicConfig(
    filename="app.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


class MultimeterApp(QtWidgets.QWidget):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Multimeter GUI")
        self.resize(1200, 950)

        self.mm1_hist = []
        self.mm2_hist = []
        self.mm3_hist = []

        self.inst1 = FakeMultimeter("m1")
        self.inst2 = FakeMultimeter("m2")
        self.inst3 = FakeMultimeter("m3")

        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.measure_step)

        self.autosave_timer = QtCore.QTimer()
        self.autosave_timer.timeout.connect(self.auto_save)

        self.step_s = 1.0
        self.total_time_s = 0
        self.time_elapsed = 0

        self.times = []
        self.voltages = []
        self.currents = []
        self.resistances = []

        self.init_ui()
        self.apply_style()

    def apply_style(self):
        self.setStyleSheet("""
        QWidget {
            background-color: #2b2b2b;
            color: white;
            font-size: 12px;
        }

        QPushButton {
            border-radius: 6px;
            padding: 6px;
            color: white;
        }

        QPushButton:hover {
            opacity: 0.9;
        }

        QLineEdit, QComboBox, QTableWidget {
            background-color: #3c3c3c;
            border: 1px solid #555;
            color: white;
        }

        QHeaderView::section {
            background-color: #222;
            color: white;
            padding: 4px;
        }

        QGroupBox {
            border: 2px solid #00d4ff;
            border-radius: 10px;
            margin-top: 10px;
            padding: 10px;
        }

        QLabel {
            color: #dddddd;
        }
        """)

    def connect_instruments(self):
        try:
            import pyvisa

            rm = pyvisa.ResourceManager()

            self.inst1 = rm.open_resource(self.mm1["address"].currentText())
            self.inst2 = rm.open_resource(self.mm2["address"].currentText())
            self.inst3 = rm.open_resource(self.mm3["address"].currentText())

            id1 = self.inst1.query("*IDN?")
            id2 = self.inst2.query("*IDN?")
            id3 = self.inst3.query("*IDN?")

            self.status.setText(f"Connected:\n{id1}\n{id2}\n{id3}")
            self.status.setStyleSheet("color:#00ff88; font-weight:bold;")

        except Exception as e:
            logging.warning(str(e))

            self.inst1 = FakeMultimeter("m1")
            self.inst2 = FakeMultimeter("m2")
            self.inst3 = FakeMultimeter("m3")

            self.status.setText("Simulation mode")

    def scan_instruments(self):
        try:
            import pyvisa

            rm = pyvisa.ResourceManager()
            resources = rm.list_resources()

            for mm in [self.mm1, self.mm2, self.mm3]:
                mm["address"].clear()
                for r in resources:
                    mm["address"].addItem(r)

            self.status.setText("Scan complete")

        except Exception as e:
            self.status.setText(f"Scan error: {str(e)}")

    def create_multimeter_group(self, title):
        group = QtWidgets.QGroupBox(title)
        layout = QtWidgets.QFormLayout()

        name = QtWidgets.QLineEdit(title)

        address = QtWidgets.QComboBox()
        address.setEditable(True)

        quantity = QtWidgets.QComboBox()
        quantity.addItems(["Voltage", "Current", "Resistance"])

        mode = QtWidgets.QComboBox()
        mode.addItems(["DC", "AC"])

        range_mode = QtWidgets.QComboBox()
        range_mode.addItems(["AUTO", "Manual"])

        range_value = QtWidgets.QLineEdit("1")

        layout.addRow("Name:", name)
        layout.addRow("Address:", address)
        layout.addRow("Quantity:", quantity)
        layout.addRow("Mode:", mode)
        layout.addRow("Range:", range_mode)
        layout.addRow("Range value:", range_value)

        group.setLayout(layout)

        return group, {
            "name": name,
            "address": address,
            "quantity": quantity,
            "mode": mode,
            "range_mode": range_mode,
            "range_value": range_value
        }

    def create_live_table(self):
        table = QtWidgets.QTableWidget(3, 3)
        table.setHorizontalHeaderLabels(["Device", "Type", "Value"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        table.setFixedHeight(150)
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setSectionResizeMode(
            QtWidgets.QHeaderView.Stretch
        )
        return table

    def init_ui(self):
        self.status = QtWidgets.QLabel("● IDLE")
        self.status.setStyleSheet("color:gray; font-weight:bold;")

        self.start_btn = QtWidgets.QPushButton("Start")
        self.stop_btn = QtWidgets.QPushButton("Stop")
        self.save_btn = QtWidgets.QPushButton("Save")
        self.connect_btn = QtWidgets.QPushButton("Connect")
        self.scan_btn = QtWidgets.QPushButton("Scan")

        self.start_btn.setStyleSheet("background:#00aa55;")
        self.stop_btn.setStyleSheet("background:#cc3333;")
        self.save_btn.setStyleSheet("background:#ffaa00;")
        self.connect_btn.setStyleSheet("background:#007acc;")
        self.scan_btn.setStyleSheet("background:#0099cc;")

        self.start_btn.clicked.connect(self.start_measurement)
        self.stop_btn.clicked.connect(self.stop_measurement)
        self.save_btn.clicked.connect(self.save_data)
        self.connect_btn.clicked.connect(self.connect_instruments)
        self.scan_btn.clicked.connect(self.scan_instruments)

        self.filename = QtWidgets.QLineEdit("measurement.dat")
        self.step_input = QtWidgets.QLineEdit("1")
        self.time_input = QtWidgets.QLineEdit("5")

        self.rate_combo = QtWidgets.QComboBox()
        self.rate_combo.addItems(["Slow", "Medium", "Fast"])

        self.plot = RealTimePlot(self)
        self.live_table = self.create_live_table()

        self.mm1_group, self.mm1 = self.create_multimeter_group("Multimeter 1")
        self.mm2_group, self.mm2 = self.create_multimeter_group("Multimeter 2")
        self.mm3_group, self.mm3 = self.create_multimeter_group("Multimeter 3")

        layout = QtWidgets.QVBoxLayout()

        top = QtWidgets.QHBoxLayout()
        for btn in [
            self.start_btn,
            self.stop_btn,
            self.save_btn,
            self.connect_btn,
            self.scan_btn
        ]:
            top.addWidget(btn)

        settings = QtWidgets.QHBoxLayout()
        settings.addWidget(QtWidgets.QLabel("Step [s]:"))
        settings.addWidget(self.step_input)

        settings.addWidget(QtWidgets.QLabel("Time [min]:"))
        settings.addWidget(self.time_input)

        settings.addWidget(QtWidgets.QLabel("Rate:"))
        settings.addWidget(self.rate_combo)

        mm_layout = QtWidgets.QHBoxLayout()
        mm_layout.addWidget(self.mm1_group)
        mm_layout.addWidget(self.mm2_group)
        mm_layout.addWidget(self.mm3_group)

        layout.addLayout(top)
        layout.addLayout(settings)
        layout.addLayout(mm_layout)
        layout.addWidget(self.filename)
        layout.addWidget(self.status)
        layout.addWidget(self.live_table)
        layout.addWidget(self.plot)

        self.setLayout(layout)

    def start_measurement(self):
        try:
            self.step_s = float(self.step_input.text())
            self.total_time_s = float(self.time_input.text()) * 60
            self.time_elapsed = 0

            self.times.clear()
            self.voltages.clear()
            self.currents.clear()
            self.resistances.clear()

            self.mm1_hist.clear()
            self.mm2_hist.clear()
            self.mm3_hist.clear()

            interval = self.step_s

            rate = self.rate_combo.currentText()

            if rate == "Slow":
                interval *= 2
            elif rate == "Fast":
                interval *= 0.5

            self.timer.start(int(interval * 1000))
            self.autosave_timer.start(20000)

            self.status.setText("● MEASURING")
            self.status.setStyleSheet("color:#00ff88; font-weight:bold;")

        except:
            self.status.setText("Input error")

    def stop_measurement(self):
        self.timer.stop()
        self.autosave_timer.stop()

        self.status.setText("● STOPPED")
        self.status.setStyleSheet("color:#ff4444; font-weight:bold;")

    def measure_value(self, inst, settings):
        q = settings["quantity"].currentText()
        mode = settings["mode"].currentText()
        rmode = settings["range_mode"].currentText()
        rval = settings["range_value"].text()

        try:
            if rmode == "Manual":
                try:
                    if q == "Voltage":
                        inst.write(f"VOLT:RANG {rval}")
                    elif q == "Current":
                        inst.write(f"CURR:RANG {rval}")
                    elif q == "Resistance":
                        inst.write(f"RES:RANG {rval}")
                except:
                    pass

            if q == "Voltage":
                if mode == "DC":
                    val = float(inst.query("MEAS:VOLT:DC?"))
                else:
                    val = float(inst.query("MEAS:VOLT:AC?"))

            elif q == "Current":
                if mode == "DC":
                    val = float(inst.query("MEAS:CURR:DC?"))
                else:
                    val = float(inst.query("MEAS:CURR:AC?"))

            elif q == "Resistance":
                try:
                    val = float(inst.query("MEAS:RES?"))
                except:
                    # fallback for fake device
                    v = float(inst.query("MEAS:VOLT:DC?"))
                    i = float(inst.query("MEAS:CURR:DC?"))
                    val = v / i if i != 0 else np.nan
            else:
                val = np.nan

            if rmode == "Manual":
                try:
                    lim = float(rval)
                    val = max(min(val, lim), -lim)
                except:
                    pass

            return val

        except:
            return np.nan

    def update_live_table(self, vals, types):
        names = [
            self.mm1["name"].text(),
            self.mm2["name"].text(),
            self.mm3["name"].text()
        ]

        for row in range(3):
            self.live_table.setItem(row, 0,
                QtWidgets.QTableWidgetItem(names[row]))
            self.live_table.setItem(row, 1,
                QtWidgets.QTableWidgetItem(types[row]))
            self.live_table.setItem(row, 2,
                QtWidgets.QTableWidgetItem(f"{vals[row]:.5f}"))

    def measure_step(self):
        self.time_elapsed += self.step_s

        if self.time_elapsed >= self.total_time_s:
            self.stop_measurement()
            return

        try:
            m1 = self.measure_value(self.inst1, self.mm1)
            m2 = self.measure_value(self.inst2, self.mm2)
            m3 = self.measure_value(self.inst3, self.mm3)

            q1 = self.mm1["quantity"].currentText()
            q2 = self.mm2["quantity"].currentText()
            q3 = self.mm3["quantity"].currentText()

            self.times.append(self.time_elapsed)

            self.mm1_hist.append(m1)
            self.mm2_hist.append(m2)
            self.mm3_hist.append(m3)

            v = []
            c = []
            r = []

            for val, q in [(m1, q1), (m2, q2), (m3, q3)]:
                if q == "Voltage":
                    v.append(val)
                elif q == "Current":
                    c.append(val)
                else:
                    r.append(val)

            self.voltages.append(np.nanmean(v) if v else np.nan)
            self.currents.append(np.nanmean(c) if c else np.nan)
            self.resistances.append(np.nanmean(r) if r else np.nan)

            if len(self.times) > MAX_POINTS:
                self.times.pop(0)
                self.mm1_hist.pop(0)
                self.mm2_hist.pop(0)
                self.mm3_hist.pop(0)
                self.voltages.pop(0)
                self.currents.pop(0)
                self.resistances.pop(0)

            self.update_live_table(
                [m1, m2, m3],
                [q1, q2, q3]
            )

            currents = []
            voltages = []
            resistances = []

            if q1 == "Current":
                currents.append((self.mm1["name"].text(), self.mm1_hist))
            elif q1 == "Voltage":
                voltages.append((self.mm1["name"].text(), self.mm1_hist))
            else:
                resistances.append((self.mm1["name"].text(), self.mm1_hist))

            if q2 == "Current":
                currents.append((self.mm2["name"].text(), self.mm2_hist))
            elif q2 == "Voltage":
                voltages.append((self.mm2["name"].text(), self.mm2_hist))
            else:
                resistances.append((self.mm2["name"].text(), self.mm2_hist))

            if q3 == "Current":
                currents.append((self.mm3["name"].text(), self.mm3_hist))
            elif q3 == "Voltage":
                voltages.append((self.mm3["name"].text(), self.mm3_hist))
            else:
                resistances.append((self.mm3["name"].text(), self.mm3_hist))

            self.plot.update_plot(
                self.times,
                currents,
                voltages,
                resistances
            )

        except Exception as e:
            logging.error(str(e))
            self.status.setText("Measurement error")
            self.timer.stop()

    def save_data(self):
        save_measurements(
            self.times,
            self.voltages,
            self.currents,
            self.resistances,
            self.filename.text()
        )

        self.status.setText("Saved")

    def auto_save(self):
        try:
            self.save_data()
            logging.info("Auto-saved")

        except Exception as e:
            logging.error(str(e))


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    win = MultimeterApp()
    win.show()
    sys.exit(app.exec_())