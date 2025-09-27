from pathlib import Path
path = Path("dedup-service/app/database.py")
text = path.read_text(encoding="utf-8")
text = text.replace("    def create_tables(self):\n        \"\"\"创建必要的数据表\"\"\"\n\n    def _calculate_hamming_distance(self, hash1: int, hash2: int) -> int:\n        return bin(hash1 ^ hash2).count('1')\n\n        create_table_sql = \"\"\"", "    def create_tables(self):\n        \"\"\"创建必要的数据表\"\"\"\n        create_table_sql = \"\"\"")
if "    def _calculate_hamming_distance" not in text:
    insert = "    def _calculate_hamming_distance(self, hash1: int, hash2: int) -> int:\n        return bin(hash1 ^ hash2).count('1')\n\n"
    marker = "        return None\n\n    def insert_content"
    if marker not in text:
        raise SystemExit('marker not found for inserting helper')
    text = text.replace(marker, insert + "    def insert_content", 1)
else:
    # ensure helper located before find_similar_content
    pass
path.write_text(text, encoding="utf-8")
