"""يتأكد أن Blender MCP يتحكم فعلاً في Blender: يبني مشهداً صغيراً عبر البروتوكول."""
import asyncio, os, subprocess, sys, time, socket
T = os.environ.get("TOOLS3D", "/workspaces/tools3d")
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
E = {**os.environ, "DISABLE_TELEMETRY": "true"}; BOOT = f"import bpy,shutil,os;p='{T}/mcp-for-blender/addon.py';bpy.ops.preferences.addon_install(filepath=p,overwrite=True);bpy.ops.preferences.addon_enable(module='addon');bpy.ops.wm.save_userpref()"
b = subprocess.Popen(["xvfb-run", "-a", "blender", "--python-expr", BOOT], env=E, stdout=open("/tmp/blender-mcp.log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
def up():
    try: socket.create_connection(("localhost", 9876), 1).close(); return True
    except OSError: return False
async def go():
    async with stdio_client(StdioServerParameters(command=f"{T}/venv-mcp/bin/mcp-for-blender", env=E)) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize(); L = [t.name for t in (await s.list_tools()).tools]; print("TOOLS", len(L), L[:8]); n = next(t for t in L if "execute" in t)
            sch = next(t for t in (await s.list_tools()).tools if t.name == n).inputSchema; k = next(p for p in sch["properties"] if "code" in p); a = {k: "import bpy\nfor i in range(3): bpy.ops.mesh.primitive_cone_add(location=(i*2,0,0))\nprint(len(bpy.data.objects))"} | {p: "check" for p in sch.get("required", []) if p != k}
            r = await s.call_tool(n, a); print("CALL", n, "ERR" if r.isError else "OK", str(r.content[0].text)[:200])
try:
    for _ in range(60):
        if up(): break
        time.sleep(1)
    print("BLENDER PORT", up()); asyncio.run(asyncio.wait_for(go(), 120))
finally:
    import signal; os.killpg(b.pid, signal.SIGTERM)
