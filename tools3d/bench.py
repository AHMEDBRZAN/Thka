"""أين يضيع وقت المعالج؟"""
import time, torch
print(torch.__version__, "threads", torch.get_num_threads(), "mkl", torch.backends.mkl.is_available(), "onednn", torch.backends.mkldnn.is_available(), torch.backends.cpu.get_cpu_capability())
def T(n, f, k=6):
    f(); t = time.time(); [f() for _ in range(k)]; return print(f"{n}: {(time.time() - t) / k * 1e3:.0f}ms", flush=True)
x = torch.randn(1370, 1536); W = torch.randn(4096, 1536); H = W.half(); F = torch.nn.functional
with torch.inference_mode():
    for th in (1, 2):
        torch.set_num_threads(th); print("--", th); T("linear 17 GFLOP", lambda: F.linear(x, W)); T("half->float", lambda: H.float()); y = x.reshape(1, 1370, 24, 64).transpose(1, 2); T("sdpa", lambda: F.scaled_dot_product_attention(y, y, y)); T("gelu", lambda: F.gelu(x)); T("silu", lambda: F.silu(x))
