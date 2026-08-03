import mss

with mss.mss() as sct:
    for i, m in enumerate(sct.monitors):
        tag = " (todos combinados)" if i == 0 else ""
        print(f"[{i}] {m['width']}x{m['height']} en ({m['left']},{m['top']}){tag}")
