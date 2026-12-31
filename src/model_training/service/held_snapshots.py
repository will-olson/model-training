"""Identities of bot research datasets held at source commit 4c8e8e2.

Canonical row hashes below were derived after byte-for-byte regeneration.
Raw-only entries identify exact files but cannot identify reserialized copies.
"""

RAW_HELD = {'00bf825efd0e97c9fd5aeac684d215dc5869e6b201206e808986897f34bc97db': 'out/multimodal/insurance_claims/train_eval.jsonl',
 '1ccff8e31542c7faab2e366282f5d07b07cf5528fa7d4c13b0dbe73e8a7c0df7': 'out/high_roi_private/kestrel_reconcile/pilot_matched.jsonl',
 '25edba02c13fb46c80c984b133381ca922fdd43c07fa3c1eb8e423109b737dba': 'out/text/support_escalation/quick_matched.jsonl',
 '493e5694b2cf3305d9e16fe3d0b525d0537ee15064932b68634ec0d2c20ea172': 'out/high_roi_private/vespera_support/pilot_matched.jsonl',
 '568f1213441c544894ee7824360a6e54f01e951dfa6fe425beef57309d941b15': 'out/high_roi_private/kestrel_reconcile/train_eval.jsonl',
 '6867272c3b434f6cac8d4b3ea23e7b407b91049a259fc41098d72d2acd376764': 'out/text/support_escalation/train_eval.jsonl',
 '6b7ecde251c87ea8fea6bd26f6a9341bf5538335f457b1b4acdbe5a555c484d8': 'out/high_roi_private/vespera_tools/pilot_matched.jsonl',
 '705012c2e69dba20cfe49ea938ba30391e5e5325401b56c50b93a675d565951f': 'out/high_roi_private/vespera_support/train_eval.jsonl',
 '791664903d985b08129c65fac1173fddb72e2ad38b059b7d85d16fb9c44538a4': 'out/multimodal/payroll_stubs/train_eval.jsonl',
 '80dc6c6e97b46db99afd3545551f6d047dbb23f9563259467c229f9b8f4376d0': 'out/high_roi_private/kestrel_reconcile/quick_matched.jsonl',
 '83554b7ccf9cc441f363218eb7cbae4393c69c7ccc3f9b0a5aa956efb258ed4b': 'out/multimodal/purchase_orders/train_eval.jsonl',
 '939286cef90fce70e350a4fec34b78a48f2d8e703c787ef898493daf3b7c3d31': 'out/high_roi_private/vespera_doc_to_json/quick_matched.jsonl',
 'bce9275876415d00f89ac57c5706eb2c021c27ee84707cea8383e02d3c2d866d': 'out/high_roi_private/vespera_tools/train_eval.jsonl',
 'be4649ca97e13402d895e947e7cd813ccac5a77d895d464ed0c923766b107686': 'out/high_roi_private/vespera_support/quick_matched.jsonl',
 'df68bae6a5cfab9065488121ef32e207cdf225bd054fc5cb8c71d758a039ab11': 'out/high_roi_private/vespera_doc_to_json/pilot_matched.jsonl',
 'e089aaae39936df8ed953af2ad32789038855d2db2b128b16a326d91b61a85d3': 'out/high_roi_private/vespera_doc_to_json/train_eval.jsonl',
 'f41f04588ac99e4e130a2091b62a2b97473d000fe5fc7423d3513b1da4cfcd88': 'out/text/support_escalation/pilot_matched.jsonl',
 'f61dd261513dd618c2285e8aff1307be4180481aff5a881146903b03a1626b40': 'out/multimodal/medical_billing/train_eval.jsonl',
 'fb43618ebeec40eeeb2a0044e40f84ca2e59a5d6452e484b35da90946763584f': 'out/high_roi_private/vespera_tools/quick_matched.jsonl'}

CANONICAL_HELD = {
 "19f99381db78bb08e5d95a5fd8978711f7015370dbc63f0932510a01b8fb12f7": "kestrel/train_eval",
 "cd0ca77f3b532bc6194a69f99669544b2e9fcb08dd69fd823c7cb6ef7d056194": "kestrel/quick_matched",
 "11b1e4548aeaa4eaf790d10921df77cdebf779294d6af9423696d79a58f21b1b": "kestrel/pilot_matched",'13840e4cacb066d438e4706f9eb345fa7258a3b4e92a1138afaa77ba074fbd2b': 'tools/train_eval',
 '20507769dbd19bc1a83ff1845a9d7af6eb415457e2f3efe1917e3ccabca9583a': 'tools/pilot_matched',
 '294b35b9cfbba1329149789110d0ed7c7d9227dd6a9a43022361da4eb027e646': 'support/train_eval',
 '39e124a4012b64567d166f25e5bdf81dbe29c24f928c2a33e15a3afd4e50754e': 'vespera/quick_matched',
 '7a089e3ff3eb5012d3007e1c9e4daf0870c6e923f0f64599488d05338b85564f': 'support/quick_matched',
 '7ca82339d814942a00056ebc76d6370361862ec0a12dda97325e1708141bf845': 'doc/pilot_matched',
 '93375715958ec72537294509429a05d05423e6d848da31b3792c87138eaf0b5d': 'support/pilot_matched',
 'a5503f9594177feb3b3c0d1659cbd5fa55232108be1948b3e01e17a4aab48c1c': 'vespera/train_eval',
 'a809dfae7c9a61a5c8f56de4481e0906e60979b049c10cb5b653920be6cb10d1': 'vespera/pilot_matched',
 'bd11ddd604e867b52d8ed73468b1e3dba8f00d5e83a526128a907922a4cb7b0d': 'doc/train_eval',
 'bff954e0a779edfee8ad07903b60b610240f252b7163df2b53c488a0eee9ada6': 'doc/quick_matched',
 'fd762f881f486a9a9ac7403d0e40d62a06e1bc73328f4e47bcf90fd8c7094300': 'tools/quick_matched'}

def refuse_held_snapshot(canonical_sha256, path=None):
    """Refuse named audit snapshots by canonical rows or original file bytes.

    Canonical fingerprints also apply to in-memory uploads. Exact raw-byte
    checks cover additional snapshots whose canonical rows are not available.
    Other data retains the normal validation path.
    """
    from hashlib import sha256
    from pathlib import Path

    source = CANONICAL_HELD.get(canonical_sha256)
    if not source and path is not None:
        source = RAW_HELD.get(sha256(Path(path).read_bytes()).hexdigest())
    if source:
        raise ValueError(
            f"Held research dataset ({source}); review its source audit before training."
        )
