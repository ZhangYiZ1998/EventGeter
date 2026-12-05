#!/usr/bin/env python
"""Judge stage 2 (encoder + backbone frozen, heads trained verb by verb); writes a consolidated checkpoint with a judge_variant description.

Reuses (from eventgeter/judge/training/actdis.py, the original script) SingleVerbActJudgeDataset / collate_stage2 / build_trainer / freeze & activate; the loss is computed here
(the original Stage2LitModel calls compute_losses of the released library, whose three regularisers are all commented out, unlike at training time).
Default lambda_s=0.20, lambda_p=lambda_t=0 -- inferred: the original script calls the same compute_losses in both stages, and the stage-1 tfevents confirm smoothT was on.

Base (--base-ckpt):
  default run-dir/stage1/stage1_consolidated.ckpt; if missing, falls back to run-dir/stage1/best.ckpt (Lightning format, no variant description -> treated as the original Judge).
  example: --base-ckpt <run>/stage2/consolidated.ckpt --verbs look --part-override look=spine
          -> the other heads of the base are kept unchanged, only look is retrained.
Switches: --input (must match the base), --part-override, --reinit-head (re-initialise the heads to be trained first), the three lambdas.
Other: --verbs (default: the 36 used by the validation queries), --shard K/N, --merge (only merge verb_heads/*.pt), --smoke.
"""
import argparse, json, os, sys, time
from pathlib import Path

from eventgeter.judge.training import stage1 as S1
import torch
import torch.nn.functional as F
import lightning.pytorch as pl
from eventgeter.judge import action_judge as AJ
from eventgeter.judge.training import actdis as O
from eventgeter.judge import factory as JF
from eventgeter.judge.training import aux_arms as ARM
from eventgeter.common.datautil import get_config


def resolve_base(run, base_arg):
    if base_arg:
        return S1.from_launch(base_arg)
    for c in (run / 'stage1' / 'stage1_consolidated.ckpt', run / 'stage1' / 'best.ckpt'):
        if c.exists():
            return c
    raise FileNotFoundError(f'base not found: {run}/stage1/stage1_consolidated.ckpt or best.ckpt; pass --base-ckpt')


def load_base(cfg, base_path, input_arg, override, mirror_arg=None, topk_arg=None, topk_ratio_arg=None,
              erase_arg=None):
    ck = torch.load(base_path, map_location='cpu', weights_only=False)
    base_var = ck.get('judge_variant') or JF.make_variant()
    if input_arg is not None and input_arg != base_var['input']:
        raise RuntimeError(f"--input={input_arg} differs from the base's input variant {base_var['input']} (different encoder structure, cannot be mixed)")
    base_mirror = JF.variant_mirror(base_var)
    if mirror_arg is not None and mirror_arg != base_mirror:
        # the mirror convention does not change parameter shapes, so strict loading cannot catch it; it must be stopped here
        raise RuntimeError(f'--mirror={mirror_arg} differs from the base mirror convention {base_mirror} (the backbone was trained with the base convention)')
    base_topk = JF.variant_topk(base_var)
    if topk_arg is not None and topk_arg != base_topk:
        # the top-k rule does not change parameter shapes either; stage 2 must use the stage-1 rule, otherwise the heads are trained under different supervision
        raise RuntimeError(f'--topk={topk_arg} differs from the base MIL rule {base_topk} (the backbone was trained with the base rule)')
    base_ratio = JF.variant_topk_ratio(base_var)
    if topk_ratio_arg is not None and topk_ratio_arg != base_ratio:
        raise RuntimeError(f'--topk-ratio={topk_ratio_arg} differs from the base top-k ratio {base_ratio} (the backbone was trained with the base ratio)')
    base_erase = JF.variant_erase(base_var)
    if erase_arg is not None and erase_arg != base_erase:
        # erasing does not change parameter shapes either; stage 2 must use the stage-1 setting, otherwise the heads are trained under different augmentation
        raise RuntimeError(f'--erase setting {erase_arg} differs from the base temporal erasing {base_erase} (the backbone was trained with the base setting)')
    # keep every switch of the base (including head / mask_set / r141 statistics sha); only the part overrides are merged
    variant = JF.rebuild_variant(base_var, override)
    net = JF.build_judge(cfg, variant)
    JF.load_state_strict(net, ck['state_dict'] if 'state_dict' in ck else ck, variant)
    return net, variant, list(ck.get('trained_verbs') or [])


def all_head_verbs(net):
    """Head list for --all-heads. The original O.get_stage2_head_verbs takes only "keys of the original HumanML3D/action_dic.pkl & heads of the network",
    which would silently miss the heads added in vocabulary v3 (split posture heads, kneel, added heads) -> original list (order unchanged) + the network's extra heads appended in mask-table order.
    Older mask sets have no extra heads, so the list is identical to the original one (shard assignment and random streams unchanged)."""
    base = O.get_stage2_head_verbs(net)
    return base + [v for v in net.heads.keys() if v not in set(base)]


def reinit_head(net, cfg, verb, variant):
    net.heads[verb] = JF.make_head(cfg, verb, variant)          # fused head variants build a fused head
    JF.apply_masks(net, variant['masks'])


class Stage2Lit(pl.LightningModule):
    def __init__(self, net, act, lr, wd, lam, erase=None, erase_seed=0, arm_weight=False, lam_dir=0.0):
        super().__init__()
        self.net, self.act, self.lr, self.wd, self.lam = net, act, lr, wd, lam
        self.arm_weight, self.lam_dir = arm_weight, float(lam_dir)   # control arms (training/aux_arms.py); off by default = baseline
        self.erase = erase
        self.egen = torch.Generator().manual_seed(int(erase_seed) + 20260922) if erase else None

    def _modes(self):
        O.set_stage2_module_modes(self.net, self.act, training=self.training)
    def on_train_start(self): self._modes()
    def on_train_epoch_start(self): self._modes()
    def on_validation_epoch_start(self): self._modes()

    def _one(self, x, tm, y, prefix, suffix, w=None, rev=None):
        out = self.net(x, [self.act] * x.shape[0], tm)
        cfg = self.net.cfg
        if w is None:
            cls = F.binary_cross_entropy_with_logits(out['pooled_logits'], y.float(),
                                                     pos_weight=torch.tensor(float(cfg.pos_weight), device=y.device))
        else:
            cls = ARM.weighted_cls(out['pooled_logits'], y, w, cfg.pos_weight)
        sm = AJ.temporal_smoothness_loss_masked(out['probs_map'], time_mask=tm, beta=cfg.smooth_l1_beta)
        sp = AJ.part_sparsity_loss_masked(out['probs_map'], time_mask=tm)
        st = AJ.time_sparsity_loss_masked(out['probs_map'], time_mask=tm)
        total = cls + self.lam[0] * sm + self.lam[1] * sp + self.lam[2] * st
        kw = dict(on_epoch=True, sync_dist=True, batch_size=x.shape[0])
        for k, v in [('loss_cls', cls), ('loss_smoothT', sm), ('loss_sparseP', sp), ('loss_sparseT', st)]:
            self.log(f'{prefix}/{k}{suffix}', v.detach(), **kw)
        if rev is not None:
            ld, n_el, frac = ARM.direction_loss(self.net, out['logits_map'], [self.act] * x.shape[0], y, rev, tm)
            total = total + self.lam_dir * ld
            self.log(f'{prefix}/loss_dir{suffix}', ld.detach(), **kw)
            self.log(f'{prefix}/dir_rev_frac{suffix}', float(frac), **kw)
        return total

    def _step(self, batch, prefix):
        x, tm, y = batch[:3]
        arms = len(batch) > 3 and prefix == 'train'        # control arms act on the training set only
        w = batch[3] if arms and self.arm_weight else None
        rev = batch[4] if arms and self.lam_dir > 0 else None
        total = self._one(x, tm, y, prefix, '', w, rev)
        kw = dict(on_epoch=True, sync_dist=True, batch_size=x.shape[0])
        if self.erase is not None and prefix == 'train':   # the validation set stays clean, the same rule as stage 1
            tmb = tm.bool()
            em = JF.sample_erase_mask(tmb.detach().cpu(), self.erase, self.egen).to(tmb.device)
            tot_e = self._one(x, tmb & ~em, y, prefix, '_erase', w, rev)
            lam_e = float(self.erase['lam'])
            total = (total + lam_e * tot_e) / (1.0 + lam_e)
            self.log(f'{prefix}/erase_frac',
                     (em & tmb).sum().float() / tmb.sum().float().clamp_min(1.0), **kw)
        self.log(f'{prefix}/loss', total, prog_bar=True, **kw)
        return total

    def training_step(self, b, i): return self._step(b, 'train')
    def validation_step(self, b, i): return self._step(b, 'val')
    def configure_optimizers(self):
        ps = [p for p in self.net.parameters() if p.requires_grad]
        if not ps:
            raise RuntimeError(f'{self.act} has no trainable parameters')
        return torch.optim.Adam(ps, lr=self.lr, weight_decay=self.wd)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--base-ckpt', default=None)
    ap.add_argument('--input', default=None, choices=JF.INPUTS, help='must match the base; omitted = taken from the base')
    ap.add_argument('--part-override', nargs='*', default=[])
    ap.add_argument('--mirror', default=None, choices=JF.MIRRORS, help='must match the base; omitted = taken from the base')
    ap.add_argument('--topk', default=None, choices=JF.TOPK_MODES, help='must match the base; omitted = taken from the base')
    ap.add_argument('--topk-ratio', type=float, default=None, help='must match the base; omitted = taken from the base')
    ap.add_argument('--erase', action='store_true', help='random temporal erasing; must match the base (omitted = the base setting)')
    ap.add_argument('--erase-ratio-lo', type=float, default=0.15)
    ap.add_argument('--erase-ratio-hi', type=float, default=0.30)
    ap.add_argument('--erase-min-block', type=int, default=JF.ERASE_MIN_BLOCK)
    ap.add_argument('--erase-max-blocks', type=int, default=JF.ERASE_MAX_BLOCKS)
    ap.add_argument('--erase-lam', type=float, default=JF.ERASE_LAM)
    ap.add_argument('--reinit-head', action='store_true')
    ap.add_argument('--verbs', nargs='*', default=None)
    ap.add_argument('--keep-current', action='store_true',
                    help='keep the intermediate Lightning ckpts under stage2/_current/<head>/ (about 1.2 GB full model per head; by default deleted once the head .pt is written)')
    ap.add_argument('--all-heads', action='store_true',
                    help='train every head: the original stage-2 head list (actdis.get_stage2_head_verbs) plus the heads the network adds; exclusive with --verbs')
    ap.add_argument('--shard', default=None)
    ap.add_argument('--batch-size', type=int, default=176)
    ap.add_argument('--lr', type=float, default=5e-5)
    ap.add_argument('--weight-decay', type=float, default=1e-4)
    ap.add_argument('--patience', type=int, default=15)
    ap.add_argument('--max-epochs', type=int, default=1000)
    ap.add_argument('--num-workers', type=int, default=2)
    ap.add_argument('--lam-smooth', type=float, default=0.20)
    ap.add_argument('--lam-sparse-p', type=float, default=0.0)
    ap.add_argument('--lam-sparse-t', type=float, default=0.0)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--smoke-names', type=int, default=150, help='smoke run: first N sample names per split')
    ap.add_argument('--merge', action='store_true')
    ap.add_argument('--action-dic', default=None, help='source pkl of the MIL positive / negative bags; omitted = the original HumanML3D/action_dic.pkl')
    ap.add_argument('--arm-weight', action='store_true', help='control arm: positives weighted by annotation consistency k/n (must match stage 1)')
    ap.add_argument('--arm-dir-lam', type=float, default=0.0, help='control arm: lambda of the direction auxiliary supervision (0 = off)')
    S1.add_dataset_arg(ap)
    a = ap.parse_args()
    S1.setup_dataset(a)
    if not (a.all_heads or a.verbs):
        raise SystemExit('give --all-heads (as in the paper) or --verbs')

    run = S1.from_launch(a.run_dir); s2 = run / 'stage2'; heads_dir = s2 / 'verb_heads'; heads_dir.mkdir(parents=True, exist_ok=True)
    cfg = get_config(str(S1.DIS_CFG))
    base = resolve_base(run, a.base_ckpt)
    override = JF.parse_part_override(a.part_override)
    erase_arg = JF.make_erase(a.erase_ratio_lo, a.erase_ratio_hi, a.erase_min_block,
                              a.erase_max_blocks, a.erase_lam) if a.erase else None
    net, variant, base_trained = load_base(cfg, base, a.input, override, a.mirror, a.topk, a.topk_ratio, erase_arg)
    if a.dataset_cfg is not None:                       # the base must come from the same dataset (mask table / 141-D statistics)
        want_ms = JF.mask_set_for_file(S1.DC.artifact('mask_file'))
        if JF.variant_mask_set(variant) != want_ms:
            raise RuntimeError(f'base mask set {JF.variant_mask_set(variant)} differs from the configuration\'s {want_ms}')
        if variant['input'] == 'r141' and JF.variant_norm_path(variant).resolve() != S1.DC.artifact('norm').resolve():
            raise RuntimeError(f'base 141-D statistics {JF.variant_norm_path(variant)} differ from the configuration\'s {S1.DC.artifact("norm")}')
    erase = JF.variant_erase(variant)
    if a.all_heads and a.verbs:
        raise ValueError('--all-heads and --verbs are mutually exclusive')
    verbs = all_head_verbs(net) if a.all_heads else a.verbs
    missing = [v for v in verbs if v not in net.heads]
    if missing:
        raise KeyError(f'these verbs have no head: {missing}')
    print(f"[base] {base}  input={variant['input']}  head={JF.variant_head(variant)}  mask_set={JF.variant_mask_set(variant)}  {len(verbs)} verbs  mirror={variant['mirror']}  top-k={JF.variant_topk(variant)} ratio={JF.variant_topk_ratio(variant)} (installed {JF.installed_topk()} ratio {JF.installed_topk_ratio()})  part overrides={variant['part_override'] or 'none'}  {len(base_trained)} verbs already trained in the base", flush=True)
    print(f"[rule] random temporal erasing={erase or 'none'} (from the base; training set only)", flush=True)

    if a.merge:
        done, skipped = [], []
        for v in verbs:
            f = heads_dir / f'{v}.pt'
            if f.exists():
                net.heads[v].load_state_dict(torch.load(f, map_location='cpu', weights_only=False)['state_dict'], strict=True)
                done.append(v)
            elif (heads_dir / f'{v}.skip.json').exists():
                skipped.append(v)            # as the original flow: keep the base (stage-1) weights, not counted as trained
            else:
                raise FileNotFoundError(f'head of {v} is not finished (neither {f.name} nor a skip record): {f}')
        JF.apply_masks(net, variant['masks']); JF.check_masks(net, variant['masks'])
        trained = [v for v in net.heads if v in set(base_trained) | set(done)]
        out = s2 / 'consolidated.ckpt'
        JF.save_consolidated(out, net, variant, trained, base_checkpoint=str(base), retrained_verbs=done, skipped_verbs=skipped,
                             lambdas={'smooth': a.lam_smooth, 'sparse_p': a.lam_sparse_p, 'sparse_t': a.lam_sparse_t})
        print(f'[merge] {len(done)} heads of this run + {len(base_trained)} already trained in the base; {len(skipped)} skipped (stage-1 weights kept): {skipped} -> {out}', flush=True)
        return

    if a.shard:
        k, n = map(int, a.shard.split('/')); verbs = [v for i, v in enumerate(verbs) if i % n == k]
    pl.seed_everything(a.seed, workers=True)
    torch.set_float32_matmul_precision('high')
    maxn = a.smoke_names if a.smoke else 0
    tr = S1.build_motion_dict_no_h5(None, 'train', maxn, variant['input']); va = S1.build_motion_dict_no_h5(None, 'val', maxn, variant['input'])
    actdic, actdic_path, actdic_sha, negex_sha = S1.setup_action_dic(a.action_dic)
    arms_meta = S1.install_arms(a, actdic_path, list(net.heads.keys()))
    opt = O.make_stage_opt(a.batch_size, a.max_epochs, a.lr, str(s2), a.num_workers, a.patience, a.weight_decay)
    (s2 / f'run_meta_{(a.shard or "all").replace("/", "of")}.json').write_text(json.dumps(
        {'argv': sys.argv, 'base': str(base), 'variant': {'input': variant['input'], 'part_override': variant['part_override'],
                                                          'head': JF.variant_head(variant), 'mask_set': JF.variant_mask_set(variant)},
         'mirror': variant['mirror'], 'topk': JF.variant_topk(variant), 'topk_ratio': JF.variant_topk_ratio(variant), 'erase': erase, 'verbs': verbs, 'lambdas': [a.lam_smooth, a.lam_sparse_p, a.lam_sparse_t], 'reinit_head': a.reinit_head, 'action_dic': actdic_path, 'action_dic_sha16': actdic_sha, 'neg_exclude_sha16': negex_sha, 'arms': arms_meta,
         'started': time.strftime('%Y-%m-%dT%H:%M:%S'), 'host': os.uname().nodename}, ensure_ascii=False, indent=1))
    log = open(s2 / f'train_{(a.shard or "all").replace("/", "of")}.jsonl', 'a')
    for v in verbs:
        f = heads_dir / f'{v}.pt'
        if f.exists():
            print(f'[{v}] done, skipping', flush=True); continue
        if (heads_dir / f'{v}.skip.json').exists():
            print(f'[{v}] recorded as skipped for lack of data', flush=True); continue
        if a.reinit_head:
            reinit_head(net, cfg, v, variant)
        O.freeze_shared_extractor(net); O.activate_only_one_head(net, v)
        n_train = O.count_trainable_params(net)
        expect = sum(p.numel() for p in net.heads[v].parameters())
        if n_train != expect:
            raise RuntimeError(f'[{v}] {n_train} trainable parameters != {expect} parameters of the head (freezing did not take effect)')
        dm = O.SingleVerbDataModule(None, opt, act_name=v, train_data_dic=tr, val_data_dic=va, act_dic=actdic)
        try:
            dm.setup('fit')
        except ValueError as exc:
            # as the original flow (stage-2 loop of eventgeter/judge/training/actdis.py): verbs lacking positives (or negatives) in train/val are skipped, the head keeps its stage-1 weights.
            # (e.g. 33 of 282 heads have no validation positive.) Only ValueError is caught (the dataset's missing-sample error).
            (heads_dir / f'{v}.skip.json').write_text(json.dumps({'verb': v, 'reason': str(exc)}, ensure_ascii=False))
            log.write(json.dumps({'verb': v, 'skipped': str(exc)}, ensure_ascii=False) + '\n'); log.flush()
            print(f'[{v}] skipped: {exc}', flush=True)
            continue
        trainer, best_cb = O.build_trainer(str(s2 / '_current' / v), 2 if a.smoke else a.max_epochs, a.patience)
        if a.smoke:
            trainer.limit_train_batches = 2; trainer.limit_val_batches = 2
        t0 = time.time()
        before = {k: t.detach().cpu().clone() for k, t in net.state_dict().items() if not k.startswith('heads.')}
        trainer.fit(Stage2Lit(net, v, a.lr, a.weight_decay, (a.lam_smooth, a.lam_sparse_p, a.lam_sparse_t),
                              erase=erase, erase_seed=a.seed, arm_weight=a.arm_weight, lam_dir=a.arm_dir_lam), datamodule=dm)
        if best_cb.best_model_path:
            ck = torch.load(best_cb.best_model_path, map_location='cpu', weights_only=False)['state_dict']
            hs = {k[len(f'net.heads.{v}.'):]: t for k, t in ck.items() if k.startswith(f'net.heads.{v}.')}
            net.heads[v].load_state_dict(hs, strict=True)
            JF.apply_masks(net, variant['masks'])
        after = net.state_dict()
        moved = [k for k in before if not torch.equal(before[k], after[k].detach().cpu())]
        if moved:
            raise RuntimeError(f'[{v}] frozen shared parameters were changed: {moved[:3]}')
        torch.save({'verb': v, 'state_dict': {k: t.detach().cpu() for k, t in net.heads[v].state_dict().items()}}, f)
        if not a.keep_current:
            # the head weights are in f; best/last in _current/<v>/ are full models (frozen part equal to the base); only the *.ckpt of this head directory are deleted
            chk = torch.load(f, map_location='cpu', weights_only=False)['state_dict']
            if set(chk) != set(net.heads[v].state_dict()):
                raise RuntimeError(f'[{v}] key set of the head weight file read back is wrong; intermediate ckpts not deleted')
            for c in sorted((s2 / '_current' / v).glob('*.ckpt')):
                c.unlink()
        rec = {'verb': v, 'n_pos_train': len(dm.train_dataset.pos_motion_names), 'n_pos_val': len(dm.val_dataset.pos_motion_names),
               'best_val_loss': float(best_cb.best_model_score) if best_cb.best_model_score is not None else None,
               'epochs': trainer.current_epoch, 'sec': round(time.time() - t0, 1)}
        log.write(json.dumps(rec) + '\n'); log.flush()
        print(f'[{v}] done {rec}', flush=True)


if __name__ == '__main__':
    main()
