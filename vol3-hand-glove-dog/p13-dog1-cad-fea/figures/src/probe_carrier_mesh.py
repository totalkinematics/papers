"""Probe the production FL carrier mesh at h = 2.0 mm (dog1 at the pinned commit).

Builds carrier_front(1) and the shared Wilson Q6 setup exactly as joint_b_strut_metrics does, and records
the element and node counts, the total and free DOF counts behind the SA-PCG systems logged by
run_instrumented_fea.py, and the voxel volume ratio. Output: figures/data/carrier_mesh.json.
"""
import sys

sys.dont_write_bytecode = True

import time  # noqa: E402

import _common as C  # noqa: E402


def main():
    t0 = time.perf_counter()
    with C.pinned_tree(("cad",)):
        import cad.build_carrier as bc
        front = bc.carrier_front(1)
        ctx = bc._carrier_fea_setup(front, 2.0, 1)
        nn = int(ctx["nn"])
        rec = {
            "commit": C.COMMIT,
            "source": C.cite("cad/build_carrier.py", C.find_line("cad/build_carrier.py", "def _carrier_fea_setup")),
            "call": "_carrier_fea_setup(carrier_front(1), 2.0, 1)",
            "voxel_mm": 2.0,
            "elements": int(ctx["ne"]),
            "nodes": nn,
            "dof_total": 3 * nn,
            "boss_nodes": int(len(ctx["boss_nodes"])),
            "pad_a_nodes": int(len(ctx["pad_a"])),
            "pad_b_nodes": int(len(ctx["pad_b"])),
            "vol_ratio": float(ctx["vol_ratio"]),
            "odd_cols": int(ctx["odd_cols"]),
        }
    run = C.read_json(C.DATA_DIR / "instrumented_run.json")
    nfr = sorted({int(r["nfr"]) for r in run["sapcg"]})
    rec["sapcg_free_dof"] = nfr
    rec["sapcg_fixed_dof"] = [rec["dof_total"] - n for n in nfr]
    rec["boss_fixed_dof"] = 3 * rec["boss_nodes"]
    rec["wall_s_this_run"] = round(time.perf_counter() - t0, 1)
    C.write_json(C.DATA_DIR / "carrier_mesh.json", rec)
    print("carrier mesh: %d hex, %d nodes, %d DOF total; SA-PCG free %s; fixed %s; boss DOF %d"
          % (rec["elements"], nn, rec["dof_total"], nfr, rec["sapcg_fixed_dof"], rec["boss_fixed_dof"]))


if __name__ == "__main__":
    main()
