"""
Stuchkut language
By XiaohezAWA
"""

__version__ = "1.0.1"
__author__ = "XiaohezAWA"
__title__ = "Stuchkut 1.0.1"
__summary__ = """OwO"""

import os
import sys
import shlex
import traceback
import importlib.util
import subprocess as sp
import pathlib as path


def env_num(name, default):
    try:
        return type(default)(os.environ.get(name, default))
    except ValueError:
        return default


MAX_STEPS = env_num("STUCH_MAX_STEPS", 20000000)
CMD_TIMEOUT = env_num("STUCH_CMD_TIMEOUT", 30.0)


def abnrm_exit():
    sys.exit(-1)


def val_of(obj):
    if isinstance(obj, Character):
        return obj.value
    return obj


def expect_type(ch, ctype):
    """
    ctype: "int" / "str" / "list" / "map"
    """

    py_map = {
        "int": int,
        "str": str,
        "list": list,
        "map": dict,
    }

    if isinstance(ch, Character):
        if ch.gettype() != ctype:
            CharacterError(
                f"Expected Character.{ctype}, got Character.{ch.gettype()}",
                "typed_task"
            ).throw()
        return

    if not isinstance(ch, py_map[ctype]):
        CharacterError(
            f"Expected {ctype}, got {type(ch).__name__}",
            "typed_task"
        ).throw()


class StuchException:
    def __init__(self, info: str, loc: str):
        self.info = info
        self.loc = loc
        self.name = self.__class__.__name__

    def getinfo(self):
        return self.info

    def throw(self):
        where = globals().get("current_src", None)
        count = f"line{where + 1}" if where is not None else "line?"
        print(f'Exception at "{self.name}", loc {str(self.loc)} :\n{self.info}\n (excepted at {count})')
        code = globals().get("lines", [])
        if where is not None and 0 <= where < len(code):
            print(f" > {code[where].strip()}")
        print("The program terminated abnormally.")
        abnrm_exit()


class CodeError(StuchException):
    def __init__(self, info: str, loc: str):
        super().__init__(info, loc)


class CharacterError(StuchException):
    def __init__(self, info: str, loc: str):
        super().__init__(info, loc)


class StampError(StuchException):
    def __init__(self, info: str, loc: str):
        super().__init__(info, loc)


class LibError(StuchException):
    def __init__(self, info: str, loc: str):
        super().__init__(info, loc)


class InpyStuchError(StuchException):
    def __init__(self, info: str, loc: str):
        super().__init__(info, loc)

    def throw(self):
        print("An Error had threw outside your stuch program")
        print("Please submit the following as an issue:")
        try:
            print(traceback.format_exc())
            super().throw()
        except SystemExit:
            raise
        except BaseException:
            super().throw()


class Character:
    def __init__(self, name, ctype="null"):
        self.name = name
        self.ctype = ctype
        self.value = None

    def __str__(self):
        return str(self.value)

    def __int__(self):
        return int(self.value)

    def getname(self):
        return self.name

    def gettype(self):
        return self.ctype

    def define(self, value):
        value = val_of(value)
        if not isinstance(value, self.pylike()):
            return (-1, f'A "{self.ctype}" type Character cannot have values of other types')
        self.value = value.value if isinstance(value, Character) else value
        return (0, "Success")

    def pylike(self):
        return object


class StrCharacter(Character):
    def __init__(self, name):
        super().__init__(name, "str")
        self.value = ""

    def pylike(self):
        return str


class IntCharacter(Character):
    def __init__(self, name):
        super().__init__(name, "int")
        self.value = 0

    def pylike(self):
        return int


class ListCharacter(Character):
    def __init__(self, name):
        super().__init__(name, "list")
        self.value = []

    def pylike(self):
        return list


class MapCharacter(Character):
    def __init__(self, name):
        super().__init__(name, "map")
        self.value = {}

    def pylike(self):
        return dict


def definedCPT(cclass: type, name: str, value):
    if not issubclass(cclass, Character):
        CharacterError(
            "Invalid class type for Character definition",
            "definedCPT"
        ).throw()
    if cclass == Character:
        CharacterError(
            "The parameter cclass cannot be the Character class itself",
            "definedCPT"
        ).throw()
    cpt = cclass(name)
    res = cpt.define(value)
    if res[0] == -1:
        CharacterError(res[1], "definedCPT_inPy").throw()
    return cpt


def define_newCPT(cclass: type, name: str, value, return_value=False):
    cpt = definedCPT(cclass, name, value)
    characters[cpt.gettype()][name] = cpt
    characters_index[name] = cpt.gettype()
    return cpt if return_value else 0


def getCPT(name: str):
    if name in characters_index:
        return characters[characters_index[name]][name]
    CharacterError(f'Character "{name}" does not exist', "getCPT").throw()


def mg_str(value: str):
    if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    return value


def mg_int(value: str):
    try:
        return int(value)
    except ValueError:
        CharacterError(f'Invalid integer format: "{value}"', "mg_int").throw()


def mg_list(value: str):
    if value.startswith("[") and value.endswith("]"):
        value = value[1:-1].strip()
        if value == "":
            return []
        return [mg_str(p.strip()) for p in value.split(",")]
    CharacterError('Invalid list format, expected [a,b,c]', "mg_list").throw()


def mg_map(value: str):
    if value.startswith("{") and value.endswith("}"):
        value = value[1:-1].strip()
        if value == "":
            return {}
        out = {}
        for pair in value.split(","):
            if ":" not in pair:
                CharacterError('Invalid map format, expected {k:v}', "mg_map").throw()
            k, v = pair.split(":", 1)
            out[mg_str(k.strip())] = mg_str(v.strip())
        return out
    CharacterError('Invalid map format, expected {k:v}', "mg_map").throw()


mgs = {
    "str": mg_str,
    "int": mg_int,
    "list": mg_list,
    "map": mg_map,
}


class Task:
    def __init__(self, func: callable, is_condition=False):
        if not callable(func):
            InpyStuchError(
                "The parameter func is not a callable object",
                "definedTask"
            ).throw()
        self.func = func
        self.args = []
        self.is_condition = is_condition

    def add(self, arg):
        self.args.append(arg)

    def resolved(self):
        out = []
        for arg in self.args:
            if isinstance(arg, str) and arg in characters_index:
                out.append(getCPT(arg))
            else:
                out.append(arg)
        return out

    def run(self):
        args = self.resolved()
        if self.is_condition:
            result = self.func(args)
            self.args.clear()
            return bool(result)
        self.func(args)
        self.args.clear()
        return None

    def clear(self):
        self.args.clear()


def need(args, count, name):
    if len(args) == count + 1 and isinstance(args[0], Character) and args[0] is current_character:
        return list(args[1:])
    if len(args) != count:
        CharacterError(f"{name} requires exactly {count} argument(s), got {len(args)}", name).throw()
    return list(args)


def intro(args):
    args = need(args, 1, "intro")
    if not isinstance(args[0], Character):
        CharacterError("intro expects a Character", "intro").throw()
    print(args[0].value)


def cset(args):
    args = need(args, 1, "set")
    val = val_of(args[0])
    ctype = current_character.gettype()
    if ctype == "int" and not isinstance(val, int):
        CharacterError("set expects int value", "set").throw()
    if ctype == "str" and not isinstance(val, str):
        CharacterError("set expects str value", "set").throw()
    if ctype == "list" and not isinstance(val, list):
        CharacterError("set expects list value", "set").throw()
    if ctype == "map" and not isinstance(val, dict):
        CharacterError("set expects map value", "set").throw()
    current_character.value = val


def ints(args, name):
    if len(args) == 1:
        args = [current_character, args[0]]
    args = need(args, 2, name)
    out = []
    for item in args:
        expect_type(item, "int")
        out.append(val_of(item))
    for item in out:
        if isinstance(item, bool):
            CharacterError(f"{name} expects int, got bool", name).throw()
    return out


def add(args):
    a, b = ints(args, "add")
    current_character.value = a + b


def drop(args):
    a, b = ints(args, "drop")
    current_character.value = a - b


def mtpy(args):
    a, b = ints(args, "mtpy")
    current_character.value = a * b


def dvsn(args):
    a, b = ints(args, "dvsn")
    if b == 0:
        CharacterError("Division by zero", "dvsn").throw()
    current_character.value = a // b


def mdls(args):
    a, b = ints(args, "mdls")
    if b == 0:
        CharacterError("Division by zero", "mdls").throw()
    current_character.value = a % b


def apnd(args):
    lst, val = need(args, 2, "apnd")
    expect_type(lst, "list")
    lst.value.append(val_of(val))


def dlnd(args):
    lst = need(args, 1, "dlnd")[0]
    expect_type(lst, "list")
    if not lst.value:
        CharacterError("dlnd on an empty list", "dlnd").throw()
    lst.value.pop()


def istl(args):
    lst, idx, val = need(args, 3, "istl")
    expect_type(lst, "list")
    expect_type(idx, "int")
    pos = val_of(idx)
    if pos < 0 or pos > len(lst.value):
        CharacterError(f"istl index {pos} out of range", "istl").throw()
    lst.value.insert(pos, val_of(val))


def get(args):
    container, key = need(args, 2, "get")
    if not isinstance(container, Character):
        CharacterError("get expects a Character.list or Character.map", "get").throw()
    if container.gettype() == "list":
        expect_type(key, "int")
        pos = val_of(key)
        if not -len(container.value) <= pos < len(container.value):
            CharacterError(f"get index {pos} out of range", "get").throw()
        current_character.value = container.value[pos]
    elif container.gettype() == "map":
        expect_type(key, "str")
        name = val_of(key)
        if name not in container.value:
            CharacterError(f'get key "{name}" not found', "get").throw()
        current_character.value = container.value[name]
    else:
        CharacterError("get only supports list or map", "get").throw()


def setmap(args):
    mp, key, val = need(args, 3, "setm")
    expect_type(mp, "map")
    expect_type(key, "str")
    mp.value[val_of(key)] = val_of(val)


def dlmp(args):
    container, key = need(args, 2, "dlmp")
    if not isinstance(container, Character):
        CharacterError("dlmp expects a Character.list or Character.map", "dlmp").throw()
    if container.gettype() == "list":
        expect_type(key, "int")
        pos = val_of(key)
        if not -len(container.value) <= pos < len(container.value):
            CharacterError(f"dlmp index {pos} out of range", "dlmp").throw()
        del container.value[pos]
    elif container.gettype() == "map":
        expect_type(key, "str")
        name = val_of(key)
        if name not in container.value:
            CharacterError(f'dlmp key "{name}" not found', "dlmp").throw()
        del container.value[name]
    else:
        CharacterError("dlmp only supports list or map", "dlmp").throw()


def size(args):
    target = need(args, 1, "size")[0]
    if not isinstance(target, Character):
        CharacterError("size expects a Character", "size").throw()
    if target.gettype() in ("list", "map", "str"):
        current_character.value = len(target.value)
        return
    CharacterError("size only supports Character.list, Character.map or Character.str", "size").throw()


def bigr(args):
    a, b = ints(args, "bigr")
    return a > b


def smlr(args):
    a, b = ints(args, "smlr")
    return a < b


def eqal(args):
    a, b = ints(args, "eqal")
    return a == b


def sym_create(args):
    if len(args) != 2:
        CodeError(
            f"create requires <type> <name>, got: {' '.join(args)}",
            "Symbol.create"
        ).throw()

    full_type, name = args[0], args[1]

    if full_type.startswith("Task."):
        task_name = full_type.split(".", 1)[1]
        is_condition = task_name in condition_tasks
        if task_name not in tasks_func:
            CharacterError(f"Unknown task type: {task_name}", "Symbol.create").throw()
        tasks[name] = Task(tasks_func[task_name], is_condition)
        return

    if full_type.startswith("Chapter."):
        full_type = "Character." + full_type.split(".", 1)[1]

    if full_type.startswith("Character."):
        ctype = full_type.split(".", 1)[1]
        if ctype not in characters_func:
            CharacterError(
                f"Unknown Character type: {ctype}",
                "Symbol.create"
            ).throw()
        if name in characters_index:
            CharacterError(f'Character "{name}" already exists', "Symbol.create").throw()
        characters[ctype][name] = characters_func[ctype](name)
        characters_index[name] = ctype
        return

    CodeError(
        f"Invalid object type: {full_type}",
        "Symbol.create"
    ).throw()


def sym_run(args):
    args = need(args, 1, "run")
    name = args[0]
    if name not in tasks:
        CharacterError(f'Task "{name}" does not exist', "Symbol.run").throw()
    if tasks[name].is_condition:
        CharacterError(f'Task "{name}" is a condition task, use it with ifstamp', "Symbol.run").throw()
    tasks[name].run()


def sym_ready(args):
    args = need(args, 1, "ready")
    name = args[0]
    if name not in tasks:
        CharacterError(f'Task "{name}" does not exist', "Symbol.ready").throw()
    tasks[name].add(current_character)


def sym_switch(args):
    global current_character
    args = need(args, 1, "switch")
    name = args[0]
    if name not in characters_index:
        CharacterError(f'Character "{name}" does not exist', "Symbol.switch").throw()
    current_character = getCPT(name)


def sym_go(args):
    if len(args) < 3:
        CodeError("go requires <task> <type> <value>", "Symbol.go").throw()
    name, const_type = args[0], args[1]
    raw_value = " ".join(args[2:])

    if name not in tasks:
        CharacterError(f'Task "{name}" does not exist', "Symbol.go").throw()
    if const_type not in mgs:
        CodeError(f'Invalid constant type: "{const_type}"', "Symbol.go").throw()
    if raw_value in characters_index:
        tasks[name].add(getCPT(raw_value))
        return
    tasks[name].add(mgs[const_type](raw_value))


def sym_startstamp(args):
    if not args:
        StampError("startstamp requires a stamp name", "Symbol.startstamp").throw()
    if args[0] not in stamp_line:
        StampError(f'Stamp "{args[0]}" was not registered', "Symbol.startstamp").throw()


def sym_onlystamp(args):
    global current_line
    if not args:
        StampError("onlystamp requires a stamp name", "Symbol.onlystamp").throw()
    idx = current_line - 1
    if idx not in block_end:
        StampError(f'Stamp "{args[0]}" has no endstamp', "Symbol.onlystamp").throw()
    current_line = block_end[idx] + 1


def sym_endstamp(args):
    global current_line
    idx = current_line - 1
    owner = end_owner.get(idx)
    if owner is None:
        StampError("endstamp without startstamp", "Symbol.endstamp").throw()
    name = block_name[owner]
    back = None
    while frames and frames[-1][0] == "cond" and frames[-1][1] == name:
        back = frames.pop()[2]
    if frames and frames[-1][0] == "call" and frames[-1][1] == name:
        back = frames.pop()[2]
    if back is not None:
        current_line = back


def sym_backstamp(args):
    args = need(args, 1, "backstamp")
    goto_stamp(args[0], "Symbol.backstamp")


def sym_ifstamp(args):
    args = need(args, 2, "ifstamp")
    cond, stamp_name = args
    if cond not in tasks:
        CharacterError(f'Task "{cond}" does not exist', "Symbol.ifstamp").throw()
    if not tasks[cond].is_condition:
        CharacterError(f'Task "{cond}" is not a condition task', "Symbol.ifstamp").throw()
    if tasks[cond].run():
        goto_stamp(stamp_name, "Symbol.ifstamp", "cond")


def sym_ret(args):
    global current_line
    popped = []
    while frames and frames[-1][0] == "cond":
        popped.append(frames.pop())
    if frames and frames[-1][0] == "call":
        current_line = frames.pop()[2]
        return
    frames.extend(reversed(popped))
    StampError("ret can only be used inside a called stamp", "Symbol.ret").throw()


def sym_clrtsk(args):
    args = need(args, 1, "clrtsk")
    name = args[0]
    if name not in tasks:
        CharacterError(f'Task "{name}" does not exist', "Symbol.clrtsk").throw()
    tasks[name].clear()


def stuch_home():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def lib_dirs():
    dirs = []
    if import_stack:
        dirs.append(import_stack[-1][1])
    elif program_dir:
        dirs.append(program_dir)
    if program_dir and program_dir not in dirs:
        dirs.append(program_dir)
    dirs.append(os.path.join(stuch_home(), "libs"))
    for item in os.environ.get("STUCH_PATH", "").split(os.pathsep):
        if item and item not in dirs:
            dirs.append(item)
    return dirs


def find_file(name, suffixes):
    names = [name] if name.endswith(suffixes) else [name + s for s in suffixes]
    for folder in lib_dirs():
        for item in names:
            target = os.path.join(folder, item)
            if os.path.isfile(target):
                return os.path.abspath(target)
    return None


def clean_line(line):
    pos = line.find("^")
    if pos != -1:
        line = line[:pos]
    return line.strip()


def checkcode(code: str):
    for ch in code:
        if ord(ch) < 32 and ch not in "\n\t\r":
            CodeError(f"Invalid control character: {repr(ch)}", "checkcode").throw()


def scan_lines(raws, base):
    opened = []
    for offset, raw in enumerate(raws):
        idx = base + offset
        text = clean_line(raw)
        if not text:
            continue
        parts = text.split()
        head = parts[0]
        if head in ("startstamp", "onlystamp"):
            if len(parts) < 2:
                StampError(f"{head} requires a name", "scan_lines").throw()
            name = parts[1]
            if name in stamp_line:
                StampError(f'Stamp "{name}" is already defined', "scan_lines").throw()
            stamp_line[name] = idx + 1
            block_name[idx] = name
            opened.append(idx)
        elif head == "endstamp":
            if not opened:
                StampError("endstamp without startstamp", "scan_lines").throw()
            start = opened.pop()
            block_end[start] = idx
            end_owner[idx] = start
    if opened:
        StampError(f'Missing endstamp for stamp "{block_name[opened[-1]]}"', "scan_lines").throw()


def load_code(code: str):
    checkcode(code)
    raws = code.splitlines()
    base = len(lines)
    lines.extend(raws)
    scan_lines(raws, base)
    return base


def goto_stamp(name, loc, kind="call"):
    global current_line
    if name not in stamp_line:
        StampError(f'Stamp "{name}" does not exist', loc).throw()
    target = stamp_line[name]
    if kind == "cond" and frames and frames[-1][1] == name:
        current_line = target
        return
    frames.append([kind, name, current_line])
    current_line = target


def sym_import(args):
    global current_line
    if not args:
        LibError("import requires a library name", "Symbol.import").throw()
    name = args[0]
    stem = os.path.basename(name)
    if stem.endswith(".shk"):
        stem = stem[:-4]
    for item in import_stack:
        if item[0] == stem:
            chain = " -> ".join([step[0] for step in import_stack] + [stem])
            LibError(f'Circular import detected: {chain}', "Symbol.import").throw()
    if stem in imported:
        return
    target = find_file(stem, (".shk",))
    if not target:
        LibError(
            f'Library "{stem}" not found, searched: {", ".join(lib_dirs())}',
            "Symbol.import"
        ).throw()
    with open(target, "r", encoding="utf-8") as f:
        code = f.read()
    imported.add(stem)
    base = load_code(code)
    lines.append("__libend__")
    import_stack.append([stem, os.path.dirname(target)])
    frames.append(["<lib>", current_line])
    current_line = base


def sym_end(args):
    global halted
    halted = True


def sym_libend(args):
    global current_line
    if import_stack:
        import_stack.pop()
    if not frames:
        CodeError("Library returned without a caller", "Symbol.libend").throw()
    _, ret = frames.pop()
    current_line = ret


def apply_reg(reg):
    if not isinstance(reg, dict):
        LibError("getReg() must return a dict", "Symbol.usepylib").throw()
    for name in reg.get("characters", {}):
        ctype, value = reg["characters"][name]
        if ctype not in characters_func:
            LibError(f'Unknown Character type in library: "{ctype}"', "Symbol.usepylib").throw()
        if name in characters_index:
            continue
        define_newCPT(characters_func[ctype], name, value)
    conditions = reg.get("conditions", {})
    for name in reg.get("tasks", {}):
        register_task(name, reg["tasks"][name], name in conditions or name in condition_tasks)
    for name in reg.get("syms", {}):
        syms[name] = reg["syms"][name]


def sym_usepylib(args):
    if not args:
        LibError("usepylib requires a library name", "Symbol.usepylib").throw()
    for name in args:
        stem = name[:-3] if name.endswith(".py") else name
        target = find_file(stem, (".py",))
        if not target:
            LibError(
                f'pylib "{stem}" not found, searched: {", ".join(lib_dirs())}',
                "Symbol.usepylib"
            ).throw()
        spec = importlib.util.spec_from_file_location(stem, target)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[stem] = mod
        spec.loader.exec_module(mod)
        if not hasattr(mod, "getReg"):
            LibError(f'pylib "{stem}" missing getReg()', "Symbol.usepylib").throw()
        apply_reg(mod.getReg())


def split_cmd(text, loc):
    try:
        return shlex.split(text, posix=(os.name != "nt"))
    except ValueError as err:
        CodeError(f"Invalid command line: {err}", loc).throw()


def run_process(argv, use_shell, loc):
    global current_cmd
    if not argv:
        CodeError(f"{loc} requires a command", loc).throw()
    current_cmd = argv
    try:
        res = sp.run(
            argv,
            shell=use_shell,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=CMD_TIMEOUT,
        )
    except FileNotFoundError:
        LibError(f'Command not found: "{argv[0]}"', loc).throw()
    except sp.TimeoutExpired:
        LibError(f"Command timed out after {CMD_TIMEOUT} seconds", loc).throw()
    except OSError as err:
        LibError(f"Failed to run command: {err}", loc).throw()
    getCPT("shellout").value = res.stdout.rstrip("\r\n")
    getCPT("shellerr").value = res.stderr.rstrip("\r\n")
    getCPT("shellcode").value = res.returncode
    return res.returncode


def sym_sysrun(args):
    run_process(split_cmd(current_tail, "sysrun"), False, "Symbol.sysrun")


def sym_sysshell(args):
    text = current_tail
    if not text:
        CodeError("sysshell requires a command", "Symbol.sysshell").throw()
    run_process(text, True, "Symbol.sysshell")


def sym_exit(args):
    if not args:
        sys.exit(0)
    code = mg_int(args[0])
    sys.exit(code)


characters = {
    "int": {},
    "str": {},
    "list": {},
    "map": {},
}

characters_index = {}

characters_func = {
    "str": StrCharacter,
    "int": IntCharacter,
    "list": ListCharacter,
    "map": MapCharacter,
}

tasks = {}

tasks_func = {
    "intro": intro,
    "set": cset,
    "add": add,
    "drop": drop,
    "mtpy": mtpy,
    "dvsn": dvsn,
    "mdls": mdls,
    "apnd": apnd,
    "dlnd": dlnd,
    "istl": istl,
    "get": get,
    "setm": setmap,
    "dlmp": dlmp,
    "size": size,
    "bigr": bigr,
    "smlr": smlr,
    "eqal": eqal,
}

condition_tasks = ("bigr", "smlr", "eqal")

syms = {
    "create": sym_create,
    "run": sym_run,
    "ready": sym_ready,
    "switch": sym_switch,
    "go": sym_go,
    "startstamp": sym_startstamp,
    "onlystamp": sym_onlystamp,
    "endstamp": sym_endstamp,
    "backstamp": sym_backstamp,
    "ifstamp": sym_ifstamp,
    "ret": sym_ret,
    "clrtsk": sym_clrtsk,
    "import": sym_import,
    "usepylib": sym_usepylib,
    "sysrun": sym_sysrun,
    "sysshell": sym_sysshell,
    "exit": sym_exit,
    "__libend__": sym_libend,
    "__end__": sym_end,
}

lines = []
halted = False
stamp_line = {}
block_end = {}
block_name = {}
end_owner = {}
frames = []
imported = set()
import_stack = []
current_line = 0
current_src = 0
current_tail = ""
current_cmd = []
steps = 0
program_dir = ""
current_character = None


def register_task(name, func, is_condition=False):
    tasks_func[name] = func
    tasks[name] = Task(func, is_condition)


def register_sym(name, func):
    syms[name] = func


def register_character(ctype, name, value):
    return define_newCPT(characters_func[ctype], name, value, True)


def store(value, ctype=None):
    if ctype and current_character.gettype() != ctype:
        CharacterError(
            f"Current Character is Character.{current_character.gettype()}, not Character.{ctype}",
            "store"
        ).throw()
    current_character.value = value


def unquote(text):
    return mg_str(text.strip())


def work_dir():
    if program_dir:
        return program_dir
    return os.path.dirname(os.path.abspath(sys.argv[0])) if sys.argv else os.getcwd()


sys.modules.setdefault("stuch", sys.modules[__name__])


def run(text):
    global current_tail
    text = text.strip()
    if not text:
        return
    pos = text.find(" ")
    if pos == -1:
        code, tail, args = text, "", []
    else:
        code = text[:pos]
        tail = text[pos + 1:].strip()
        args = text.split()[1:]
    current_tail = tail
    if code not in syms:
        CodeError(f'Invalid symbol: "{code}"', "running").throw()
    syms[code](args)


def runlines():
    global current_line, current_src, steps
    while current_line < len(lines) and not halted:
        steps += 1
        if steps > MAX_STEPS:
            CodeError(
                f"Step limit reached ({MAX_STEPS}), the program may be looping forever",
                "runlines"
            ).throw()
        current_src = current_line
        raw = lines[current_line]
        current_line += 1
        text = clean_line(raw)
        if not text:
            continue
        run(text)


def reset():
    global lines, stamp_line, block_end, block_name, end_owner, frames
    global imported, import_stack, current_line, current_src, current_tail
    global steps, program_dir, current_character
    lines = []
    stamp_line = {}
    block_end = {}
    block_name = {}
    end_owner = {}
    frames = []
    imported = set()
    import_stack = []
    current_line = 0
    current_src = 0
    current_tail = ""
    steps = 0
    program_dir = ""
    characters["int"].clear()
    characters["str"].clear()
    characters["list"].clear()
    characters["map"].clear()
    characters_index.clear()
    tasks.clear()
    current_character = define_newCPT(StrCharacter, "lang", f"StuchkutV{__version__}", True)
    define_newCPT(StrCharacter, "shellout", "")
    define_newCPT(StrCharacter, "shellerr", "")
    define_newCPT(IntCharacter, "shellcode", 0)
    define_newCPT(StrCharacter, "pyexe", sys.executable or "python")


def run_code(code, base_dir=""):
    global program_dir
    program_dir = os.path.abspath(base_dir) if base_dir else ""
    if import_stack:
        import_stack.clear()
    load_code(code)
    lines.append("__end__")
    runlines()


def run_file(filepath):
    target = os.path.abspath(filepath)
    with open(target, "r", encoding="utf-8") as f:
        code = f.read()
    run_code(code, os.path.dirname(target))


if __name__ == "__main__":
    reset()
    if len(sys.argv) < 2:
        print("用法：\n    python stuch.py <filepath>")
        sys.exit(1)
    source = sys.argv[1]
    if not os.path.exists(source):
        print(f"Error: File '{source}' not found.")
        sys.exit(1)
    run_file(source)
