# Budget Alexa

Budget Alexa is a smart-home voice assistant built from scratch, capable of executing multiple smart-home commands using only voice input.

---

## How to use
### For best experience hold on half a second before saying the command and try to be as close as possible to the mic 
![Gate](./readme_stuffs/state_1.png)


1. Start at the entrance and click on the glowing spot on the door to call Alexa.
2. Alexa then asks you to speak one of the authorized voice passwords to verify your identity.

![PasswordScreen](./readme_stuffs/state_2.png)

After successful authentication, you can interact with your smart home entirely using voice commands.

![LivingRoom](./readme_stuffs/state_3.png)

---

# Architecture

The project is structured into four interconnected layers:

- **Frontend Interface (`app.py`)**
  - Built using **Streamlit** with custom CSS to create a cartoon-inspired interactive smart-home interface.
  - Handles navigation between virtual rooms and updates the interface according to the current application state.
  - custom made pics btw built using refernces from Tom & jerry :0

- **Machine Learning & Voice Processing Pipeline**
  - Audio inputs are processed and transformed into MFCC features.
  - Features are normalized using trained feature scalers before inference.
  - Two independent machine learning models are used:
    - Speaker Recognition Model (Authentication)
    - Command Recognition Model (Voice Commands)

- **Application Logic**
  - Manages session state, navigation, command execution, and synchronization between UI, machine learning models, and hardware.

- **Hardware Layer**
  - Communicates with an Arduino Uno through Serial communication.
  - Sends smart-home commands and receives sensor information.

---

# Overall System Architecture

```text
                              User
                                │
                                ▼
                     Streamlit User Interface
                                │
                ┌───────────────┴───────────────┐
                │                               │
                ▼                               ▼
     Speaker Authentication          Voice Command Recognition
                │                               │
                ▼                               ▼
      Speaker Recognition Model      Command Recognition Model
                │                               │
                └───────────────┬───────────────┘
                                ▼
                    Application State Manager
                                │
             ┌──────────────────┴──────────────────┐
             │                                     │
             ▼                                     ▼
      Living Room Interface               Arduino Communication
                                                    │
                                                    ▼
                                            Smart Home Devices
```

---

# Software Architecture

The project follows a modular architecture where every module has a single responsibility.

```text
SmartHome/
│
├── app.py
│
├── states/
│   ├── entrance.py
│   ├── password.py
│   └── living_room.py
│
├── command_reg.py
├── arduino_conn.py
│
├── static/
│   ├── images/
│   └── music/
│
├── Speaker Recognition Model.pkl
├── Command Recognition Model.pkl
├── speaker_feature_scaler.pkl
├── command_feature_scaler.pkl
├── speaker_label_encoder.pkl
└── command_label_encoder.pkl
```

---

# Application Flow

The application behaves as a finite-state machine.

```text
              Application Start
                      │
                      ▼
              Entrance Screen
                      │
          Click on the Door
                      │
                      ▼
         Speaker Authentication
                      │
      ┌───────────────┴───────────────┐
      │                               │
Authentication Failed          Authentication Success
      │                               │
      ▼                               ▼
 Retry Password               Living Room Dashboard
                                      │
                                      ▼
                           Voice Command Recognition
                                      │
                                      ▼
                          UI Update + Arduino Command
```

---

# Frontend Layer

The frontend is implemented using **Streamlit**.

Its responsibilities include:

- Rendering the virtual smart-home environment.
- Managing navigation between rooms.
- Recording microphone input.
- Displaying smart-home status.
- Updating images according to the current home state.
- Managing user interaction.

The interface state is maintained using `st.session_state`, allowing information to persist across Streamlit reruns.

Main application states include:

| Variable | Description |
|----------|-------------|
| `ep` | Current application screen |
| `music` | Music player state |
| `light_on` | Light status |
| `listening` | Microphone recording status |
| `arduino` | Arduino serial object |

---

# Voice Processing Pipeline

The project uses **two independent machine learning pipelines**.

## 1. Speaker Authentication

Responsible for verifying the user's identity before granting access.

```text
Microphone
     │
     ▼
Audio Recording
     │
     ▼
MFCC Feature Extraction
     │
     ▼
Feature Scaling
     │
     ▼
Speaker Recognition Model
     │
     ▼
Authorized User ?
     │
     ├──── No ───► Retry
     │
     └──── Yes ──► Living Room
```

Purpose:

- Home security
- User authentication
- Prevent unauthorized access

---

## 2. Voice Command Recognition

Executed only after successful authentication.

```text
Microphone
     │
     ▼
Audio Recording
     │
     ▼
FFmpeg Audio Conversion
     │
     ▼
MFCC Feature Extraction
     │
     ▼
Feature Scaling
     │
     ▼
Command Recognition Model
     │
     ▼
Predicted Command
     │
     ▼
Execute Action
```

Current supported commands:

- Turn lights ON
- Turn lights OFF
- Play music
- Stop music

The predicted command updates both the interface and the connected Arduino device.

---

# Machine Learning Pipeline

Both machine learning models share the same preprocessing philosophy.

```text
Voice Input
      │
      ▼
Pre-processing
      │
      ▼
MFCC Feature Extraction
      │
      ▼
Feature Scaler
      │
      ▼
Machine Learning Model
      │
      ▼
Label Decoder
      │
      ▼
Prediction
```

Stored preprocessing components include:

- `speaker_feature_scaler.pkl`
- `command_feature_scaler.pkl`
- `speaker_label_encoder.pkl`
- `command_label_encoder.pkl`

Using identical preprocessing during both training and inference guarantees consistent predictions.

---

# Hardware Communication

Communication with the smart-home hardware is isolated inside `arduino_conn.py`.

The communication pipeline is:

```text
Voice Command
      │
      ▼
Python Application
      │
Serial Communication (9600 baud)
      │
      ▼
Arduino Uno
      │
      ▼
Smart Home Components
```

The Arduino layer is responsible for:

- Receiving smart-home commands.
- Controlling connected devices.
- Sending sensor data back to the application.
- Providing temperature readings.

This abstraction keeps hardware communication independent from both the UI and machine learning modules.

---

# Technologies Used

- Python
- Streamlit
- Scikit-learn
- Librosa
- FFmpeg
- Whisper
- NumPy
- Pandas
- Arduino
- Serial Communication (PySerial)

---

# Design Principles

The project follows several software engineering principles:

- Modular architecture
- Separation of concerns
- State-driven interface
- Independent machine learning pipelines
- Hardware abstraction
- Scalable project structure

Because each subsystem is isolated, additional rooms, smart devices, sensors, or voice commands can be integrated with minimal changes to the existing codebase.


if you made it all the way down here have a cookie 🍪