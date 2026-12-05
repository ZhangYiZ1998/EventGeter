"""HumanML3D per-joint motion18 -> the motion16 layout the paper trains and evaluates on.

motion18 is ``[pos(3), vel(3), rot6d(6), rot6d_vel(6)]`` per joint; motion16 keeps position, velocity and rot6d and
adds the root-heading-aligned, root-relative joint XZ position and its one-frame velocity. The two functions below are
the paper's conversion, unchanged.
"""
from __future__ import annotations

from typing import Tuple

import torch
import torch.nn.functional as F


def _lazy_imports():
    from eventgeter.common.rotation_conversions import rotation_6d_to_matrix
    return None, None, rotation_6d_to_matrix, None, None


def _extract_aligned_joint_xz_and_vel(
    root_rot6d: torch.Tensor,
    joints_xyz: torch.Tensor,
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Express root-relative joint XZ positions and velocities in heading coordinates.

    Args:
        root_rot6d: Root rotations of shape ``[..., T, 6]`` or ``[T, 6]``.
        joints_xyz: Joint positions of shape ``[..., T, J, 3]`` or ``[T, J, 3]``.

    Returns:
        ``(aligned_xz, aligned_xz_velocity)`` tensors of shape ``[..., T, J, 2]``.
        Velocity is a one-frame backward difference; its first frame is zero.
    """
    _, _, rotation_6d_to_matrix, _, _ = _lazy_imports()

    rotation_mats = rotation_6d_to_matrix(root_rot6d)
    xznorm = torch.norm(rotation_mats[..., [0, 2], 2], dim=-1)
    target_z = torch.stack([torch.zeros_like(xznorm), rotation_mats[..., 1, 2], xznorm], dim=-1)
    target_z = F.normalize(target_z, dim=-1, eps=1e-8)
    target_x = torch.zeros_like(target_z)
    target_x[..., 0] = 1.0
    target_y = torch.cross(target_z, target_x, dim=-1)
    target_y = F.normalize(target_y, dim=-1, eps=1e-8)

    flip_mask = target_y[..., 1] < 0
    if flip_mask.any():
        target_y = target_y.clone()
        target_z = target_z.clone()
        target_y[flip_mask] = -target_y[flip_mask]
        target_z[flip_mask] = -target_z[flip_mask]

    target_rot = torch.stack([target_x, target_y, target_z], dim=-1)
    align_rot = torch.matmul(target_rot, rotation_mats.transpose(-1, -2))

    rel_xyz = joints_xyz - joints_xyz[..., 0:1, :]
    aligned_rel_xyz = torch.einsum('...ij,...kj->...ki', align_rot, rel_xyz)
    aligned_joint_xz = aligned_rel_xyz[..., [0, 2]]

    aligned_joint_xz_vel = torch.zeros_like(aligned_joint_xz)
    td = aligned_joint_xz.dim() - 3
    if aligned_joint_xz.shape[td] > 1:
        sa = [slice(None)] * aligned_joint_xz.dim()
        sb = [slice(None)] * aligned_joint_xz.dim()
        sd = [slice(None)] * aligned_joint_xz.dim()
        sa[td] = slice(1, None); sb[td] = slice(None, -1); sd[td] = slice(1, None)
        aligned_joint_xz_vel[tuple(sd)] = aligned_joint_xz[tuple(sa)] - aligned_joint_xz[tuple(sb)]

    return aligned_joint_xz, aligned_joint_xz_vel


def motion18_to_motion16(motion18: torch.Tensor) -> torch.Tensor:
    """Convert joint motion features to the evaluator's 16-channel layout.

    Args:
        motion18: Tensor of shape ``[T, J, D]`` with ``D >= 12``. Channels 0:3 are
            joint positions, 3:6 velocities, and 6:12 rot6d rotations.

    Returns:
        Tensor of shape ``[T, J, 16]`` containing the original position, velocity,
        and rot6d channels plus root-relative heading-aligned joint XZ position and
        one-frame XZ velocity.

    Raises:
        ValueError: If the input is not rank 3 or has fewer than 12 channels.
    """
    if motion18.ndim != 3 or motion18.shape[-1] < 12:
        raise ValueError(f'Expected (T,J,D>=12), got {tuple(motion18.shape)}')
    pos   = motion18[..., 0:3]
    vel   = motion18[..., 3:6]
    rot6d = motion18[..., 6:12]
    aligned_rel_xz, aligned_rel_xz_vel = _extract_aligned_joint_xz_and_vel(rot6d[:, 0], pos)
    return torch.cat([pos, vel, rot6d, aligned_rel_xz, aligned_rel_xz_vel], dim=-1)
