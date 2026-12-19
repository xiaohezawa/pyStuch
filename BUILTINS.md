# Stuchkut 内置函数说明

这份文档把 `stuch.py` 里用 Python 定义的函数全部列出来：名字、参数、返回值、作用、出错时什么样。

阅读约定：

- `Character` 指一个变量对象（`create Character.int x` 里的 `x`），下文简称「变量」。
- 「当前变量」指最近一次 `switch` 指向的那个变量，数学任务和 `set` 都写进它。
- 大多数错误不会抛 Python 异常，而是打印

  ```
  Exception at "<错误类名>", loc <位置> :
  <说明>
   (excepted at lineN)
   > <出错那行源码>
  The program terminated abnormally.
  ```

  然后 `sys.exit(-1)`（进程退出码 255）。文档里写「报错」都指这个流程。

---

## 一、启动与运行

### `env_num(name, default)`
- 参数：`name` 环境变量名，`default` 默认值（同时决定类型）。
- 返回：环境变量的值，转换成 `type(default)`；转换失败返回 `default`。
- 说明：给 `STUCH_MAX_STEPS`、`STUCH_CMD_TIMEOUT` 两个配置项用。

### `abnrm_exit()`
- 参数：无。返回：不返回。
- 说明：`sys.exit(-1)`，即退出码 255。所有 `throw()` 最后都走这里。

### `reset()`
- 参数：无。返回 `None`。
- 说明：清空全部运行时状态（源码行、stamp 表、帧栈、已导入库、步数、当前变量），并重新登记内建变量。只适合在进程内跑一段新程序前调用。

### `run_code(code, base_dir="")`
- 参数：`code` 完整源码字符串；`base_dir` 程序所在目录（相对路径的基准、库查找的起点）。
- 返回：`None`。
- 说明：加载源码、追加结束哨兵 `__end__`、进入主循环。

### `run_file(filepath)`
- 参数：`filepath` `.shk` 路径。
- 返回：`None`。
- 说明：读文件后调用 `run_code`，`base_dir` 用文件所在目录。

### `run(text)`
- 参数：`text` 去掉注释后的单行源码。
- 返回：`None`。
- 说明：把一行拆成「命令 + 参数」，查 `syms` 表分发。命令不存在就报 `CodeError: Invalid symbol: "xxx"`。

### `runlines()`
- 参数：无。返回：`None`。
- 说明：解释器主循环，单层 `while`，靠 `current_line` 跳转（1.0.1 起不再递归，一万次循环也不爆栈）。
- 出错：步数超过 `STUCH_MAX_STEPS`（默认 2000 万）报 `CodeError: Step limit reached (...)`，用来兜住死循环。

### `load_code(code)`
- 参数：`code` 源码。返回：这段代码在全局 `lines` 里的起始行号 `base`。
- 说明：追加源码行并做 stamp 预扫描。`import` 进来的库也是这样拼到 `lines` 末尾的。

### `scan_lines(raws, base)`
- 参数：`raws` 原始行列表，`base` 起始偏移。返回：`None`。
- 说明：预扫描 `startstamp` / `onlystamp` / `endstamp`，建立 `stamp_line`（stamp 名 → 首行）、`block_end`（起始行 → endstamp 行）、`end_owner`（endstamp 行 → 起始行）三张表。
- 出错：重名 stamp 报 `StampError: Stamp "x" is already defined`；`endstamp` 没有对应开头报 `StampError: endstamp without startstamp`；文件结束还有没闭合的 stamp 报 `StampError: Missing endstamp for stamp "x"`。

### `checkcode(code)`
- 参数：`code` 源码。返回：`None`。
- 说明：拦截除 `\n \t \r` 以外的控制字符（粘贴进来的奇怪字符）。
- 出错：`CodeError: Invalid control character: ...`。

### `clean_line(line)`
- 参数：一行原始文本。返回：去掉 `^` 之后内容并 `strip()` 的字符串。
- 说明：`^` 就是行注释符，整行注释和行尾注释都能处理。

### `goto_stamp(name, loc, kind="call")`
- 参数：`name` stamp 名；`loc` 出错时报告的位置；`kind` 为 `"call"` 时压帧，`"cond"` 时若栈顶已经是同名帧则直接跳（尾跳转，不涨栈）。
- 返回：`None`。
- 出错：`StampError: Stamp "x" does not exist`。

---

## 二、值和类型工具

### `val_of(obj)`
- 参数：任意对象。返回：变量取其 `.value`，其他原样返回。

### `expect_type(ch, ctype)`
- 参数：`ch` 变量或原生值；`ctype` 取 `"int" / "str" / "list" / "map"`。返回：`None`。
- 说明：变量检查 `gettype()`，原生值检查 Python 类型。
- 出错：`CharacterError: Expected Character.int, got Character.str` 或 `Expected int, got str`。

### `definedCPT(cclass, name, value)`
- 参数：`cclass` Character 子类；`name` 变量名；`value` 初始值。返回：新建的 `Character` 实例。
- 说明：只造对象、不登记进全局表；会校验初始值类型。
- 出错：`cclass` 不是 `Character` 子类或恰好是 `Character` 本身、初始值类型不符，都报 `CharacterError`。

### `define_newCPT(cclass, name, value, return_value=False)`
- 参数：同上，`return_value` 为真时返回对象，否则返回 `0`。
- 返回：`Character` 实例或 `0`。
- 说明：`definedCPT` + 登记进 `characters` / `characters_index`。注意**不检查重名**，重名检查在 `create` 命令里。

### `getCPT(name)`
- 参数：`name` 变量名。返回：对应的 `Character`。
- 出错：`CharacterError: Character "x" does not exist`。

### `mg_str(value)`
- 参数：文本。返回：带首尾双引号的去掉引号，否则原样。
- 说明：`go t str "hi"` 里的 `"hi"` 就是它处理的。

### `mg_int(value)`
- 参数：文本。返回：`int`。出错：`CharacterError: Invalid integer format: "abc"`。

### `mg_list(value)`
- 参数：形如 `[a,b,c]` 的文本。返回：字符串列表。
- 出错：格式不对报 `CharacterError: Invalid list format, expected [a,b,c]`。

### `mg_map(value)`
- 参数：形如 `{k:v}` 的文本。返回：`dict`。
- 出错：格式不对或某段缺 `:` 报 `CharacterError: Invalid map format, expected {k:v}`。

### `need(args, count, name)`
- 参数：`args` 参数字符串列表；`count` 期望个数；`name` 报错时显示的命令名。返回：规整后的参数列表。
- 说明：允许「当前变量 + N 个参数」的写法（`ready` 自动把自己的变量塞在最前面，`need` 会把多余的那一个剥掉）。
- 出错：`CharacterError: xxx requires exactly N argument(s), got M`。

---

## 三、异常类

| 类 | 用途 |
| --- | --- |
| `StuchException` | 基类，`throw()` 打印统一格式错误并退出 255 |
| `CodeError` | 语法/结构错（符号不存在、参数个数不对、类型名不认识） |
| `CharacterError` | 变量相关错（不存在、类型不符、越界、除零） |
| `StampError` | stamp 相关错（重名、未闭合、不存在、`ret` 位置不对） |
| `LibError` | 库相关错（找不到库、缺 `getReg()`、循环导入、命令找不到） |
| `InpyStuchError` | 解释器自身出问题（比如给 `Task` 传了不可调用的东西），额外打印 Python 栈 |

- `getinfo()` → 返回错误说明字符串。
- `throw()` → 打印 + 退出。`InpyStuchError.throw()` 会先打印 traceback 再走同一套。

---

## 四、Character 类型

### `Character(name, ctype="null")`
- 属性：`name` 名字、`ctype` 类型名、`value` 值。
- `__str__()` → `str(value)`；`__int__()` → `int(value)`。
- `getname()` → 名字；`gettype()` → 类型名。
- `define(value)` → 返回 `(0, "Success")` 或 `(-1, 错误说明)`，校验 `pylike()` 类型后写入。
- `pylike()` → 该类允许的 Python 类型，基类返回 `object`。

### 四个具体类型

| 类 | 类型名 | 初始值 | `pylike()` |
| --- | --- | --- | --- |
| `StrCharacter` | `str` | `""` | `str` |
| `IntCharacter` | `int` | `0` | `int` |
| `ListCharacter` | `list` | `[]` | `list` |
| `MapCharacter` | `map` | `{}` | `dict` |

### `register_character(ctype, name, value)`
- 参数：`ctype` 类型名，`name` 变量名，`value` 初始值。返回：新建的 `Character`。
- 说明：给 Python 扩展库批量登记变量用，已存在同名变量会被覆盖。

---

## 五、任务（Task）

### `Task(func, is_condition=False)`
- `add(arg)` → 追加一个参数。
- `resolved()` → 返回解析后的参数列表：字符串若是变量名就换成那个变量对象。
- `run()` → 执行；条件任务返回 `bool`，普通任务返回 `None`，执行完自动清空参数。
- `clear()` → 清空参数。

### `register_task(name, func, is_condition=False)`
- 返回 `None`。登记一个新的任务类型（同时创建一个同名任务实例），供 `create Task.xxx` 之外的场景使用。

### `register_sym(name, func)`
- 返回 `None`。登记一条新的顶层命令，`func(args)` 里的 `args` 是参数列表。

### 任务函数一览

所有任务函数签名都是 `func(args) -> None`，除了三个条件任务返回 `bool`。

| 函数 | 任务名 | 参数 | 作用 | 出错 |
| --- | --- | --- | --- | --- |
| `intro` | `intro` | 1 个变量 | 打印它的值 | 传的不是变量 |
| `cset` | `set` | 1 个值 | 写进当前变量，按当前变量类型校验 | 类型不符 |
| `add` | `add` | 2 个 int（可省 1 个 = 当前变量） | 当前变量 = a + b | 非 int |
| `drop` | `drop` | 同上 | 当前变量 = a - b | 非 int |
| `mtpy` | `mtpy` | 同上 | 当前变量 = a * b | 非 int |
| `dvsn` | `dvsn` | 同上 | 当前变量 = a // b（整除） | `Division by zero` |
| `mdls` | `mdls` | 同上 | 当前变量 = a % b | `Division by zero` |
| `apnd` | `apnd` | 1 个 list + 1 个值 | 往列表尾追加 | 不是 list |
| `dlnd` | `dlnd` | 1 个 list | 弹掉末尾一个 | 空列表 `dlnd on an empty list` |
| `istl` | `istl` | 1 个 list + 位置 + 值 | 指定位置插入，位置可为 `len` | 越界 |
| `get` | `get` | 容器 + 键 | 取 list（支持负索引）或 map 的值，写进当前变量 | 越界 / 键不存在 / 类型不支持 |
| `setmap` | `setm` | map + 键 + 值 | 写 map | 不是 map、键不是 str |
| `dlmp` | `dlmp` | 容器 + 键 | 删 list 元素或 map 键 | 越界 / 键不存在 |
| `size` | `size` | 1 个变量 | 长度写进当前变量，支持 list / map / str | 不支持的类型 |
| `bigr` | `bigr` | 2 个 int | **条件任务**：a > b | 非 int |
| `smlr` | `smlr` | 2 个 int | **条件任务**：a < b | 非 int |
| `eqal` | `eqal` | 2 个 int | **条件任务**：a == b | 非 int |

---

## 六、顶层命令（`syms`）

| 函数 | 命令 | 作用 | 出错 |
| --- | --- | --- | --- |
| `sym_create` | `create <type> <name>` | 建变量或任务。`Character.str/int/list/map`，旧的 `Chapter.xxx` 也认；`Task.<任务名>` | 类型不认识、变量重名、参数个数不对 |
| `sym_run` | `run <task>` | 执行任务 | 任务不存在、条件任务不能 `run` |
| `sym_ready` | `ready <task>` | 把当前变量塞成任务的第一个参数 | 任务不存在 |
| `sym_switch` | `switch <变量>` | 切换当前变量 | 变量不存在 |
| `sym_go` | `go <task> <type> <value>` | 给任务加参数。`value` 若是变量名则直接引用变量；否则按 `str/int/list/map` 解析字面量 | 任务不存在、类型名不认识、字面量格式错 |
| `sym_startstamp` | `startstamp <名字>` | 定义 stamp 并**顺势执行**它的代码块 | 未注册（说明缺 `endstamp`） |
| `sym_onlystamp` | `onlystamp <名字>` | 只定义不执行，跳到 `endstamp` 之后 | 没有对应 `endstamp` |
| `sym_endstamp` | `endstamp` | 块的结束：有帧就回到调用点 | 没有对应的 `startstamp` |
| `sym_backstamp` | `backstamp <名字>` | 直接调用 stamp（压一帧） | stamp 不存在 |
| `sym_ifstamp` | `ifstamp <条件任务> <名字>` | 条件成立就跳到 stamp | 任务不存在、不是条件任务 |
| `sym_ret` | `ret` | 从被调用的 stamp 里返回 | 不在调用里用 → `ret can only be used inside a called stamp` |
| `sym_clrtsk` | `clrtsk <task>` | 清空任务参数 | 任务不存在 |
| `sym_import` | `import <库名>` | 导入 stuch 写的库（`.shk`），见第七节 | 找不到库、循环导入 |
| `sym_usepylib` | `usepylib <库名>` | 导入 Python 写的扩展库（`.py`），可一次写多个 | 找不到库、缺 `getReg()` |
| `sym_sysrun` | `sysrun <命令>` | 直接执行程序（不经 shell），结果进 `shellout` / `shellerr` / `shellcode` | 命令不存在、超时、启动失败 |
| `sym_sysshell` | `sysshell <命令>` | 交给系统 shell 执行（支持管道、重定向），结果同上 | 命令为空、超时 |
| `sym_exit` | `exit [code]` | 结束程序，默认 0 | —— |

### 系统命令相关

- `split_cmd(text, loc)` → 用 `shlex` 拆命令（Windows 走非 POSIX 规则）。引号不配对报 `CodeError: Invalid command line: ...`。
- `run_process(argv, use_shell, loc)` → 跑进程，写三个内建变量，返回退出码。
  - 超时上限 `STUCH_CMD_TIMEOUT`，默认 30 秒，超时报 `LibError: Command timed out after N seconds`。
  - `sysrun` 找不到可执行文件报 `LibError: Command not found: "xxx"`。
  - `shellout` / `shellerr` 会去掉行尾换行；`shellcode` 是整数退出码。
- 内建变量 `pyexe` 保存当前 Python 解释器路径，方便 `sysrun` 直接调 Python。

---

## 七、库系统

### `sym_import(args)`
- 参数：库名（`.shk` 可省略）。
- 说明：按顺序在**当前程序所在目录**、**当前库所在目录**、**解释器目录下的 `libs/`**、`STUCH_PATH` 环境变量里的目录中找 `<名字>.shk`。
- 已导入过的直接跳过；导入栈里出现过同名库则报：

  ```
  Circular import detected: a -> b -> a
  ```

- 找不到报：`Library "x" not found, searched: <目录列表>`。
- 导入的库代码直接拼进源码行数组，执行完后靠 `__libend__` 回到 `import` 的下一行。因此库里的 `create`、`onlystamp`、`import` 都会生效，库内定义的 stamp 外部可以直接 `backstamp` / `ifstamp` 调用。

### `sym_libend(args)`
- 内部命令 `__libend__`：弹出库调用帧，回到 `import` 的下一行。

### `sym_end(args)`
- 内部命令 `__end__`：主程序末尾哨兵，置 `halted = True`，防止主程序顺着执行到后面拼进来的库代码。

### `sym_usepylib(args)`
- 参数：一个或多个 Python 库名（可省略 `.py`）。
- 说明：按同样的路径规则找 `.py`，动态加载模块，调用它的 `getReg()`：
  - `syms`：`{命令名: 处理函数}`
  - `tasks`：`{任务名: 处理函数}`
  - `conditions`：哪些任务算条件任务
  - `chapters`：`{变量名: (类型名, 初始值)}`
- 找不到报 `pylib "x" not found, searched: ...`；没写 `getReg()` 报 `pylib "x" missing getReg()`。

### `apply_reg(reg)`
- 参数：`getReg()` 返回的字典。返回 `None`。
- 说明：把上面四类内容登记进解释器；同名变量已存在时跳过（不覆盖）。
- 出错：`getReg()` 不返回 dict 报 `LibError: getReg() must return a dict`；类型名不认识报 `Unknown Character type in library`。

### `lib_dirs()` / `find_file(name, suffixes)` / `stuch_home()`
- `lib_dirs()` → 按优先级返回要搜索的目录列表（库目录 → 程序目录 → `解释器目录/libs` → `STUCH_PATH`）。
- `find_file(name, suffixes)` → 在 `lib_dirs()` 里找第一个命中，返回绝对路径或 `None`。
- `stuch_home()` → 解释器 `stuch.py` 所在目录。

### 给 Python 扩展库用的便捷函数

| 函数 | 作用 |
| --- | --- |
| `store(value, ctype=None)` | 写进当前变量；给了 `ctype` 就先校验类型 |
| `unquote(text)` | 去掉首尾引号并 `strip()`，处理库命令的裸参数 |
| `work_dir()` | 程序目录（没有就用解释器目录 / 当前目录），库里的相对路径都该基于它 |
| `getCPT(name)` | 取变量对象，例如 `getCPT("shellout")` |
| `register_task` / `register_sym` / `register_character` | 手动登记任务 / 命令 / 变量 |
| `CharacterError` 等异常 | 出错时 `CharacterError("说明", "库名").throw()`，输出格式与解释器一致 |
