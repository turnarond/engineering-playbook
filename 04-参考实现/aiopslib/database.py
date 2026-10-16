"""SQLite 查询 — 自动路径推导 + 预定义健康检查"""
import sqlite3
from pathlib import Path


def _find_root() -> Path:
    """从当前文件向上查找项目根目录 (包含 data/ 和 scripts/ 的目录)"""
    p = Path(__file__).resolve()
    for parent in p.parents:
        if (parent / "data").is_dir() and (parent / "scripts").is_dir():
            return parent
    # fallback: 相对于 scripts/aiopslib/ 上两级
    return Path(__file__).resolve().parent.parent.parent


class AiopDB:
    """AIBAS 业务数据库只读访问"""

    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = str(_find_root() / "data" / "bas-business.db")
        self.db_path = db_path

    def query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        """只读查询, 返回 Row 列表"""
        conn = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(sql, params).fetchall()
        finally:
            conn.close()
        return rows

    def query_one(self, sql: str, params: tuple = ()):
        """返回单个标量值, 无结果返回 None"""
        rows = self.query(sql, params)
        if not rows:
            return None
        return rows[0][0]

    # ---- 预定义检查 ----

    def check_rule_role(self) -> dict:
        """rule_role 分布: {global_guard: N, scene_trigger: N, scene_member: N}"""
        result = {}
        for role in ("global_guard", "scene_trigger", "scene_member"):
            result[role] = self._count("t_eca_policy", "rule_role=?", (role,))
        return result

    def check_mode_active(self) -> int:
        """活跃模式数"""
        return self._count("t_eca_modes", "is_active=1")

    def count_eca_rules(self) -> int:
        """ECA 规则总数 (生产最小集为 0 → 无 AlarmPublish 属预期)"""
        return self._count("t_eca_policy", "1=1")

    def check_fk_orphans(self, table: str, fk_col: str, ref_table: str) -> int:
        """FK 孤儿计数.
        注意: table/fk_col/ref_table 必须来自受信调用方 (非用户输入).
        """
        sql = f"SELECT COUNT(*) FROM {table} WHERE {fk_col} IS NOT NULL AND {fk_col} NOT IN (SELECT id FROM {ref_table})"
        return self._count_raw(sql)

    def check_enable_control(self) -> int:
        """point_type=2 且非CALC_ 且 enable_control=0 的点位数"""
        sql = "SELECT COUNT(*) FROM t_points WHERE point_type=2 AND enable_control=0 AND name NOT LIKE 'CALC\\_%' ESCAPE '\\'"
        return self._count_raw(sql)

    def _count(self, table: str, where: str, params: tuple = ()) -> int:
        sql = f"SELECT COUNT(*) FROM {table} WHERE {where}"
        return self._count_raw(sql, params)

    def _count_raw(self, sql: str, params: tuple = ()) -> int:
        conn = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
        try:
            return conn.execute(sql, params).fetchone()[0]
        finally:
            conn.close()
