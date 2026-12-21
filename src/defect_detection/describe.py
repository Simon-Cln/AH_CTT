"""Descripteur DINOv2 des tuiles.

Ce module a besoin de `torch` et `timm` (groupe de dépendances `ml`). Il n'est importé que là
où l'on décrit réellement des images, pour que le reste du paquet fonctionne sans eux.
"""

import numpy as np
import timm
import torch
import torch.nn.functional as F  # noqa: N812

MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


def default_device() -> str:
    return "mps" if torch.backends.mps.is_available() else "cpu"


class Describer:
    """Modèle DINOv2 gelé : une tuile en niveaux de gris -> une grille de descripteurs."""

    def __init__(self, model_name: str, input_size: int, device: str | None = None):
        self.device = device or default_device()
        self.input_size = input_size
        self.model = (
            timm.create_model(model_name, pretrained=True, img_size=input_size, num_classes=0)
            .eval()
            .to(self.device)
        )
        self.prefix = self.model.num_prefix_tokens
        self.mean = torch.tensor(MEAN, device=self.device).view(1, 3, 1, 1)
        self.std = torch.tensor(STD, device=self.device).view(1, 3, 1, 1)

    @torch.no_grad()
    def __call__(self, arrays: np.ndarray) -> torch.Tensor:
        """Descripteurs normalisés [B, N, C] des tuiles en niveaux de gris [B, H, W]."""
        x = torch.from_numpy(np.ascontiguousarray(arrays)).to(self.device).float().div(255)
        x = F.interpolate(
            x[:, None], size=self.input_size, mode="bilinear", antialias=True, align_corners=False
        )
        x = (x.expand(-1, 3, -1, -1) - self.mean) / self.std
        tokens = self.model.forward_features(x)[:, self.prefix :]
        return F.normalize(tokens, dim=-1)

    def numpy(self, arrays: np.ndarray) -> np.ndarray:
        """Même chose, en tableau `numpy` float32 : la forme attendue par `detect`."""
        return self(arrays).float().cpu().numpy()
