import mss
import numpy as np
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont, ImageTk
from ultralytics import YOLO
import ctypes

model = YOLO(r"H:\Downloads\ships.v2i.yolo26\yolo26m-obb.pt") #<==== Put your model location here

COLORS = [
    (255, 0, 0),
    (0, 255, 0),
    (0, 0, 255),
    (255, 255, 0),
    (255, 0, 255),
    (0, 255, 255),
    (255, 128, 0),
    (128, 0, 255),
    (0, 255, 128),
    (255, 0, 128),
]

class_colors = {}

def get_color(class_id):
    if class_id not in class_colors:
        class_colors[class_id] = COLORS[class_id % len(COLORS)]
    return class_colors[class_id]

try:
    font = ImageFont.truetype("arialbd.ttf", 22)
except:
    font = ImageFont.truetype("arial.ttf", 22)

root = tk.Tk()
root.title("overlay")
root.attributes("-fullscreen", True)
root.attributes("-topmost", True)
root.attributes("-transparentcolor", "black")
root.config(bg="black")
root.overrideredirect(True)

canvas = tk.Canvas(root, bg="black", highlightthickness=0)
canvas.pack(fill=tk.BOTH, expand=True)

hwnd = ctypes.windll.user32.FindWindowW(None, "overlay")
styles = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
ctypes.windll.user32.SetWindowLongW(hwnd, -20, styles | 0x80000 | 0x20)

def detect():
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        frame = np.array(sct.grab(monitor))
        img = Image.fromarray(frame).convert("RGBA")
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        img_np = np.array(img.convert("RGB"))
        results = model(img_np, verbose=False)[0]

        if results.obb is not None and len(results.obb) > 0:
            for i in range(len(results.obb)):
                score = float(results.obb.conf[i])
                class_id = int(results.obb.cls[i])
                label = model.names[class_id]
                color = get_color(class_id)
                color_alpha = color + (255,)

                pts = results.obb.xyxyxyxy[i].cpu().numpy().astype(int)
                poly = [tuple(p) for p in pts]

                draw.polygon(poly, outline=color_alpha)
                for j in range(len(poly)):
                    p1 = poly[j]
                    p2 = poly[(j + 1) % len(poly)]
                    draw.line([p1, p2], fill=color_alpha, width=3)

                x, y = pts[0]
                text = f"{label} {score:.2f}"
                bbox = draw.textbbox((x, y), text, font=font)
                pad = 5
                draw.rectangle(
                    [bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad],
                    fill=(0, 0, 0, 200)
                )
                draw.text((x, max(0, y - 26)), text, fill=color_alpha, font=font)

        imgtk = ImageTk.PhotoImage(overlay)
        canvas.imgtk = imgtk
        canvas.create_image(0, 0, anchor=tk.NW, image=imgtk)

    root.after(100, detect)

root.bind("<Escape>", lambda e: root.destroy())
root.after(100, detect)
root.mainloop()
