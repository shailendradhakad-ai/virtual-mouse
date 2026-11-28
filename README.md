# Virtual Mouse using Hand Gestures

Control your computer mouse with hand gestures using a webcam. No physical mouse needed.
Built with Python, OpenCV and MediaPipe.

## Demo
Web demo (browser version): https://shailendradhakad-ai.github.io/virtual-mouse/

## Gestures
| Action | Gesture |
|---|---|
| Move cursor | Thumb near index base, fingers straight |
| Left click | Bend index finger slightly |
| Right click | Bend middle finger slightly |
| Double click | Close fingers, thumb out |
| Screenshot | Closed fist |
| Scroll | Index + middle straight, ring + pinky bent, thumb out, move hand up/down |

## Setup
MediaPipe 0.10.14 needs Python 3.12 or lower (it does not work on 3.13+).

```
pip install -r requirements.txt
python main.py
```

On Windows with multiple Python versions:
```
py -3.12 main.py
```

Press `q` in the camera window to quit.

## Files
- `main.py`: the virtual mouse
- `util.py`: angle and distance helper functions
- `Detecting_Video.py`, `hand_points.py`, `hand_tracking.py`: step-by-step test files (camera, hand landmarks, finger tracking)

## Tech
Python, OpenCV, MediaPipe, PyAutoGUI, pynput, NumPy