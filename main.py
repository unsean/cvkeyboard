import cv2
import numpy as np
from cvzone.HandTrackingModule import HandDetector
import time

class Button:
    def __init__(self, pos, text, size=(80, 80), color=(200, 200, 220), 
                 pressed_color=(100, 200, 100), text_color=(0, 0, 0), 
                 key_type="normal"):
        self.pos = pos
        self.size = size
        self.text = text
        self.state = False
        self.pressed = False
        self.color = color
        self.pressed_color = pressed_color
        self.text_color = text_color
        self.key_type = key_type
        self.shadow_offset = 5
        self.last_press_time = 0
        
    def draw(self, img):
        x, y = self.pos
        w, h = self.size

        x, y, w, h = int(x), int(y), int(w), int(h)
        
        shadow_color = (50, 50, 50)
        cv2.rectangle(img, (x + self.shadow_offset, y + self.shadow_offset), 
                     (x + w + self.shadow_offset, y + h + self.shadow_offset), 
                     shadow_color, cv2.FILLED)
        
        if self.state:
            cv2.rectangle(img, (x, y), (x + w, y + h), self.pressed_color, cv2.FILLED)
            cv2.rectangle(img, (x, y), (x + w, y + h), (255, 255, 255), 3)
        else:
            cv2.rectangle(img, (x, y), (x + w, y + h), self.color, cv2.FILLED)
            cv2.rectangle(img, (x, y), (x + w, y + h), (100, 100, 100), 2)

        font_scale = 0.8 if len(self.text) <= 2 else 0.6
        (text_w, text_h), _ = cv2.getTextSize(self.text, cv2.FONT_HERSHEY_DUPLEX, font_scale, 2)
        text_x = x + (w - text_w) // 2
        text_y = y + (h + text_h) // 2

        cv2.putText(img, self.text, (text_x+1, text_y+1), cv2.FONT_HERSHEY_DUPLEX, font_scale, 
                   (50, 50, 50), 2)

        cv2.putText(img, self.text, (text_x, text_y), cv2.FONT_HERSHEY_DUPLEX, font_scale, 
                   self.text_color, 2)
        
        return img
    
    def isOver(self, pos):
        x, y = self.pos
        w, h = self.size
        x2, y2 = pos
        
        if x < x2 < x + w and y < y2 < y + h:
            return True
        return False

cap = cv2.VideoCapture(0)
screen_width = 1920
screen_height = 1080
cap.set(3, screen_width)
cap.set(4, screen_height)
detector = HandDetector(detectionCon=0.8)

key_colors = {
    "normal": (180, 180, 220),  # Light purple
    "pressed": (100, 200, 100),  # Light green
    "special": (220, 180, 180),  # Light pink
    "special_pressed": (100, 200, 200),  # Light teal
    "function": (180, 220, 220),  # Light blue
    "function_pressed": (100, 200, 200),  # Light teal
}

keys = [
    ["`", "1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "-", "=", "Backspace"],
    ["Tab", "Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "[", "]", "\\"],
    ["Caps", "A", "S", "D", "F", "G", "H", "J", "K", "L", ";", "'", "Enter"],
    ["Shift", "Z", "X", "C", "V", "B", "N", "M", ",", ".", "/", "Shift"],
    ["Ctrl", "Win", "Alt", "Space", "Alt", "Menu", "Ctrl"]
]

key_width = 70
key_height = 70
key_margin = 8

key_widths = {
    "Backspace": 140,  # 2x width
    "Tab": 105,        # 1.5x width
    "\\": 70,          # 1x width
    "Caps": 126,       # 1.8x width
    "Enter": 154,      # 2.2x width
    "Shift": 175,      # 2.5x width
    "Ctrl": 105,       # 1.5x width
    "Win": 70,         # 1x width
    "Alt": 105,        # 1.5x width
    "Space": 420,      # 6x width
    "Menu": 105,       # 1.5x width
}

key_types = {
    "Backspace": "special", "Tab": "function", "Caps": "function", 
    "Enter": "special", "Shift": "function", "Ctrl": "function", 
    "Win": "function", "Alt": "function", "Space": "special", 
    "Menu": "function",
}

button_list = []
start_y = screen_height - 650  

for i, row in enumerate(keys):
    total_row_width = 0
    for key in row:
        width = key_widths.get(key, key_width)
        total_row_width += width + key_margin
    total_row_width -= key_margin 
    
    row_start_x = (screen_width - total_row_width) // 2
    x_pos = row_start_x
    
    for j, key in enumerate(row):
        width = key_widths.get(key, key_width)
        y_pos = start_y + i * (key_height + key_margin)
        
        key_type = key_types.get(key, "normal")
        if key_type == "normal":
            color = key_colors["normal"]
            pressed_color = key_colors["pressed"]
        elif key_type == "special":
            color = key_colors["special"]
            pressed_color = key_colors["special_pressed"]
        else:  # function
            color = key_colors["function"]
            pressed_color = key_colors["function_pressed"]
            
        button_list.append(Button(
            (x_pos, y_pos), key, 
            size=(width, key_height),
            color=color,
            pressed_color=pressed_color,
            key_type=key_type
        ))
        
        x_pos += width + key_margin

text = ""
text_area = (50, 50, screen_width - 100, 100)
font_scale = 2
font_thickness = 3

click_cooldown = 0
click_delay = 15
last_key_pressed = None

def create_gradient_background(width, height):
    background = np.zeros((height, width, 3), dtype=np.uint8)
    for y in range(height):
        b = int(150 + (y / height) * 50)
        g = int(100 + (y / height) * 50)
        r = int(150 + (y / height) * 50)
        background[y, :] = (b, g, r)
    return background

cv2.namedWindow("Virtual Keyboard", cv2.WINDOW_NORMAL)
cv2.setWindowProperty("Virtual Keyboard", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

background = create_gradient_background(screen_width, screen_height)

pinch_threshold = 40
clicked = False
hover_key = None
caps_lock = False
shift_active = False

prev_hand_pos = None
smoothing_factor = 0.7

cursor_visible = True
last_cursor_toggle = time.time()
cursor_blink_interval = 0.5 

last_key_position = None
key_repeat_threshold = 30  # pixels

while True:
    success, img = cap.read()
    if not success:
        continue

    h, w = img.shape[:2]
    target_width = screen_width
    target_height = int(target_width * h / w)

    img = cv2.resize(img, (target_width, target_height))
 
    if target_height > screen_height:
        img = img[0:screen_height, 0:target_width]
    else:
        pad = np.zeros((screen_height - target_height, target_width, 3), dtype=np.uint8)
        img = np.vstack((img, pad))
    
    img = cv2.flip(img, 1)

    alpha = 0.7
    blended_bg = cv2.addWeighted(background, 0.3, img, 0.7, 0)

    hands, hand_img = detector.findHands(img, flipType=False, draw=True)

    mask = hand_img > 0
    blended_bg[mask] = hand_img[mask]
    img = blended_bg

    text_panel = np.zeros((text_area[3], text_area[2], 3), dtype=np.uint8)
    text_panel[:] = (240, 240, 240)
    x, y, w, h = text_area
    roi = img[y:y+h, x:x+w]
    roi = cv2.addWeighted(text_panel, 0.8, roi, 0.2, 0)
    img[y:y+h, x:x+w] = roi

    cv2.rectangle(img, (text_area[0], text_area[1]), 
                 (text_area[0] + text_area[2], text_area[1] + text_area[3]), 
                 (50, 50, 50), 3)

    y0 = text_area[1] + 60
    x_pos = text_area[0] + 20
    words = text.split(' ')
    line = ''
    
    for word in words:
        test_line = line + word + ' '
        (test_width, _), _ = cv2.getTextSize(test_line, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness)
        
        if test_width < text_area[2] - 40:
            line = test_line
        else:
            cv2.putText(img, line, (x_pos, y0), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), font_thickness)
            line = word + ' '
            y0 += 60
    
    cv2.putText(img, line, (x_pos, y0), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0, 0, 0), font_thickness)
    
    current_time = time.time()
    if current_time - last_cursor_toggle > cursor_blink_interval:
        cursor_visible = not cursor_visible
        last_cursor_toggle = current_time
    
    if cursor_visible:
        (text_width, text_height), _ = cv2.getTextSize(line, cv2.FONT_HERSHEY_SIMPLEX, font_scale, font_thickness)
        cursor_x = x_pos + text_width
        cursor_y = y0
        cv2.line(img, (cursor_x, cursor_y - 30), (cursor_x, cursor_y + 10), (0, 0, 0), 2)
    
    for button in button_list:
        button.state = False
    
    if click_cooldown > 0:
        click_cooldown -= 1
    
    if hands:
        hand = hands[0]
        lmList = hand["lmList"]
        
        thumb_tip = lmList[4]
        index_tip = lmList[8]
        
        if prev_hand_pos is None:
            prev_hand_pos = (index_tip[0], index_tip[1])
        
        smoothed_x = int(prev_hand_pos[0] * smoothing_factor + index_tip[0] * (1 - smoothing_factor))
        smoothed_y = int(prev_hand_pos[1] * smoothing_factor + index_tip[1] * (1 - smoothing_factor))
        prev_hand_pos = (smoothed_x, smoothed_y)

        distance = np.sqrt((thumb_tip[0] - index_tip[0])**2 + (thumb_tip[1] - index_tip[1])**2)
        
        cv2.line(img, (thumb_tip[0], thumb_tip[1]), (index_tip[0], index_tip[1]), (0, 255, 0), 2)
        
        if distance < pinch_threshold:
            cv2.circle(img, (thumb_tip[0], thumb_tip[1]), 10, (0, 0, 255), cv2.FILLED)
            cv2.circle(img, (index_tip[0], index_tip[1]), 10, (0, 0, 255), cv2.FILLED)
            
            if not clicked and hover_key is not None and click_cooldown == 0:
                current_key_position = (smoothed_x, smoothed_y)
                should_register_key = True
                
                if last_key_position is not None:
                    # Calculate distance from last key press
                    move_distance = np.sqrt((current_key_position[0] - last_key_position[0])**2 + 
                                           (current_key_position[1] - last_key_position[1])**2)

                    if move_distance < key_repeat_threshold and hover_key.text == last_key_pressed:
                        should_register_key = False
                
                if should_register_key:
                    clicked = True
                    click_cooldown = click_delay
                    last_key_position = current_key_position

                    if hover_key.text == "Backspace":
                        text = text[:-1]
                    elif hover_key.text == "Space":
                        text += " "
                    elif hover_key.text == "Enter":
                        text += "\n"
                    elif hover_key.text == "Caps":
                        caps_lock = not caps_lock
                    elif hover_key.text == "Shift":
                        shift_active = not shift_active
                    elif hover_key.text == "Tab":
                        text += "    " 
                    else:
                        key_text = hover_key.text
                        if shift_active or caps_lock:
                            if len(key_text) == 1 and key_text.isalpha():
                                key_text = key_text.upper()
                            else:
                                shift_map = {
                                    "`": "~", "1": "!", "2": "@", "3": "#", "4": "$", "5": "%",
                                    "6": "^", "7": "&", "8": "*", "9": "(", "0": ")", "-": "_",
                                    "=": "+", "[": "{", "]": "}", "\\": "|", ";": ":", "'": "\"",
                                    ",": "<", ".": ">", "/": "?"
                                }
                                key_text = shift_map.get(key_text, key_text)
                        
                        text += key_text

                        if shift_active and hover_key.text != "Shift":
                            shift_active = False

                    hover_key.state = True
                    hover_key.last_press_time = time.time()
                    last_key_pressed = hover_key.text
        else:
            clicked = False
            hover_key = None
            for button in button_list:
                if button.isOver((smoothed_x, smoothed_y)):
                    hover_key = button
                    button.state = True
                    break

            cv2.circle(img, (smoothed_x, smoothed_y), 15, (0, 255, 0), cv2.FILLED)
            cv2.circle(img, (smoothed_x, smoothed_y), 15, (0, 100, 0), 2)
    else:
        hover_key = None
        clicked = False
        prev_hand_pos = None
        last_key_position = None

    for button in button_list:
        img = button.draw(img)

    status_y = 30
    if caps_lock:
        cv2.putText(img, "CAPS LOCK", (50, status_y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        status_y += 30
    
    if shift_active:
        cv2.putText(img, "SHIFT", (50, status_y), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

    cv2.putText(img, "Advanced Virtual Keyboard", (screen_width//2 - 250, 30), 
               cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 3)

    cv2.putText(img, "Point with your index finger, pinch thumb and index to click", 
               (screen_width//2 - 300, screen_height - 30), 
               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    cv2.imshow("Virtual Keyboard", img)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()