import os, sys, time, subprocess, cv2, easyocr

def tap(x, y):
    subprocess.run(["adb", "shell", "input", "tap", str(x), str(y)], check=True)

def get_screen():
    subprocess.run(["adb", "shell", "screencap", "-p", "/sdcard/s.png"], check=True)
    subprocess.run(["adb", "pull", "/sdcard/s.png", "d:/antigravity_data/s_hall.png"], check=True, stdout=subprocess.DEVNULL)
    return cv2.imread("d:/antigravity_data/s_hall.png")

reader = easyocr.Reader(['vi', 'en'], gpu=False)

candidates = [
    (480, 200), (480, 150), (440, 180), (520, 180),
    (400, 220), (560, 220), (480, 280), (480, 320),
    (360, 200), (600, 200), (440, 240), (520, 240)
]

print("Starting scan for Dai Quan Doanh...")
for pt in candidates:
    print(f"Testing tap at {pt}...")
    tap(pt[0], pt[1])
    time.sleep(0.4)
    img = get_screen()
    if img is None:
        continue
    # crop building banner
    crop = img[400:445, 200:750]
    res = reader.readtext(crop)
    text = " ".join([t for _, t, p in res if p > 0.2])
    print(f"  -> Found text at {pt}: '{text}'")
    if any(k in text.lower() for k in ["đại quân", "dai quan", "quân doanh", "quan doanh", "doanh"]):
        print(f"*** FOUND DAI QUAN DOANH at {pt} ***: {text}")
        # Save proof
        cv2.imwrite("d:/antigravity_data/dai_quan_doanh.png", img)
        cv2.imwrite("d:/antigravity_data/dai_quan_doanh_crop.png", crop)
        break
