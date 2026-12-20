# Stuchkut（stuch）

用 Python 写的行式（line-oriented）小语言解释器，当前版本 1.0.1，需要 Python 3.10+，无第三方依赖。每行一条命令，变量靠 `switch` 指定，函数用 stamp 拼。内置函数逐个说明见 [BUILTINS.md](BUILTINS.md)。

## 安装与运行

```bash
git clone https://github.com/xiaohezawa/pyStuch.git
cd pyStuch
python stuch.py examples/01_loop_sum.shk
```

- `python stuch.py <文件.shk>` 运行；正常结束退出码 0，报错打印原因并以 255 退出；不带参数打印用法。
- 用 VS Code 打开 `.shk` 按 F5 直接跑（`.vscode/launch.json` 已配好）。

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

输出 `Hello stuch`：`create` 造东西，`switch` 指定当前变量，`ready` / `go` 给任务塞参数，`run` 执行。

## 核心概念

- **Character**：变量，类型有 `Character.str` / `int` / `list` / `map`，旧的 `Chapter.xxx` 写法仍可用。
- **Task**：内置小函数（`set`、`add`、`get`、`size`…），用 `create Task.<任务名> <你的名字>` 实例化，实例之间互相独立。
- **Symbol**：语言关键字（`create`、`switch`、`backstamp`…），即每行开头那个词。

同一时刻只有**一个当前变量**：`set`、`add`、`get`、`size` 都写到它上面，`switch` 换它。被 stamp 调起的代码会改当前变量，回到调用点要自己 `switch` 回来。

## 语法

`^` 之后全是注释，行尾也能写。每行按第一个空格切成「命令 + 参数」，含空格的参数要加引号。`ready` 把当前变量当任务的第一个参数，`go` 按类型追加字面量或别的变量，`run` 执行，例如：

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
```

`go` 的写法是 `go <任务> <类型> <值>`，类型取 `str` / `int` / `list` / `map`，值写另一个变量名即引用它。参数用完自动清空，想提前清用 `clrtsk 任务名`。

### stamp：代码块与函数

```shk
onlystamp NAME
    ...      ^ 块内容
endstamp
```

- `onlystamp` 只定义不执行（当函数用）；`startstamp` 定义并立刻往下执行（当循环体用）。
- `backstamp NAME` 调用它，跑完 `endstamp` 回到调用处；`ifstamp <条件任务> NAME` 条件成立就跳过去；`ret` 提前返回。

循环示例见 `examples/01_loop_sum.shk`，迭代执行，两万次也不爆栈。

## 命令与任务

| 命令 | 说明 |
| --- | --- |
| `create <类型> <名字>` | 造变量或任务，如 `create Character.int n`、`create Task.add ADD` |
| `switch <变量>` | 切换当前变量 |
| `ready` / `go` / `run` / `clrtsk` | 塞第一个参数 / 追加参数 / 执行 / 清空参数 |
| `startstamp` / `onlystamp` / `endstamp` | 定义代码块 |
| `backstamp` / `ifstamp` / `ret` | 调用 / 条件跳转 / 返回 |
| `import <库>` / `usepylib <库>` | 导入 stuch 库 / Python 扩展库 |
| `sysrun` / `sysshell` | 调系统命令 |
| `exit [code]` | 退出 |

- 值：`intro` 打印变量，`set` 赋值（按当前变量类型校验），`size` 把长度写进当前变量。
- 算术：`add` `drop` `mtpy` `dvsn` `mdls`，结果写进当前变量。
- 列表：`apnd` 追加、`dlnd` 弹尾、`istl` 插入、`get` 取元素（支持负索引）。
- map：`setm` 写、`dlmp` 删键或元素、`get` 取值。
- 条件：`bigr` 大于、`smlr` 小于、`eqal` 等于，只能配 `ifstamp`，不能 `run`。

细节和报错格式在 [BUILTINS.md](BUILTINS.md)。

## 调用系统命令

`sysrun <命令>` 不经过 shell 直接执行程序，参数自己带引号，跨平台最稳；`sysshell <命令>` 交给系统 shell（Windows `cmd /c`，Linux/macOS `/bin/sh`），可用管道与重定向。结果放在三个内建变量里：`shellout`（标准输出）、`shellerr`（标准错误）、`shellcode`（退出码，int），行尾换行会去掉。找不到命令会直接报错退出。

## 扩展库

查找顺序：程序所在目录 → 当前库所在目录 → `stuch.py` 同级的 `libs/` → `STUCH_PATH`。

- **stuch 库（`import`）**：普通 `.shk` 文件，只写定义，函数用 `onlystamp`，导入时不会执行块内代码。库里可再 `import`，循环导入会报 `Circular import detected: a -> b -> a`；同一库重复导入只生效一次。
- **Python 库（`usepylib`）**：`.py` 模块里给一个 `getReg()`，返回 `syms` / `tasks` / `conditions` / `chapters` 四键（都可省略），`chapters` 格式为 `{变量名: (类型名, 初始值)}`。模块里可 `import stuch`，用 `stuch.getCPT()`、`stuch.store()`、`stuch.work_dir()`、`stuch.CharacterError(...).throw()`。

自带三个基准库：

| 库 | 命令 | 说明 |
| --- | --- | --- |
| `fileio` | `fread` `flines` `fsize` `fexists` `fdir` `fwrite` `fappend` `fmkdir` `fmove` `fdelete` | 文本读写、追加、列目录、存在判断、改名、删除，路径相对程序目录 |
| `netlib` | `netget` `netpost` | HTTP 请求，正文写进当前变量，状态码在 `netstatus`，错误信息在 `neterror` |
| `winio` | `winopen` `wintitle` `winbg` `wincolor` `winrect` `wintext` `winline` `winclear` `winshow` `winkey` `winwait` `winclose` | tkinter 画布：开窗、上色、画矩形/线/文字、取按键、关闭；无图形环境自动无头，命令照跑 |

## 示例与测试

`examples/` 下八个文件都能直接跑：循环累加、stamp 递归算 fib(20)、文件 IO、HTTP、开窗画图、系统命令、导入库、同目录库。回归测试跑 `python tests/run_tests.py`，逐条比对输出并打印失败数。

## 已知限制

- 没有表达式层：运算都是「写进当前变量」，不能把 `a + b` 当参数嵌套。
- 没有作用域：所有变量和任务都是全局的。
- 只有一个当前变量，stamp 改过之后要自己 `switch` 回来。
- 参数个数、类型错误要等运行到那一行才发现。
- `go` 的字面量按空格切，含空格要加引号；列表/映射字面量写作 `[a,b]`、`{k:v}`，元素都是字符串。
- 条件任务只比较 int；字符串没有内建的拼接/切片任务。
- 递归深度受 `STUCH_MAX_STEPS` 限制；错误信息走标准输出而非 stderr，便于手机端看日志。
