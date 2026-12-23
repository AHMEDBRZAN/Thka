"""تصغير النماذج لتعمل في ذاكرة 8GB بلا بطاقة رسوم."""
import torch


def slim(m):
    """الطبقات الخطية تُخزّن بنصف الدقة، وتُوسّع لحظة حسابها فقط: نصف الذاكرة تقريباً."""
    def up(l, _): l._half = [p.data for p in l.parameters(recurse=False)]; [setattr(p, "data", p.data.float()) for p in l.parameters(recurse=False)]
    def down(l, _, o): [setattr(p, "data", h) for p, h in zip(l.parameters(recurse=False), l._half)]; l._half = None
    for l in m.modules():
        if isinstance(l, torch.nn.Linear): l.half(); l.register_forward_pre_hook(up); l.register_forward_hook(down)
    return m


def lift(m):
    """ما ليس خطياً يبقى بدقته الكاملة: صغير الحجم."""
    for l in m.modules():
        if not isinstance(l, torch.nn.Linear):
            for p in l.parameters(recurse=False): p.data = p.data.float()
            for k, b in l.named_buffers(recurse=False):
                if b is not None and b.is_floating_point(): l._buffers[k] = b.float()
    return slim(m)
