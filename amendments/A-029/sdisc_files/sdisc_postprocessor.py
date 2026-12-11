"""sdisc_postprocessor.py - enveloppe OpenOOD/OpenMIBOOD (NON TESTEE : torch indisponible lors de l'ecriture).
A placer dans openood/postprocessors/ avec sdisc_core.py et sdisc_scorer.py, puis enregistrer (utils.py) et ajouter configs/postprocessors/sdisc.yml."""
from typing import Any

import numpy as np
import torch
import torch.nn as nn
from tqdm import tqdm

from .base_postprocessor import BasePostprocessor
from .sdisc_scorer import SDiscScorer


class SDiscPostprocessor(BasePostprocessor):
    def __init__(self, config):
        super(SDiscPostprocessor, self).__init__(config)
        self.args = self.config.postprocessor.postprocessor_args
        self.k, self.r, self.sigma = self.args.k, self.args.r, self.args.sigma
        self.args_dict = self.config.postprocessor.postprocessor_sweep
        self.setup_flag = False
        self._feats = None

    def _extract(self, net, loader, desc):
        out, labels = [], []
        net.eval()
        dev = next(net.parameters()).device
        with torch.no_grad():
            for batch in tqdm(loader, desc=desc, position=0, leave=True):
                _, feature = net(batch['data'].to(dev).float(), return_feature=True)
                out.append(feature.data.cpu().numpy())
                labels.append(batch['label'].cpu().numpy())
        return np.concatenate(out, axis=0), np.concatenate(labels, axis=0)

    def _fit(self):
        self.scorer = SDiscScorer(self.k, self.args.n_ref, self.args.n_cal, self.args.alpha, getattr(self, "seed", self.args.seed))
        self.scorer.fit(self._feats['train'][0], self._feats['val'][0], self._feats['train'][1])

    def setup(self, net: nn.Module, id_loader_dict, ood_loader_dict):
        if not self.setup_flag:
            self._feats = {'train': self._extract(net, id_loader_dict['train'], 'Setup train: '),
                           'val': self._extract(net, id_loader_dict['val'], 'Setup val: ')}
            self._fit()
            self.setup_flag = True

    @torch.no_grad()
    def postprocess(self, net: nn.Module, data: Any):
        output, feature = net(data, return_feature=True)
        s = self.scorer.anomaly(feature.data.cpu().numpy(), self.r, self.sigma)
        _, pred = torch.max(torch.softmax(output, dim=1), dim=1)
        return pred, torch.from_numpy(-s)

    def set_hyperparam(self, hyperparam: list):
        k, self.r, self.sigma = int(hyperparam[0]), hyperparam[1], hyperparam[2]
        if k != self.k:
            self.k = k
            self._fit()

    def get_hyperparam(self):
        return [self.k, self.r, self.sigma]
