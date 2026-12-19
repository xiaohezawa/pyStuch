# Stuchkut（stuch）

> 一个用 Python 写的、行式（line-oriented）的小语言解释器。每行一条命令，变量靠 `switch` 指定，函数靠 stamp 拼。

当前版本：**1.0.1** · 需要 **Python 3.10+** · 无第三方依赖

内置函数逐个说明见 [BUILTINS.md](BUILTINS.md)。

## 安装与运行

```bash
git clone https://github.com/xiaohezawa/pyStuch.git
cd pyStuch
python stuch.py examples/01_loop_sum.shk
```

- 入口就是 `stuch.py`，`python stuch.py <文件.shk>` 运行。
- 正常结束退出码 0；报错打印原因并以 255 退出。
- 直接 `python stuch.py` 不带参数会打印用法。
- 用 VS Code 的话，`.vscode/launch.json` 已经配好，打开 `.shk` 按 F5 直接跑。

可选环境变量：

| 变量 | 默认 | 作用 |
| --- | --- | --- |
| `STUCH_MAX_STEPS` | `20000000` | 单次运行允许执行的代码行数，兜死循环 |
| `STUCH_CMD_TIMEOUT` | `30` | `sysrun` / `sysshell` 的超时秒数 |
| `STUCH_PATH` | 空 | 额外的库搜索目录，多个用路径分隔符隔开 |
| `STUCH_NET_TIMEOUT` | `15` | 网络库的请求超时秒数 |

## 第一个程序

```shk
create Character.str greet
create Task.set SET
create Task.intro SHOW

switch greet
ready SET
go SET str "Hello stuch"
run SET

ready SHOW
run SHOW
```

输出：

```
Hello stuch
```

三件事都在这几行里：`create` 造东西，`switch` 指定「当前变量」，`ready` / `go` 给任务塞参数，`run` 执行。

## 核心概念

只有三样东西：

- **Character**：变量。类型有 `Character.str`、`Character.int`、`Character.list`、`Character.map`。旧的 `Chapter.xxx` 写法仍然能用。
- **Task**：一堆内置小函数（`set`、`add`、`get`、`size`…），用 `create Task.<任务名> <你的名字>` 实例化，实例之间互相独立。
- **Symbol**：语言关键字（`create`、`switch`、`backstamp`…），每行开头那一个词。

一个程序同一时刻只有**一个当前变量**。`set`、`add`、`get`、`size` 这类任务都写进它；`switch` 换它。递归时尤其注意：被调用的 stamp 会改当前变量，回到调用点后要自己 `switch` 回来。

## 语法速查

### 一行 = 一条命令

```shk
create Character.int n        ^ 这一行是注释
switch n                      ^ 行尾也能写注释
```

`^` 之后全是注释。一行以第一个空格切成「命令 + 参数」，所以参数里的空格要用引号包起来（`go SET str "Hello stuch"`）。

### 变量

```shk
create Character.int count
create Character.list stack
create Character.map conf
switch count
```

### 任务：ready / go / run

`ready` 把当前变量作为任务的**第一个**参数，`go` 按类型追加字面量或别的变量，`run` 执行。

```shk
create Character.int total
create Task.set SET
create Task.add ADD

switch total
go SET int 0
run SET

ready ADD
go ADD int 5
run ADD

create Task.intro SHOW
ready SHOW
run SHOW
```

输出 `5`。

`go` 的写法是 `go <任务> <类型> <值>`，类型取 `str` / `int` / `list` / `map`；值写成别的变量名时直接引用那个变量，比如 `go ADD str other` 传的是 `other` 的值。

参数用完会被清空，所以循环里不用担心叠加；想提前清就 `clrtsk 任务名`。

### stamp：代码块和函数

```shk
onlystamp NAME
    ...      ^ 块内容
endstamp
```

- `onlystamp`：只定义，不执行（当函数用）。
- `startstamp`：定义并**立刻往下执行**（当循环体用）。
- `backstamp NAME`：调用它，跑完 `endstamp` 回到调用处。
- `ifstamp <条件任务> NAME`：条件成立就跳过去。
- `ret`：在 `backstamp` 调起来的 stamp 里提前返回。

循环就这么写：

```shk
create Character.int i
create Character.int sum
create Task.intro SHOW
create Task.set SET
create Task.add ADD
create Task.smlr LESS

switch i
go SET int 1
run SET
switch sum
go SET int 0
run SET

startstamp LOOP
    clrtsk ADD
    clrtsk LESS
    switch sum
    ready ADD
    go ADD str i
    run ADD
    switch i
    ready ADD
    go ADD int 1
    run ADD
    ready LESS
    go LESS int 11
    ifstamp LESS LOOP
endstamp

switch sum
ready SHOW
run SHOW
```

输出 `55`（1 加到 10）。循环是迭代执行的，两万次也不会爆栈（`tests/01_loop_20000.shk` 就在测这个）。

### 条件任务

`bigr`（大于）、`smlr`（小于）、`eqal`（等于）是条件任务，只能配 `ifstamp` 用，不能 `run`。

## 命令一览

### 关键字

| 命令 | 说明 |
| --- | --- |
| `create <类型> <名字>` | 造变量或任务，如 `create Character.int n`、`create Task.add ADD` |
| `switch <变量>` | 切换当前变量 |
| `ready <任务>` | 把当前变量塞进任务参数 |
| `go <任务> <类型> <值>` | 追加参数 |
| `run <任务>` | 执行任务 |
| `clrtsk <任务>` | 清空任务参数 |
| `startstamp` / `onlystamp` / `endstamp` | 定义代码块 |
| `backstamp` / `ifstamp` / `ret` | 调用、条件跳转、返回 |
| `import <库>` | 导入 stuch 写的库 |
| `usepylib <库>` | 导入 Python 写的扩展库 |
| `sysrun` / `sysshell` | 调系统命令 |
| `exit [code]` | 退出 |

### 任务

| 任务 | 作用 |
| --- | --- |
| `intro` | 打印变量的值 |
| `set` | 赋值（按当前变量类型校验） |
| `add` / `drop` / `mtpy` / `dvsn` / `mdls` | 加减乘整除取余，结果写进当前变量 |
| `apnd` / `dlnd` / `istl` | 列表追加 / 弹尾 / 插入 |
| `get` | 取列表（支持负索引）或 map 的值到当前变量 |
| `setm` / `dlmp` | 写 map / 删元素或键 |
| `size` | 长度（list / map / str）写进当前变量 |
| `bigr` / `smlr` / `eqal` | 条件任务 |

细节和报错格式在 [BUILTINS.md](BUILTINS.md)。

## 调用系统命令

```shk
create Task.intro SHOW

sysshell echo hello
switch shellout
ready SHOW
run SHOW

switch shellcode
ready SHOW
run SHOW
```

结果放在三个内建变量里：`shellout`（标准输出）、`shellerr`（标准错误）、`shellcode`（退出码，int）。行尾换行会去掉。

- `sysrun <命令>`：不经过 shell，直接执行程序，参数自己带引号，例如 `sysrun git status`。跨平台最稳。
- `sysshell <命令>`：交给系统 shell，能用管道和重定向。Windows 走 `cmd /c`，Linux/macOS 走 `/bin/sh`，所以 `&&`、`|` 可用但要在脑子里分清平台差异。

找不到命令会直接报错退出，不会静默。

## 扩展库

两种库，查找位置一样：**当前程序所在目录** → **当前库所在目录** → **`stuch.py` 同级的 `libs/`** → `STUCH_PATH` 里的目录。

### 一、stuch 写的库（`import`）

库就是一个普通 `.shk` 文件，但只写定义，结尾不留会执行的东西：

```shk
^ stuch 库：给外部程序复用的循环块和辅助 Character

create Character.int seq_i
create Character.int seq_end
create Character.int seq_step
create Task.intro seq_show
create Task.set seq_set
create Task.add seq_add
create Task.smlr seq_less

switch seq_step
go seq_set int 1
run seq_set

onlystamp SEQ_STEP
    clrtsk seq_add
    clrtsk seq_less
    switch seq_i
    ready seq_add
    go seq_add str seq_step
    run seq_add
    ready seq_show
    run seq_show
    ready seq_less
    go seq_less str seq_end
    ifstamp seq_less SEQ_STEP
endstamp
```

导入之后里面的变量和 stamp 都能直接用：

```shk
import seqx

create Task.set SET

switch seq_end
go SET int 5
run SET

backstamp SEQ_STEP
```

输出 `1 2 3 4 5`（`seq_end` 设成 5）。

规则：

- 用 `onlystamp` 写库里的函数，`import` 时不会执行块内代码。
- 库里可以再 `import` 别的库（`libs/tabx.shk` 里就 `import seqx`），嵌套多少层都行。
- 循环导入会被拦住，报 `Circular import detected: a -> b -> a`，不会死循环。
- 重复 `import` 同一个库只生效一次。
- 库里的顶层代码（`create`、初始化赋值）在 `import` 的那一刻执行一次。
- 找不到库报 `Library "x" not found, searched: <搜过的目录>`。

### 二、Python 写的库（`usepylib`）

需要 Python 能力的库（窗口、网络、文件）直接写 `.py`，模块里给一个 `getReg()`：

```python
^ libs/xxx.py 的结构
def getReg():
    return {
        "syms": {"mycmd": lambda args: ...},
        "tasks": {"mytask": lambda args: ...},
        "conditions": {"mycond"},
        "chapters": {"myvar": ("str", "初始值")},
    }
```

四个键都可不写。`chapters` 的格式是 `{变量名: (类型名, 初始值)}`，类型名取 `str` / `int` / `list` / `map`。在 stuch 里这样用：

```shk
usepylib fileio
```

库里的函数可以直接 `import stuch`，用 `stuch.getCPT()` 读变量、`stuch.store()` 写当前变量、`stuch.work_dir()` 拿程序目录、`stuch.CharacterError(...).throw()` 抛和解释器一致的错误。

`sys.argv` 之类用法不保证；库最好只依赖 `getReg()` 和上面的 `stuch.*` 接口。

### 自带的三个基准库

| 库 | 命令 | 说明 |
| --- | --- | --- |
| `fileio` | `fread` `flines` `fsize` `fexists` `fdir` `fwrite` `fappend` `fmkdir` `fmove` `fdelete` | 文本读写、追加、列目录、存在判断、改名、删除，路径相对程序目录 |
| `netlib` | `netget` `netpost` | HTTP 请求，正文写进当前变量，状态码在 `netstatus`，错误信息在 `neterror` |
| `winio` | `winopen` `wintitle` `winbg` `wincolor` `winrect` `wintext` `winline` `winclear` `winshow` `winkey` `winwait` `winclose` | tkinter 画布：开窗、上色、画矩形/线/文字、取按键、关闭。没有图形环境时自动进入无头模式，命令照跑不报错 |

## 示例

`examples/` 下每个都能直接跑：

| 文件 | 内容 | 怎么跑 |
| --- | --- | --- |
| `01_loop_sum.shk` | 循环累加 1 到 10 | `python stuch.py examples/01_loop_sum.shk` |
| `02_fib.shk` | 用 stamp 递归算 fib(20) | `python stuch.py examples/02_fib.shk` |
| `03_files.shk` | 文件 IO 库：写、追加、读、列目录、删 | `python stuch.py examples/03_files.shk` |
| `04_http.shk` | 网络库：一次 GET、一次 POST | `python stuch.py examples/04_http.shk` |
| `05_window.shk` | 窗口库：开窗画图（无图形环境自动无头） | `python stuch.py examples/05_window.shk` |
| `06_syscmd.shk` | 调系统命令并看退出码 | `python stuch.py examples/06_syscmd.shk` |
| `07_import_lib.shk` | 导入 `libs/` 里的库和同目录的库 | `python stuch.py examples/07_import_lib.shk` |
| `_local_util.shk` | 同目录库的示例，被 `07` 导入 | 被导入用，不需要单独跑 |

## 测试

```bash
python tests/run_tests.py
```

跑 `tests/` 下的回归用例（含 `test.shk`、`fibotest.shk`）加上 `examples/` 全部示例，逐条比对输出，最后打印失败数。

## 已知限制

- 没有表达式层：`add` 之类都是「写进当前变量」，不能 `a + b` 当参数嵌套。复杂运算要分几行。
- 没有作用域：所有变量和任务都是全局的，库导入进来就进全局名字空间。
- 只有一个当前变量：stamp 内部改过它之后，`ret` 回到调用点要自己 `switch` 回来。
- 任务参数是逐个 `go` 进去的，参数个数错、类型错都在运行到那一行时才发现。
- 字符串只有 `str` 类型，没有内建的拼接/切片任务，需要就自己用库补。
- `go` 的字面量按空格切，含空格的字符串要加引号；列表/映射字面量是 `[a,b]`、`{k:v}` 这种简化格式，元素都是字符串。
- 条件任务（`bigr` 等）只比较 int。
- 递归深度受 `STUCH_MAX_STEPS` 限制，太深的递归会先撞步数上限。
- 错误信息统一走标准输出（方便手机端看日志），不是 stderr。

## 1.0.1 变更

- 修了循环跑约 249 次就 `RecursionError` 的问题：主循环改成迭代。
- 修了 `backstamp` 返回时计数被加两次的问题。
- 修了 `dvsn` 除零判断失效、直接崩栈的问题，现在报 `Division by zero`。
- 修了 `ifstamp` 会把条件任务重复执行一次的问题，以及 `apnd` / `get` / `setm` 拿到字面量时报 `'list' object has no attribute 'value'` 的问题。
- `chapter` 系命名统一为 `Character`（`Chapter.xxx` 仍兼容）。
- 新增：`sysrun` / `sysshell` 调系统命令、`import` stuch 库、`usepylib` Python 扩展库、`fileio` / `netlib` / `winio` 三个基准库、`size` 任务、`ret`。
- 新增 `BUILTINS.md`、`examples/`、`tests/`。
