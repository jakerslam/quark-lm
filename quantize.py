"""Portable group-wise INT8 / INT4 weight quantization & artifact accounting."""

import io
from typing import Any

import torch


def quantize_tensor(
    tensor: torch.Tensor, bits: int = 8, group_size: int = 64
) -> dict[str, Any]:
    """Symmetric group-wise quantization for 2D+ tensors."""
    if bits not in (4, 8):
        raise ValueError("bits must be 4 or 8")
    qmax = (1 << (bits - 1)) - 1  # 127 for int8, 7 for int4
    orig_shape = tuple(tensor.shape)
    flat = tensor.detach().cpu().float().reshape(-1)
    pad = (group_size - (flat.numel() % group_size)) % group_size
    if pad:
        flat = torch.cat((flat, torch.zeros(pad)))
    grouped = flat.view(-1, group_size)
    scales = grouped.abs().amax(dim=1, keepdim=True).clamp(min=1e-8) / qmax
    q = torch.clamp(torch.round(grouped / scales), -qmax, qmax).to(torch.int8)
    if bits == 4:
        # Pack two signed int4 values [-7, 7] -> unsigned [0, 15] per byte.
        u = (q + 8).to(torch.uint8).reshape(-1, 2)
        packed = (u[:, 0] << 4) | u[:, 1]
        data = packed
    else:
        data = q.reshape(-1)
    return {
        "qdata": data,
        "scales": scales.squeeze(1).half(),
        "shape": orig_shape,
        "pad": pad,
        "bits": bits,
        "group_size": group_size,
    }


def dequantize_tensor(payload: dict[str, Any]) -> torch.Tensor:
    bits = payload["bits"]
    group_size = payload["group_size"]
    scales = payload["scales"].float().unsqueeze(1)
    if bits == 4:
        packed = payload["qdata"]
        hi = ((packed >> 4) & 0x0F).to(torch.int8) - 8
        lo = (packed & 0x0F).to(torch.int8) - 8
        q = torch.stack((hi, lo), dim=1).reshape(-1, group_size).float()
    else:
        q = payload["qdata"].reshape(-1, group_size).float()
    flat = (q * scales).reshape(-1)
    if payload["pad"]:
        flat = flat[: -payload["pad"]]
    return flat.reshape(payload["shape"])


def quantize_state_dict(
    state_dict: dict[str, torch.Tensor], bits: int = 8, group_size: int = 64, min_elems: int = 1024
) -> dict[str, Any]:
    quantized = {}
    for name, tensor in state_dict.items():
        if tensor.ndim >= 2 and tensor.numel() >= min_elems and tensor.is_floating_point():
            quantized[name] = quantize_tensor(tensor, bits=bits, group_size=group_size)
        else:
            quantized[name] = tensor.detach().cpu()
    return quantized


def dequantize_state_dict(quantized: dict[str, Any]) -> dict[str, torch.Tensor]:
    out = {}
    for name, val in quantized.items():
        if isinstance(val, dict) and "qdata" in val:
            out[name] = dequantize_tensor(val)
        else:
            out[name] = val
    return out


def serialized_size_bytes(obj: Any) -> int:
    buf = io.BytesIO()
    torch.save(obj, buf)
    return buf.tell()
