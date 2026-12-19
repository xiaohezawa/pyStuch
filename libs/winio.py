import os
import sys
import time


def getReg():
    return {
        "syms": {
            "winopen": sym_winopen,
            "wintitle": sym_wintitle,
            "winbg": sym_winbg,
            "wincolor": sym_wincolor,
            "winrect": sym_winrect,
            "winline": sym_winline,
            "wintext": sym_wintext,
            "winclear": sym_winclear,
            "winshow": sym_winshow,
            "winkey": sym_winkey,
            "winwait": sym_winwait,
            "winclose": sym_winclose,
        },
        "characters": {
            "winkey": ("str", ""),
        },
    }


STATE = {
    "tk": None,
    "root": None,
    "canvas": None,
    "color": "#000000",
    "key": "",
    "ops": [],
    "headless": False,
}


def lib():
    import stuch
    return stuch


def fail(stuch, info):
    stuch.LibError(info, "winio").throw()


def nums(stuch, args, count, name):
    if len(args) < count:
        fail(stuch, f"{name} 需要 {count} 个数字参数")
    out = []
    for item in args[:count]:
        try:
            out.append(int(item))
        except ValueError:
            fail(stuch, f"{name} 的参数必须是整数：{item}")
    return out


def text_of(args):
    text = " ".join(args).strip()
    return text[1:-1] if len(text) >= 2 and text.startswith('"') and text.endswith('"') else text


def rgb(args):
    return "#%02x%02x%02x" % tuple(max(0, min(255, value)) for value in args[:3])


def need_window(stuch, name):
    if STATE["root"] is None:
        fail(stuch, f"{name} 之前需要先 winopen")
    return STATE["canvas"]


def load_tk():
    try:
        import tkinter
        return tkinter
    except Exception:
        return None


def sym_winopen(args):
    stuch = lib()
    if STATE["root"] is not None:
        fail(stuch, "窗口已经打开了，先 winclose")
    width, height = nums(stuch, args, 2, "winopen")
    title = text_of(args[2:]) or "Stuchkut"
    tk = load_tk()
    if tk is None:
        STATE["headless"] = True
        STATE["root"] = "headless"
        STATE["ops"].append(("open", width, height, title))
        print("winio: 当前环境没有图形界面，已切换到无头模式", file=sys.stderr)
        return
    root = tk.Tk()
    root.title(title)
    root.geometry(f"{width}x{height}")
    canvas = tk.Canvas(root, width=width, height=height, bg="#ffffff", highlightthickness=0)
    canvas.pack()

    def on_key(event):
        STATE["key"] = event.keysym

    root.bind("<Key>", on_key)
    STATE["tk"] = tk
    STATE["root"] = root
    STATE["canvas"] = canvas
    root.update()


def sym_wintitle(args):
    stuch = lib()
    need_window(stuch, "wintitle")
    title = text_of(args)
    if STATE["headless"]:
        STATE["ops"].append(("title", title))
        return
    STATE["root"].title(title)


def sym_winbg(args):
    stuch = lib()
    need_window(stuch, "winbg")
    color = rgb(nums(stuch, args, 3, "winbg"))
    if STATE["headless"]:
        STATE["ops"].append(("bg", color))
        return
    STATE["canvas"].configure(bg=color)


def sym_wincolor(args):
    stuch = lib()
    need_window(stuch, "wincolor")
    STATE["color"] = rgb(nums(stuch, args, 3, "wincolor"))


def sym_winrect(args):
    stuch = lib()
    canvas = need_window(stuch, "winrect")
    x, y, w, h = nums(stuch, args, 4, "winrect")
    if STATE["headless"]:
        STATE["ops"].append(("rect", x, y, w, h, STATE["color"]))
        return
    canvas.create_rectangle(x, y, x + w, y + h, fill=STATE["color"], outline="")


def sym_winline(args):
    stuch = lib()
    canvas = need_window(stuch, "winline")
    x1, y1, x2, y2 = nums(stuch, args, 4, "winline")
    if STATE["headless"]:
        STATE["ops"].append(("line", x1, y1, x2, y2, STATE["color"]))
        return
    canvas.create_line(x1, y1, x2, y2, fill=STATE["color"], width=2)


def sym_wintext(args):
    stuch = lib()
    canvas = need_window(stuch, "wintext")
    x, y = nums(stuch, args, 2, "wintext")
    text = text_of(args[2:])
    if STATE["headless"]:
        STATE["ops"].append(("text", x, y, text, STATE["color"]))
        return
    canvas.create_text(x, y, text=text, fill=STATE["color"], anchor="nw", font=("Consolas", 13))


def sym_winclear(args):
    stuch = lib()
    canvas = need_window(stuch, "winclear")
    if STATE["headless"]:
        STATE["ops"].clear()
        return
    canvas.delete("all")


def sym_winshow(args):
    stuch = lib()
    need_window(stuch, "winshow")
    if STATE["headless"]:
        return
    STATE["root"].update()


def sym_winkey(args):
    stuch = lib()
    need_window(stuch, "winkey")
    key = ""
    if not STATE["headless"]:
        STATE["root"].update()
        key = STATE["key"]
        STATE["key"] = ""
    stuch.getCPT("winkey").value = key
    stuch.store(key, "str")


def sym_winwait(args):
    stuch = lib()
    need_window(stuch, "winwait")
    span = nums(stuch, args, 1, "winwait")[0]
    end = time.time() + max(0, span) / 1000
    while time.time() < end:
        if STATE["headless"]:
            time.sleep(max(0, end - time.time()))
            break
        STATE["root"].update()
        time.sleep(0.01)


def sym_winclose(args):
    stuch = lib()
    need_window(stuch, "winclose")
    if not STATE["headless"]:
        try:
            STATE["root"].destroy()
        except Exception:
            pass
    STATE.update({"tk": None, "root": None, "canvas": None, "key": ""})
