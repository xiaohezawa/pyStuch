import os


def getReg():
    return {
        "syms": {
            "fread": sym_fread,
            "flines": sym_flines,
            "fwrite": sym_fwrite,
            "fappend": sym_fappend,
            "fexists": sym_fexists,
            "fsize": sym_fsize,
            "fdir": sym_fdir,
            "fdelete": sym_fdelete,
            "fmove": sym_fmove,
            "fmkdir": sym_fmkdir,
        }
    }


def lib():
    import stuch
    return stuch


def path_of(stuch, raw):
    text = stuch.unquote(raw)
    if not text:
        stuch.LibError("文件路径不能为空", "fileio").throw()
    if os.path.isabs(text):
        return text
    return os.path.join(stuch.work_dir(), text)


def fail(stuch, info):
    stuch.LibError(info, "fileio").throw()


def read_text(stuch, raw):
    target = path_of(stuch, raw)
    if not os.path.isfile(target):
        fail(stuch, f"文件不存在：{target}")
    try:
        with open(target, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError as err:
        fail(stuch, f"读取失败：{err}")


def sym_fread(args):
    stuch = lib()
    if not args:
        fail(stuch, "fread 需要一个文件路径")
    stuch.store(read_text(stuch, args[0]), "str")


def sym_flines(args):
    stuch = lib()
    if not args:
        fail(stuch, "flines 需要一个文件路径")
    text = read_text(stuch, args[0])
    stuch.store(text.splitlines(), "list")


def tail_text(args):
    text = " ".join(args).strip()
    return text[1:-1] if len(text) >= 2 and text.startswith('"') and text.endswith('"') else text


def write_text(stuch, raw, text, mode):
    target = path_of(stuch, raw)
    folder = os.path.dirname(target)
    try:
        if folder and not os.path.isdir(folder):
            os.makedirs(folder, exist_ok=True)
        with open(target, mode, encoding="utf-8", newline="\n") as f:
            f.write(text)
    except OSError as err:
        fail(stuch, f"写入失败：{err}")


def sym_fwrite(args):
    stuch = lib()
    if not args:
        fail(stuch, "fwrite 需要 <路径> <内容>")
    write_text(stuch, args[0], tail_text(args[1:]), "w")


def sym_fappend(args):
    stuch = lib()
    if not args:
        fail(stuch, "fappend 需要 <路径> <内容>")
    write_text(stuch, args[0], tail_text(args[1:]), "a")


def sym_fexists(args):
    stuch = lib()
    if not args:
        fail(stuch, "fexists 需要一个路径")
    stuch.store(1 if os.path.exists(path_of(stuch, args[0])) else 0, "int")


def sym_fsize(args):
    stuch = lib()
    if not args:
        fail(stuch, "fsize 需要一个文件路径")
    target = path_of(stuch, args[0])
    if not os.path.isfile(target):
        fail(stuch, f"文件不存在：{target}")
    stuch.store(os.path.getsize(target), "int")


def sym_fdir(args):
    stuch = lib()
    target = path_of(stuch, args[0]) if args else stuch.work_dir()
    if not os.path.isdir(target):
        fail(stuch, f"目录不存在：{target}")
    names = sorted(os.listdir(target))
    stuch.store(names, "list")


def sym_fdelete(args):
    stuch = lib()
    if not args:
        fail(stuch, "fdelete 需要一个路径")
    target = path_of(stuch, args[0])
    if not os.path.exists(target):
        fail(stuch, f"路径不存在：{target}")
    try:
        if os.path.isdir(target):
            os.rmdir(target)
        else:
            os.remove(target)
    except OSError as err:
        fail(stuch, f"删除失败：{err}")


def sym_fmove(args):
    stuch = lib()
    if len(args) < 2:
        fail(stuch, "fmove 需要 <源路径> <目标路径>")
    source = path_of(stuch, args[0])
    target = path_of(stuch, args[1])
    if not os.path.exists(source):
        fail(stuch, f"路径不存在：{source}")
    try:
        os.replace(source, target)
    except OSError as err:
        fail(stuch, f"移动失败：{err}")


def sym_fmkdir(args):
    stuch = lib()
    if not args:
        fail(stuch, "fmkdir 需要一个目录路径")
    target = path_of(stuch, args[0])
    try:
        os.makedirs(target, exist_ok=True)
    except OSError as err:
        fail(stuch, f"创建目录失败：{err}")
