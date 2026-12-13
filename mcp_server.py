#!/usr/bin/env python3
"""MCP stdio server for GemuseAPI: muse_chat + workspace read/search tools.
Env: GEMUSEAPI_URL (default http://127.0.0.1:18610), GEMUSEAPI_KEY (worker key).
"""
import json, os, sys, urllib.request

BASE = os.environ.get("GEMUSEAPI_URL", "http://127.0.0.1:18610").rstrip("/")
KEY = os.environ.get("GEMUSEAPI_KEY", "")

TOOLS = [
 {"name":"muse_chat","description":"Chat with Muse via GemuseAPI","inputSchema":{"type":"object","properties":{"prompt":{"type":"string"},"model":{"type":"string","default":"muse-chat"}},"required":["prompt"]}},
 {"name":"workspace_list","description":"List files in a registered workspace folder","inputSchema":{"type":"object","properties":{"root":{"type":"string"},"path":{"type":"string","default":""}},"required":["root"]}},
 {"name":"workspace_read","description":"Read a text file in a registered workspace","inputSchema":{"type":"object","properties":{"root":{"type":"string"},"path":{"type":"string"}},"required":["root","path"]}},
 {"name":"workspace_search","description":"Search text in a registered workspace","inputSchema":{"type":"object","properties":{"root":{"type":"string"},"query":{"type":"string"}},"required":["root","query"]}},
]

def call(path, payload):
    req = urllib.request.Request(BASE+path, data=json.dumps(payload).encode(),
        headers={"Content-Type":"application/json","Authorization":"Bearer "+KEY}, method="POST")
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())

def run_tool(name, args):
    if name == "muse_chat":
        out = call("/v1/chat/completions", {"model":args.get("model","muse-chat"),
            "messages":[{"role":"user","content":args["prompt"]}]})
        return out["choices"][0]["message"]["content"]
    if name == "workspace_list":
        return json.dumps(call("/v1/workspace/list", args), ensure_ascii=False)
    if name == "workspace_read":
        return call("/v1/workspace/read", args)["content"]
    if name == "workspace_search":
        return json.dumps(call("/v1/workspace/search", args), ensure_ascii=False)
    raise ValueError("unknown tool "+name)

def main():
    for line in sys.stdin:
        line=line.strip()
        if not line: continue
        msg=json.loads(line); mid=msg.get("id"); method=msg.get("method","")
        if mid is None: continue
        try:
            if method=="initialize":
                result={"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"gemuseapi","version":"1.0"}}
            elif method=="tools/list":
                result={"tools":TOOLS}
            elif method=="tools/call":
                p=msg.get("params",{})
                result={"content":[{"type":"text","text":str(run_tool(p["name"],p.get("arguments",{})))}]}
            elif method=="ping":
                result={}
            else:
                raise ValueError("unknown method "+method)
            print(json.dumps({"jsonrpc":"2.0","id":mid,"result":result}), flush=True)
        except Exception as e:
            print(json.dumps({"jsonrpc":"2.0","id":mid,"error":{"code":-32000,"message":str(e)}}), flush=True)

if __name__=="__main__":
    main()
