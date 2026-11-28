import cv2
import mediapipe as mp
import pyautogui
import time
import math
import util
from pynput.mouse import Button, Controller

mouse = Controller()
screen_width, screen_height = pyautogui.size()

mpHands = mp.solutions.hands
hands = mpHands.Hands(
    static_image_mode=False,
    model_complexity=0,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7,
    max_num_hands=1
)

# ---- Settings (zarurat ho toh yahin badlo) ----
COOLDOWN = 1.0       # ek action ke baad kitna ruke (seconds)
HOLD = 0.15          # gesture itni der pakadna padega
BEND = 1.25          # chhota = zyada modni padegi, bada = thodi modne par bhi click
FAR = 80             # thumb "door" kab maana jaye
MARGIN = 0.2         # camera frame ke kinaare ka kitna hissa chhodna hai (active box)
CURSOR_POINT = 5     # 5 = index ka base (steady), 8 = index ka tip (zyada kaampta hai)
SLOW_SMOOTH = 6      # haath dheere chale toh smoothing (steady cursor)
FAST_SMOOTH = 1      # haath tez chale toh smoothing (kam lag)
DEAD_ZONE = 3        # itne pixel se chhota hilna ignore (kaampna band)
SCROLL_SPEED = 150   # bada = tez scroll
SCROLL_DEAD = 0.008  # itna chhota hilna ignore

last_action = 0
prev_x, prev_y = screen_width / 2, screen_height / 2
cur_gesture = None
gesture_since = 0
prev_scroll_y = None


def curl_ratio(lm, tip, pip):
    tip_d = math.hypot(lm[tip][0] - lm[0][0], lm[tip][1] - lm[0][1])
    pip_d = math.hypot(lm[pip][0] - lm[0][0], lm[pip][1] - lm[0][1])
    return tip_d / pip_d


def move_mouse(lm):
    global prev_x, prev_y
    px, py = lm[CURSOR_POINT]

    # active box: frame ka beech wala hissa poori screen par map hota hai
    nx = min(max((px - MARGIN) / (1 - 2 * MARGIN), 0), 1)
    ny = min(max((py - MARGIN) / (1 - 2 * MARGIN), 0), 1)
    x, y = nx * screen_width, ny * screen_height

    dist = math.hypot(x - prev_x, y - prev_y)
    if dist < DEAD_ZONE:
        return

    # dheere chalo = zyada smooth, tez chalo = turant follow
    t = min(dist / 150, 1)
    smooth = SLOW_SMOOTH * (1 - t) + FAST_SMOOTH * t

    curr_x = prev_x + (x - prev_x) / smooth
    curr_y = prev_y + (y - prev_y) / smooth
    mouse.position = (int(curr_x), int(curr_y))
    prev_x, prev_y = curr_x, curr_y


def scroll_page(lm):
    global prev_scroll_y
    y = lm[9][1]    # hatheli ke beech ka point
    if prev_scroll_y is not None:
        diff = prev_scroll_y - y    # haath upar = positive = page upar
        if abs(diff) > SCROLL_DEAD:
            mouse.scroll(0, int(diff * SCROLL_SPEED))
    prev_scroll_y = y


def decide_gesture(lm):
    th = util.get_distance([lm[4], lm[5]])
    r1 = curl_ratio(lm, 8, 6)     # index
    r2 = curl_ratio(lm, 12, 10)   # middle
    r3 = curl_ratio(lm, 16, 14)   # ring
    r4 = curl_ratio(lm, 20, 18)   # pinky
    c1, c2, c3, c4 = r1 < BEND, r2 < BEND, r3 < BEND, r4 < BEND
    thumb_far = th > FAR

    if (not c1) and (not c2) and c3 and c4 and thumb_far:
        name = "scroll"        # index + middle seedhi, ring + pinky mudi, thumb bahar
    elif c1 and c2 and c3 and c4:
        name = "double" if thumb_far else "screenshot"
    elif r1 < r2 - 0.15:
        name = "left"          # index zyada mudi
    elif r2 < r1 - 0.15:
        name = "right"         # middle zyada mudi
    elif not c1 and not c2 and not thumb_far:
        name = "move"
    else:
        name = None

    return name, r1, r2, th


def do_action(name):
    if name == "left":
        mouse.press(Button.left)
        mouse.release(Button.left)
    elif name == "right":
        mouse.press(Button.right)
        mouse.release(Button.right)
    elif name == "double":
        pyautogui.doubleClick()
    elif name == "screenshot":
        img = pyautogui.screenshot()
        img.save(f"my_screenshot_{int(time.time())}.png")


def detect_gesture(frame, landmark_list):
    global last_action, cur_gesture, gesture_since, prev_scroll_y

    if len(landmark_list) < 21:
        cur_gesture = None
        prev_scroll_y = None
        return

    name, r1, r2, th = decide_gesture(landmark_list)
    now = time.time()

    if name != cur_gesture:
        cur_gesture = name
        gesture_since = now

    if name != "scroll":
        prev_scroll_y = None

    if name == "move":
        move_mouse(landmark_list)
    elif name == "scroll":
        scroll_page(landmark_list)
    elif name is not None:
        held = now - gesture_since
        if held > HOLD and (now - last_action) > COOLDOWN:
            do_action(name)
            last_action = now
            gesture_since = now + 999   # gesture badalne tak dobara fire nahi hoga

    cv2.putText(frame, f"{name}", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.putText(frame, f"idx:{r1:.2f} mid:{r2:.2f} th:{int(th)}", (10, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)


def main():
    draw = mp.solutions.drawing_utils
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.flip(frame, 1)
            h, w, _ = frame.shape

            # active box dikhao (haath isi dabbe ke andar rakho)
            cv2.rectangle(frame,
                          (int(w * MARGIN), int(h * MARGIN)),
                          (int(w * (1 - MARGIN)), int(h * (1 - MARGIN))),
                          (255, 0, 0), 2)

            frameRGB = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            processed = hands.process(frameRGB)

            landmark_list = []
            if processed.multi_hand_landmarks:
                hand_landmarks = processed.multi_hand_landmarks[0]
                draw.draw_landmarks(frame, hand_landmarks, mpHands.HAND_CONNECTIONS)
                for lm in hand_landmarks.landmark:
                    landmark_list.append((lm.x, lm.y))

            detect_gesture(frame, landmark_list)

            cv2.imshow('Frame', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == '__main__':
    main()