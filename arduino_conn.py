import streamlit as st
import serial
import time

SERIAL_PORT = "COM4"
BAUD_RATE = 9600

def init_arduino():
    if "arduino" not in st.session_state:
        try:
            st.session_state.arduino = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
            time.sleep(2)
            print(f"✅ Arduino Connected Successfully on {SERIAL_PORT}!")
        except Exception as e:
            st.session_state.arduino = None
            print(f"❌ Failed to connect to Arduino on {SERIAL_PORT}: {e}")

def send_command(command_char):
    arduino = st.session_state.get("arduino")
    if arduino and arduino.is_open:
        try:
            arduino.write(command_char.encode())
            print(f"🚀 Sent Command: {command_char}")
        except Exception as e:
            print(f"❌ Error sending command: {e}")
    else:
        print("⚠️ Arduino is not connected!")

def read_temperature():
    arduino = st.session_state.get("arduino")
    if arduino and arduino.is_open:
        try:
            if arduino.in_waiting > 0:
                line = arduino.readline().decode('utf-8').strip()
                if line.startswith("TEMP:"):
                    temp_val = float(line.split(":")[1])
                    st.session_state.current_temp = temp_val
                    return temp_val
        except Exception:
            pass
    return st.session_state.get("current_temp", "--")