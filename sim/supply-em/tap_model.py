"""Supply-current probes and substrate boundary condition for rcosc_top."""


def probe_groups(net):
    """Each mapped terminal belongs to one tap or to the shared return."""
    yield from net["taps"]
    if "shared_substrate" in net:
        yield net["shared_substrate"]


def substrate_probe(tap_map):
    """The VSS probe through which substrate charge returns on this layout.

    The tracer assigns substrate bulks to the sole contacted tap or to one
    shared group when several taps contact the substrate. The pre-implant
    map has no VSS bulk terminals.
    """
    groups = [g["id"] for g in probe_groups(tap_map["nets"]["vss"])
              if any(kind == "bulk" for _, _, _, kind in g["fed_terminals"])]
    if len(groups) > 1:
        raise ValueError(f"ambiguous substrate return through {groups}: rebuild the tap map")
    return groups[0] if groups else None


AS_EXTRACTED = "as-extracted"
IDEAL_SUBSTRATE_TIE = "ideal-vsubs-to-vss"


def substrate_model(tap_map):
    return IDEAL_SUBSTRATE_TIE if substrate_probe(tap_map) else AS_EXTRACTED
