"""Hierarchical semantic addressing decoupled from immutable primitive UIDs."""

from concept.ontology.schema import Primitive


class SemanticAddressTree:
    """Tree index mapping immutable UIDs <-> hierarchical dotted addresses."""

    def __init__(self) -> None:
        self._by_uid: dict[str, Primitive] = {}
        self._uid_by_addr: dict[str, str] = {}

    def register(self, primitive: Primitive) -> None:
        if primitive.uid in self._by_uid:
            raise ValueError(f"duplicate primitive uid: {primitive.uid}")
        if primitive.address in self._uid_by_addr:
            raise ValueError(f"duplicate address {primitive.address} for {primitive.uid}")
        self._by_uid[primitive.uid] = primitive
        self._uid_by_addr[primitive.address] = primitive.uid

    def get(self, uid: str) -> Primitive:
        return self._by_uid[uid]

    def by_address(self, address: str) -> Primitive | None:
        uid = self._uid_by_addr.get(address)
        return self._by_uid[uid] if uid is not None else None

    def parent_address(self, address: str) -> str | None:
        if "." not in address:
            return None
        return address.rsplit(".", 1)[0]

    def ancestor_addresses(self, address: str) -> list[str]:
        parts = address.split(".")
        return [".".join(parts[:i]) for i in range(1, len(parts))]

    def ancestors(self, uid: str) -> list[Primitive]:
        addr = self._by_uid[uid].address
        out = []
        for anc_addr in self.ancestor_addresses(addr):
            p = self.by_address(anc_addr)
            if p is not None:
                out.append(p)
        return out

    def descendants(self, uid: str) -> list[Primitive]:
        prefix = self._by_uid[uid].address + "."
        return [
            p for p in self._by_uid.values() if p.address.startswith(prefix)
        ]

    def subtree(self, address_prefix: str) -> list[Primitive]:
        return [
            p
            for p in self._by_uid.values()
            if p.address == address_prefix or p.address.startswith(address_prefix + ".")
        ]

    def migrate_address(self, uid: str, new_address: str) -> None:
        """Reorganize hierarchical address while preserving immutable uid."""
        if new_address in self._uid_by_addr and self._uid_by_addr[new_address] != uid:
            raise ValueError(f"target address {new_address} already occupied")
        prim = self._by_uid[uid]
        del self._uid_by_addr[prim.address]
        prim.address = new_address
        self._uid_by_addr[new_address] = uid

    def all_primitives(self) -> list[Primitive]:
        return sorted(self._by_uid.values(), key=lambda p: [int(x) for x in p.address.split(".")])
