# Prototype – Multimeter Measurement GUI

This directory contains a prototype implementation developed as part of the
bachelor thesis:

**"Grafické užívateľské rozhranie pre riadenie a záznam dlhodobých meraní elektrických veličín"**

## Description

The prototype is a desktop application implemented in **Python** using the
**PyQt5** framework. It provides a graphical user interface for controlling
measurement instruments and for recording electrical quantities during
long-term experiments.

The application periodically acquires measurement data, processes the values,
visualizes them in real time and stores them for later analysis.

Two operating modes are supported:

- **Real measurement mode** – communication with measurement instruments
  using the **PyVISA** interface.
- **Simulation mode** – generation of simulated measurement data used for
  development and testing when real hardware is not available.

## Features

- Real-time acquisition of voltage and current values  
- Automatic calculation of electrical resistance  
- Real-time graphical visualization of measured data using **Matplotlib**  
- Periodic data logging to a **CSV file**  
- Sliding window visualization for long-term measurements  
- Simulation mode for testing without physical instruments  

## Project structure

src/

├ main.py # main application logic and GUI

├ plot.py # real-time graph visualization

├ data_logger.py # CSV data storage

└ instruments.py # instrument communication and simulation mode



## Running the application

Install the required Python dependencies and run the application:

python src/main.py


## Notes

The prototype was developed for educational and research purposes as part of
a bachelor thesis project focused on the development of a graphical interface
for automated electrical measurements.