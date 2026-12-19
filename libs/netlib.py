import os
import urllib.request
import urllib.error


TIMEOUT = float(os.environ.get("STUCH_NET_TIMEOUT", "15"))
AGENT = "Stuchkut-netlib/1.0"


def getReg():
    return {
        "syms": {
            "netget": sym_netget,
            "netpost": sym_netpost,
        },
        "characters": {
            "netstatus": ("int", 0),
            "neterror": ("str", ""),
        },
    }


def lib():
    import stuch
    return stuch


def fail(stuch, info):
    stuch.LibError(info, "netlib").throw()


def endpoint(stuch, raw):
    url = stuch.unquote(raw)
    if not url:
        fail(stuch, "请求地址不能为空")
    if not (url.startswith("http://") or url.startswith("https://")):
        fail(stuch, f"只支持 http/https 地址：{url}")
    return url


def body_text(args):
    text = " ".join(args).strip()
    return text[1:-1] if len(text) >= 2 and text.startswith('"') and text.endswith('"') else text


def request(stuch, req):
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            raw = res.read()
            stuch.getCPT("netstatus").value = res.status
            stuch.getCPT("neterror").value = ""
            return raw.decode("utf-8", "replace"), res.status
    except urllib.error.HTTPError as err:
        raw = err.read()
        stuch.getCPT("netstatus").value = err.code
        stuch.getCPT("neterror").value = str(err)
        return raw.decode("utf-8", "replace"), err.code
    except urllib.error.URLError as err:
        stuch.getCPT("netstatus").value = 0
        stuch.getCPT("neterror").value = str(err.reason)
        fail(stuch, f"请求失败：{err.reason}")
    except OSError as err:
        stuch.getCPT("netstatus").value = 0
        stuch.getCPT("neterror").value = str(err)
        fail(stuch, f"请求失败：{err}")


def sym_netget(args):
    stuch = lib()
    if not args:
        fail(stuch, "netget 需要一个地址")
    url = endpoint(stuch, args[0])
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    text, _ = request(stuch, req)
    stuch.store(text, "str")


def sym_netpost(args):
    stuch = lib()
    if not args:
        fail(stuch, "netpost 需要 <地址> <请求体>")
    url = endpoint(stuch, args[0])
    payload = body_text(args[1:]).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"User-Agent": AGENT, "Content-Type": "text/plain; charset=utf-8"},
        method="POST",
    )
    text, _ = request(stuch, req)
    stuch.store(text, "str")
