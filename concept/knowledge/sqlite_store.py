"""SQLite disk-backed partitioned knowledge store & real sourced historical/scientific facts (Cycle 11, P4/P5)."""

from dataclasses import dataclass
from pathlib import Path
import sqlite3


@dataclass(frozen=True)
class SourcedFact:
    fact_id: str
    domain: str        # "history" | "physics"
    subject: str
    predicate: str
    value: str
    unit: str
    condition: str
    source: str


REAL_SEED_FACTS: tuple[SourcedFact, ...] = (
    # History (authoritative standard dates)
    SourcedFact("h1", "history", "printing_press_gutenberg", "year", "1440", "CE", "circa", "standard_hist"),
    SourcedFact("h2", "history", "fall_of_constantinople", "year", "1453", "CE", "exact", "standard_hist"),
    SourcedFact("h3", "history", "columbus_first_voyage", "year", "1492", "CE", "exact", "standard_hist"),
    SourcedFact("h4", "history", "newton_principia", "year", "1687", "CE", "exact", "standard_hist"),
    SourcedFact("h5", "history", "wright_brothers_flight", "year", "1903", "CE", "exact", "standard_hist"),
    SourcedFact("h6", "history", "transistor_invention_bell_labs", "year", "1947", "CE", "exact", "standard_hist"),
    SourcedFact("h7", "history", "apollo_11_moon_landing", "year", "1969", "CE", "exact", "standard_hist"),
    SourcedFact("h8", "history", "world_wide_web_public", "year", "1991", "CE", "exact", "standard_hist"),
    # Physics / Semiconductor constants (standard CODATA / textbook values)
    SourcedFact("p1", "physics", "silicon_band_gap", "energy", "1.12", "eV", "300 K indirect", "textbook_semi"),
    SourcedFact("p2", "physics", "germanium_band_gap", "energy", "0.66", "eV", "300 K indirect", "textbook_semi"),
    SourcedFact("p3", "physics", "gaas_band_gap", "energy", "1.42", "eV", "300 K direct", "textbook_semi"),
    SourcedFact("p4", "physics", "speed_of_light_vacuum", "velocity", "299792458", "m/s", "exact SI", "CODATA"),
    SourcedFact("p5", "physics", "earth_surface_gravity", "acceleration", "9.80665", "m/s^2", "standard", "CODATA"),
    SourcedFact("p6", "physics", "water_boiling_point", "temperature", "100", "C", "1 atm", "standard_chem"),
    SourcedFact("p7", "physics", "water_freezing_point", "temperature", "0", "C", "1 atm", "standard_chem"),
    SourcedFact("p8", "physics", "absolute_zero", "temperature", "-273.15", "C", "exact SI", "CODATA"),
)


class SQLiteKnowledgeStore:
    """Disk-backed partitioned store using stdlib sqlite3 with indexed subject/domain lookups."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.execute(
            """CREATE TABLE IF NOT EXISTS facts (
                fact_id TEXT PRIMARY KEY,
                domain TEXT NOT NULL,
                subject TEXT NOT NULL,
                predicate TEXT NOT NULL,
                value TEXT NOT NULL,
                unit TEXT NOT NULL,
                condition TEXT NOT NULL,
                source TEXT NOT NULL
            )"""
        )
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_subject ON facts(subject)")
        self.conn.execute("CREATE INDEX IF NOT EXISTS idx_domain ON facts(domain)")
        self.conn.commit()

    def upsert(self, fact: SourcedFact) -> None:
        self.conn.execute(
            """INSERT OR REPLACE INTO facts
               (fact_id, domain, subject, predicate, value, unit, condition, source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (fact.fact_id, fact.domain, fact.subject, fact.predicate, fact.value, fact.unit, fact.condition, fact.source),
        )
        self.conn.commit()

    def bulk_insert(self, facts: list[SourcedFact]) -> None:
        self.conn.executemany(
            """INSERT OR REPLACE INTO facts
               (fact_id, domain, subject, predicate, value, unit, condition, source)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [(f.fact_id, f.domain, f.subject, f.predicate, f.value, f.unit, f.condition, f.source) for f in facts],
        )
        self.conn.commit()

    def get_by_subject(self, subject: str) -> list[SourcedFact]:
        cur = self.conn.execute(
            "SELECT fact_id, domain, subject, predicate, value, unit, condition, source FROM facts WHERE subject = ?",
            (subject,),
        )
        return [SourcedFact(*row) for row in cur.fetchall()]

    def count(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) FROM facts").fetchone()[0])

    def close(self) -> None:
        self.conn.close()
